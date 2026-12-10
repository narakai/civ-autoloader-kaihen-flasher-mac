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


def is_frozen():
    """True when running inside a PyInstaller-built .app, not a plain script."""
    return bool(getattr(sys, "frozen", False))


def bundle_dir():
    """Where PyInstaller unpacked this app's own data files (read-only).

    Only meaningful when is_frozen(). Holds the bundled esptool-bin helper
    and nothing else third-party: no firmware, no kaiHEN SD files, no Pico
    UF2s ship inside the app bundle (see packaging/build_mac.sh).
    """
    return getattr(sys, "_MEIPASS", root_dir())


def root_dir():
    """Where resources/, sd/ and pico/ are looked for.

    Running as a plain script: the flasher-app-mac/ directory (one level
    above lib/), same as always. Running as a frozen .app: a writable
    per-user folder instead, since the .app bundle itself is read-only
    (and may be code-signed, which forbids writing inside it) — the user
    builds/downloads resources/sd/pico into this folder next to the app,
    same three folders, just not inside the bundle.
    """
    if is_frozen():
        return os.path.expanduser(os.path.join("~/Library/Application Support", APP_FOLDER_NAME + "-mac"))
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


def bundled_esptool_path():
    """Path to the esptool helper binary PyInstaller ships inside the app.

    Built as its own tiny PyInstaller executable (packaging/esptool_entry.py)
    because the frozen app has no `python3 -m esptool` to fall back on — the
    app bundle isn't a Python installation, just this one process. This is
    the generic, MIT-licensed esptool CLI (flashes any ESP32 board); nothing
    game- or console-specific ships with it. Returns None when not frozen or
    not found (caller falls back to the venv/system esptool).
    """
    if not is_frozen():
        return None
    candidate = os.path.join(bundle_dir(), "esptool-bin", "esptool")
    return candidate if os.path.isfile(candidate) else None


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
