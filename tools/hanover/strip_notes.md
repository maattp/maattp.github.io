# The shopping strip, east side of 10th Street: survey

Sources: Street View from the road (June 2026) and in the lots (June 2024), looked at as reference only; footprints read from the aerial photo and roof heights from lidar with `estrip.py`.

**Frame E** = [950,-234, 2550,-585], the centre of 10th Street: `s` metres east, `v` metres south (negative = north side). Frame Q is E turned a quarter (its s = E's v, its v = minus E's s). Street View heading for the north side is 347.6 degrees. Positions are good to about 1 m.

Tools: `estrip.py out.jpg s0 s1 v0 v1 [px/m] [h]` straightened photo or heights, `estrip.py ? s0 s1 v0 v1` roof heights, `estrip.not_trees()` writes `src/strip_trees.js` (surveyed "trees" that are lamps, wires, roofs or cars). Pictures: `D=shots-strip bash street.sh name "E,s,v,yaw[,pitch,tod]"`.

## The road
Corrected in round two from the aerial (road10.py has the numbers): two lanes with parking up to s -231; four lanes, about 14 m kerb to kerb, no centre turn lane, from there to s 1040; two lanes with paved shoulders to s 1300; a left-turn lane for Walmart from s 1300 to 1496, and a right-turn lane west-bound from s 1655. Signals at s 3, 187, 594, 880 and 1515. The Independent's wall stands at v -99.6 under a canopy that reaches v -96.5; its sign reads "Independent" with "Your Independent Grocer" beneath. Walmart's entrance is s 1598.6..1612.7.

## North side, west to east (s, v, roof m)
| Place | s | v | roof | Front |
|---|---|---|---|---|
| dark office, red door | -154..-145 | -32..-13.5 | 2.7/4.6 | dark siding on stone |
| Aldersley Securities | -131..-115.5 | -31..-21.5 | 3.9 | shakes, blue ribbed fascia |
| Beer Store (11th St) | -87..-35.5 | -172..-149 | 6.6 | cream warehouse, black store front, trailers |
| MacEwen / Quickie (was Esso) | -47..-18.5 | -56.5..-13 | 5 / 6.9 | teal canopy with blue swoosh, stone and red-brown wood, hip roof; car wash s -67.5..-57.5 |
| Elephant Thoughts | 26.5..45.5 | -47.5..-22 | 5 | black fascia, stone piers |
| used cars, long shed | 84..166 | -90..-11 | 4.4 | timber sign |
| Hanover Chrysler | 182..205.5 | -69..-36.5 | 4.2 / 7 | white fascia, red edges, brown stone |
| NAPA / Ideal Supply | 228.5..254 | -74..-29 | 5 / 7.6 | white ribbed, blue gable; 30 m mast |
| KFC | 268..279 | -46..-24 | 4.6 | red block with portrait, grey panels |
| Liquidators Outlet | 297..342 | -60..-42 | 5.9 | brown brick, red porch |
| Pizza Hut, M&M, Pet Valu, Burrito Guyz, China8, HearingLife, Hanover Nails, Edward Jones | 386..456.7 | -56.5..-31 | 4.3 | red-brown brick, shake mansard |
| Typocraft | 465.7..481.5 | -55..-24.5 | 2.7/4 | |
| McArthur Tire | 543..573 | -72.5..-33.5 | 6 | grey ribbed, 4 bays, black office |
| McDonald's | 607.5..621.7 | -68..-28 | 5.5, tower 9.9 | drive-through on 22nd Ave side |
| Independent, PC wall | 682..754 | -147..-96.5 | 5.1, gable 7.9 | charcoal canopy, buff brick |
| Best Buy express, Scotiabank, Giant Tiger, Dollarama, Canna Cabana, Stacked | 754..856 | -206..-101 | 5.7 | |
| Home Hardware (faces E) | 777.5..827.5 | -321.5..-277.5 | 7 | grey metal, red band, red sign tower |
| Canadian Tire | 921..1023 | -145.5..-101 | 7.2, panel 8.8 | gas bar canopy s 895..917 v -62..-49 |
| easyhome, First Choice, Chuck's (face W) | 1475.5..1501 | -66..-27.5 | 5.8, tower 8 | |
| Mark's (faces E) | 1531..1558 | -69..-32 | 5.9, tower 7.3 | |
| Osmow's, Firehouse Subs (face W) | 1614..1626 | -62..-30 | 5.4 | |
| Walmart | 1537.5..1637.5 | -262..-183 | 6.2, entrance 9 | garden centre at the W end, Pickup at the E end |

