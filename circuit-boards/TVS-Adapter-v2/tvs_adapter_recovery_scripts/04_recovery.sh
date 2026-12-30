#!/bin/sh
# Put the Jetson into Force Recovery (RCM): REC low -> RESET pulse -> hold REC 2 s -> release.
# Close the serial console first; replug USB afterwards to get /dev/ttyUSB* back.
exec "$HOME/.local/share/ftdi-venv/bin/python" "$(dirname "$0")/jetson_rcm.py" --url "${1:-ftdi://ftdi:232r/1}" recovery
