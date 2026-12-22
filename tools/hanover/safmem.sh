#!/bin/bash
# Memory of the game in real Safari while it loads: ./safmem.sh [query]    Prints MB for the page and Safari's graphics process, then stops the page it opened.
cd "$(dirname "$0")"
mb() { footprint -p "$1" 2>/dev/null | grep -o 'Footprint: [0-9.]* [KMG]B' | head -1 | awk '{v=$2; if($3=="GB")v*=1024; if($3=="KB")v/=1024; printf "%d", v}'; }
for p in $(pgrep -f com.apple.WebKit.WebContent); do [ "$(mb $p)" -gt 60 ] && echo $p; done | sort > data/shots/before.txt      # pages already in use; Safari keeps small spare processes ready
MAX=${MAX:-55000} node safari.mjs "$1" < /dev/null > data/shots/saf.txt 2>&1 & J=$!; S=$(date +%s); peak=0
while kill -0 $J 2>/dev/null; do sleep 2; o=""; for p in $(pgrep -f com.apple.WebKit.WebContent | sort | comm -13 data/shots/before.txt -); do m=$(mb $p); [ "${m:-0}" -gt 60 ] && { o="$o page $p $m"; [ $m -gt $peak ] && peak=$m; MINE="$MINE $p"; }; done
for p in $(pgrep -f com.apple.WebKit.GPU); do m=$(mb $p); [ "${m:-0}" -gt 40 ] && o="$o graphics $m"; done; echo "$(( $(date +%s)-S ))s$o | $(grep 'step:\|frames' data/shots/saf.txt | tail -1 | cut -c1-50)"; done
echo "page peak $peak MB"; grep -v '^req\|step:\|frames' data/shots/saf.txt | cut -c1-500
P=$(echo $MINE | tr ' ' '\n' | sort -u | tail -1); [ -n "$P" ] && vmmap --summary $P 2>/dev/null | grep -E 'JS VM Res|WebKit Malloc  |owned unmapped|Physical'
for p in $(echo $MINE | tr ' ' '\n' | sort -u); do kill -9 $p; done      # a suspended page ignores a plain kill
