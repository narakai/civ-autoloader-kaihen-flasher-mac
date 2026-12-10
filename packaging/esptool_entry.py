"""Entry point for the standalone esptool helper binary.

Built into its own tiny PyInstaller executable (see build_mac.sh) and
shipped inside the app bundle as esptool-bin/esptool, because the frozen
GUI app has no `python3` of its own to run `python3 -m esptool` with.

This is exactly the public, MIT-licensed esptool CLI from
https://github.com/espressif/esptool — a generic flashing tool for any
ESP32/ESP8266 board. Nothing console- or game-specific is built, embedded,
or distributed here; it is only the ability to write a .bin file the user
already has onto a board's flash, the same thing `pip install esptool`
gives you on any platform.
"""
import esptool

if __name__ == "__main__":
    esptool.main()
