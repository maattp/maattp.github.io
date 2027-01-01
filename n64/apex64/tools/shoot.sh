#!/bin/bash
# tools/shoot.sh OUTPREFIX "mode track car laps cars skill auto at osd - start" "t1 t2 ..." [display] [keyscript]
#   mode  -1 normal boot, 0 race, 1 time trial, 3 attract     auto  1 = the AI drives your car
#   at    metres round the lap to start from, -1 = the grid   osd   1 = timings on screen, 2 = wait for the RSP between sections
#   start 1 = skip the grid, 2 = also start on the last lap, 3 = hop round the circuit
# Patches the scene into a copy of apex64_test.z64 (make TEST=1) and screenshots gopher64 under Xvfb after t1, t2... seconds.
# keyscript is run with DISPLAY set, for xdotool. Set GOPHER64 to the emulator binary, EMUARGS for extra flags.
set -e; cd "$(dirname "$0")/.."; O=$1; D=${4:-90}
python3 - "$O.z64" "$2" <<'P'
import sys
d=bytearray(open('apex64_test.z64','rb').read()); i=d.index(b'TSTCFG:')+7; s=sys.argv[2].encode()+b'\0'; d[i:i+len(s)]=s; open(sys.argv[1],'wb').write(d)
P
export HOME=$(mktemp -d); Xvfb :$D -screen 0 640x480x24 >/dev/null 2>&1 & XP=$!
sleep 1; export DISPLAY=:$D SDL_AUDIODRIVER=${SDL_AUDIODRIVER:-dummy} SDL_VIDEODRIVER=x11
"${GOPHER64:-gopher64}" $EMUARGS "$O.z64" >"$O.log" 2>&1 & EP=$!
[ -n "$5" ] && bash "$5" &
s=$(date +%s.%N)
for t in $3; do sleep "$(python3 -c "import time; print(max(0, $t-(time.time()-$s)))")"; import -window root "${O}_$t.png"; done
kill $EP $XP; wait 2>/dev/null || true; rm -f "$O.z64"; rm -rf "$HOME"
