# TVS-Adapter-v1: Jetson recovery over the on-board FTDI

The adapter's FT232RNL can drive the Jetson's `~REC` and `~SYS_RESET` lines
(same nets as the RECOVERY / RESET push buttons) through its CBUS2 / CBUS3
pins. No jumpers: R1 and R2 (0R) must be fitted, the FT232R EEPROM must have
CBUS2/CBUS3 set to GPIO, and then software toggles the pins.

    CBUS2 -> ISO6741 A -> Q8 -> Q6 -> R2 -> ~REC        (J3.3)
    CBUS3 -> ISO6741 B -> Q4 -> Q3 -> R1 -> ~SYS_RESET  (J3.5)

Two inverting stages: CBUS LOW = line asserted, CBUS HIGH / tri-state = released.

## Prerequisites

Ubuntu/Debian laptop with `python3-venv`, `libusb-1.0-0`, `usbutils` and sudo
(for the udev rule). Everything else is installed into `~/.local/share/ftdi-venv`
by `00_setup.sh`. The adapter must have **R1 and R2 (0R, bottom side) fitted**;
they are DNP in the fab BOM. Symptom of a missing R2: reset works, recovery doesn't.

## Run in this order

| Step | Script | When |
|---|---|---|
| 0 | `./00_setup.sh` | Once per laptop. Creates the pyftdi venv and installs the udev rule (asks for sudo). |
| 1 | `./01_find_board.sh` | Plug the adapter's USB-C in; confirms the FT232R enumerates (`0403:6001`). |
| 2 | `./02_program_eeprom.sh` | **Once per board.** Sets CBUS2/CBUS3 = GPIO. Then **unplug and replug USB**. |
| 3 | `./03_check.sh` | Confirms the EEPROM reads back `cbus_func_2=GPIO cbus_func_3=GPIO`. |
| 4 | `./04_recovery.sh` | Each time you want RCM. Then `lsusb | grep 0955:` on the flashing host shows "NVIDIA Corp. APX". |
| 5 | `./05_reset.sh` | Optional: normal reset / reboot. |

All scripts accept an optional pyftdi URL if more than one FT232R is attached,
e.g. `./04_recovery.sh ftdi://ftdi:232r:FTXXXXXX/1` (serial from step 1).

## Serial console

    picocom -b 115200 /dev/ttyUSB0      # Ctrl-A Ctrl-X to quit

Close it before running steps 2, 4 or 5 (they take the FTDI away from the
kernel driver); unplug/replug USB afterwards to get `/dev/ttyUSB0` back.

## Gotchas

- **Boards with R1/R2 fitted but an unprogrammed EEPROM sit in reset whenever
  USB is plugged in.** Factory CBUS2 = TXDEN (idles low -> REC asserted) and
  CBUS3 = PWREN# (low once enumerated -> RESET asserted). Step 2 fixes it; the
  Jetson will not boot normally until it is done and the USB has been replugged.
- Steps 2, 4 and 5 detach the `ftdi_sio` kernel driver. Close `screen`/`minicom`
  first; replug USB afterwards to get `/dev/ttyUSB*` back.
- If `01_find_board.sh` shows a `bcdDevice` other than `6.00`, `ftconf.py` may
  refuse the chip (FT232RN revision); tell Adam.
- `jetson_rcm.py` is the actual logic; the `.sh` files are thin wrappers.

## Debugging

`diag_uart.py` drives the same CBUS lines while listening to the Jetson console
on the same FT232R and printing the live CBUS pin readback:

    ~/.local/share/ftdi-venv/bin/python diag_uart.py recovery 8        # success = console stays silent
    ~/.local/share/ftdi-venv/bin/python diag_uart.py rst_only 2 10     # hold ~RESET 10 s for probing
    ~/.local/share/ftdi-venv/bin/python diag_uart.py rec_only 2 10     # hold ~REC 10 s for probing

Known trap (2026-12-29): pyftdi's `Ftdi.set_cbus_gpio()` restores UART mode right
after writing, which tri-states the CBUS pins, so the level is only a glitch. The
scripts therefore call `set_bitmode(value, BitMode.CBUS)` directly.
