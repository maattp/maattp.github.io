#!/bin/bash
# tools/shoot.sh OUTPREFIX "mode track skip osd"   (skip: 60ths of a second the autopilot drives first) "t1 t2 ..." [display] [keyscript]
#   mode 0 the game from the title, 1 the autopilot on a track, 2 the benchmark, 3 straight into a race,
#        4 compare drawing with and without depth, 5 stand still, 6 all autopilot laps, 7 a cup by autopilot, 8 a 2 player round (osd 128: side by side)
#   osd  1 libdragon's validator, 2 timings on screen, 4 title-screen view without the race HUD , 8 full view distance, 16 autopilot in a race, 256 the short view a console ends up with, 512 the governor believes frames take 1.65 times as long (about a console), 32 time each part apart (add them up)
# Screenshots of gopher64 under Xvfb, t1, t2... seconds after it starts; needs make TEST=1. The keyscript runs with DISPLAY set, for
# xdotool (A Shift_L, B Control_L, Start Return, stick arrows). GOPHER64 is the emulator binary. Never read frame rates off an emulator.
cd "$(dirname "$0")/.."; O=$1; D=${4:-90}
python3 - "$O.z64" "$2" <<'P'
import sys
d=bytearray(open('hyperline_test.z64','rb').read()); i=d.index(b'TSTCFG:')+7; s=sys.argv[2].encode()+b'\0'; d[i:i+len(s)]=s; open(sys.argv[1],'wb').write(d)
P
OWN=$KEEP; export HOME=${KEEP:-$(mktemp -d)};  # KEEP=dir keeps the cartridge save between runs
 Xvfb :$D -screen 0 ${SCREEN:-640x480}x24 >/dev/null 2>&1 & XP=$!
sleep .7; export DISPLAY=:$D SDL_AUDIODRIVER=dummy SDL_VIDEODRIVER=x11
timeout 200 "${GOPHER64:-gopher64}" $EMUARGS "$O.z64" >"$O.log" 2>&1 & EP=$!
[ -n "$5" ] && bash "$5" &
s=$(date +%s.%N)
for t in $3; do sleep "$(python3 -c "import time; print(max(0, $t-(time.time()-$s)))")"; import -window root "${O}_$t.png"; done
kill $EP $XP; wait 2>/dev/null; rm -f "$O.z64"; [ -n "$OWN" ] || rm -rf "$HOME"
