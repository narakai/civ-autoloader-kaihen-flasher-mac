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

# A python3 whose tkinter isn't real (Homebrew's plain `python3` splits
# _tkinter into a separate python-tk@X.Y keg that PyInstaller's analysis
# does not reliably discover) builds a venv and an app that look fine but
# crash on launch with "Standard library module 'tkinter' was not found".
# Catch that here, before spending minutes on a build that will not run,
# and on a dev machine try to fix it with Homebrew the same way setup.sh
# does; CI instead pins a tkinter-complete interpreter via
# actions/setup-python (see build-dmg.yml) so this should already pass there.
echo "== Checking python3 has a real tkinter =="
if ! python3 -c "import tkinter" >/dev/null 2>&1; then
  if command -v brew >/dev/null 2>&1; then
    PYVER=$(python3 -c 'import sys; print("%d.%d" % sys.version_info[:2])')
    echo "python3's tkinter is missing; trying: brew install python-tk@${PYVER}"
    brew install "python-tk@${PYVER}" || true
  fi
  if ! python3 -c "import tkinter" >/dev/null 2>&1; then
    echo "ERROR: python3 ($(command -v python3)) cannot import tkinter." >&2
    echo "Building from this interpreter would produce a .app that crashes on launch." >&2
    echo "Install a tkinter-complete Python (e.g. python.org's installer, or" >&2
    echo "'brew install python-tk@<version>' for this python3) and retry." >&2
    exit 1
  fi
fi

echo "== Setting up build venv =="
python3 -m venv "$BUILD_VENV"
"$BUILD_VENV/bin/pip" install --quiet --upgrade pip
"$BUILD_VENV/bin/pip" install --quiet -r requirements.txt pyinstaller

PY="$BUILD_VENV/bin/python3"
PYI="$BUILD_VENV/bin/pyinstaller"

echo "== Checking the build venv itself can import tkinter =="
"$PY" -c "import tkinter" || {
  echo "ERROR: the build venv's python3 cannot import tkinter even though" >&2
  echo "the outer python3 could — this would still produce a crashing .app." >&2
  exit 1
}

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

echo "== Verifying tkinter actually made it into the bundle =="
if ! find "$APP_PATH" -iname "_tkinter*" | grep -q .; then
  echo "ERROR: $APP_PATH has no _tkinter extension bundled — it will crash" >&2
  echo "on launch with 'Standard library module tkinter was not found'." >&2
  exit 1
fi

echo "== Smoke-testing the built binary (expect no tkinter error) =="
SMOKE_LOG="$WORK_DIR/smoke-test.log"
"$APP_PATH/Contents/MacOS/$APP_NAME" >"$SMOKE_LOG" 2>&1 &
SMOKE_PID=$!
sleep 3
if ! kill -0 "$SMOKE_PID" 2>/dev/null; then
  echo "ERROR: $APP_NAME exited on its own within 3s. Output:" >&2
  cat "$SMOKE_LOG" >&2
  exit 1
fi
kill "$SMOKE_PID" 2>/dev/null
wait "$SMOKE_PID" 2>/dev/null || true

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
