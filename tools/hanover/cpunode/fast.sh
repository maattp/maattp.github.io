#!/bin/sh
# A copy of the game (links, no space) without warm.js's building of every shader, which takes a quarter of an hour on a processor:  cpunode/fast.sh path/to/apps/hanover newdir     then APP=newdir
A=$(cd "$1" && pwd) && cp -rs "$A" "$2" && rm "$2/src/warm.js" && sed 's/export async function warmUp(h, say) {/&\n  h.steps[0][1](); return;/' "$A/src/warm.js" > "$2/src/warm.js" && grep -c 'h.steps\[0\]\[1\](); return' "$2/src/warm.js"
