# 26th Avenue, a hand-made street: survey notes

Source: Street View (captured June 2024), the town's aerial photo and lidar. Ids are positions in `data/buildings.json`, not addresses.
Nothing from Street View is stored here: only sizes, shapes and colours read off by eye and by measurement.

How a front was measured: each picture was projected on to the plane of the garage front (camera position and heading are known, the plane comes from
the lidar footprint), which gives an elevation with a metre grid. Garage doors came out at 2.67-2.74 x 2.44 m, the standard 9 x 8 ft door, so the scale holds to about 3 %.
The panorama positions are about 0.8 m off along the street against lidar and aerial photo; `d` in `homes.js` corrects that.

| id | type | walls | roof, trim | garage | seen |
|---|---|---|---|---|---|
| 2727 | corner, raised, front to the cross street | grey-brown ashlar below, taupe siding above | dark grey, white | two white panel doors | front, west side |
| 2718 | raised, wing with three tall windows | white painted ashlar | near black, black | two cedar doors with X braces | front, left side |
| 2724 | bungalow, porch under the main eave | strongly mixed ashlar | brown-grey, slate | two slate raised-panel | front, part of both sides |
| 2725 | bungalow, open porch gable | brown-taupe ashlar, dark shakes | brown-taupe, dark taupe | two dark taupe raised-panel | front, part of both sides |
| 2723 | bungalow, porch on stone columns | grey ashlar | charcoal, black | two black flush, four side lights | front, part of both sides |
| 2717 | bungalow, open porch gable | taupe ashlar, slate-blue shakes | charcoal-grey, slate | two slate carriage-panel | front, part of both sides |
| 2726 | raised, three gables | grey-brown ashlar | charcoal, white | two white carriage, black straps | front, one door hidden by a van |
| 2702 | raised | warm tan ashlar, grey siding | brown-grey, brown, timber trusses | one double, dark taupe | front, right side |
| 2722 | bungalow, hips only | grey ashlar | black-charcoal, black | two black flush | front, left side |
| 2737 | raised | tan ashlar, taupe shakes, stone arches | brown, charcoal; blue door | one double, black | front, left side |
| 2731, 2721, 2700, 2713, 2695, 2736, 2732, 2716 | the eight houses of the middle; each is described at the head of its entry in `homes.js` | | | | fronts, some sides |
| 2680 | log house, side gable, two timber trusses | honey squared logs, brown boards in the gables | brown | one double, brown | front, right side |
| 2686 | bungalow, open porch gable | grey-brown ledgestone, charcoal shakes | charcoal | two dark grey raised-panel | front, left side |
| 2673 | craftsman, four shake gables | cream shakes, dark board and batten, tan stone | charcoal, white | a wide and a single, white | front, left side |
| 2682 | bungalow, two wings and a white porch | light grey stone, dark shakes | charcoal, white | two black | front, both sides |
| 2684 | bungalow, stone arches over the doors | blue-grey stone, dark shakes; blue door | brown-grey, dark grey | two arched, grey | front, right side |
| 2662 | corner, white gable | white painted stone, black board and batten | black | a wide and a single, black | front, part of both sides |
| 2683 | bungalow, open porch gable; red door | grey-brown stone | charcoal | two grey | front, part of both sides |
| 2678 | bungalow, tall dark entry | pale ashlar, charcoal plaster | charcoal, black | two black flush, side lights | front, left side |
| 2681 | bungalow, red-brown timbers | tan stone, dark siding | brown | two, each with a glass strip above | front, left side |
| 2672 | corner, taupe gable over the garage | cream stone, taupe plaster | brown-grey, cream | a single and a wide, red-brown | front, right side |
| 2688 | black farmhouse, five gables | black shakes and boards, fieldstone | charcoal | two cedar carriage doors | front |
| 2693 | bungalow, timber porch | light ashlar | charcoal, black | two grey, one hidden by a van | front |
| 2734 | bungalow, porch with a black rail | grey stone, dark shakes | charcoal, navy | two navy | front, right side |
| 2708, 2707 | rows of four townhouses, two storeys | dark brick and cream siding; tan brick and grey boards | charcoal | four grey each | front, one end |
| 2692 | corner of the cross street | tan stone, dark shakes | brown | two dark taupe | front, left side |
| 2690 | bungalow, arched porch beam | brown stone, dark shakes | brown, taupe | two taupe | front |
| 2687 | white farmhouse, wrap-around porch | white board and batten, wood porch | grey, white | two black and a side door | front |

Not visible from the road, so matched to the visible sides: every rear wall (deck positions and covered porches follow the aerial photo and lidar), the
right-hand garage door of 2726, the second door of 2713, the first of 2693 and the right-hand door of 2707.

**2701, 2694 and 2734** were measured again from photographs of December 2026 (not stored): camera fitted to the 8 ft garage doors, outline from the aerial photo.
2701: open porch gable on stone piers, slate-blue shakes, two slate ten-foot doors, grey-brown ashlar. 2694: strongly mixed ashlar (grey, gold, blue), grey shakes, two slate doors
with three windows, cedar side door, full stone porch columns, roof vents. 2734: black, not navy; the machines stand on its left side. Christmas things were left out.

**Houses no picture shows.** Two lots were still bare in June 2024: 2689 and 2676. Their outline, roof shape, roof colour and drive (2689) come from
the newer aerial photo; 2676 was only framed on it. Walls, doors, windows and porches are made up after the houses beside them. Replace them when newer pictures exist.
The street has no sidewalk; the lots at the south end and at both ends of the north-west arm are still sand, gravel and weeds.
