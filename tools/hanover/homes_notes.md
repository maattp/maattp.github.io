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

Not visible from the road, so matched to the visible sides: every rear wall (deck positions and covered porches follow the aerial photo and lidar), and the
right-hand garage door of 2726. The street has no sidewalk; the lots at the south end are still gravel and weeds.
