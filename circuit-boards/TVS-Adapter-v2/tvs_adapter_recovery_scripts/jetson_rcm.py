#!/usr/bin/env python3
"""Put the Jetson behind a TVS-Adapter-v1 into Force Recovery (RCM) over the
on-board FT232RNL, or just pulse reset.

Signal path (usb-serial.kicad_sch):
  CBUS2 -> ISO6741 A -> Q8 -> Q6 -> R2 -> ~FORCE_RECOVERY (J3.3  ~REC)
  CBUS3 -> ISO6741 B -> Q4 -> Q3 -> R1 -> ~RESET          (J3.5  ~SYS_RESET)
Two inverting stages, so CBUS LOW = line ASSERTED (pulled to GND), CBUS HIGH
or tri-state = released. R1/R2 must be fitted and the FT232R EEPROM must have
CBUS2/CBUS3 = GPIO (see --check / README).

The pins are driven with a raw SET_BITMODE in CBUS bit-bang mode (see cbus()),
NOT pyftdi's set_cbus_gpio(), which un-latches the pin immediately.

Usage:  jetson_rcm.py [--url ftdi://ftdi:232r/1] [recovery|reset|check]
Needs pyftdi; detaches ftdi_sio for the duration, so close the serial console
first and re-plug (or rebind) the USB afterwards to get /dev/ttyUSB* back.
"""
import argparse, sys, time
from pyftdi.ftdi import Ftdi
from pyftdi.eeprom import FtdiEeprom

REC, RST = 1 << 2, 1 << 3          # CBUS2, CBUS3
MASK = REC | RST
RELEASED = MASK                     # both high

def check(url):
    ee = FtdiEeprom(); ee.open(url)
    f2, f3 = (getattr(ee, k, None) for k in ('cbus_func_2', 'cbus_func_3'))
    print(f"device 0x{ee.device_version:04x}  cbus_func_2={f2}  cbus_func_3={f3}")
    ee.close()
    ok = f2 == 'GPIO' and f3 == 'GPIO'
    if not ok:
        print("EEPROM not programmed for CBUS GPIO. Fix with:\n"
              f"  ftconf.py {url} -c cbus_func_2:GPIO -c cbus_func_3:GPIO -u -v\n"
              "then unplug/replug the USB. Do this BEFORE fitting R1/R2: the\n"
              "defaults (CBUS2=TXDEN idles low, CBUS3=PWREN# low once enumerated)\n"
              "hold the Jetson in recovery+reset whenever a host is attached.")
    return ok

def cbus(ftdi, pins):
    # Raw SET_BITMODE in CBUS bit-bang mode: [dir3..0 | val3..0]. Do NOT use
    # pyftdi's set_cbus_gpio(): when the device is in UART mode it writes the
    # value and then immediately restores UART mode, which tri-states the pins
    # again, so the level only appears as a microsecond glitch.
    # read_pins() in CBUS mode returns the real pin levels and is the ground truth.
    ftdi.set_bitmode((MASK << 4) | (pins & MASK), Ftdi.BitMode.CBUS)

def drive(url, seq):
    ftdi = Ftdi(); ftdi.open_from_url(url)
    try:
        cbus(ftdi, RELEASED)
        for pins, dwell, what in seq:
            cbus(ftdi, pins); v = ftdi.read_pins() & MASK
            print(f"{what:<40s} ({dwell*1000:.0f} ms)  pins: REC={v>>2&1} RST={v>>3&1}")
            if v != (pins & MASK): print("  WARNING: CBUS readback does not match command")
            time.sleep(dwell)
        cbus(ftdi, RELEASED)
    finally:
        ftdi.close()   # leaves CBUS bitbang; pins tri-state -> 5k1 pull-ups -> released

RECOVERY = [(RST,       0.10, "assert  ~REC"),
            (0,         0.10, "assert  ~REC + ~RESET"),
            (RST,       2.00, "release ~RESET, hold ~REC"),
            (RELEASED,  0.05, "release ~REC  -> Jetson in RCM")]
RESET    = [(REC,       0.10, "assert  ~RESET"),
            (RELEASED,  0.05, "release ~RESET -> normal boot")]

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('action', nargs='?', default='recovery', choices=['recovery', 'reset', 'check'])
    ap.add_argument('--url', default='ftdi://ftdi:232r/1', help='pyftdi URL (add serial: ftdi://ftdi:232r:SERIAL/1)')
    a = ap.parse_args()
    if a.action == 'check':
        sys.exit(0 if check(a.url) else 1)
    drive(a.url, RECOVERY if a.action == 'recovery' else RESET)
    if a.action == 'recovery':
        print("verify on the flashing host: lsusb | grep -i '0955:7[0-9a-f]*'  (NVIDIA APX)")
