# CivSwitchFS-kaiHEN Safe Edition Flasher — macOS usage guide

**[简体中文](操作说明.md) · [繁體中文](操作說明-繁體.md) · [English](USAGE-EN.md) · [한국어](USAGE-KO.md)**

This is the macOS port of the Windows `flasher-app/` tool, same feature set:
flash an ESP32, inject kaiHEN files onto an SD card, flash a Pico. Porting
details are in [README-MAC.md](README-MAC.md); this document is only "how
to use it".

## What you need

- A Mac (Apple Silicon or Intel, either works)
- An ESP32 board: ESP32-S3, ESP32-S2 (LOLIN S2 Mini), or ESP32-WROOM, any
  flash size
- Optional: a Raspberry Pi Pico or Pico 2
- A microSD card
- A USB cable (a real data cable, not a charge-only one)

## Step 0 — Install, or just download the prebuilt app

**If you don't want to set up a dev environment**, GitHub Actions rebuilds
`SWITCH2-Mac-Flasher.dmg` on every commit and publishes it to this repo's
[latest release](../../releases/tag/latest). Download it, double-click to
mount, and drag the app into **Applications**.

It isn't signed with an Apple Developer ID (a paid certificate — see
README-MAC.md's "Why unsigned"), so Gatekeeper blocks it the first time you
open it. On current macOS (Ventura and later), right-click → **Open**
doesn't always work by itself; the reliable path is through System
Settings:

1. Double-click the app. You'll get a dialog saying it "cannot be opened
   because the developer cannot be verified" — dismiss it (**Done**, not
   **Move to Trash**).
2. Open **System Settings → Privacy & Security**, scroll all the way down
   to the **Security** section. You'll see a line like
   "'SWITCH2-Mac-Flasher' was blocked from use" with an **Open Anyway**
   button next to it — click it.
3. You'll be asked for your login password or Touch ID to confirm.
4. Double-click the app again. This time the dialog has an **Open**
   button — click it. After this it opens normally with no more prompts.

Or, if you'd rather skip the menus, run this once on the downloaded app
(same effect as the steps above):

```bash
xattr -cr /Applications/SWITCH2-Mac-Flasher.app
```

**If you've done all of the above and the app still disappears/quits
immediately on launch** (not the "developer cannot be verified" dialog —
it actually fails to start): that's a different problem, not a permissions
one — see the `ModuleNotFoundError: tkinter` entry under Troubleshooting
below.

**If you want to run from source instead**, macOS ships Python 3 but not
always Tkinter (the GUI library it needs). Open a terminal, `cd` into this
repo, then:

```bash
./setup.sh
```

This script will:

