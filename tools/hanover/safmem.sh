#!/bin/bash
# Memory of the game in real Safari while it loads: ./safmem.sh [query]    Prints MB for the page every second, the peak the kernel recorded, and what the settled page holds; then stops the page it opened.
# Which process is ours: a Safari page process that was small (or absent) before, and has since both grown and used seconds of processor time. macOS gives it no better name. Only that one is stopped. KEEP=1 leaves it.
cd "$(dirname "$0")"; D=shots-memory; mkdir -p $D
mb() { footprint -p "$1" 2>/dev/null | grep -o 'Footprint: [0-9.]* [KMG]B' | head -1 | awk '{v=$2; if($3=="GB")v*=1024; if($3=="KB")v/=1024; printf "%d", v}'; }
# Safari's labels mislead: "WebKit Malloc" is script objects and plain arrays, "WebAssembly Memory" is typed arrays (measured with test pages)
split() { footprint -p "$1" > $D/now.txt 2>/dev/null; grep -q TOTAL $D/now.txt && cp $D/now.txt $D/fp.txt; awk 'function v(a,b){return b=="GB"?a*1024:b=="KB"?a/1024:a} /Footprint: /{for(i=1;i<NF;i++)if($i=="Footprint:")t=v($(i+1),$(i+2))} /WebKit Malloc$/{o=v($1,$2)} /WebAssembly Memory$/{a=v($1,$2)} /\(graphics\)$/{g+=v($1,$2)} END{printf "%d %d %d %d",t,o,a,g}' $D/now.txt; }
cpu() { ps -o time= -p "$1" 2>/dev/null | awk -F'[:.]' '{print $1*60+$2}'; }
pages() { lsappinfo list | awk '/^ *[0-9]+\) /{hit=/"Safari Web Content"/} hit&&/pid = /{print $3}'; }
# WK=1: the same system WebKit in a bare window (wk.swift) instead of Safari: the page process is known for certain, and RAM=2048 makes the script engine
# believe it has that much memory (MB). An iPhone tells it the page's own limit, about 2 GB, so it collects garbage far sooner there than on this Mac.
[ -n "$WK" ] && { export WK; [ wk.swift -nt $D/wk ] && swiftc -O wk.swift -o $D/wk; [ -n "$RAM" ] && export __XPC_JSC_forceRAMSize=$((RAM*1048576)); }
for p in $(pages); do echo "$p $(mb $p) $(cpu $p)"; done > $D/before.txt
was() { awk -v p=$1 -v k=$2 '$1==p{f=1;print $k} END{if(!f)print 0}' $D/before.txt; }
MAX=${MAX:-60000} node safari.mjs "$1" < /dev/null > $D/saf.txt 2>&1 & J=$!; S=$(date +%s); peak=0; MINE=
while kill -0 $J 2>/dev/null; do sleep ${STEP:-1}
  if [ -n "$WK" ]; then MINE=$(grep -o 'pid [0-9]*' $D/saf.txt | head -1 | cut -c5-); elif [ -z "$MINE" ]; then for p in $(pages); do [ $(was $p 2) -lt 60 ] && [ $(( $(cpu $p) - $(was $p 3) )) -ge 2 ] && [ $(mb $p) -gt 150 ] && MINE=$p; done; fi
  if [ -n "$MINE" ]; then set -- $(split $MINE); m=$1; [ "${m:-0}" -gt $peak ] && peak=$m; echo "$(( $(date +%s)-S ))s total $1 objects $2 arrays $3 graphics $4 | $(grep 'step:\|frames' $D/saf.txt | tail -1 | cut -c1-70)"; fi
done
grep -v '^wk\|^req\|step:\|frames' $D/saf.txt | cut -c1-700; [ -z "$MINE" ] && { echo "no page process found"; exit 1; }
echo "process $(ps -o pid=,lstart=,time= -p $MINE); before this run: $(was $MINE 2) MB, $(was $MINE 3) s"; split $MINE > /dev/null; vmmap --summary $MINE > $D/vm.txt 2>/dev/null
echo "peak seen $peak MB, kernel peak $(awk '/phys_footprint_peak/{print $2,$3}' $D/fp.txt), settled $(awk '/phys_footprint:/{print $2,$3}' $D/fp.txt)"; sed -n '5,13p' $D/fp.txt
[ -n "$KEEP" ] || { [ $peak -gt 150 ] && kill -9 $MINE 2>/dev/null; }      # a suspended page ignores a plain kill
