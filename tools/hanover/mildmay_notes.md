# Mildmay: what stands in the village, and how sure it is

Seen in 2024 street pictures unless another year is given; heights and roofs from the 2022 lidar strip (`data/raw/south`), plans from the leaf-off aerial photo.
World metres, x east, z south. Frame `ME` (main street): origin -7247.5, 12137 at the lights, turned 35.75 degrees, s along Elora Street to the south-east, v to the south-west.

## Main street (`mildmay.js`)
Elora Street (Highway 9) from s -110 to 210, both rows wall to wall, with Absalom Street across it at s 0. Lights on black poles, blue village banners on the hydro poles, concrete tubs, benches, pear trees, pavers along the kerb.
Sure: number and height of storeys, brick and trim colours, cornices, shop front layout, awnings, which shops are lit, the mural wall, the memorial garden, the creamery and its yard behind.
Guessed: rear walls the street does not show, rooms behind the glass, small print on signs (left out or shortened).

## Churches (`mildmay-churches.js`)
| What | Where | Looks | Uncertain |
| --- | --- | --- | --- |
| Sacred Heart, Roman Catholic | -7086, 12440 | buff brick on rough stone, tower over 30 m with four corner turrets and slate cap, nine front steps, niche with a statue, transepts, apse, sacristy | pictures in the glass are invented; in 2024 the tower stood in scaffolding, left out |
| Sacred Heart School and rectory | beside it | low brown brick, red-brown roof, flat wings | rear windows |
| St. Paul's United | -7199, 12327 | white clapboard, square tower astride the ridge, eight-sided belfry, green doors | rear annex |
| St. Matthew's Lutheran | -7050, 11826 | yellow brick, brick tower stage, white eight-sided belfry with pointed cap | rear annex; letter board text is generic |

No church has a graveyard on its lot; the cemeteries lie outside the village (-7698, 13167 and -6274, 12903) and are not built.

## Public places (`mildmay-public.js`)
| What | Where | Looks | Uncertain |
| --- | --- | --- | --- |
| Stewart's Market with LCBO and pharmacy, as in July 2014 | -6580, 12515 | long hall, teal sheet roof, three cupolas, tan ribbed walls, open roofed garden centre at the south-east end, blue road sign on a ribbed pillar | rear doors; the inside |
| Recreation complex (arena, curling, halls) | -6857, 12615 | white sheet halls, charcoal gable on stone piers, brown brick low wings | rear doors, rink not enterable |
| Ball diamonds, pavilions, store shed, track, play places | south and east of the arena | | sizes of stands and dugouts |
| Mildmay-Carrick Central School | -6722, 12648 | dark brick under a deep brown sheet eave, flat roofs | rear windows |
| Medical clinic, tennis courts, lit diamond, playground | -7145, 12008 and behind | tan-grey brick, single tall windows in stone surrounds, two-line wall sign, brown hip roof | the lot side of the clinic, exact play equipment |
| Fire hall | -7134, 11937 | tan sheet walls, brown brick piers, three black doors | text on the light board |
| Funeral home | -7178, 12283 | buff brick, two storeys, red brick wing | sign is generic |
| Outdoor pool | -7415, 11929 | open basin with a blue slide, long open timber shelter on concrete piers with a solar roof, grey change house, block lift station in its fence | what the slope hides from the street: far side of the change house, inner fittings |
| Rotary Park | -7580, 11740 | heart-shaped pond with stone rim, eight-sided two-tier summerhouse, playground, willow, pavilion, grey container food stand with a lean-to, creek paths | the lean-to and its board fences; paths under trees; pond level 298.2 |
| Water tower | -7752, 12557 | ribbed concrete shaft, blue tank, 42 m | top of the tank |
| Welcome sign of 2009 | -7539, 11935 | red timber under a small roof, cream board, club badges | badges drawn freely |
| Older wooden sign | -6245, 12862 and -6777, 11473 | grey board with a coach lamp | which entrances it stood at |
| Skatepark | -6943, 12037 | timber-edged pad, steel ramps, rail | place read from the aerial photo, equipment guessed |

The village sidewalks are buff pavers in reality; the game lays plain concrete.

The post office, bank and hardware store are part of main street. The rail trail comes with the road data. A Knights of Columbus hall is in the map data at -6700, 11640, but only houses stand there: not built. No separate village library building was found.
The former junior school's lot (x -7010..-6900, z 12490..12600) is not part of these files.

## Where else the village lives
- `tools/hanover/build_surfaces.py` holds the main street's measured kerbs (14.7 m wide, 2.4 m parking lanes, centreline from the photo); run it with `pin`, it may run again and again.
- `water.js`: `POND` and `BROOK` are the Rotary Park pond and the creek beside it, which the water data lacks.
- `roads.js`: one yellow centre line on the main street; `signals.js`: black poles at the lights.
- `lots.mjs mildmay` drives twelve routes; `blankfronts.mjs` covers the village box.

## To look at again when the map data changes
Kerbs, yellow line, parking marks and the lights of the main street; the ground at the floors: Sacred Heart 321.62, its school 319.85, St. Paul's 317.35, St. Matthew's 320.72, plaza 322.42, arena 321.24, central school 324.35, clinic 313.8, fire hall 318.22, funeral home 316, pool 304, park pavilion 319.6; the two water levels; lanes and yards of the import that the `OFF` and `ZONES` boxes drop.
The highway beside Rotary Park lies up to 3 m east of the photo and narrower than its paved shoulders.
