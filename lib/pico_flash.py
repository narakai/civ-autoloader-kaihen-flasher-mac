"""Pico (BOOTSEL) UF2 flashing — macOS port of PicoForm in app.cs.

On macOS a Pico held in BOOTSEL mode mounts under /Volumes just like on
Windows it appears as a drive letter; we look for the same signature
(volume named RPI-RP2 / RP2350, or an INFO_UF2.TXT file at its root).
"""

import os
import shutil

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
