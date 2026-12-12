"""Pico (BOOTSEL) UF2 flashing — macOS port of PicoForm in app.cs.

On macOS a Pico held in BOOTSEL mode mounts under /Volumes just like on
Windows it appears as a drive letter; we look for the same signature
(volume named RPI-RP2 / RP2350, or an INFO_UF2.TXT file at its root).
"""

import os
import shutil

from . import release_fetch

VARIANTS = [
    ("Pico 1 (RP2040) - US", "civ7-pico1.uf2"),
    ("Pico 1 (RP2040) - JIS", "civ7-pico1-jis.uf2"),
    ("Pico 2 (RP2350) - US", "civ7-pico2.uf2"),
    ("Pico 2 (RP2350) - JIS", "civ7-pico2-jis.uf2"),
]


def find_bootsel_drive():
    try:
        names = os.listdir("/Volumes")
    except OSError:
        return None
    for name in names:
        mount_point = os.path.join("/Volumes", name)
        info_path = os.path.join(mount_point, "INFO_UF2.TXT")
        label = name.upper()
        if "RPI-RP2" in label or "RP2350" in label or os.path.isfile(info_path):
            # /Volumes can keep a stale entry for a beat after the drive is
            # physically unplugged without ejecting first; confirm it's
            # actually still reachable before trusting the name match, so a
            # yanked Pico doesn't leave the GUI thinking it's still there.
            try:
                os.listdir(mount_point)
            except OSError:
                continue
            return mount_point
    return None


def read_info(mount_point):
    info_path = os.path.join(mount_point, "INFO_UF2.TXT")
    try:
        with open(info_path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def guess_variant_index(info_text):
    low = info_text.lower()
    if "pico 2" in low:
        return 2
    if "pico" in low:
        return 0
    return None


def ensure_pico_files(pico_dir, log=None, repo=release_fetch.DEFAULT_REPO):
    """Downloads any civ7-pico*.uf2 not already in pico_dir.

    The Windows release zip ships these as plain files (built upstream
    from Gezine's CivSwitch repo's PicoSwitch/), so — unlike the ESP32
    firmware — no extraction trickery is needed, just a couple of ranged
    reads out of that same release zip. Returns the set of variant names
    now present (already-there ones included).
    """
    os.makedirs(pico_dir, exist_ok=True)
    names = [v[1] for v in VARIANTS]
    missing = [n for n in names if not os.path.isfile(os.path.join(pico_dir, n))]
    present = set(names) - set(missing)
    if not missing:
        return present

    if log:
        log("Fetching Pico UF2 files from the {} release...".format(repo))
    tag, zip_url = release_fetch.latest_release_zip_url(repo=repo)
    zf = release_fetch.open_remote_zip(zip_url)

    got = set()
    for name in missing:
        member = "pico/" + name
        if member not in zf.namelist():
            if log:
                log("Release " + tag + " has no " + member)
            continue
        data = release_fetch.read_zip_member(zf, member)
        with open(os.path.join(pico_dir, name), "wb") as f:
            f.write(data)
        got.add(name)
        if log:
            log("Saved " + name + " ({} bytes)".format(len(data)))

    return present | got


def flash(pico_dir, variant_index, mount_point=None):
    mount_point = mount_point or find_bootsel_drive()
    if not mount_point:
        raise RuntimeError("No BOOTSEL drive. Hold BOOTSEL, plug in, then refresh.")
    name = VARIANTS[variant_index][1]
    source = os.path.join(pico_dir, name)
    if not os.path.isfile(source):
        raise FileNotFoundError("Missing " + source)
    target = os.path.join(mount_point, os.path.basename(source))
    shutil.copyfile(source, target)
    return target
