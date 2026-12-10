# CivSwitchFS-kaiHEN Safe Edition Flasher — macOS

Chinese step-by-step usage guide: [操作说明.md](操作说明.md). This file covers
the port itself — what maps to what, and what's verified.

A macOS GUI with the same feature set as the Windows `flasher-app/` tool:
flash an ESP32 / ESP32-S2 / ESP32-S3 with the CivSwitchFS-kaiHEN firmware,
inject the kaiHEN files onto an SD card with hash verification, and flash a
Pico over BOOTSEL. Python 3 + Tkinter instead of WinForms, so it builds and
runs with tools already on macOS.

This does not replace `flasher-app/`, which stays as the Windows build.

## Why Python + Tkinter, not a .NET port

The Windows app's only two truly OS-specific pieces were WinForms (not
supported on macOS by modern .NET) and WMI (`System.Management`, used only
to score COM ports by USB-bridge chip). Everything else — `esptool`,
`DriveInfo`-style drive enumeration, `SerialPort`, plain file copies with a
SHA-256 manifest — has a direct, well-supported macOS equivalent, and
Python's standard library plus two small pip packages (`pyserial`,
`esptool`) cover all of it without needing the .NET SDK installed. See
`lib/` for the mapping, documented at the top of each module.

## Setup

```bash
cd flasher-app-mac
./setup.sh
```

This creates `venv/` and installs `pyserial` + `esptool`. If `tkinter` is
missing (Homebrew's python.org builds don't ship it), the script installs
the matching `python-tk@<version>` formula for you.

Run it:

```bash
./venv/bin/python3 switch2_flasher_mac.py
```

## What it needs next to the script (not in git, same as Windows)

| Folder | Contents | How to produce it |
|---|---|---|
| `resources/` | `firmware-s3.bin.gz`, `firmware-s2.bin.gz`, `firmware-esp32.bin.gz` | Build with `arduino-cli` per [`BUILD.md`](../BUILD.md) step 2, then gzip with [`tools/gzip_new.py`](../tools/gzip_new.py) (same files the Windows build embeds as resources — reuse them here as plain gzip files instead). |
| `sd/` | `manifest.txt` + the kaiHEN SD tree | Build with [`tools/build_sd_sets.py`](../tools/build_sd_sets.py), or just launch the app and open **SD CIV7 FILES** — the same manifest-driven downloader the Windows app uses (`SdInstaller.EnsureSource`) is ported in `lib/sd_installer.py` and fetches/extracts it on first use. |
| `pico/` | `civ7-pico1.uf2`, `civ7-pico1-jis.uf2`, `civ7-pico2.uf2`, `civ7-pico2-jis.uf2` | Built upstream per `BUILD.md` step 4 (`PicoSwitch/build_all.sh`). |

Missing firmware files aren't fatal: the app still starts, still detects
boards and serial ports, still handles SD cards and Pico — it just reports
which chip it has no image for until you add it.

## Feature parity with `flasher-app/app.cs`

- **Board detection** (`lib/esp32_flash.py`): scans serial ports with
  `pyserial`, scores USB-bridge chips the same way the Windows WMI query
  did (CH343 > native USB-CDC > CP210x > CH340 > FTDI), probes each with
  `esptool ... chip-id`, and picks the firmware image by the detected chip.
- **Flashing**: runs the real `esptool` CLI (same tool the Windows build
  freezes into `esptool.exe`) with the same `write-flash` arguments, parses
  the same progress/log lines.
- **SD card files** (`lib/mac_disks.py`, `lib/sd_installer.py`): lists
  mounted volumes via `diskutil info -plist` (macOS's equivalent of
  `DriveInfo`), excludes the internal boot disk, shows free space against
  the manifest's needed bytes, and only writes after a confirmation dialog
  naming the exact volume — same manifest hash-before-and-after guarantee.
- **Pico (BOOTSEL)** (`lib/pico_flash.py`): looks for a mounted volume named
  `RPI-RP2`/`RP2350` or carrying `INFO_UF2.TXT`, same as the Windows
  `DriveInfo` scan, and copies the matching `.uf2`.
- **Update check**: a read-only "CHECK FOR UPDATES" button compares the
  pinned upstream commit against the GitHub API, same as the Windows app's
  startup check. It does **not** reimplement the Windows app's automatic
  rebuild pipeline (`UPDATE FROM S8N`'s node/npm/esbuild + arduino-cli
  build): that pipeline is already OS-agnostic as written, so on macOS run
  it the same way BUILD.md describes — `node`, `python3`, `arduino-cli` all
  work unchanged — or invoke `update_firmware.ps1` directly with
  PowerShell 7 (`brew install --cask powershell`), which is cross-platform.
  Automating that handoff from this GUI is a reasonable follow-up, not done
  here.

## Verified on this Mac

- The GUI launches and stays running (no exceptions) with Tkinter installed
  via `python-tk`.
- Serial port scan runs and correctly filters out non-USB ports (Bluetooth
  SPP devices, the debug console) using `pyserial`'s port descriptions.
- The SD-card volume picker runs via `diskutil info -plist` and correctly
  excludes the internal boot volume.
- Pico BOOTSEL detection runs cleanly with no device attached.

No ESP32, SD card or Pico was physically plugged in during this port, so the
actual flashing/copy code paths are implemented to the same manifest/hash
logic as the Windows app but have not been exercised against real hardware
here — test with real hardware before relying on it.

## CLI smoke test (no GUI)

```bash
./venv/bin/python3 - <<'EOF'
from lib import esp32_flash, mac_disks, pico_flash
print("ports:", esp32_flash.candidate_ports())
print("volumes:", mac_disks.list_candidate_volumes())
print("pico:", pico_flash.find_bootsel_drive())
EOF
```
