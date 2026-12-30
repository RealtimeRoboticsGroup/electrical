#!/bin/sh
# Verify the EEPROM now reports CBUS2/CBUS3 = GPIO. Safe to run any time.
exec "$HOME/.local/share/ftdi-venv/bin/python" "$(dirname "$0")/jetson_rcm.py" --url "${1:-ftdi://ftdi:232r/1}" check
