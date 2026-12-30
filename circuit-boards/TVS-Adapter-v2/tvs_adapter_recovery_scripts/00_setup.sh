#!/bin/sh
# One-time laptop setup: pyftdi venv + udev rule for the FT232R (0403:6001).
set -e
VENV=$HOME/.local/share/ftdi-venv
[ -x "$VENV/bin/ftconf.py" ] || { python3 -m venv "$VENV" && "$VENV/bin/pip" install -q pyftdi; }
echo "pyftdi: $("$VENV/bin/pip" show pyftdi | awk '/^Version/{print $2}')"
if [ ! -f /etc/udev/rules.d/99-tvs-adapter-ftdi.rules ]; then
  echo "Installing udev rule (needs sudo)..."
  sudo cp "$(dirname "$0")/99-tvs-adapter-ftdi.rules" /etc/udev/rules.d/ && sudo udevadm control --reload && sudo udevadm trigger
fi
echo "setup done"
