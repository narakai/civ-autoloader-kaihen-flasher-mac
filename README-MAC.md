# Civ-Autoloader + kaiHEN Flasher — macOS, developer notes

Step-by-step usage guide (incl. the Gatekeeper walkthrough for the
unsigned app) in [简体中文](操作说明.md) · [繁體中文](操作說明-繁體.md) ·
[English](USAGE-EN.md) · [한국어](USAGE-KO.md). This file covers the app
itself — architecture and module layout.

A macOS/Tkinter GUI for [SeanHeuc/Civ-Autoloader](https://github.com/SeanHeuc/Civ-Autoloader)'s
ESP32-S3 install path: flash the project's own latest release onto an
ESP32-S3 using your own `prod.keys`, then format/populate an SD card with
kaiHEN and, optionally, nx2-flow. Python 3 + Tkinter so it runs with tools
already on macOS; no Xcode project, no bundled Nintendo material.

## Setup

```bash
./setup.sh
```

This creates `venv/` and installs `pyserial` + `esptool` + `certifi`. If
`tkinter` is missing (Homebrew's python.org builds don't ship it), the
script installs the matching `python-tk@<version>` formula for you.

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
HTTPS client, not anything console/game-specific). It does **not** contain
any Civ-Autoloader firmware, kaiHEN/nx2-flow SD files, or anyone's
`prod.keys` — this is a flashing/setup tool, not a copy of those projects'
own payloads. The running app fetches the firmware and SD files
automatically on demand, straight from each project's public GitHub
release (see the table below); `prod.keys` is always a local file the user
picks with "Browse...".

To build it yourself instead of waiting for CI:

```bash
./packaging/build_mac.sh
```

Output: `dist/SWITCH2-Mac-Flasher.app` and `dist/SWITCH2-Mac-Flasher.dmg`.

### Why unsigned

There's no Apple Developer ID Application certificate behind this build —
signing a console-homebrew-adjacent tool with a real developer identity
isn't worth tying a personal Apple account to. The build is ad-hoc signed
only (`codesign --sign -`), which Apple Silicon requires just to run a
binary at all; it carries no identity and does nothing to satisfy
Gatekeeper, hence the right-click/`xattr` step above.

## What the app downloads on first use (not in git)

Nothing ships in this repo or in the built `.dmg` beyond this project's own
code. Everything below is fetched into a writable per-user folder the
first time the matching button is used, and cached there afterward.

| What | From | Where it's cached |
|---|---|---|
| Civ-Autoloader's ESP32-S3 release zip (ships its own `flash_prebuilt.py`) | [SeanHeuc/Civ-Autoloader releases](https://github.com/SeanHeuc/Civ-Autoloader/releases) | `civ-autoloader-esp32/` (`lib/civauto_flash.py`) |
| kaiHEN's `sdcard/` tree | [SeanHeuc/kaihen releases](https://github.com/SeanHeuc/kaihen/releases) | `kaihen-fork/` (`lib/kaihen_sd.py`) |
| nx2-flow + its matching kaiHEN-fork patch | [Olmectron/nx2-flow releases](https://github.com/Olmectron/nx2-flow/releases) | `nx2-flow/` (`lib/kaihen_sd.py`) |

Running as a plain script, the cache lives next to `switch2_flasher_mac.py`
as `SWITCH2Flasher-data/` (or the user's home/temp dir as a fallback).
Running the built `.app`, it lives in
`~/Library/Application Support/SWITCH2Flasher/` instead (the bundle itself
is read-only) — `lib/paths.py` picks whichever applies. All three fetches
are re-checked against the upstream release tag and non-fatal if they
fail (e.g. offline): the app still starts, still detects boards/serial
ports, and reports what it's still missing.

`prod.keys` is never one of these — it only ever comes from a local file
the user picks themselves (`on_browse_keys` in `switch2_flasher_mac.py`),
and is never uploaded or cached anywhere by this app.

## Module layout (`lib/`)

- **`esp32_flash.py`** — board detection only: scores USB serial ports by
  bridge chip (CH343 > native USB-CDC > CP210x > CH340 > FTDI, same idea
  as the old Windows WMI query) via `pyserial`, then probes each with
  `esptool ... chip-id` to find a connected ESP32-S3.
- **`civauto_flash.py`** — downloads Civ-Autoloader's latest ESP32-S3
  release package and runs its own `flash_prebuilt.py` (built on esptool)
  with `--keys <prod.keys> --port <port>`, streaming its progress/log
  lines into the GUI. The key-blob format is that upstream project's own
  detail, so this calls its script rather than re-deriving it.
- **`kaihen_sd.py`** — downloads kaiHEN's and nx2-flow's latest releases
  and copies their `sdcard/` folders onto the SD card root, verifying
  every copied file's SHA-256 against the source.
- **`mac_disks.py`** — lists mounted volumes via `diskutil info -plist`
  (macOS's equivalent of .NET's `DriveInfo`), excludes the internal boot
  disk, and can reformat a whole disk as FAT32 or exFAT (`diskutil
  eraseDisk`) after a confirmation naming the exact volume.
- **`net.py`** — a `urllib` wrapper that always verifies HTTPS against
  `certifi`'s CA bundle, working around some Python installs (notably
  python.org framework builds, and PyInstaller-frozen apps built from
  them) having a broken default SSL context.
- **`paths.py`** — where the app's writable cache lives, and the path to
  the `esptool` binary PyInstaller bundles into the frozen `.app`.

## Verified on real hardware

Flashing an ESP32-S3 with the latest Civ-Autoloader release, formatting an
SD card, and installing kaiHEN + nx2-flow onto it have all been run
end-to-end on this Mac against real hardware — see the commit history for
the fixes that came out of that (flash-button visibility, footer layout,
TLS verification, Pico removal once it turned out unsupported here).

## CLI smoke test (no GUI)

```bash
./venv/bin/python3 - <<'EOF'
from lib import esp32_flash, mac_disks
print("ports:", esp32_flash.candidate_ports())
print("volumes:", mac_disks.list_candidate_volumes())
EOF
```
