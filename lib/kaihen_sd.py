"""SD card contents for Civ-Autoloader: kaiHEN (SeanHeuc fork) + nx2-flow.

Downloads the upstream releases this user's working setup actually uses
(not the old s8n/CivSwitchFS-kaiHEN pinned manifest) and copies their
sdcard/ folders onto the card root, hash-verifying every copied file.
"""

import hashlib
import json
import os
import shutil
import zipfile

from . import net, paths

# macOS writes a hidden AppleDouble "._name" sidecar (resource fork) next
# to every file it copies onto a filesystem without native resource-fork
# support (FAT32/exFAT). The Switch doesn't understand these, and tools
# that scan a folder's contents (e.g. nx2-flow's games/) can mistake them
# for real entries. COPYFILE_DISABLE stops macOS's copy syscalls from
# creating them in the first place.
os.environ.setdefault("COPYFILE_DISABLE", "1")

KAIHEN_REPO = "SeanHeuc/kaihen"
KAIHEN_RELEASES_LATEST_API = "https://api.github.com/repos/{}/releases/latest".format(KAIHEN_REPO)

NX2FLOW_REPO = "Olmectron/nx2-flow"
NX2FLOW_RELEASES_LATEST_API = "https://api.github.com/repos/{}/releases/latest".format(NX2FLOW_REPO)


class SdInstallError(Exception):
    pass


def _get_json(url):
    req = net.request(url)
    with net.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _download(url, out_path):
    req = net.request(url)
    with net.urlopen(req, timeout=180) as resp, open(out_path, "wb") as f:
        while True:
            chunk = resp.read(1024 * 1024)
            if not chunk:
                break
            f.write(chunk)


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _cache_dir(name):
    return os.path.join(paths.app_data_dir(), name)


def _copy_tree_verified(src_dir, dst_dir, log=None):
    """Copy every file under src_dir into dst_dir, verifying each by hash."""
    for root, _dirs, files in os.walk(src_dir):
        rel_root = os.path.relpath(root, src_dir)
        for name in files:
            src_file = os.path.join(root, name)
            dst_subdir = dst_dir if rel_root == "." else os.path.join(dst_dir, rel_root)
            os.makedirs(dst_subdir, exist_ok=True)
            dst_file = os.path.join(dst_subdir, name)
            shutil.copy2(src_file, dst_file)
            if _sha256(src_file) != _sha256(dst_file):
                raise SdInstallError("Hash mismatch after copying " + dst_file)
            if log:
                log("  " + os.path.relpath(dst_file, dst_dir))


def ensure_kaihen_package(log=None, force=False):
    """Download+extract the latest SeanHeuc/kaihen release. Returns its sdcard/ dir."""
    out_dir = _cache_dir("kaihen-fork")
    marker = os.path.join(out_dir, ".release-tag")
    release = _get_json(KAIHEN_RELEASES_LATEST_API)
    tag = release.get("tag_name", "")

    if not force and os.path.isfile(marker):
        with open(marker) as f:
            if f.read().strip() == tag and os.path.isdir(os.path.join(out_dir, "sdcard")):
                if log:
                    log("kaiHEN package already up to date (" + tag + ").")
                return os.path.join(out_dir, "sdcard")

    asset = next((a for a in release.get("assets", [])
                   if a["name"].lower().startswith("kaihen-") and a["name"].endswith(".zip")), None)
    if not asset:
        raise SdInstallError("No kaiHEN-*.zip asset in the latest SeanHeuc/kaihen release.")

    if log:
        log("Downloading " + asset["name"] + " (" + tag + ")...")
    os.makedirs(out_dir, exist_ok=True)
    zip_path = os.path.join(out_dir, asset["name"])
    _download(asset["browser_download_url"], zip_path)

    if log:
        log("Extracting...")
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(out_dir)
    os.remove(zip_path)

    if not os.path.isdir(os.path.join(out_dir, "sdcard")):
        raise SdInstallError("Extracted kaiHEN package has no sdcard/ folder.")

    with open(marker, "w") as f:
        f.write(tag)
    return os.path.join(out_dir, "sdcard")


def install_kaihen(target_root, log=None):
    """Copy the kaiHEN sdcard/ contents onto target_root (an SD card mount point)."""
    sdcard_dir = ensure_kaihen_package(log=log)
    if log:
        log("Copying kaiHEN files to " + target_root + " ...")
    _copy_tree_verified(sdcard_dir, target_root, log=log)
    if log:
        log("kaiHEN install done.")


