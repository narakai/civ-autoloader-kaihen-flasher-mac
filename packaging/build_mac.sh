#!/bin/sh
# Build SWITCH2-Mac-Flasher.app and wrap it in a .dmg.
#
# What this does and does NOT ship, on purpose:
#   - Ships: this repo's own Python/Tkinter code, plus pyserial and esptool
#     (both generic, MIT/BSD pip packages for talking to any ESP32/serial
#     device — nothing console- or game-specific).
#   - Does NOT ship: any CivSwitchFS-kaiHEN firmware image, any kaiHEN SD
#     card file, any Pico UF2. Those stay exactly as documented in
#     README-MAC.md — built or downloaded by the user into resources/,
#     sd/ and pico/ next to (or, for a built .app, inside the per-user
#     folder paths.py picks) the app. This project is the flashing/SD
#     tool; it carries none of the exploit's own payloads.
set -e
cd "$(dirname "$0")/.."
REPO_ROOT="$(pwd)"

BUILD_VENV="packaging/.build-venv"
DIST_DIR="dist"
WORK_DIR="build"
APP_NAME="SWITCH2-Mac-Flasher"

echo "== Setting up build venv =="
python3 -m venv "$BUILD_VENV"
"$BUILD_VENV/bin/pip" install --quiet --upgrade pip
"$BUILD_VENV/bin/pip" install --quiet -r requirements.txt pyinstaller

PY="$BUILD_VENV/bin/python3"
PYI="$BUILD_VENV/bin/pyinstaller"

echo "== Building bundled esptool helper =="
rm -rf packaging/build-esptool packaging/dist-esptool
"$PYI" --onefile --name esptool \
  --distpath packaging/dist-esptool \
  --workpath packaging/build-esptool \
  --specpath packaging \
  packaging/esptool_entry.py

echo "== Building $APP_NAME.app =="
rm -rf "$WORK_DIR" "$DIST_DIR/$APP_NAME.app" "$DIST_DIR/$APP_NAME"
"$PYI" -y --windowed --name "$APP_NAME" \
  --icon "$REPO_ROOT/AppIcon.icns" \
  --add-binary "$REPO_ROOT/packaging/dist-esptool/esptool:esptool-bin" \
  --distpath "$DIST_DIR" \
  --workpath "$WORK_DIR" \
  --specpath packaging \
  --osx-bundle-identifier "com.narakai.switch2macflasher" \
  "$REPO_ROOT/switch2_flasher_mac.py"

APP_PATH="$DIST_DIR/$APP_NAME.app"
if [ ! -d "$APP_PATH" ]; then
  echo "Build failed: $APP_PATH not found" >&2
  exit 1
fi

echo "== Ad-hoc signing (no Developer ID; just satisfies the local Gatekeeper/arm64 signature requirement) =="
codesign --force --deep --sign - "$APP_PATH"

echo "== Assembling .dmg =="
STAGING="$WORK_DIR/dmg-staging"
rm -rf "$STAGING"
mkdir -p "$STAGING"
cp -R "$APP_PATH" "$STAGING/"
ln -s /Applications "$STAGING/Applications"

DMG_PATH="$DIST_DIR/$APP_NAME.dmg"
rm -f "$DMG_PATH"
hdiutil create -volname "$APP_NAME" -srcfolder "$STAGING" -ov -format UDZO "$DMG_PATH"

echo
echo "Built: $REPO_ROOT/$DMG_PATH"
echo "(unsigned with a Developer ID — first launch needs right-click > Open,"
echo " or: xattr -cr \"/Applications/$APP_NAME.app\")"
