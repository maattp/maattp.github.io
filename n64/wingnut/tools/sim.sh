#!/bin/bash
# tools/sim.sh check [track] | race [track] [runs] | battle 0 RUNS | map OUT.png : the game's own simulation on the PC, in seconds
cd "$(dirname "$0")/.."; mkdir -p build; gcc -O2 -w -o build/sim tools/sim.c src/{data,track,kart,items,ai,race}.c -lm || exit 1
if [ "$1" = map ]; then build/sim map | python3 tools/map.py "$2"; else build/sim "$@"; fi
