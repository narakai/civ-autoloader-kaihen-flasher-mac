"""ESP32-S3 flashing for SeanHeuc/Civ-Autoloader.

Downloads the project's own prebuilt release package (which ships its own
`flash_prebuilt.py`, built on esptool) and runs that script rather than
re-implementing its key-blob generation — that format is this upstream
project's own detail, not ours to re-derive.
"""

import json
import os
import re
import subprocess
import sys
import zipfile

from . import net, paths

REPO = "SeanHeuc/Civ-Autoloader"
RELEASES_LATEST_API = "https://api.github.com/repos/{}/releases/latest".format(REPO)

_PCT_RE = re.compile(r"(\d{1,3})(?:\.\d+)?\s*%")


class FlashError(Exception):
    pass


def package_dir():
    return os.path.join(paths.app_data_dir(), "civ-autoloader-esp32")


def _find_asset(release, name_prefix):
    for asset in release.get("assets", []):
        if asset["name"].startswith(name_prefix) and asset["name"].endswith(".zip"):
            return asset
    return None


def ensure_package(log=None, force=False):
    """Download + extract the latest Civ-Autoloader ESP32 release package.

    Returns the directory containing flash_prebuilt.py and the images.
    Skips the download if a package is already extracted here and
    force is False (first run only, same pattern as the other asset
    downloaders in this app).
    """
    out_dir = package_dir()
    marker = os.path.join(out_dir, ".release-tag")
    req = net.request(RELEASES_LATEST_API)
    with net.urlopen(req, timeout=30) as resp:
        release = json.loads(resp.read().decode("utf-8"))
    tag = release.get("tag_name", "")

    if not force and os.path.isdir(out_dir) and os.path.isfile(marker):
        with open(marker) as f:
            if f.read().strip() == tag:
                if log:
                    log("Civ-Autoloader ESP32 package already up to date (" + tag + ").")
                return out_dir

    asset = _find_asset(release, "Civ-Autoloader-esp32-")
    if not asset:
        raise FlashError("No Civ-Autoloader-esp32-*.zip asset in the latest release.")

    if log:
        log("Downloading " + asset["name"] + " (" + tag + ")...")
    os.makedirs(out_dir, exist_ok=True)
    zip_path = os.path.join(out_dir, asset["name"])
    req = net.request(asset["browser_download_url"])
    with net.urlopen(req, timeout=120) as resp, open(zip_path, "wb") as f:
        while True:
            chunk = resp.read(1024 * 1024)
            if not chunk:
                break
            f.write(chunk)

    if log:
        log("Extracting...")
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(out_dir)
    os.remove(zip_path)

    # The release zips contain one top-level folder; flatten it so
    # flash_prebuilt.py ends up directly under out_dir.
    entries = [e for e in os.listdir(out_dir) if not e.startswith(".")]
    subdirs = [e for e in entries if os.path.isdir(os.path.join(out_dir, e))]
    if len(subdirs) == 1 and not os.path.isfile(os.path.join(out_dir, "flash_prebuilt.py")):
        inner = os.path.join(out_dir, subdirs[0])
        for name in os.listdir(inner):
            os.rename(os.path.join(inner, name), os.path.join(out_dir, name))
        os.rmdir(inner)

    with open(marker, "w") as f:
        f.write(tag)

    if log:
        log("Package ready (" + tag + ").")
    return out_dir


def flash(pkg_dir, keys_path, port, progress=None, log=None, stage=None, timeout=300):
    """Run the package's own flash_prebuilt.py --keys ... --port ... .

    Returns True on success. Streams esptool's own progress output through
    progress()/log()/stage() the same way the old esp32_flash.flash() did.
    """
    script = os.path.join(pkg_dir, "flash_prebuilt.py")
    if not os.path.isfile(script):
        raise FlashError("flash_prebuilt.py not found in " + pkg_dir)
    if not os.path.isfile(keys_path):
        raise FlashError("prod.keys not found at " + keys_path)

    cmd = [sys.executable, script, "--keys", keys_path, "--port", port]
    if log:
        log("Running: " + " ".join(cmd))

    proc = subprocess.Popen(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, bufsize=1,
    )

    state = {"last_pct": -1, "stage": ""}

    def set_stage(value):
        if state["stage"] != value:
            state["stage"] = value
            if stage:
                stage(value)

    def handle_line(line):
        line = line.strip()
        if not line:
            return
        low = line.lower()
        if "writing at" in low:
            m = _PCT_RE.search(line)
            if m:
                pct = max(0, min(100, int(m.group(1))))
                if pct != state["last_pct"]:
                    state["last_pct"] = pct
                    if progress:
                        progress(pct)
            set_stage("Writing firmware...")
            return
        if "connecting" in low:
            set_stage("Connecting to board...")
        elif "erasing flash" in low or "full chip erase" in low:
            set_stage("Erasing flash...")
        elif "verifying" in low:
            set_stage("Verifying flash...")
        elif "hard resetting" in low:
            set_stage("Restarting board...")
        if log:
            log(line)

    timed_out = False
    try:
        for raw_line in proc.stdout:
            handle_line(raw_line)
        proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=5)
        timed_out = True

    if timed_out:
        if log:
            log("Timed out waiting for the flasher.")
        return False

    if log:
        log("flash_prebuilt.py exit code: " + str(proc.returncode))
    return proc.returncode == 0