def ensure_nx2flow_package(log=None, force=False):
    """Download+extract the latest Olmectron/nx2-flow release + its matching
    kaiHEN-fork patch asset. Returns (nx2flow_extract_dir, fork_patch_dir)."""
    out_dir = _cache_dir("nx2-flow")
    marker = os.path.join(out_dir, ".release-tag")
    release = _get_json(NX2FLOW_RELEASES_LATEST_API)
    tag = release.get("tag_name", "")

    nx2_dir = os.path.join(out_dir, "nx2-flow-extracted")
    fork_dir = os.path.join(out_dir, "fork-extracted")

    if not force and os.path.isfile(marker):
        with open(marker) as f:
            if f.read().strip() == tag and os.path.isdir(nx2_dir):
                if log:
                    log("nx2-flow package already up to date (" + tag + ").")
                return nx2_dir, (fork_dir if os.path.isdir(fork_dir) else None)

    assets = release.get("assets", [])
    main_asset = next((a for a in assets
                        if a["name"].startswith("nx2-flow-") and a["name"].endswith(".zip")), None)
    fork_asset = next((a for a in assets
                        if a["name"].startswith("kaihen-nx2-fork-") and a["name"].endswith(".zip")), None)
    if not main_asset:
        raise SdInstallError("No nx2-flow-*.zip asset in the latest nx2-flow release.")

    os.makedirs(out_dir, exist_ok=True)

    if log:
        log("Downloading " + main_asset["name"] + " (" + tag + ")...")
    zip_path = os.path.join(out_dir, main_asset["name"])
    _download(main_asset["browser_download_url"], zip_path)
    if os.path.isdir(nx2_dir):
        shutil.rmtree(nx2_dir)
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(nx2_dir)
    os.remove(zip_path)

    if fork_asset:
        if log:
            log("Downloading " + fork_asset["name"] + " (matching kaiHEN fork patch)...")
        zip_path = os.path.join(out_dir, fork_asset["name"])
        _download(fork_asset["browser_download_url"], zip_path)
        if os.path.isdir(fork_dir):
            shutil.rmtree(fork_dir)
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(fork_dir)
        os.remove(zip_path)
    else:
        fork_dir = None

    with open(marker, "w") as f:
        f.write(tag)
    return nx2_dir, fork_dir


def install_nx2flow(target_root, log=None):
    """Copy nx2-flow onto target_root and apply its matching kaiHEN fork
    patch (hen/main + ro/main) so LayeredFS / large dumps work."""
    nx2_dir, fork_dir = ensure_nx2flow_package(log=log)
    if log:
        log("Copying nx2-flow files to " + target_root + " ...")
    _copy_tree_verified(nx2_dir, target_root, log=log)

    if fork_dir:
        patch_sdcard = os.path.join(fork_dir, "sdcard")
        if os.path.isdir(patch_sdcard):
            if log:
                log("Applying kaiHEN fork patch (LayeredFS / large-file support)...")
            _copy_tree_verified(patch_sdcard, target_root, log=log)

    if log:
        log("nx2-flow install done. Put game dumps in <card>/nx2-flow/games/")
        log("and, if you need to unpack .nsp/.xci, put your own prod.keys at <card>/switch/prod.keys.")


def install_local_nro(src_nro_path, target_root, log=None):
    """Copy a single .nro the user already has locally (e.g. the Switch 2
    side exFAT-driver installer out of a downloaded AIO toolkit) onto
    <target_root>/switch/<same filename>.

    This is a plain local-to-local file copy, never a download — the
    source file must already exist on this Mac.
    """
    if not os.path.isfile(src_nro_path):
        raise SdInstallError("File not found: " + src_nro_path)
    name = os.path.basename(src_nro_path)
    dst_dir = os.path.join(target_root, "switch")
    os.makedirs(dst_dir, exist_ok=True)
    dst_path = os.path.join(dst_dir, name)
    if log:
        log("Copying " + name + " to " + dst_path + " ...")
    shutil.copy2(src_nro_path, dst_path)
    if _sha256(src_nro_path) != _sha256(dst_path):
        raise SdInstallError("Hash mismatch after copying " + dst_path)
    if log:
        log("Done.")
