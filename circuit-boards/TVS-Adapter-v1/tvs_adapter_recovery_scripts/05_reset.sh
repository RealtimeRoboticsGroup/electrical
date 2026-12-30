#!/bin/sh
# Plain reset pulse (normal boot). Close the serial console first.
exec "$HOME/.local/share/ftdi-venv/bin/python" "$(dirname "$0")/jetson_rcm.py" --url "${1:-ftdi://ftdi:232r/1}" reset
