#!/bin/bash
# tools/sim.sh check          tracks that dip underground or run into themselves
# tools/sim.sh laps           the autopilot drives every track with its racing line (src/lines.c)
# tools/sim.sh opt [tries]    finds new racing lines, which set the author times and medals: run after any change to physics or tracks
# tools/sim.sh trace N | map
cd "$(dirname "$0")/.."; B=$(mktemp -d); trap 'rm -rf $B' EXIT
CC="gcc -O3 -ffast-math -Wall -Wno-misleading-indentation"
if [ "$1" = opt ]; then
    $CC -DNOLINES tools/sim.c src/track.c src/phys.c -o $B/sim -lm || exit 1; N=$(grep -oP 'NTRK \K\d+' src/core.h)
    seq 0 $((N-1)) | xargs -P 4 -I{} sh -c "$B/sim opt {} ${2:-6000} > $B/{}.txt || echo track {} not finished" || true
    { echo '// Made by tools/sim.sh opt. Racing lines (offset from the middle in %, speed in % of the safe speed) and author times.'; echo '#include "core.h"'
      echo 'const Line LINES[NTRK] = {'; for i in $(seq 0 $((N-1))); do tail -n +2 $B/$i.txt; done; echo '};'
      echo "const uint16_t AUTHOR_CS[NTRK] = { $(for i in $(seq 0 $((N-1))); do head -1 $B/$i.txt; done | paste -sd,) };"; } > src/lines.c
    set -- laps
fi
[ -f src/lines.c ] || F=-DNOLINES
$CC -Wno-overflow $F tools/sim.c src/track.c src/phys.c -o $B/sim -lm && $B/sim "$@"
