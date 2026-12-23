"""Filesystem locations for the macOS flasher.

Everything this app needs at runtime (the Civ-Autoloader ESP32 package,
the kaiHEN/nx2-flow SD files) is downloaded from each project's own
GitHub releases into app_data_dir() on first use — nothing ships inside
this repo or the built .app.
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
    """Where this project lives, used as a fallback app-data location.

    Running as a plain script: the project directory (one level above
    lib/). Running as a frozen .app, app_data_dir() below is preferred
    instead, since the .app bundle itself is read-only.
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
