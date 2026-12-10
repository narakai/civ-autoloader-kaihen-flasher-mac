# CivSwitchFS-kaiHEN Safe Edition Flasher — macOS

Step-by-step usage guide (incl. the Gatekeeper walkthrough for the
unsigned app) in [简体中文](操作说明.md) · [繁體中文](操作說明-繁體.md) ·
[English](USAGE-EN.md) · [한국어](USAGE-KO.md). This file covers the port
itself — what maps to what, and what's verified.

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
./setup.sh
```

This creates `venv/` and installs `pyserial` + `esptool`. If `tkinter` is
missing (Homebrew's python.org builds don't ship it), the script installs
the matching `python-tk@<version>` formula for you.

Run it:

```bash
./venv/bin/python3 switch2_flasher_mac.py
```

## Prebuilt .app / .dmg

GitHub Actions ([.github/workflows/build-dmg.yml](.github/workflows/build-dmg.yml))
builds `SWITCH2-Mac-Flasher.dmg` on every push to `main` and publishes it to
the repo's rolling `latest` release, plus as a workflow artifact on every
push/PR. It's unsigned (no Apple Developer ID — see "Why unsigned" below),
so after unzipping, current macOS needs a trip through **System Settings →
Privacy & Security → Open Anyway** (right-click → Open alone doesn't
reliably work anymore) — see the usage guide linked above for the exact
steps, or just run `xattr -cr SWITCH2-Mac-Flasher.app` once instead.

The `.dmg` contains only this project's own code plus `pyserial` and
`esptool` (both generic MIT/BSD tools for any ESP32/serial device). It does
**not** contain any CivSwitchFS-kaiHEN firmware, kaiHEN SD files, or Pico
UF2s — see the table below for where those come from. This is a flashing/
injection tool, not a copy of the exploit chain's own payloads.

To build it yourself instead of waiting for CI:

```bash
./packaging/build_mac.sh
```

Output: `dist/SWITCH2-Mac-Flasher.app` and `dist/SWITCH2-Mac-Flasher.dmg`.

### Why unsigned

There's no Apple Developer ID Application certificate behind this build
(see the project discussion — signing this with a real developer identity
would tie a personal Apple account to a console-exploit tool, which isn't
worth the risk). The build is ad-hoc signed only (`codesign --sign -`),
which Apple Silicon requires just to run a binary at all; it carries no
identity and does nothing to satisfy Gatekeeper, hence the right-click/
`xattr` step above.

## What it needs next to the script (not in git, same as Windows)

| Folder | Contents | How to produce it |
|---|---|---|
| `resources/` | `firmware-s3.bin.gz`, `firmware-s2.bin.gz`, `firmware-esp32.bin.gz` | Build with `arduino-cli` per the [CivSwitchFS-kaiHEN-Safe-Edition](https://github.com/soniciso1/CivSwitchFS-kaiHEN-Safe-Edition) repo's `BUILD.md` step 2, then gzip with its `tools/gzip_new.py` (same files the Windows build embeds as resources — reuse them here as plain gzip files instead). |
| `sd/` | `manifest.txt` + the kaiHEN SD tree | Build with that repo's `tools/build_sd_sets.py`, or just launch the app and open **SD CIV7 FILES** — the same manifest-driven downloader the Windows app uses (`SdInstaller.EnsureSource`) is ported in `lib/sd_installer.py` and fetches/extracts it on first use. |
| `pico/` | `civ7-pico1.uf2`, `civ7-pico1-jis.uf2`, `civ7-pico2.uf2`, `civ7-pico2-jis.uf2` | Built upstream per that repo's `BUILD.md` step 4 (`PicoSwitch/build_all.sh`). |

None of these three folders ship in this repo or in the built `.dmg` — same
split as the Windows build: this project is the flashing/injection tool,
not a copy of the upstream exploit chain's own files. Missing firmware
files aren't fatal either way: the app still starts, still detects boards
and serial ports, still handles SD cards and Pico — it just reports which
chip it has no image for until you add it.

Running as a plain script, these three folders go next to
`switch2_flasher_mac.py` as always. Running the built `.app`, they go in
`~/Library/Application Support/SWITCH2Flasher-mac/` instead (the bundle
itself is read-only) — `lib/paths.py` picks whichever applies.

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
