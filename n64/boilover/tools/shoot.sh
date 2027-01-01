#!/bin/bash
# tools/shoot.sh OUTPREFIX "mode level chefs skip flags seed" "t1 t2 ..." [display] [keyscript]
#   mode   boot = normal start, run = a whole round with its countdown, play = CPU chefs already "skip" seconds into the round, still = nobody moves, solo, over = the round ends, bench = benchmark (skip = seconds a row), loop = kitchens started and left over and over
#   flags  1 fps, 2 full readout, 4 RDP validator, 8 4:3, 16 30 fps, 32 crash on purpose, 64 kitchens open with stars, 128 two stoves on fire, 256 pads steer instead of the CPU, 512 room as triangles, 1024 time stands still, 2048 RDP stopped (ares), 4096 failed check, 8192 as after a stopped benchmark, 16384 check the restored depth
# Patches the scene into a copy of boilover_test.z64 (make TEST=1) and screenshots gopher64 under Xvfb after t1, t2... seconds. Use a different display for each one run at the same time.
# keyscript is run with DISPLAY set, for xdotool. Set GOPHER64 to the emulator binary, EMUARGS for extra flags, EMUCFG for a config.json (four pads), SIZE for the window.
set -e; cd "$(dirname "$0")/.."; O=$1; D=${4:-90}
python3 - "$O.z64" "$2" <<'P'
import sys
d=bytearray(open('boilover_test.z64','rb').read()); i=d.index(b'TSTCFG:')+7; s=sys.argv[2].encode()+b'\0'; d[i:i+len(s)]=s; open(sys.argv[1],'wb').write(d)
P
export MESA_SHADER_CACHE_DIR=${MESA_SHADER_CACHE_DIR:-/tmp/shoot-shaders} HOME=$(mktemp -d); Xvfb :$D -screen 0 ${SIZE:-640x480}x24 >/dev/null 2>&1 & XP=$!
[ -n "$EMUCFG" ] && mkdir -p "$HOME/.config/gopher64" && cp "$EMUCFG" "$HOME/.config/gopher64/config.json"      # e.g. a second controller
sleep 1; export DISPLAY=:$D SDL_AUDIODRIVER=${SDL_AUDIODRIVER:-dummy} SDL_VIDEODRIVER=x11
"${GOPHER64:-gopher64}" $EMUARGS "$O.z64" >"$O.log" 2>&1 & EP=$!
[ -n "$5" ] && bash "$5" &
s=$(date +%s.%N)
for t in $3; do sleep "$(python3 -c "import time; print(max(0, $t-(time.time()-$s)))")"; import -window root "${O}_$t.png"; done
kill $EP $XP; wait 2>/dev/null || true; rm -f "$O.z64"; rm -rf "$HOME"
