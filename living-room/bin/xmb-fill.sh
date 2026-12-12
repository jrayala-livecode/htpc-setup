#!/bin/bash
set -u
export DISPLAY="${DISPLAY:-:0}"
if [[ -z "${XAUTHORITY:-}" && -f "$HOME/.Xauthority" ]]; then
  export XAUTHORITY="$HOME/.Xauthority"
fi
mapfile -t before < <(xwininfo -root -tree 2>/dev/null | awk '/^[[:space:]]*0x/{print $1}')
"$@" &
app=$!
XMB_APP=$app python3 - "${before[@]}" <<'PY' &
import os, subprocess, sys, time
app = int(os.environ["XMB_APP"])
before = set(sys.argv[1:])

def rows():
    try:
        out = subprocess.check_output(["xwininfo", "-root", "-tree"], text=True, errors="replace")
    except subprocess.CalledProcessError:
        return []
    found = []
    for line in out.splitlines():
        s = line.strip()
        if not s.startswith("0x"):
            continue
        parts = s.split()
        wid = parts[0]
        geom = next((p for p in parts if "x" in p and "+" in p and p[0].isdigit()), "")
        if not geom:
            continue
        try:
            w, h = (int(x) for x in geom.split("+", 1)[0].split("x"))
        except ValueError:
            continue
        found.append((wid, w, h, s.lower()))
    return found

end = time.time() + 25
while time.time() < end and os.path.exists(f"/proc/{app}"):
    for wid, w, h, text in rows():
        if wid in before or w < 400 or h < 300 or "retroarch" in text:
            continue
        if w < 1900 or h < 1000:
            subprocess.call(["xdotool", "windowmove", wid, "0", "0"])
            subprocess.call(["xdotool", "windowsize", wid, "1920", "1080"])
            subprocess.call(["xdotool", "windowactivate", wid])
    time.sleep(0.4)
PY
filler=$!
wait "$app"
st=$?
kill "$filler" 2>/dev/null || true
wait "$filler" 2>/dev/null || true
exit "$st"
