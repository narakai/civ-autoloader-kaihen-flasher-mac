"""Filesystem locations for the macOS flasher.

Mirrors flasher-app/app.cs's Flasher.AppDirectory() / resource layout, but for
macOS: no embedded .NET resources, so firmware/sd/pico assets live in plain
folders next to this script instead of being extracted from EXE resources.
"""

import os
import sys
import tempfile
import uuid

APP_FOLDER_NAME = "SWITCH2Flasher"


def root_dir():
    """The flasher-app-mac/ directory (one level above lib/)."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _writable(path):
    try:
        os.makedirs(path, exist_ok=True)
        probe = os.path.join(path, ".write-test-" + uuid.uuid4().hex)
        with open(probe, "w") as f:
            f.write("ok")
        os.remove(probe)
        return True
    except OSError:
        return False


def app_data_dir():
    """Per-user writable folder for extracted firmware / logs.

    Candidate order mirrors the Windows app: a proper per-user app-support
    folder first, then a folder beside the script, then home, then temp.
    """
    candidates = [
        os.path.join(os.path.expanduser("~/Library/Application Support"), APP_FOLDER_NAME),
        os.path.join(root_dir(), APP_FOLDER_NAME + "-data"),
        os.path.join(os.path.expanduser("~"), APP_FOLDER_NAME),
        os.path.join(tempfile.gettempdir(), APP_FOLDER_NAME),
    ]
    last_err = None
    for candidate in candidates:
        if _writable(candidate):
            return candidate
    raise IOError("No writable data folder was available." + (str(last_err) if last_err else ""))


def resource_dir():
    """Where built firmware/esptool/source assets are looked for.

    Populate this folder using the same BUILD.md steps used for Windows
    (arduino-cli compile + tools/gzip_new.py); see README-MAC.md.
    """
    env = os.environ.get("SWITCH2_RESOURCE_DIR")
    if env:
        return env
    return os.path.join(root_dir(), "resources")


def sd_source_dir(seed=False):
    env = os.environ.get("SWITCH2_SD_SOURCE")
    if env:
        return env
    return os.path.join(root_dir(), "sd-seedsow" if seed else "sd")


def pico_dir():
    return os.path.join(root_dir(), "pico")
