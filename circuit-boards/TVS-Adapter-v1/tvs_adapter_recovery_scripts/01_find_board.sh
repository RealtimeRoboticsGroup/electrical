#!/bin/sh
# Confirm the TVS adapter's FT232R is visible and show its serial + bcdDevice.
lsusb -d 0403:6001 || { echo "No FT232R (0403:6001) found - is the adapter's USB-C plugged in?"; exit 1; }
lsusb -v -d 0403:6001 2>/dev/null | grep -E 'bcdDevice|iSerial|iProduct'
echo "(bcdDevice should be 6.00 for ftconf.py to accept the chip)"
