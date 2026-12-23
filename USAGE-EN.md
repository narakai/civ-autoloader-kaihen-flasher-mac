# Civ-Autoloader + kaiHEN Flasher — macOS usage guide

This covers the macOS app itself: downloading or building it, approving it
past Gatekeeper, flashing the ESP32-S3, and setting up an SD card. The
actual install/boot steps for Civ-Autoloader (what to do with the flashed
board and the SD card on your Switch 2) are kept up to date in one place —
the app's own **INSTRUCTIONS** window (English and 中文) — rather than
copied here, so they can't drift out of sync with the app.

## What you need

- A Mac running macOS (Apple Silicon or Intel).
- An ESP32-S3 board (16 MB flash / 8 MB PSRAM).
- Your own `prod.keys`, dumped from your own jailbroken Switch 1. This app
  never downloads or generates one for you.
- A microSD or microSD Express card.
- A Switch 2 on firmware **23.0.1**, with a physical **Civilization VII**
  cartridge, version **1.0.0**. Read Civ-Autoloader's own
  [`BRICK_RISKS.md`](https://github.com/SeanHeuc/Civ-Autoloader/blob/main/BRICK_RISKS.md)
  before you start.

## Step 0 — Install, or just download the prebuilt app

**Easiest: download the prebuilt app.** Grab `SWITCH2-Mac-Flasher.dmg` from
this repo's [Releases](../../releases), open the dmg, and drag the app to
Applications.

It isn't signed with a paid Apple Developer ID, so the first launch is
blocked by Gatekeeper. Pick one:

- **System Settings route**: double-click the app once (it will refuse to
  open), then go to **System Settings → Privacy & Security**, scroll down
  to the message about the app being blocked, and click **Open Anyway**.
  Confirm in the dialog that appears.
- **Terminal route** (one-time, no clicking through Settings):
  ```bash
  xattr -cr "/Applications/SWITCH2-Mac-Flasher.app"
  ```
  Then open it normally.

**Or run from source**, if you'd rather not run an unsigned binary:

```bash
git clone https://github.com/narakai/CivSwitchFS-kaiHEN-Safe-Edition-Mac.git
cd CivSwitchFS-kaiHEN-Safe-Edition-Mac
./setup.sh
./venv/bin/python3 switch2_flasher_mac.py
```

`setup.sh` creates a `venv/`, installs `pyserial` + `esptool` + `certifi`,
and installs `python-tk` via Homebrew if your `python3` doesn't already
have `tkinter`.

## Step 1 — Open the app and pick your prod.keys

Launch the app. Click **Browse...** next to "prod.keys" and select your
own `prod.keys` file. It's remembered for next time; the app never
uploads or downloads this file.

## Step 2 — Flash the ESP32-S3

Plug the board in over USB. The status line changes to **Board found**
once it's detected. The first time, the app also downloads the latest
Civ-Autoloader ESP32-S3 release package in the background (needs an
internet connection once; cached afterward).

Once both the board and the package are ready, the big button turns red
and reads **FLASH ESP32-S3**. Click it, confirm, and wait (don't unplug
the board). The log pane shows esptool's own output.

### If the board isn't found

- Try a different USB cable/port — some cables are power-only.
- If `esptool` still can't connect, hold **BOOT**, tap **RESET**, release
  **BOOT**, then try again.

## Step 3 — Set up the SD card

Click **SD CARD FILES**. Select your card from the list.

- If its filesystem isn't FAT32 or exFAT, format it first with **Format as
  FAT32** or **Format as exFAT** (erases the whole card — FAT32 needs no
  system driver and just works everywhere; exFAT is the native Switch
  layout but needs a driver some Switch 2 firmware is missing).
- Click **INSTALL kaiHEN** to write the latest kaiHEN (SeanHeuc fork)
  release onto the card.
- Optionally, click **INSTALL nx2-flow** to also set up the kaiHEN-based
  game-dump launcher. Afterwards, put game dumps in
  `<card>/nx2-flow/games/`; if any need unpacking (`.nsp`/`.xci`), also
  copy your own `prod.keys` to `<card>/switch/prod.keys`.

Every file written is hash-verified against the download before the app
reports success.

## Step 4 — Follow the in-app instructions

Click **INSTRUCTIONS** in the app's header for the full install-the-save
and every-boot walkthrough, in English or 中文. Keep that window open on
a second screen (or your phone) while you work through it on the console.

## Checking for updates

**CHECK FOR UPDATES** just reports the latest Civ-Autoloader release tag —
the app always re-fetches the latest release the next time you flash or
install, so there's nothing separate to "apply".

## Troubleshooting

| Symptom | What to do |
|---|---|
| Gatekeeper still blocks the app after "Open Anyway" | Run `xattr -cr` on the `.app` as shown above, then relaunch |
| `esptool` can't connect | Hold **BOOT**, tap **RESET**, release **BOOT**, retry |
| Board found but flash fails partway | Try a different USB cable/port; don't use a USB hub |
| SD card buttons stay disabled | Its filesystem isn't FAT32/exFAT — format it first |
| Download fails (package/kaiHEN/nx2-flow) | Check your internet connection and retry; the app re-checks the upstream release each time |

## What this app doesn't do

- It doesn't support the Raspberry Pi Pico path — only the ESP32-S3 route
  that Civ-Autoloader documents as its recommended, fully-automatic
  install method.
- It doesn't dump, generate, or fetch `prod.keys` for you.
- It doesn't bundle Nintendo firmware, game files, or any upstream
  project's SD files or firmware images — everything is fetched live from
  each project's own public GitHub release.