1. Check for `tkinter`; if missing, install the matching `python-tk` via
   Homebrew (if you don't have Homebrew, it'll point you to
   https://brew.sh first)
2. Create an isolated `venv/`
3. Install `pyserial` (serial port detection) and `esptool` (the flashing
   tool — the same one the Windows build freezes into `esptool.exe`) into
   it

No errors means you're ready for the next step.

## Step 1 — Firmware, SD card files and Pico files

Same as the Windows build: these aren't in the repo or in the packaged
dmg (this project is the flashing/injection tool only — it doesn't ship
any of the upstream exploit chain's own files). **But you don't have to
prepare or build any of it yourself — the app downloads all three
automatically the first time it needs them.** They land next to the
script when running from source, or in
`~/Library/Application Support/SWITCH2Flasher-mac/` when running the
packaged app — you don't need to go look for them:

| Folder | Contents | When it's fetched |
|---|---|---|
| `resources/` | `firmware-s3.bin.gz`, `firmware-s2.bin.gz`, `firmware-esp32.bin.gz` | On app startup, if missing — extracted directly out of the Windows build's own published `.exe` |
| `sd/` | `manifest.txt` + the kaiHEN SD tree | The first time you click **SD CIV7 FILES** |
| `pico/` | The four `.uf2` files (Pico 1/2, US/JIS) | The first time you click **FLASH PICO (BOOTSEL)** |

No terminal, no `arduino-cli`, no manually downloading a zip from GitHub
— all of it happens inside the app. Each needs a few tens of seconds
online (about 5 MB each for the firmware and the Pico files) and is only
downloaded once, then cached locally. If a download fails (no internet,
say) the app doesn't crash — it just reports the failure in the log or
status line, and you can still build/place the files yourself per
README-MAC.md.

## Step 2 — Open the app

```bash
./venv/bin/python3 switch2_flasher_mac.py
```

A window opens, looking much like the Windows version:

- A status dot at the top (yellow = scanning for a board, green = found
  one, red = flashing/error)
- A big button in the middle, grey and unclickable while reading
  "WAITING FOR BOARD" until a board is detected
- The flashing log below it
- Bottom right: **FLASH PICO (BOOTSEL)**, **CREDITS**, **CHECK FOR
  UPDATES**
- Top right: **SD CIV7 FILES**

## Step 3 — Flash the ESP32

1. Plug the board into the Mac with a USB cable.
2. Wait a few seconds — the app rescans serial ports every 2.5s. Once it
   finds the board, the status dot turns green and the button turns red,
   reading something like "FLASH ESP32-S3".
3. Click the big button. A confirmation dialog shows the exact port and
   chip type — make sure it's the right board before confirming.
4. Wait for the progress bar to finish; "DONE - SWITCH2 SAFE" means it
   worked.
5. **Don't unplug the cable while the progress bar is moving.**

Once flashed, the board creates its own `SWITCH2` Wi-Fi network (password
`12345678`). What comes next is exactly the same as "Step 4 — First run"
in the [CivSwitchFS-kaiHEN-Safe-Edition](https://github.com/soniciso1/CivSwitchFS-kaiHEN-Safe-Edition)
README — follow that from here.

### If the board isn't found

- Try a different USB cable — it needs to be a real data cable, not a
  charge-only one.
- Try a different USB port, preferably one built into the Mac rather than
  a hub.
- If the board uses a CH340/CP210x-style USB-UART bridge chip, macOS
  usually has drivers built in; only look for a separate driver if the
  port doesn't show up at all in the system logs.
- Close anything else holding the serial port open (Arduino IDE's Serial
  Monitor, `screen`/`minicom`, etc.).

## Step 4 — Inject the kaiHEN files onto an SD card

1. Insert the microSD card into the Mac (a card reader works fine too).
2. Click **SD CIV7 FILES** in the top right.
3. The first time, it downloads the kaiHEN release from GitHub and
   verifies the hash automatically — nothing for you to do.
4. The list shows the removable disks macOS can see (**the internal boot
   disk never appears**) — pick your SD card, double-checking the volume
   name and capacity so you don't pick the wrong one.
5. A note below shows whether there's enough free space (about 59 MB
   needed); the **INJECT** button only becomes clickable once there is.
6. Click **INJECT**, confirm once more in the dialog that pops up, and it
   writes for real.
7. Every file is hashed before and after writing — any mismatch stops
   immediately with an error, never leaving a half-written file.

The existing `kaihen`, `switch`, and `hbmenu.nro` on the card get
overwritten; everything else is left alone — the card is never reformatted.

## Step 5 (optional) — Flash a Pico

1. Hold the Pico's BOOTSEL button, plug in the USB cable, then release the
   button.
2. Click **FLASH PICO (BOOTSEL)** — the first time it opens it downloads
   the four `.uf2` files (a few seconds), then auto-detects the Pico (its
   volume is usually named `RPI-RP2` or `RP2350`; you don't need to go
   hunting for it in Finder).
3. Pick Pico 1 or Pico 2, and US or JIS keymap, from the dropdown.
4. Click **FLASH** — the Pico reboots on its own once it's done.

## Checking for updates

**CHECK FOR UPDATES** just asks GitHub whether a newer upstream firmware
exists — it's informational only, it doesn't rebuild anything
automatically. To actually update the firmware, follow step 2 of
[CivSwitchFS-kaiHEN-Safe-Edition](https://github.com/soniciso1/CivSwitchFS-kaiHEN-Safe-Edition)'s
`BUILD.md` again (`arduino-cli` compile + `gzip_new.py`) and replace the
files in `resources/`.

## Troubleshooting

- **The downloaded app disappears/quits the instant you open it**
  (not the "developer cannot be verified" dialog — it actually fails to
  launch): this was a bug in an earlier build pipeline — the Python used
  to build it didn't bundle a complete Tcl/Tk, so the shipped app was
  missing its GUI library entirely and crashed on startup. This has been
  fixed in CI (the build now pins a Python with a complete Tcl/Tk, and
  automatically smoke-tests the result for 3 seconds before publishing,
  so a broken build like that should never ship again). Just grab a fresh
  copy from the [latest release](../../releases/tag/latest).
- **Running from source, the window won't open / you get
  `ModuleNotFoundError: No module named 'tkinter'`**
  `setup.sh` either didn't finish or couldn't install `python-tk` — run
  `brew install python-tk@$(python3 -c 'import sys;print("%d.%d"%sys.version_info[:2])')`
  manually.
- **`esptool: command not found`**
  Don't run the system's own `python3` directly — launch with
  `venv/bin/python3 switch2_flasher_mac.py`; `esptool` is installed inside
  the venv.
- **The SD card list is empty**
  Make sure the card is actually mounted by macOS (visible in Finder's
  sidebar) — an unmounted card won't show up.
- **Flashing failed partway through**
  Unplug and replug the board, wait for the app to rescan it, then click
  **FLASH** again — esptool is fine with repeated retries.

## What this GUI doesn't do

The "UPDATE FROM S8N" one-click rebuild pipeline wasn't ported, because
that step is already cross-platform as written (`node`/`python3`/
`arduino-cli`) — on a Mac it's simpler and more reliable to just run the
commands in
[CivSwitchFS-kaiHEN-Safe-Edition](https://github.com/soniciso1/CivSwitchFS-kaiHEN-Safe-Edition)'s
`BUILD.md` by hand; a dedicated button wasn't worth adding for it.
