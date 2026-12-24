"""Q5 serial helper: send G-code one line at a time, wait for 'ok', log with timestamps.

Usage:
  python q5serial.py COM3 "M115" "M119"          send commands, wait for ok each
  python q5serial.py COM3 --poll M119 --every 0.5 --for 60   repeat a command
  python q5serial.py COM3 --listen 600                       only log what the printer sends
  python q5serial.py COM3 --emergency                        send M112 now, wait for nothing
  options: --timeout S  give up after S seconds of silence (default 30; "busy" lines count as activity)
           --max S      give up S seconds after sending, even while the printer answers "busy" (default: no limit)
           --log FILE   append to FILE

Giving up only stops this script: the printer goes on with the command. During G33 / G29, M410 stops
just the current move; to really stop use --emergency (Marlin halts, then restart the printer) or the
power switch. Only one program can hold the port: close --listen, Pronterface or Cura first.
"""
import argparse, sys, time, datetime
import serial

def ts():
    return datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("port")
    ap.add_argument("cmds", nargs="*")
    ap.add_argument("--baud", type=int, default=250000)
    ap.add_argument("--timeout", type=float, default=30.0)
    ap.add_argument("--max", type=float, default=0, help="total seconds per command, 0 = no limit")
    ap.add_argument("--emergency", action="store_true", help="send M112 at once and exit")
    ap.add_argument("--poll")
    ap.add_argument("--every", type=float, default=0.5)
    ap.add_argument("--for", dest="dur", type=float, default=30.0)
    ap.add_argument("--log")
    ap.add_argument("--listen", type=float, default=0, help="only read and log for N seconds, send nothing")
    a = ap.parse_args()

    logf = open(a.log, "a", encoding="utf-8") if a.log else None
    def out(s):
        line = f"{ts()} {s}"
        print(line, flush=True)
        if logf: logf.write(line + "\n"); logf.flush()

    try:
        ser = serial.Serial(a.port, a.baud, timeout=0.1)
    except serial.SerialException as e:
        out(f"!! cannot open {a.port}: {e}")
        sys.exit(2)

    if a.emergency:
        out(">> M112")
        ser.write(b"\nM112\n")
        ser.flush()
        end = time.time() + 2
        while time.time() < end:
            l = ser.readline()
            if l: out("<< " + l.decode(errors="replace").rstrip())
        ser.close()
        sys.exit(0)

    time.sleep(0.3)
    # drain anything pending (boot text, busy messages)
    end = time.time() + 0.7
    while time.time() < end:
        l = ser.readline()
        if l: out("<< " + l.decode(errors="replace").rstrip())

    def send(cmd, timeout):
        out(">> " + cmd)
        ser.write((cmd + "\n").encode())
        t0 = time.time(); last = t0
        while True:
            l = ser.readline()
            if l:
                s = l.decode(errors="replace").rstrip()
                out("<< " + s)
                last = time.time()          # Any line counts as activity, "busy: processing" too
                if s.startswith("ok"): return True
            if a.max and time.time() - t0 > a.max:
                out(f"!! no ok after {a.max}s in total on: {cmd}")
                return False
            if time.time() - last > timeout:
                out(f"!! timeout {timeout}s without ok on: {cmd}")
                return False

    ok = True
    try:
        if a.listen:
            stop = time.time() + a.listen
            while time.time() < stop:
                l = ser.readline()
                if l: out("<< " + l.decode(errors="replace").rstrip())
        if a.poll:
            stop = time.time() + a.dur
            while time.time() < stop:
                send(a.poll, a.timeout)
                time.sleep(a.every)
        for c in a.cmds:
            if not send(c, a.timeout):
                ok = False; break
    finally:
        ser.close()
        if logf: logf.close()
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
