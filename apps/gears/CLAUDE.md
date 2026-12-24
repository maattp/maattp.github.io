# Gears

3D toy-plastic gear sandbox: drag parts from the tray, they snap together, motors
or a hand crank turn them. Three.js r160 (vendored), one `index.html`.

**Bump `VERSION` in `index.html` and `CACHE` in `sw.js` (`gears-vN`) together, once per change.**

## How it works
- **Connections are never stored.** `contact(a, b)` decides from geometry whether two
  parts mesh; `rebuild()` re-derives everything after each edit. Anything that places a
  part must land it exactly (tolerance `EPS`), so go through `placements()`.
- Axles are implicit: a `shaft` exists while a part sits on it. Axles point along world
  x, y or z only. Each has 3 rotating bodies: the axle and two sleeves (`sl`), which is
  how three clock hands share one centre.
- One mesh equation covers every kind: surface speed `cA*rateA = cB*rateB`, tooth offset
  `c*(q+phi-al)+e`. `align()` only changes a part's `phi`, never `q`, so clock hands don't jump.
- `solve()` finds jams: a loop that disagrees, two motors that disagree, a gear driving a worm.
- Snaps are judged by distance **on screen** (`seek()`), so depth never matters. Snaps that
  would jam are not offered (`agree()`).
- `resize()` pushes the neighbours along to keep meshes; the motor's axle stays put.
- Corner gears are cut for their partner: `a.mate === b.N` and vice versa.
- Reflections are 8-bit canvases on Phong, no PMREM: float targets have failed on the iPhone.
- The frame loop draws only when something moved (phone heat).

## Verify
`python3 -m http.server 8137 &` then `node tools/gears/verify.mjs` (about 20 s, sections run
in parallel), then look at `tools/data/gearshots/`. `node tools/gears/verify.mjs icon` redraws the icons.
