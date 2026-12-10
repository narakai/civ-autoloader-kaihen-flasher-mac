#!/bin/sh
# One-time setup for the macOS flasher GUI.
set -e
cd "$(dirname "$0")"

if ! python3 -c "import tkinter" >/dev/null 2>&1; then
    if command -v brew >/dev/null 2>&1; then
        PYVER=$(python3 -c 'import sys; print("%d.%d" % sys.version_info[:2])')
        echo "Installing python-tk@${PYVER} via Homebrew (needed for the GUI)..."
        brew install "python-tk@${PYVER}" || {
            echo "Could not install python-tk@${PYVER} automatically."
            echo "Install it yourself, e.g.: brew install python-tk@${PYVER}"
            exit 1
        }
    else
        echo "tkinter is missing and Homebrew isn't installed."
        echo "Install Homebrew (https://brew.sh) then: brew install python-tk"
        exit 1
    fi
fi

python3 -m venv venv
./venv/bin/pip install --quiet --upgrade pip
./venv/bin/pip install --quiet -r requirements.txt

echo
echo "Setup done. Run the app with:"
echo "  ./venv/bin/python3 switch2_flasher_mac.py"