## South side
| Place | s | v | roof |
|---|---|---|---|
| NAPA Autopro | -140..-116 | 20.5..40 | 4.6/7.2 |
| Carquest | -27.5..-4.5 | 29..43 | 5 |
| Canadiena Motel | 17..61.5 | 16..50 | 3/6.6 |
| Tim Hortons | 98..120 | 39..54 | 4.4 |
| Hanover Family Dental | 158.5..168.5 | 24..52 | 6 |
| Bill Brown's Income Tax | 199..216 | 27..56 | 3.4/5.6 |
| Central Beauty Supply plaza | 216.5..259 | 38..60.5 | 4.6 |
| Midwest Co-op | 275..301.5 | 62..105 | 5/7 |
| Jiffy Lube, Sunrise Carwash | 336..353.5 | 21..93.5 | 4.6/7 |
| DJ's Solid Wood Furniture | 615.7..634 | 28.5..75.5 | 4.6/6.8 |
| Harvey's / Swiss Chalet | 681.5..697.5 | 27..53 | 4.2/6.4 |
| Andy's Billiards strip | 704.7..733 | 64..81 | 4.4/7.1 |
| A&W | 737.5..747 | 22.5..42 | 4.6 |
| Pioneer, On the Run | 762..800 | 14..66 | 4.3/3.6 |
| Cuneo's Carpet One, Ontario Home Health | 816..849 | 23..69 | 5 |
| LCBO, Shoppers | 915..986.5 | 38..74 | 7, Shoppers 9 |
| One Plant, barBURRITO, Popeyes | 1025..1048 | 40..59 | 5.4 |

Water tower: s 630.8 v -537, tank radius 13 m, top about 38 m.

## Not read on a sign, so guessed
The plaza by 18th Avenue: Headlines and Central Beauty Supply were read, the other four names are fillers. In the Andy's strip the "wealth" office and the hair studio are partly fillers. Auto Repair at s -25 v -168. Menu boards, posters, letter boards, prices and window displays are invented. Backs of buildings are simple.

## Food Basics plaza (plaza.js)
Frame M: origin (-200, 735), turned -0.1676 rad; s east, v south. N is the same ground turned a quarter. Read off Street View (August 2024) and the aerial photo.
- Food Basics s -5..57, v -1..43 (floor level 277.36); Dollarama and Randy's s -29..26, v -46..-1; low row with Cravings s -26..-1, v 43..66; Smitty's s -13..44, v 68..102; motel s -4..116, v -75..-59; Tim Hortons s 112..136, v 33..43; sign at 145, -1.
- Not confirmed: where gbsd sits (it is only on the road sign; placed in the low row); the unit beside it is shown as for lease; the motel's name is only in OpenStreetMap, so it carries no name.
- 7th Avenue is 13 m with three lanes, 5th Street crosses it at one set of lights (road10.py AVE, cross5; roads.js controls). In reality the two arms are 17 m apart.
- `lawn` cuts holes in the OpenStreetMap parking areas (field.js GREEN); without that, asphalt is painted over it.
- Ordinary buildings replaced: 3, 104, 1193.

## Hanover Raceway and the casino (raceway.js, trotters.js)
- Frame RW: s along the home stretch, v = 0 at the outer rail, away from the stand is positive. Outlines OUT and INN are traced from the aerial photo; lidar heights already hold the banking.
- The ground is repainted in COVER.fix: GROUND lists outlines (0 grass, 1 asphalt, 2 stone dust). Paving with 'soil' 255 inside the box RWY of land.js is drawn as stone dust, harrowed along the edge.
- Ordinary buildings replaced: 152, 93, 415, 6066, 7063 (barns and sheds), 12520 (a false shed). Automatic stall paint is off there (`ours` in lanepaint.js).
- Lot rows and lamp posts follow the photo. The map's service lanes south and east of the stand predate the present casino and run through it: 1590, 1606, 1607, 1608. AI traffic does not use them.
- trotters.js: one instanced mesh, pose in a uniform array (this frame and the last). A mesh in the shops' group needs userData.d (metres seen) or it is hidden.
- Not confirmed from photos: tote board, seat colour, finish line, track side of the casino in detail.

