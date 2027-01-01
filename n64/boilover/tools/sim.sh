#!/bin/bash
# Kitchens played by CPU chefs on the PC, four at a time.   tools/sim.sh [level, -1 = all] [chefs, 0 = 2 to 4] [rounds] [1 events, 2 every second] [skill 0..1]
set -e; cd "$(dirname "$0")/.."; mkdir -p build; gcc ${SAN--O1 -g -fsanitize=undefined,address} -Wall -Wno-unused-variable -Wno-misleading-indentation -Ibuild/gen -o build/sim tools/sim.c src/sim.c src/bot.c -lm
L=${1:--1}; shift || true; [ "$L" != -1 ] && exec build/sim "$L" "$@"
T=$(mktemp -d); for l in $(seq 0 14); do echo "$l"; done | xargs -P4 -I{} bash -c 'l=$1; t=$2; shift 2; build/sim "$l" "$@" > "$t/$(printf %02d "$l")"' _ {} "$T" "${@:-0}"
cat "$T"/*; rm -rf "$T"
