#!/bin/bash
# Works out what a star costs from how CPU chefs do, and writes src/stars.h. Run after changing rules or kitchens (about 40 s).
set -e; cd "$(dirname "$0")/.."; SAN=-O2 tools/sim.sh -1 0 12 | python3 -I -c '
import sys, re
out = ["// written by tools/stars.sh: points for one, two and three stars, by kitchen and by number of chefs (one player working two chefs, 2, 3, 4)", "#pragma once", "static const short STARS[][4][3] = {"]
for l in sys.stdin:
    v = {int(a): float(b) for a, b in re.findall(r"\| (\d): +(\d+)", l)}; v.setdefault(3, (v[2]+v[4])/2); v[3] = max(v[3], v[2]); v[4] = max(v[4], v[3]); v[1] = v[2]*.68
    f = lambda q: "{ %s }" % ", ".join(str(int(q*k/10+.5)*10) for k in (.18, .40, .66)); out.append("    { " + ", ".join(f(v[c]) for c in (1, 2, 3, 4)) + " },   // " + l.split("|")[0].strip())
print("\n".join(out + ["};"]))' > build/stars.h; mv build/stars.h src/stars.h; cat src/stars.h
