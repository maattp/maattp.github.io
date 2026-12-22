# A hand-made farm block

x 4200..6480, z 690..2365: between the 10th Sideroad, the concession, the county road and the gravel townline, plus what faces it across those roads.

## Where it comes from
Outlines, lanes, roofs and colours: the open aerial photo (spring, before the leaves). Heights and trees: lidar. Crops: the national crop inventory for one summer, drawn as in August. Walls, doors and fences: looked at from the public road. Nothing is copied from those pictures.

## Files
`block/fields.py` fields by hand (crop, class, row direction) · `block/yards.py` lawns, planted spruces, sand, places without trees · `block/water.py` ponds · `block/species.py` crowns and kinds of trees · `block/build.py` writes `apps/hanover/data/block.bin` (after build_surfaces.py and the lanes) · `src/block.js` lays it over the map's grids · `src/farmkit.js` parts · `src/farmblock.js` buildings, fences, bridge, lanes round the sand pond.

## Seen from the road
Farm on the county road (barn with the orange doors, maroon sheds, brick house) · white house with timber gables at the corner · side-split, dormered bungalow, two stone houses, yellow-brick house on the concession · grey barns with two silos · green-roofed barn, partly · steel truss bridge · gate and clearing on the townline · green-sided house with a school bus, and the iron gate with stone pillars, on the side road · drive between cedars with the wagon wheels.

## Lanes
`MEND` in farmblock.js corrects or drops lanes of the map-wide tracing by their first point, `LANES` and `YARDS` add what it did not find; `block/lib.py` reads the same lists, so trees keep off them. Run `block/build.py` after changing any.

## Assumed (hidden from the road; roof, size and colour from above, the rest guessed)
All buildings along the cabin lane and at the ponds. The houses in the cedars by the river. The old farmhouse at the end of the long lane and its small sheds. The dark barn and its house. Backs and far sides of everything. Every window that faces away from a road.
Round bales: placed along the windrows of four cut fields, not from a picture. Parked vehicles: kinds from the game's own list. Yard lights: where a pole stands.
No hydro line on the two gravel roads: none was seen.

## Left out on purpose
Names, numbers and lettering on gates and mailboxes. Animals: one was seen, too far off to tell what it was.
