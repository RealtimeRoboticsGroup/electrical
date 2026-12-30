#!/bin/sh
# ONE TIME PER BOARD: set FT232R CBUS2 and CBUS3 to GPIO so they can drive ~REC / ~RESET.
# Close any serial console on the board first. Unplug/replug USB afterwards.
set -e
VENV=$HOME/.local/share/ftdi-venv
URL=${1:-ftdi://ftdi:232r/1}
echo "--- before:"; "$VENV/bin/ftconf.py" "$URL" -v 2>/dev/null | grep -E 'cbus_func_[23]' || true
"$VENV/bin/ftconf.py" "$URL" -c cbus_func_2:GPIO -c cbus_func_3:GPIO -u -v | grep -E 'cbus_func_[23]|rror' || true
echo "--- EEPROM written. UNPLUG and REPLUG the USB cable now, then run 03_check.sh"
