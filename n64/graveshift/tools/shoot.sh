#!/bin/bash
# tools/shoot.sh OUTPREFIX "mode x y z yaw pitch gun round zombies flags act" "t1 t2 ..." [display] [keyscript]
#   mode   boot = normal start, still = no spawning, play = rounds run, drops = one of each power-up, bench = benchmark then its results (y = first row), loop = start and quit over and over, sim = automated play, fight = the same with a player who can be hurt,
#          stuck = bodies and a still player dropped at random, mostly against furniture; lists those that stop short (round = seed). chase = the same with a player who keeps moving
#          fight takes flag 4096 for a slower, less steady hand, and needs act 1 or more (rounds before it starts again); train act 5 = cannot die, everybody on the platform side, counts bodies inside a platform
#          hide = random views with and without the visibility table (round = seed), range and train = those modes (act 12 = bot),
#          coop = two players (act 12 = bots, 13 = bots that can die and help, 11 = player 2 goes down, 15 / 16 = one circles the other to show its body, flag 8192 = no drawing, as fast as it goes)
#          duel = one against one: gun = style, zombies = arena, round = index of kills to win; act 12 = two hard bots, 1 2 3 = a bot of that strength against a still player, 9 = face to face, 14 = look from the given spot,
#                 15 = whole matches with results, 16 = the same from match point, flag 8192 = no drawing. hide takes the map (0 station, 1 Roundhouse, 2 Signal Hill) in zombies
#          line = High Line: round = first wave, zombies = how good the made-up player is (0 to 2, -1 = nobody); act 12 = no drawing, as fast as it goes, prints what each wave was like; 9 = checks the layout, 13 = in and out over and over, 14 = looks at one thing (zombies = which, see peek() in line.c)
#          sim needs a position inside a room, e.g. 8 0 9
#   flags  1 power and doors, 2 full readout, 4 RDP validator, 8 4:3, 16 overcharged, 32 fps, 64 all perks, 128 antialiasing, 256 bare windows, 512 log every draw of one frame (bench: count triangles and pixels per row and stage), 1024 crash on purpose
#   act    1 aim, 2 fire, 3 both, 4 reload, 5 use, 6 knife, 7 grenade, 8 hounds, 9 boss, 10 walk about, 11 die, 12 aimbot, 17 a minute of play through two make-believe pads, for tools/film.py
# Patches the scene into a copy of graveshift_test.z64 (make TEST=1) and screenshots gopher64 under Xvfb after t1, t2... seconds.
# keyscript is run with DISPLAY set, for xdotool. Set GOPHER64 to the emulator binary, EMUARGS for extra flags.
set -e; cd "$(dirname "$0")/.."; O=$1; D=${4:-90}
python3 - "$O.z64" "$2" <<'P'
import sys, os
d=bytearray(open(os.environ.get('ROM', 'graveshift_test.z64'),'rb').read()); i=d.index(b'TSTCFG:')+7; s=sys.argv[2].encode()+b'\0'; d[i:i+len(s)]=s; open(sys.argv[1],'wb').write(d)
P
export MESA_SHADER_CACHE_DIR=${MESA_SHADER_CACHE_DIR:-/tmp/shoot-shaders} HOME=$(mktemp -d); Xvfb :$D -screen 0 640x480x24 >/dev/null 2>&1 & XP=$!
[ -n "$EMUCFG" ] && mkdir -p "$HOME/.config/gopher64" && cp "$EMUCFG" "$HOME/.config/gopher64/config.json"      # e.g. a second controller
sleep 1; export DISPLAY=:$D SDL_AUDIODRIVER=${SDL_AUDIODRIVER:-dummy} SDL_VIDEODRIVER=x11
"${GOPHER64:-gopher64}" $EMUARGS "$O.z64" >"$O.log" 2>&1 & EP=$!
[ -n "$5" ] && bash "$5" &
s=$(date +%s.%N)
for t in $3; do sleep "$(python3 -c "import time; print(max(0, $t-(time.time()-$s)))")"; import -window root "${O}_$t.png"; done
kill $EP $XP; wait 2>/dev/null || true; rm -f "$O.z64"; rm -rf "$HOME"
