"""ESP32 board detection and esptool flashing — macOS port of the
Flasher class in flasher-app/app.cs.

Windows used embedded esptool.exe + WMI (Win32_PnPEntity) to score COM
ports by USB-bridge chip. On macOS:
  - esptool.exe -> the cross-platform `esptool` PyPI package (same tool,
    same CLI, just not frozen into an .exe). `pip install esptool`.
  - WMI port scoring -> pyserial's comports() descriptions/hwid strings,
    which carry the same chip names (CH343, CP210x, CH340, FTDI) plus the
    native Espressif USB-CDC vendor id (0x303A) that shows up as
    /dev/cu.usbmodem* on macOS.
"""

import gzip
import hashlib
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from collections import namedtuple

from . import paths

try:
    from serial.tools import list_ports
except ImportError:  # pragma: no cover - surfaced as a clear error in the GUI
    list_ports = None

BoardInfo = namedtuple("BoardInfo", ["port", "chip", "mac"])

_PCT_RE = re.compile(r"(\d{1,3})(?:\.\d+)?\s*%")
_CHIP_TYPE_RE = re.compile(r"Chip type:\s+([^\r\n]+)")
_MAC_RE = re.compile(r"MAC:\s+([0-9A-Fa-f:]{17})")

FIRMWARE_FILES = {
    "ESP32-S3": "firmware-s3.bin",
    "ESP32-S2": "firmware-s2.bin",
    "ESP32-WROOM-32E": "firmware-esp32.bin",
}
FIRMWARE_GZ = {
    "ESP32-S3": "firmware-s3.bin.gz",
    "ESP32-S2": "firmware-s2.bin.gz",
    "ESP32-WROOM-32E": "firmware-esp32.bin.gz",
}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().upper()


class ToolsError(Exception):
    pass


def esptool_command():
    """Return the argv prefix used to invoke esptool."""
    bundled = paths.bundled_esptool_path()
    if bundled:
        # Frozen .app: sys.executable is this app's own binary, not a
        # python3 you can `-m esptool` with, so use the esptool helper
        # PyInstaller packaged alongside it instead.
        return [bundled]
    on_path = shutil.which("esptool")
    if on_path:
        return [on_path]
    # Fall back to `python3 -m esptool` using this interpreter (works from
    # inside the venv created by setup.sh too).
    return [sys.executable, "-m", "esptool"]


def ensure_tools():
    """Extract/verify firmware images from resources/ into the app data dir.

    Returns a dict: {"dir": ..., "esptool": [...], "firmware": {chip: path}}
    Missing firmware files are simply omitted (not fatal) so the rest of the
    app — SD card tools, Pico flashing — still works without them; the GUI
    reports which boards are flashable.
    """
    data_dir = paths.app_data_dir()
    res_dir = paths.resource_dir()
    firmware = {}
    for chip, gz_name in FIRMWARE_GZ.items():
        gz_path = os.path.join(res_dir, gz_name)
        if not os.path.isfile(gz_path):
            continue
        out_name = FIRMWARE_FILES[chip]
        out_path = os.path.join(data_dir, out_name)
        gz_hash = sha256_file(gz_path)
        stamp_path = out_path + ".source-sha256"
        needs_extract = True
        if os.path.isfile(out_path) and os.path.isfile(stamp_path):
            try:
                with open(stamp_path) as f:
                    if f.read().strip() == gz_hash:
                        needs_extract = False
            except OSError:
                pass
        if needs_extract:
            with gzip.open(gz_path, "rb") as src, open(out_path, "wb") as dst:
                shutil.copyfileobj(src, dst)
            with open(stamp_path, "w") as f:
                f.write(gz_hash)
        firmware[chip] = out_path
    return {"dir": data_dir, "esptool": esptool_command(), "firmware": firmware}


# --- Port scoring -----------------------------------------------------

_SCORE_RULES = [
    ("CH343", 0),
    ("VID_303A", 0),  # Espressif native USB VID, in case it's exposed in hwid
    ("303A", 0),
    ("CP210", 2),
    ("CH340", 3),
    ("FTDI", 4),
    ("USB SERIAL", 4),
]


