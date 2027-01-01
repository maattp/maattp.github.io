#!/bin/bash
# tools/shoot.sh OUTPREFIX "mode track skip osd players [to]" "t1 t2 ..." [display] [keyscript]   (arenas are tracks 100 and up)
#   mode 0 the game from the title, 1 the demonstration (bots only), 2 the benchmark (track: seconds per step, skip..to: which steps),
#        3 straight into a race or battle with skip 60ths of a second driven first, 4 a whole cup (track: which cup),
#        5 like 3 but skip metres before the short cut and on the way into it (with osd 16) or, negative, before its end
#   osd  1 libdragon's validator, 2 the full readout, 4 no race HUD in mode 1, 8 full detail always, 256 least detail always, 1024 50cc, 2048 150cc, 16 autopilot for the players,
#        32 time each part apart, 64 4:3, 128 two players side by side, 512 cups of one-lap races
# Screenshots of gopher64 under Xvfb, t1, t2... seconds after it starts; needs make TEST=1. The keyscript runs with DISPLAY set, for
# xdotool (A Shift_L, B Control_L, Start Return, stick arrows). GOPHER64 is the emulator binary. Never read frame rates off an emulator.
cd "$(dirname "$0")/.."; O=$1; D=${4:-90}
python3 - "$O.z64" "$2" <<'P'
import sys
d=bytearray(open('wingnut_test.z64','rb').read()); i=d.index(b'TSTCFG:')+7; s=sys.argv[2].encode()+b'\0'; d[i:i+len(s)]=s; open(sys.argv[1],'wb').write(d)
P
OWN=$KEEP; export HOME=${KEEP:-$(mktemp -d)};  # KEEP=dir keeps the cartridge save between runs
 Xvfb :$D -screen 0 ${SCREEN:-640x480}x24 >/dev/null 2>&1 & XP=$!
sleep .7; export DISPLAY=:$D SDL_AUDIODRIVER=dummy SDL_VIDEODRIVER=x11
timeout ${LIMIT:-200} "${GOPHER64:-gopher64}" $EMUARGS "$O.z64" >"$O.log" 2>&1 & EP=$!
[ -n "$5" ] && bash "$5" &
s=$(date +%s.%N)
for t in $3; do sleep "$(python3 -c "import time; print(max(0, $t-(time.time()-$s)))")"; import -window root "${O}_$t.png"; done
kill $EP $XP; wait 2>/dev/null; rm -f "$O.z64"; [ -n "$OWN" ] || rm -rf "$HOME"
