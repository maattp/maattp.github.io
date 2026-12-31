#!/bin/sh
# tools/sim.sh laps | feel | race TRACK CAR SKILL   (build the ROM once first: it needs build/gen)
cd "$(dirname "$0")/.." && cc -O2 -ffast-math -w -Itools/host -Ibuild/gen -Isrc tools/sim.c src/phys.c src/road.c src/ai.c src/specs.c -lm -o build/sim && exec build/sim "$@"
