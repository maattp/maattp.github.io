#!/bin/bash
# tools/strict.sh OUTPREFIX ROM "t1 t2 ..." [display] ["mode track skip osd players", see shoot.sh]
# Screenshots from ares, which stops on what a real console stops on (a division by zero, for one); gopher64 lets it pass, and build 1
# crashed at power-on because of that. Run it before handing over any ROM. ARES is the binary; built with ARES_CORES=n64, needs SDL3.
O=$1; D=${4:-95}; cp "$2" "$O.z64"
[ -n "$5" ] && python3 - "$O.z64" "$5" <<'P'
import sys
d=bytearray(open(sys.argv[1],'rb').read()); i=d.index(b'TSTCFG:')+7; s=sys.argv[2].encode()+b'\0'; d[i:i+len(s)]=s; open(sys.argv[1],'wb').write(d)
P
export HOME=$(mktemp -d); Xvfb :$D -screen 0 1000x800x24 >/dev/null 2>&1 & XP=$!; sleep 1; export DISPLAY=:$D SDL_AUDIODRIVER=dummy
"${ARES:-ares}" --system "Nintendo 64" --no-file-prompt "$O.z64" >"$O.log" 2>&1 </dev/null & EP=$!
s=$(date +%s); for t in $3; do w=$((t-$(date +%s)+s)); [ $w -gt 0 ] && sleep $w; import -window root "${O}_$t.png"; done
kill -9 $EP $XP; wait 2>/dev/null; rm -rf "$HOME" "$O.z64"
