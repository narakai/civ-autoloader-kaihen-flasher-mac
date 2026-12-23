"""ESP32-S3 board detection on macOS.

Scores USB serial ports by bridge chip (same idea as the old Windows WMI
query, just via pyserial's comports() descriptions/hwid strings) and
probes each with `esptool chip-id` to find a connected ESP32-S3.

Writing the firmware itself is not done here: SeanHeuc/Civ-Autoloader
ships its own `flash_prebuilt.py` (which generates the key blob in a
format only that project defines), and `lib/civauto_flash.py` downloads
and runs that script directly rather than re-implementing it.
"""

import re
import shutil
import subprocess
import sys
from collections import namedtuple

from . import paths

try:
    from serial.tools import list_ports
except ImportError:  # pragma: no cover - surfaced as a clear error in the GUI
    list_ports = None

BoardInfo = namedtuple("BoardInfo", ["port", "chip", "mac"])

_CHIP_TYPE_RE = re.compile(r"Chip type:\s+([^\r\n]+)")
_MAC_RE = re.compile(r"MAC:\s+([0-9A-Fa-f:]{17})")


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
    """Civ-Autoloader only targets ESP32-S3, but keep recognizing other
    Espressif chips so the GUI can say what it found and why it's being
    ignored, instead of just reporting nothing."""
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
