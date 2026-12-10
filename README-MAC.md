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
Python's standard library plus three small pip packages (`pyserial`,
`esptool`, `certifi` — the last only to work around some Python installs'
missing CA bundle for HTTPS) cover all of it without needing the .NET SDK
installed. See
`lib/` for the mapping, documented at the top of each module.

## Setup

```bash
./setup.sh
```

This creates `venv/` and installs `pyserial` + `esptool` + `certifi`. If `tkinter` is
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

The `.dmg` contains only this project's own code plus `pyserial`, `esptool`
and `certifi` (all generic MIT/BSD/MPL tools for any ESP32/serial device or
HTTPS client, not anything console/game-specific). It does
**not** contain any CivSwitchFS-kaiHEN firmware, kaiHEN SD files, or Pico
UF2s — this is a flashing/injection tool, not a copy of the exploit chain's
own payloads. The running app does fetch all three automatically on first
use, at runtime, straight from the Windows build's own public release (see
the table below) — nothing is bundled into this dmg, same distinction
`lib/sd_installer.py`'s SD download already drew before this.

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

| Folder | Contents | Where it comes from |
|---|---|---|
| `resources/` | `firmware-s3.bin.gz`, `firmware-s2.bin.gz`, `firmware-esp32.bin.gz` | **Automatic.** The app pulls these straight out of the Windows build's own published `.exe` (its release zip, read with a few HTTP range requests — see `lib/release_fetch.py`, `lib/firmware_installer.py`) the first time it starts without them. No `arduino-cli`, no manual placement. Building them yourself with `arduino-cli` per [CivSwitchFS-kaiHEN-Safe-Edition](https://github.com/soniciso1/CivSwitchFS-kaiHEN-Safe-Edition)'s `BUILD.md` step 2 + `tools/gzip_new.py` still works as a fallback/override. |
| `sd/` | `manifest.txt` + the kaiHEN SD tree | **Automatic.** Opening **SD CIV7 FILES** fetches/extracts it on first use if missing (`lib/sd_installer.py`, same manifest-driven downloader the Windows app's `SdInstaller.EnsureSource` uses). |
| `pico/` | `civ7-pico1.uf2`, `civ7-pico1-jis.uf2`, `civ7-pico2.uf2`, `civ7-pico2-jis.uf2` | **Automatic.** Opening **FLASH PICO (BOOTSEL)** fetches any missing ones from the same Windows release zip (`lib/pico_flash.py`'s `ensure_pico_files`) — these are already plain files in that zip, no extraction needed. |

None of these three folders ship in this repo or in the built `.dmg` — same
split as the Windows build: this project is the flashing/injection tool,
not a copy of the upstream exploit chain's own files; everything above is
fetched at runtime from that project's own public release, not bundled.
All three fetches are one-time (cached next to the script, or in
`~/Library/Application Support/SWITCH2Flasher-mac/` for the built `.app`)
and non-fatal if they fail — e.g. offline — the app still starts, still
detects boards/serial ports, and reports what it's still missing.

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
