#!/bin/bash
# tools/cost.sh TRACK(0-7, 100-103) VIEWS DETAIL(0-1) [FRAMES picture.ppm FRAME] : counts what each part of the picture sends to the graphics chip, on the PC
cd "$(dirname "$0")/.."; mkdir -p build; B=${B:-build/cost}; [ -x $B -a -z "$(find src tools/cost.c tools/host -newer $B 2>/dev/null)" ] || gcc -std=gnu2x -O2 -w -Itools/host -Isrc -o $B tools/cost.c tools/host/play.c src/{model,fx,gen,data,track,kart,items,ai,race}.c -lm || exit 1
[ -n "$1" ] && exec $B "$@"