def _score(description, hwid, device):
    combined = " ".join([description or "", hwid or "", device or ""]).upper()
    if "BLUETOOTH" in combined or "DEBUG-CONSOLE" in combined:
        return None  # exclude entirely, same as Windows BTHENUM filter
    # Native USB-CDC (the ESP32-S3's own port, no USB-UART bridge chip)
    # shows up on macOS as /dev/cu.usbmodem*.
    if "USBMODEM" in combined:
        return 1
    for needle, score in _SCORE_RULES:
        if needle in combined:
            return score
    if "USBSERIAL" in combined or "USB" in combined:
        return 9
    return None  # not a USB serial device we recognize; skip (e.g. Bluetooth SPP)


def candidate_ports():
    if list_ports is None:
        return []
    scored = []
    for p in list_ports.comports():
        score = _score(p.description, p.hwid, p.device)
        if score is None:
            continue
        scored.append((score, p.device))
    scored.sort(key=lambda t: (t[0], t[1]))
    seen = set()
    result = []
    for _, device in scored:
        if device not in seen:
            seen.add(device)
            result.append(device)
    return result


def detect_chip(output):
    m = _CHIP_TYPE_RE.search(output)
    chip_type = m.group(1).strip() if m else ""

    def starts(prefix):
        return chip_type.upper().startswith(prefix.upper())

    if starts("ESP32-S3"):
        return "ESP32-S3"
    if starts("ESP32-S2"):
        return "ESP32-S2"
    if chip_type.upper() == "ESP32" or starts("ESP32-D0WD"):
        return "ESP32-WROOM-32E"

    upper = output.upper()
    if "ESP32-S3" in upper:
        return "ESP32-S3"
    if "ESP32-S2" in upper:
        return "ESP32-S2"
    if "ESP32-D0WD" in upper:
        return "ESP32-WROOM-32E"
    return None


def probe_port(tools, port, timeout=8):
    cmd = tools["esptool"] + [
        "--port", port, "--baud", "115200",
        "--before", "default-reset", "--after", "hard-reset", "chip-id",
    ]
    try:
        proc = subprocess.run(
            cmd, capture_output=True, text=True, timeout=timeout,
        )
        return (proc.stdout or "") + "\n" + (proc.stderr or "")
    except subprocess.TimeoutExpired as exc:
        out = (exc.stdout or "") if isinstance(exc.stdout, str) else ""
        err = (exc.stderr or "") if isinstance(exc.stderr, str) else ""
        return out + "\n" + err
    except OSError as exc:
        return "ERROR " + str(exc)


def find_board(tools, log=None):
    ports = candidate_ports()
    if not ports:
        if log:
            log("No serial ports found.")
        return None
    for port in ports:
        if log:
            log("Probing " + port + "...")
        output = probe_port(tools, port)
        chip = detect_chip(output)
        if chip:
            m = _MAC_RE.search(output)
            mac = m.group(1) if m else ""
            if log:
                log("Found " + chip + " on " + port + (" (" + mac + ")" if mac else ""))
            return BoardInfo(port=port, chip=chip, mac=mac)
        if "ESP32" in output.upper():
            if log:
                log("Found an unsupported ESP32 variant on " + port + "; skipping.")
    if log:
        log("No supported ESP32 found.")
    return None


# --- Flashing -----------------------------------------------------------

def flash(tools, board, progress=None, log=None, stage=None, timeout=360):
    """Flash the firmware image matching board.chip. Returns True on success."""
    firmware = tools["firmware"].get(board.chip)
    if not firmware:
        raise ToolsError(
            "No firmware image for " + board.chip +
            " (expected resources/" + FIRMWARE_GZ.get(board.chip, "?") + ")")

    if log:
        log("Port: " + board.port)
        log("Target: " + board.chip)
        log("Firmware: " + firmware)

    cmd = tools["esptool"] + [
        "--port", board.port, "--baud", "460800",
        "--before", "default-reset", "--after", "hard-reset",
        "write-flash", "0x0", firmware,
    ]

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
        elif "erasing" in low:
            set_stage("Erasing flash...")
        elif "verifying" in low:
            set_stage("Verifying flash...")
        elif "hard resetting" in low or "hard-reset" in low:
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
        log("esptool exit code: " + str(proc.returncode))
    return proc.returncode == 0
