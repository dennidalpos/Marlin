"""Q5 serial helper: send G-code one line at a time, wait for 'ok', log with timestamps.

Usage:
  python q5serial.py COM3 "M115" "M119"          send commands, wait for ok each
  python q5serial.py COM3 --poll M119 --every 0.5 --for 60   repeat a command
  python q5serial.py COM3 --listen 600                       only log what the printer sends
  options: --timeout S (per command, default 30), --log FILE (append)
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

    ser = serial.Serial(a.port, a.baud, timeout=0.1)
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
                last = time.time()
                if s.startswith("ok"): return True
                if "busy" in s: last = time.time()
                if s.startswith("Error") or "Probing Failed" in s or "!!" in s: pass
            # 'busy: processing' keeps resetting the idle timer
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
