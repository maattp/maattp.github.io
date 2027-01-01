#!/bin/bash
# tools/film.sh OUTPREFIX SECONDS "scene" [display] : plays a scene of graveshift_test.z64 in gopher64 and records picture (OUT.mkv), sound (OUT.raw) and log
set -e; cd "$(dirname "$0")/.."; O=$1; D=${4:-95}
python3 - "$O.z64" "$3" <<'P'
import sys, os
d=bytearray(open(os.environ.get('ROM', 'graveshift_test.z64'),'rb').read()); i=d.index(b'TSTCFG:')+7; s=sys.argv[2].encode()+b'\0'; d[i:i+len(s)]=s; open(sys.argv[1],'wb').write(d)
P
export MESA_SHADER_CACHE_DIR=${MESA_SHADER_CACHE_DIR:-/tmp/shoot-shaders} HOME=$(mktemp -d); Xvfb :$D -screen 0 640x480x24 >/dev/null 2>&1 & XP=$!
sleep 1; export DISPLAY=:$D SDL_VIDEODRIVER=x11 SDL_AUDIODRIVER=disk SDL_AUDIO_DRIVER=disk SDL_AUDIO_DISK_OUTPUT_FILE=$O.raw
"${GOPHER64:-gopher64}" "$O.z64" >"$O.log" 2>&1 & EP=$!
ffmpeg -y -loglevel error -f x11grab -framerate 60 -video_size 640x480 -i :$D -t "$2" -c:v libx264 -preset ultrafast -qp 0 "$O.mkv" </dev/null || true
kill $EP $XP; wait 2>/dev/null || true
