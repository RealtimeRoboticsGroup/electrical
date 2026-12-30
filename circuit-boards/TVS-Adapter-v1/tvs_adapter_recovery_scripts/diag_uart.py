#!/usr/bin/env python3
"""Drive the CBUS sequence while listening on the Jetson UART (same FT232R).
usage: diag_uart.py {listen|reset|recovery|rec_only|rst_only} [tail_seconds] [hold_seconds]
Console lines are prefixed with seconds since the first CBUS action."""
import sys, time, threading
from pyftdi.serialext import serial_for_url
REC, RST = 1<<2, 1<<3; MASK = REC|RST
action = sys.argv[1] if len(sys.argv) > 1 else 'listen'
tail = float(sys.argv[2]) if len(sys.argv) > 2 else 8.0
hold = float(sys.argv[3]) if len(sys.argv) > 3 else 10.0
port = serial_for_url('ftdi://ftdi:232r/1', baudrate=115200, timeout=0.05)
f = port.ftdi
def cbus(pins):
    # Raw SET_BITMODE in CBUS bit-bang mode: [dir3..0 | val3..0]. Do NOT use
    # pyftdi's set_cbus_gpio(): it restores UART mode straight after writing,
    # which tri-states the pins, so the level is only a microsecond glitch.
    f.set_bitmode((MASK << 4) | (pins & MASK), f.BitMode.CBUS)
cbus(MASK)
port.reset_input_buffer()
seq = {'reset':    [(REC,0.1,'RESET asserted'), (MASK,0,'RESET released')],
       'recovery': [(RST,0.1,'REC asserted'), (0,0.1,'REC+RESET asserted'), (RST,2.0,'RESET released, REC held'), (MASK,0,'REC released')],
       'rec_only': [(RST,hold,'REC asserted (held, no reset)'), (MASK,0,'REC released')],
       'rst_only': [(REC,hold,'RESET asserted (held)'), (MASK,0,'RESET released')],
       'listen':   []}[action]
t0 = time.time(); stop = False; n = 0; lock = threading.Lock()
def ts(): return f"[{time.time()-t0:6.2f}]"
def reader():
    global n; buf = b''
    while not stop:
        d = port.read(4096)
        if not d: continue
        n += len(d); buf += d
        while b'\n' in buf:
            line, buf = buf.split(b'\n', 1)
            with lock: print(f"{ts()} UART: {line.decode('utf-8','replace').rstrip()}", flush=True)
    if buf:
        with lock: print(f"{ts()} UART: {buf.decode('utf-8','replace')}", flush=True)
th = threading.Thread(target=reader, daemon=True); th.start()
for pins, dwell, what in seq:
    cbus(pins)
    with lock: print(f"{ts()} CBUS: {what}", flush=True)
    end = time.time() + dwell; last = None
    while time.time() < end:                       # poll the real CBUS pin levels during the dwell
        with lock:
            v = f.read_pins() & 0x0F
            if v != last:
                print(f"{ts()} PINS: CBUS3={v>>3&1} CBUS2={v>>2&1} CBUS1={v>>1&1} CBUS0={v&1}  (raw 0x{v:x})", flush=True)
                last = v
        time.sleep(0.1)
time.sleep(tail); stop = True; th.join()
print(f"{ts()} done, {n} bytes from UART")
cbus(MASK); port.close()