## Drive-in theatre (`drivein.js`)
Where: OSM way 116024438, about (2030, 95), east of County Road 28. Frames: `DW` = world metres, `DI` = along the screen tower from its south-west end, v towards the cars.
From the 2020s aerial photo and lidar: outline of the gravel, entrance, screen tower 14.8 x 4.5 m and 14.6 m high, ticket booth, seven curved rows about 12.4 m apart round (1955, 40), snack bar 16.2 x 11.6 m and 2.65 m high, fences. From the road (Street View, June 2026, looked at only): white block front with eight shuttered windows, letter board, brown shingled back, stone ticket booth with leaning glass, tan metal fence, globe lamps.
Invented: walls, windows, doors and signs of the snack bar and projection booth, the back door, number and places of the evening's cars, film titles, all six film pictures.
- Ground: `paintGround(D, 'DW', GROUND)` in raceway.js; the land-cover raster had beans and a farmyard here, `COVER.crops` puts mown grass over it before the crops are packed.
- Cars: `STALLS` entries with `h: [20.3, 1.2]` exist only between those hours (traffic.js).
- Ordinary buildings replaced: 968 (barn, snack bar) and 2552 (shop, screen tower).
- Film: one quad with a 1536 x 768 atlas (half on phones), hidden by `userData.d` by day and beyond 2.6 km; `stepFilm(dt)` in main.js moves it on.
- `corral()` in strip.js switches off the stalls it stands on. `it()` knows only 'N' and 'S'; use `ew()` for 'W' and 'E'.

## Parking lots
- Rows of Grant's, Giant Tiger, Canadian Tire, Walmart, LCBO, Home Hardware and the two rows at (386..456, -30..-13) are after the aerial photo. `ROWS` in strip.js lists every painted row.
- `node lots.mjs [lot]`: aisle width before each row (6 m wanted), then the Ram and the highway tractor along fixed routes through entrances and aisles, with what they touch. Parked cars and traffic are not in that test. Run it after moving anything in a lot.
- How full: `share(tod, late)` in strip.js (half on phones), against a rank per stall that `rankStalls` gives by distance to the nearest store door (`DOORAT`). Stalls with `h` keep their own hours.
- Not as in the photo: an opening from the boulevard to the Giant Tiger side at v -25, where there is a kerb in reality; square island noses.

## Walk-in stores (Independent, Food Basics, Walmart)
Rooms in mart.js, plans in `independent`, `walmart` (bigstores.js) and `basics` (plaza.js). Departments, order and goods are invented; no real packaging is drawn. Ground that shows through a floor is cured with a `LEVEL` box a little larger than the building.

## Dealers and the Shell (`dealers.js`)
- Hallman Chevrolet (M s 82-134, v 66-100, south lot v 123-170), Hanover Honda (M s 73-117, v 204-230, service annex behind), Shell with the corner store at Lake Rosalind (frames SH/SV store, SC/SD canopy, which stands at another angle).
- Invented: prices, posters, exact rows of stock. The store's name is from Street View of June 2024 and may have changed since.
- Ordinary buildings replaced: 124 (Honda), 207 and 4761 (Hallman), 1491 (Shell store), 2508 (Shell canopy, a false house).
- A dealer's stock stands day and night (`h: [-1, 25]`) and uses two models on phones: each model adds draw calls of its own.

## Things that went wrong once
- Farm lanes and gravel yards (lanes.json.gz) were traced over the store lots too. Anything mostly inside `ZONES` is left out while loading (`OFF` in farmlanes.js). A new hand-made lot needs a ZONES box for this.
- The sign sheet (facade.js) is 4096 x 8192 and about 92 % full. "sign sheet full" means wrong art on a wall: lower `ppm` in SIGN or on the sign, and share one drawing function between equal signs.
- `uniform` must come from fast.js; from three/tsl a changed value never reaches the shaders (the store interiors were washed out at night).
- Roads without a kerb get a ditch. `pavedAt` keeps it out of entrances that only the photo shows. `node entries.mjs` lists the kinks along 10th Street.
