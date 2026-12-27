# Hanover

A realistic 1:1 open world of Hanover, Ontario and 11 km around it. Chrome or Safari with WebGPU (Mac, and iPhone in landscape); tuned for an M4 Max, developed on an M2 Pro.
Summer. Drive any vehicle, fly from the real airport, walk. Everything is written from scratch: no code from Auto.

## Frame of reference
Metres, x east, z south, y elevation. Origin UTM 17N (497713, 4888721) = 44.1517, -81.0286. x -`WEST` (16384)..`EAST` (19456), z -`HALF` (11264)..`SOUTH` (14336). The offset of every grid is `WEST` for x and `HALF` for z: never use one for the other. `SIZE` and `SIZEZ` are its width and height. Heightfield 8960 columns x 6400 rows (`HN`, `NZ`) at 4 m.
Vehicles: nose at -z, x right, origin on the ground midway between axles.

## Modules (`src/`)
core (shared uniforms `U`, state `S`, loaders) · ground (CPU height/class) · terrain (CDLOD mesh) · sky, clouds · water · roads (graph `R`, `roadAt`, `surface`) · airport ·
city (buildings, material kinds `K`) · town (the baked town, see Memory) · houses (period styles) · trees (GPU-culled models and impostors) · grass (scatter engine: blades, flowers, forest floor; `flatten(x, z, r)` presses plants down) · crops (rows, bales, `cropGround` tint used by terrain) · props (poles, wires, signs, lamps, lamp-light map) · cars (instanced renderer) · physics · traffic · play (player, camera, HUD, pause menu) · pad, touch (controller and on-screen controls; keyboard, pad and touch all fill `I` in play.js, one-off actions go through `act`) · audio · post (AO, haze, night light, temporal upscale, bloom, grade) · main (boot and loop)

Landmarks: places (hospital, clinic, and the kit for public buildings: `site`, `block`, `strip`, steep roofs, playgrounds, ball fields) · rink (P&H Centre) · schools · churches (also the Legion) · civic (fire hall, ball park, Town Park). In item code `it(s, v, 'N')` stands on the north side and looks SOUTH; use `facing` for a thing that looks a given way.

Ground: roads (geometry from surveyed outlines, markings, gates, culverts) · roadmat (its shader, by `kind`) · land (terrain materials; `groundColour(w)` for plants to match) · field (fine ground near the camera, streamed) · farmlanes (farm lanes and yards traced from the aerial photo: `laneAt`, `lanesBy`, `addLane`, `addYard`; the ground itself carries them, there is no strip on top) · farms (what stands along them: mailboxes, gates, fences, wires, yard lights, silos, wagons, tanks; `farmParking`) · gtex (scan and noise helpers) · chunks (one mesh drawn as ranges)

## Laws
- Roads and water are a few big meshes. `chunked` picks the visible ranges each frame and draws them directly (indirect draws cost 2 ms of Chrome validation); do not go back to a mesh per chunk, the CPU pays per object.
- 10th Street downtown (`e.pk`) has no automatic centre line: its paint is listed in roads.js, read off the aerial photo.
- Rendering is reversed-Z, three MRT targets: colour, normal, velocity. A moving material must write `velocity`; alpha 0 means static and is reprojected from depth.
- Internal resolution is .67 of output, resolved by the temporal pass. Thin things must fade below one pixel, not alias.
- `patch` is reserved in WGSL. 16-bit red textures are not available: heights travel as RG8.
- Light is physical-ish: sun 22, exposure from sun height in main.js. Judge colours in the render, not in the code.
- Houses are styled by era (vic, war, mid, eig, late, nw) from lidar roof pitch, eave, size and neighbours; the look comes from Street View comparison. Do not copy its imagery.
- Traffic is kinematic on lanes until something hits it; then it is a rigid body.
- Night light multiplies the ambient already on a surface (post.js); there are no point lights.

- Nothing static is re-examined per frame (`fast.js`: `settle` marks meshes static, drops their CPU copies, shares one uniform group). Code that edits a static mesh's buffers must set `mesh.userData.dirty = 4`, or the edit is not uploaded: houses lost their doors and windows that way.
- `pieces` (chunks.js) lets one mesh draw other index ranges in every pass: what the view sees, what each shadow layer sees, with a distance limit for each (`userData.lim` / `limS`). Three draws the shadow layers in the middle of the first lit object, between its `onBeforeRender` and its draw, so the picture and the shadows keep separate range lists; with one list, walls vanish now and then. A low sun must lengthen the shadow limits (`longer`). Buildings are baked in map order (`together`, `Buf.cell`), or their pieces would not be compact.
- Far shadow layers are drawn 18% oversize and only every 3rd/6th frame; a turning view must not force them all to redraw at once (`Cascades`).
- `contact.js` draws the dark patch under each vehicle; without it cars look as if they hover. The chase camera has its own vertical spring, so the body is seen to dive and squat.
- From the driver's seat a vehicle's own pillars, roof and glass are cut away and `cockpit.js` draws them. Its mirrors: see v47.
- `PHONE` (core.js, `?phone=1` to force) picks smaller textures, shadows and plant ranges. `meter.js` shows the frame rate and lowers the resolution when frames are slow.
- Vendored three.js carries edits marked `HANOVER PATCH` (one in three.nodes.js, two in three.webgpu.js); reapply them on any upgrade.

- People: `people.js` draws them (one draw for everybody: an instance is a cluster of 64 triangles of one person; a compute step works out the joints once per frame, this pose and the last one), `folk.js` decides who is where and what they do. Shapes, clothes and walk cycles are code in `tools/hanover/people/` (`build_people.py` writes `data/people.*`). A step's phase follows the distance walked, never the clock, or feet slide. Positions are int16 at `SCALE` per metre in both places. Benches, planters and signs downtown are listed a second time in folk.js (`THINGS`, `BENCH`): move them there too. Eyes, lids and lashes are drawn by the shader in metres on the face (`head.py` `EYE` has the sizes, its `eyes()` is the same for previews), so blink, gaze, smile and speech are four numbers per person (`p.eye`). Hair is cut into strands with `Discard`; the vertex carries the distance to the nearest end of the hair. Street lamps in post.js multiply the colour a surface already has, moon shadows included: people get a little moonlight of their own (`emissiveNode`), or a face shaded by its own hair stays black under a lamp. The material is at the limit of 16 fragment inputs: pack a new varying into an old one.

## Memory (a phone closes the page near 2 GB, garbage included)
- The town is baked: `node bake.mjs` runs city.js, houses.js and yards.js once and writes `data/town.bin`; town.js reads it. **Bake again after any change to houses, yards, building looks, hand-made plots, paving or survey data**, and before shipping run `node bake.mjs --check`. The game itself only notices changed plots or paving (it logs an error); a changed house style shows only in `--check`. `?raw=1` builds the town the old way, for comparison.
- `C.list` holds only hand-made buildings. For the town use `buildingsNear`, `boxes`, `houses` (city.js). House records exist only near the camera.
- Meshes that come and go use `Feed` / `retire` (fast.js): pooled GPU buffers, written a slice per frame. Creating large filled buffers while driving stalls Chrome for up to half a second.
- Finished static geometry goes through `send`; it uploads at once and drops the script's copy. Large grids live in `Blocks`.
- The same bake writes `data/land/`: roads, walks, paint, poles, signs, water and field maps in 1024 m regions, plus `far.bin` for what is seen from afar. pieces.js places them in fixed arenas around the camera; grids.js keeps the ground maps in windows that wrap round. So **bake too after a change to roads, paving, lanes, poles, signs or fields**. Commit `town.bin` and `data/land` once per hand-over: every copy stays in the repository for good.
- What is baked must depend on its place, not on its position in a list: seed with `seedAt(x, z)` (core.js), or one new road changes every region file.
- A texture no script reads back goes through `free(t, true)` (core.js): its array is dropped after the upload.
- `node gpumem.mjs` lists what the graphics chip holds, by source line, and each part against its limit (exit code 1 when over).
- Headless Chrome has no screen to wait for: pictures queue up for most of a second, and uploads with them. Test streaming with `?ahead=2` (arrive.mjs and stream.mjs do), and never let a script queue more than 4 frames; more has restarted the Mac's graphics.
- `node stream.mjs 200 phone` flies across town and reports late squares and slow frames. `safmem.sh` measures real Safari (`WK=1 RAM=2048` a bare WebKit with the phone's memory setting).

## Checking (from `tools/hanover/`)
**No graphics chip (cloud session)? `tools/hanover/CPU_NODE.md`**: how to run the game, take pictures and measure on the processor alone.

`node corner.mjs` steady cornering · `node hill.mjs` undriven cars on a slope · `node pan.mjs` frame time while turning the view · `node flash.mjs dir x,z,yaw,speed` then `flash.py dir` finds things that blink · `node quick.mjs` frame time (`JSFLAGS=--jitless` for a Chrome without its compiler)

`node shot.mjs out "x,z,up,yaw,pitch,tod"` headless pictures · `node hview.mjs out era n` houses from the street · `node play.mjs out foot drive fly climb night` the game itself · `node park.mjs out model...` vehicles · `node drive.mjs` physics, flight and traffic numbers · `node quad.mjs` quads: places, fields, ditches · `node revlamp.mjs` reverse and brake lamps while driving · `node cabview.mjs out car...` the driver's seat with traffic in the mirrors, and the turn signals · `node prof.mjs` frame cost.
`node touch.mjs out [title touch pad shell keys]` plays by real touch events, a pretend controller and the keyboard, and asserts (`LOOK=1` adds night and dusk)
`node people/check.mjs` four minutes of street life, counting people in walls, cars and each other, on red and in front of a moving car · `node people/cost.mjs` the same view with and without people · `people/find.js` puts the camera in front of a kind of person · `people/round.sh NAME`, `faces.sh`, `bodies.sh NAME [cast 0-2] [hour]` the same people close up each time · `node people/longdrive.mjs` three minutes of driving, counting them
Look at the pictures. Run one Chrome per task; timings are only valid with nothing else on the GPU.

## Data (`tools/hanover/`)
Order: fetch_*.py, build_buildings.py, build_ground.py (also airport), build_trees.py, pack_city.py, build_surfaces.py (after pack_city), build_land.py, build_flow.py, build_groundtex.py, build_noise.py; plants: fetch_plants.py, build_foliage.py, build_herbs.py, grow_trees.py, build_fields.py; vehicles with build_cars.py, then floor_pans.py, then lamps.py (working lamps from a table of outlines read off ortho.py; `lampcheck.py` fails when a side or level of detail lacks one), then cabins.py (windscreen, eye point and door mirrors for the driver's seat), quads with build_atv.py (parts 105 bars, 110..118 rider, 130..134 suspension). 
Farm lanes and country roads (`lanes/`, after build_surfaces.py): lanes/align_roads.py moves rural centrelines onto the photo, then build_surfaces.py, clear_roads.py, clear_phantoms.py (`lanes/gone.json`: map buildings that are not in the photo), add_buildings.py (`lanes/added.json`), lanes/build_lanes.py (finds everything, 40 min; `w` = only tidy and write), build_land.py, build_fields.py, lanes/reshape.py (heights under moved roads and steep lanes, trees). Corrections by hand go into `lanes/edits.json` (`add`, `del`, `cut`), never into lanes.json.gz. `node lanedrive.mjs 40` drives lanes in and out and scans all of them for walls, trunks and steps.
Raw data is gitignored in `data/`.

## Phone speed, quality levels, how to measure (v17-v25)
- `quality.js`: levels Auto/Low/Medium/High/Ultra, separate for phones (`FONE`). `det` / `side`: how far close detail and kerbs are drawn; `turns`: frames between redraws of the four shadow layers (their phases in `fast.js`; a turn that never comes round freezes a layer). Auto steps down the ladder in `meter.js`.
- Phones only: half the ground grid beyond 40 m (`FINE` in `terrain.js`, `?grid=32` for the old one), five neighbours instead of nine when enlarging (`CROSS` in `post.js`, `?taps=9`), a quarter of the clouds marched each frame (`cloudFew`, `post.fullClouds`), 80 px far-tree pictures (`?fp=`). `?pack=1|2`: 4-byte pictures, no gain measured on a Mac, off.
- Trees ask for a model only when one is near (`ask()` in `trees.js`); `occ.js` hides what stands behind buildings; `pieces()` in `chunks.js` draws per pass only the squares it can see.
- `speed.js` is the Speed test in the menu (copies a report); `guard.js` logs device errors and loss to `localStorage['hanover-picture']`, which the report includes. Never read the canvas back during play: it froze the picture 15 ms every 2 s. `Past` in `meter.js` adds how the last 15 minutes of play ran, a row for every 20 s.
- `warm.js`: nothing may be built while playing (a shader takes Apple's compiler about half a second, one at a time, and after an update none are cached). Everything is built behind the loading screen, in short steps: Safari drops the graphics connection of a page that waits 15 s, so the first frame may not build many the blocking way. New passes that run in the first frame go into `H.steps`. Whatever is missed is built in the background and left out of the picture until ready (`Warm.late`, in the Speed test report). `layerStep` takes the canvas out of the layout and back on phones, because Safari sometimes did not show it (inferred from a screenshot, not reproduced).
- `helpers.js`: on a first start after an update five workers build the shaders side by side; the finished ones are shared with the game's device if text and layouts match exactly (65 s became 25 s on the Mac). `Warm.log` and the Speed test report tell what happened.
- The FJ Cruiser and the 2010 Corolla S are modelled in code (`build_fj.py`, `build_corolla.py`, format shared with `build_atv.py`). Both are always parked behind the Model 3 at the start, so their files must exist or the game does not start. Their paints are in `OWN` in traffic.js.
- Sound: engines, tyres, doors and steps from recordings (`build_recorded.py`, see v66), aeroplanes and the rest modelled: `build_engines.py`, `build_sounds.py` (`sound/world.bin`, 54 sounds, `/opt/homebrew/bin/python3.13`). Never play plain noise: on a phone it is a scratch. `node groundsound.mjs dir` records every kind of ground, walking and standing outside; `groundsound.py dir` prints the balance (hiss above 3 kHz should stay under about 5 % when driving). What is under the car: `soft()` in audio.js.
- Vehicle models share shaders: put a model's measurements into uniforms in `mkMats`, never as numbers into the shader text.
- First start after an update: `COLD=1 node phonecost.mjs` (about 25 s; must reach `boot` without errors). `KEEP=1 JSF=shaders.js` times each shader.
- Graphics chip: `passes.mjs` times every pass (`PHONE=0 W=1728 H=1000 DPR=2` for a computer), `objects.mjs` what each object of the scene pass costs.
- Timing: `phonecost.mjs` runs Safari's engine with phone settings (`APP=` another copy, `JSF=` your own script, `QS=`). After `setAnimationLoop(null)` call `renderer._nodes.nodeFrame.update()` before each frame, or shadows are never redrawn and the numbers are too low. At most 4 frames may wait for the graphics chip. Alternate old and new at least twice; differences under 0.3 ms are noise.
- `slot.mjs` lets two test browsers run at a time; `quiet.mjs 170 <command>` takes both. `touch.mjs` in full is 115 checks.
- The corner map opens from the lifted finger in `touch.js`: browsers send no click while another finger is down.
- Hand-made places: `homes.js` (a street), `farmblock.js` (a farm block), `raceway.js`, `drivein.js`, `dealers.js`, `bigmap.js` (the map you can travel by).
- **Data files:** every commit of a rebuilt file keeps another full copy in the repository. Rebuild at most once per release, never in between.

## Older phones, Androids, weak computers

- **`LEAN`** (`core.js`, `?lean=1/0`): phones with 6 GB or less. iPhones up to the 15 family are told by screen size (Safari does not report memory; the 15 Pro has the same size as the 15, so it is lean too), Androids by `navigator.deviceMemory` < 8 or a page that was closed on them before. The 16 Pro and 17 Pro must never be lean. It shortens detail ranges, uses 768 shadow maps, packs the height grid to a byte a cell (`packHeights` in `ground.js`: use `heightIJ`, never `H16`, after loading), and streams the distant building meshes (`shift` in `city.js`). Peak in Safari's engine: 1.36 GB normally, 1.13 GB lean.
- **`FRAIL`**: lean and closed by the phone last time: starts at Low.
- **`tryLevels`** (`quality.js`; `?tries=1` forces it): lean phones and Androids time the levels behind the loading screen and take the best that holds 60. Other iPhones start at High. The last step of `LADDER` is a steady 30 (`QL.cap`), never on a 16 Pro or newer.
- **Pictures** are compressed on the graphics chip: BC7, or ASTC 4x4 where BC7 cannot be read (`?tc=astc` forces it, `?raw=tex` turns it off). On computers too.
- **26 sampled textures** in the ground shader, exactly 16 samplers, 7 storage buffers: do not add a sampler. Chips that allow only 16 textures get a message (`?textures=16` shows it).
- Androids draw at most about 60 pictures a second and go full screen, sideways, on the start tap.
- Only simulated so far, never run on an older iPhone or an Android.
- `tools/hanover/alive.mjs` lists the arrays still held after loading, by the line that made them.

## Buildings and streets, steering, full screen (v35)

- `node porchroad.mjs [km]` builds every house in full (porch, steps, eaves) and lists what reaches over a street or a sidewalk; `--fix` moves those straight back in `buildings.json.gz` (a shallow porch, `np`, where a neighbour is in the way). Run it after `clear_roads.py` or any change to roads or houses, then `bake.mjs`. In road data `u` means **urban**: a filter with `!e.u` skips the whole town, which is how these were missed.
- Turning is tighter than life on purpose (`help` and `lim` in physics.js): up to 42 % more grip below 50 km/h, gone by 115, and 40 to 49 degrees of lock. `node radius.mjs` prints the turning circles.
- Full screen on computers: G, or the pause menu. `navigator.keyboard.lock` keeps Escape for the game's menu. `node touch.mjs - full` checks it.

## Chrome without its JavaScript compiler (v36)

- Some work computers switch the compiler off; scripts then take 5 to 10 times as long and hold the game up while the graphics chip waits. `JSFLAGS=--jitless` plays that with shot.mjs, cpu.mjs (profile while playing) and bootprof.mjs (profile of the start; about 75 s there, spread over many loops).
- Auto on computers decides two things (`judge`, `down` in quality.js): the rung says how much world there is, `QL.sharp` which level the picture comes from. When scripts are the limit only the world shrinks, the picture stays sharp. Phones have the rung only.
- Loops that run every frame are written out flat (`inside` in chunks.js) and `fill` in field.js drops the segments that cannot be nearest before it looks at each point. Results are the same to the bit.

## Verges, dashboards, farm fences (v37)

- Grass rings: the blades' fade distances (`F` in bladeGeometry) are for full range; `bladeMaterial` divides by `U.plant * NEARER`. A ring that is cut off (`R1`) before it has faded leaves bare ground that fills in as one drives. Tall plants: one in four (`herbC` pass 2) reaches twice as far.
- `plant` and `thick` follow the picture (`PIC` in quality.js), not the world: they cost the graphics chip, not scripts.
- cockpit.js: `STYLE` says what fills the middle of a dash ('fj', 'corolla', 'old' = plain radio, nothing = screen). Kind 7 is the vehicle's paint.
- farmkit.js: everything the kit places goes through `offRoad`, because positions come from the photo and the drawn road can lie elsewhere.

## Small churches, skatepark (v38)

- smallchurches.js: Salvation Army, New Apostolic, Hanover Missionary, Hope Community. Plans, eaves and ridges are measured; the fronts are guesses (no street view at the time) and want checking.
- `TOWERS` in city.js lists the generic churches that have a tower in the lidar; the others get none. Add a line there, not a rule.
- A hand-made lot needs its `ZONES` box to cover the gravel round it as well, or farms.js parks wagons on it.

## Cedars, cheaper passes (v39)

- The evergreen of this country is the eastern white cedar: `PK` in trees.js (map) and `block/build.py` (farm block) give it nearly all wild evergreens; spruce only in plantations, yards and `PLANTED`. block.bin still holds the older mix and `choose` corrects it, because any change to block.bin makes town.bin out of date (15 MB).
- `python build_foliage.py cedar` redraws only the cedar cell of the leaf atlas. A spray must not touch the edge of its cell, or every card shows as a square leaf.
- Contact shade is worked out at half size everywhere; computers enlarge it by depth (`aoUp` in post.js). The depth grid of occ.js reads four pixels a lookup and must never come out nearer than the true farthest depth.
- `loose` in gtex.js looks up its second scan only where it has weight; paving is found before the ground materials in land.js, so what lies under it is skipped.

## Steady picture (v40)

- **`tools/hanover/flicker.mjs` measures flashing**: each pixel against the mean of the picture before and after it, frames stepped by hand so runs
  repeat. Give it `x,z,up,yaw,pitch,tod,forward,turn`; `.25` m/s shows twinkling, walking speed mostly shows the motion itself. `EMPTY=1` hides
  people and traffic, which otherwise swamp the result.
- **`taa` remembers flicker in the history's alpha** (size: how often the clipping changed direction lately, sign: the last direction) and opens the
  clipping box there. Bars finer than a pixel (deck railings, window bars) flashed because the box was all dark, then all bright. A real change pushes
  one way only and is not held back. `?steady=0` turns it off. Anything new that writes `hist` must keep the alpha.
- **Shadow texels are lined up from a point near the camera** (`Cascades.updateBefore`). Three lines them up from the middle of the map; with a sun that
  creeps every frame the grid slid by a random part of a texel far from town (.39 of one at the farm block, now .009).
- **The contact patch follows the ground** (4 × 6 cells near you) and is drawn a hand's breadth towards the eye. As one flat sheet the gravel road
  came through it and the cut edge jumped from side to side.
- `field.js` hands over only the tile that changed: a jump sent 1.1 GB to the graphics process, now 29 MB.

## Your own car is a Model 3 (v41)

- The player starts beside a white Tesla Model 3 (`initPlay`, `P.home`); warm.js prepares the same model behind the loading screen. Change both together.
- Its cabin is style 'tesla' in cockpit.js: no dials, a wood strip and one screen (kind 8, `drawScreen`), a canvas with speed, gear, signals and the
  small map, redrawn 10 times a second (5 on phones) and only from its driver's seat.
- `taa` holds flicker steady only on things that stand still in the world: changing digits looked like flicker and blurred together.

## Plain draw counts in Safari (v42)

- **Safari's own check round `drawIndexedIndirect` could hang the graphics chip** after a jump (one picture of 3.1 to 3.3 s, then device lost). Shown by
  elimination: terrain or crops alone never, trees alone every time, the same trees with plain numbers never.
- `counts.js`: every indirect buffer is given to `watch()`. In Safari the counts are read back and `drawIndexedIndirect` becomes `drawIndexed`. Chrome is
  untouched. `?plain=1|0` forces it either way. Anything new that draws indirectly must call `watch()`.
- Counts are two or three pictures old, so each draw asks for more than was counted; the extra places hold plants of an earlier picture. `?short` counts
  the times it was not enough (`short` in counts.js). Flat cards get a wide margin because they cost almost nothing.
- It is faster too: about 1 ms of 7 in the country at High on phone settings.
- `tools/hanover/jump.js` is the test: 30 jumps in the Safari engine, run it several times after any change to how plants are drawn.

## v43: surfaces in one plane, the roundabout, dealers' stock, sound after the background
- **Two faces in one plane flash.** `nearer(rank)` in `city.js` draws every building face a hair (1 to 6 mm) towards the eye by what it is: signs over glass and doors over trim over walls, then by colour; rooms behind shop windows go the other way. `tools/hanover/coplanar.mjs` lists the pairs that are left in the buildings (227 before, 42 small ones after, along 10th Street); `coplanar-kit.mjs` does the same for the instanced farm machinery. Give a thin box real thickness; never draw an inner skin in the plane of the outer one (that was the gravity wagon).
- **Roundabout** (Grey Roads 4 and 3, `ROUND` in `roads.js`): `loadRoads` marks its ring edges (`ring`, one way, one lane, 30 km/h) and arms (`arm` 1 in, 2 out). Entries give way (`yieldA/B`), nothing stops on the ring; `gapInRing` in `traffic.js` lets a driver in, `choose` picks the way out. The importer now reads `junction=roundabout` as one way too. Islands and arrow boards are in `roundabout.js`.
- Nobody has a stop sign when driving away from a junction on a one-way road, nor where a road splits into its two directions.
- **Dealers' stock** (`stock` in `strip.js`): four lots, there day and night, clean (`sale`). A model the phone has not loaded is fetched when one of its cars comes near.
- **Sound after the home screen**: an iPhone can report a running output that is silent. After the page was hidden, or when the sound clock stops for 1.5 s, the first real touch builds a new `AudioContext` (`startAudio(true)`); samples are kept. A controller press is not a touch, so a hint asks for one.
- **Plates** (`kit` in `cars.js`): white with a raised rim, blue pressed characters, no G, I, O, Q or U.

## v44: FSD, bridges, a quiet launch screen
- **FSD** (`fsd.js`, Model 3 only; the FSD button, F, or A on a controller): drives the real car through wheel and pedals, but thinks with the traffic's own head: `sense` (signals, stops, yields, car in front) and `bodies` (anything in the way) are shared from `traffic.js`. `next` picks the way: straight on and the same name first, a turn where the road ends, three points at a dead end; a turn signal asks for the next turning. Steering by hand, the brake or the handbrake switch it off; the gas only adds. While it drives, `self.d` makes it one more driver to the others. `node fsd.mjs 9` (env `ONLY=town,walkerton`) drives from seven places and reports hits, red lights and time off the lane.
- A driver bumped below 4 m/s carries on after a few seconds (`resume` in `traffic.js`); before, the car stood in its lane for good.
- **Bridges.** `node steps.mjs` walks both lanes of every road and lists sudden steps (23 before, 1 now, at the edge of the map). Three causes: a deck reached past its square ends (`past` in `roads.js`), the lidar's cut left dips and humps in the approaches (smoothed in `build_surfaces.py`), and pavement outlines cut at a bridge still counted everything beyond the cut as road (`RG.end` in `field.js`), which filled the river under nearly all 71 bridges with an earth wall.
- A point nearest to a corner of an outline takes its side from the segment it sees more squarely (`near` in `field.js`).
- **Planes are for the player to find**: the icon, and the lists of controls (class `fl`), say nothing of them until one has been boarded (`flown` in `play.js`). Keep it that way in any text a new player sees.

## v45: a jet, smoke, the land past the edge, the other towns
- **The Tutor** (CT-114 of the Snowbirds) stands on the apron. `build_tutor.py` makes `cars/tutor.bin`; its paint table marks each thing PHOTO (seen in a picture) or MEMORY (the belly bird, the wing diamonds: least certain). The serial is made up. Parts 101 to 115 turn on hinges (`h.hinge` in `cars.js`): gear, doors, flaps, airbrakes, canopy, control surfaces, fed through `R(7)` and `R(8)`.
- **Flight of the jet**: `AERO.tutor` in `physics.js`; the light planes keep `LIGHT`. `node jetfly.mjs` flies it without a picture and prints top speed, climb, stall, roll, loop, landing. Aim: 763 km/h low down (published), about 4,200 ft/min and a stall near 71 kt with flaps (both from memory, no source found).
- **Controls**: G gear, X smoke, Space airbrakes; pad B, D-pad up, X; touch buttons of class `fl`. G stays full screen everywhere else.
- **Smoke** (`smoke.js`): puffs left in the air for 15 s; the first 15 m behind the tail are laid again every picture. Drawn in `post.over`, tested against depth by hand.
- **Dials of the jet** come from a second picture sheet (`atlas(true)` in `cockpit.js`); the cabin walls hide the inside of the painted skin.
- **Past the edge** (`outskirts.js`): the land mirrored at each edge of the map, coarse, coloured from the aerial picture. `coarse()` in `ground.js` mirrors in the same way. `play.js`: vehicles and walkers stop at the edge (`atEdge`), planes are flown home from 3 km out (`turnBack`). `node edge.mjs` checks both.
- **Mildmay**: `mildmay.js` (main street, frame `ME`, `lot`, `clearTrees`), `mildmay-churches.js`, `mildmay-public.js`; own sign sheet, every frame in `OUTER`. Floors are fixed heights from the lidar. What is sure, what is guessed and what to check after a new map: `tools/hanover/mildmay_notes.md`. The main street's kerbs are in `build_surfaces.py`, the pond and brook in `water.js`.
- `places.js` `block` takes its walls down to the ground by itself where it falls away (`falls`); `deep` only for more.
- **Neustadt and Ayton**: `neustadt.js` (its kit and the brewery, table `BREW`), `ayton.js`. The brewery's age, fieldstone and patio are documented, its windows, doors, sign and colours are guesses, and so are the other fronts: compare with Street View when there is a chance. Mill Street was drawn 4 m off; the line by hand is in `lanes/align_roads.py` (`align_roads.py hand`), then `build_surfaces.py`, `lanes/reshape.py only x0 z0 x1 z1`, `bake.mjs`.
- `node blankfronts.mjs` and `node fronts.mjs` list public buildings whose street side has no door or window, and things that stand on a street.
- **Walkerton**: `walkerton.js` (main street, Foodland, Tim Hortons), `walkerton-public.js`, `walkerton-shops.js`; helpers `town`, `lot`, `poly`, `walk`, `green`, `road`. Dates and positions are from public sources, most looks are guesses. `node lots.mjs walkerton` drives its lots. The shared sign sheet is nearly full (8120 of 8192 rows): the next town needs its own, as `neustadt.js` has.
- **`outer.js`** holds a town's windows, trim and shop rooms only while the player is near (`OUTER.add('<frame>')` before the kit builds). What a block draws must depend on nothing but its frame.
- `build_surfaces.py` writes lot outlines in the wrong direction; `field.js` turns them round on load (`countryLots`).
- **Bridges**: `clearDecks` in `roads.js` keeps the ground a hand below every deck (31 of 65 had grass through them, 7 now, a few cm at the ends); `node bridges.mjs` lists them. A road's end carries a tongue under the junction, or grass shows through the slit between the two.

## v46: a 1967 Chevrolet C10
- `build_c10.py` makes `cars/c10.bin` (long Fleetside: 8 ft box, 127 in between the axles, satin blue, white bumpers and grille, rally wheels, no bright trim on the tailgate, ribbed steel floor in the box, chrome door mirrors with a four-faced back) with the panel tools and the file writer of `build_fj.py`. Its surfaces are formulas (`Fn`), measured from seven photographs: the same 30 points marked in each, all cameras and all points solved together with a mirror-symmetric truck (`least_squares`), scaled by the published width. To check a change of shape, draw the model through such a camera over the photograph; judging by eye missed a hood 15 cm too narrow at the back and wheel openings 11 cm too long.
- The hood (`hood(a, v)`): creases that spread towards the windscreen, more crown at the back than at the front, a low spine that ends in a beak just behind the break. The mesh rows must run exactly on the creases (`hoodCols`), or dark slits show. The same goes for the pocket in the tailgate: it is laid out row by row, because the triangulator (`panel2`) cannot hold a crease. The letters on the tailgate are holes with a white floor 6 mm down (`gate_letters`, outlines from a straight-on photograph).
- Its cab is `cab10.js` (see v73). Its door mirrors are turned 28 degrees to the driver and belong to the model; cockpit.js only lays the glass on them (`mir` in the header, just in front of the model's own glass). `OWN` in traffic.js: the C10 comes in one blue only, and white is the most common FJ Cruiser.
- `park.mjs` empties its output folder's `_t` when done: give two runs at once different folders.

## v47: mirrors that show what is behind, controller buttons
- **`rear.js`** draws the real vehicle models and the buildings behind into one small picture with a cell for each mirror (left, right, inside), only from the driver's seat (about .5 ms with phone settings). Each cell looks from its own glass along the glance thrown back, as wide as needed (`cells`, worked out in `build` in cockpit.js). Copies of a vehicle know their cell from `cid`; a stretch of buildings is drawn three times and the cell is the copy's number mod 3. The buffers are those of cars.js and city.js, nothing is held twice; a copy goes when its geometry is disposed.
- cockpit.js still traces road, treeline and sky and the vehicle's own flank; the six boxes only tell how far away the nearest vehicles are and shade the road under them. No trees, people or poles are in the mirrors yet.
- `warmRear` builds its shaders behind the loading screen (`H.steps`). `Rear.on` / `Rear.town` switch it off for measuring.
- **Controller in a car**: left stick press horn, LB and RB turn signals, B handbrake, hold X frees a stuck car. In a plane LB and RB are the rudder, X the brakes, hold B frees it (jet: B is the gear).

## v48: trees that blinked
- The hiding test (`occ.js`) looks at the last picture. Leaves sway and have gaps, so a tree behind trees was hidden, seen and hidden again, and each time it came back a picture late: on a farm road some tree blinked in 67 of 70 pictures. Now a tree is drawn for `HOLD` = 30 pictures after it was last seen (`?hold=`). Whole part of `bC` = number of that picture (`tick`, starts again at `TICKS`), fraction = cloud shadow: read it with `.fract()`. `U.frame` starts again at 64, so never use it for ages.
- `slack` in occ.js: a moving eye looks a little further round edges. `top` in counts.js: cards ask for as many as were lately needed, sinking 2 % a picture.
- `blink.js` counts what blinks and why. A counter with a limit hid most of it at first: read whole lists.

## v49: graphics memory back under its limits (792 to about 727 MB on a phone)
- Distant buildings stream on every phone, not only `LEAN` ones: within 7.5 km (`FAR` in city.js), so town.js keeps the packed file (`farDone`). Pauses at jumps are the same as before.
- Shop geometry (`geo(k)` in facade.js) holds only what the material of its kind reads, normals as bytes, colours as half floats. Rooms need their normals although they are not lit: the contact shade reads them.
- three.js widens byte attributes that are not normalized to 32 bits each. Pack four into one `uint` instead (`four8` in cars.js).
- The far lane map (farmlanes.js) has 4 bits to a texel, two texels to a byte.
- `gpumem.mjs` books a buffer on whoever draws it first: the mirrors' share is mostly vehicle models, so `rear` counts as vehicles.

## v50: traffic lights are obeyed
- Two reasons why drivers (and FSD) ran reds, both in `sense` in traffic.js: a light at the end of a stretch shorter than a car (`near`, six junctions) was only seen on that stretch, and leave to go (`d.go`), given on green from the back of a queue, was kept after it turned red. 15 of about 520 crossings on red before, 1 of about 600 after.
- `reds.js` counts them (`QS="play=1" MAX=100000 JS="$(cat reds.js)" node shot.mjs -`). Keep the player off the road in such tests: drivers wait for a person standing there.

## v51: cedars, water on lawns, cars parked in the road
- **Cedars** (`conifer` in `grow_trees.py`) had their sprays scattered in the air, up to 1.8 m from any wood, and each spray had the outline of one big maple leaf. Now every spray sits on a limb. Models also dropped all twigs thinner than 11 mm at the nearest level (`readModels`, now 0), which left leaves hanging in every broadleaf tree. More sprays than now (2,700) cost .4 ms in the country.
- **`banks` in water.js**: the surveyed water surface runs 12 m past each shore to end inside the bank; where the bank is low it lay on lawns. The first 4 m of bank are raised to the water, beyond that there is none. `LAWN`: four map ponds that are back yards. `FILL`: ground under a corner of a building. It changes heights, so bake afterwards.
- **`weed` and `inLane` in traffic.js**: no stall or driveway car stands in a driving lane or on another car. Kerb places set by hand are exempt (stalls from `stalls()` carry `lot`).

## v52: one crossing with two halves
- Where a divided road crosses another, the map has two junctions a few metres apart (Walkerton, −9624, 3987, the only pair with lights). `controls` marks the piece between (`e.link`) and the two nodes (`n.twin`): the same timing, no stop on the link, poles and crosswalks only for the arms that lead in. Before, each half had its own clock and cars queued up to 86 s.

## v53: Walmart in one piece, icon
- Walmart is two `put` blocks (bigstores.js). Where the front steps back 7 m between them, neither drew the side wall, so one looked into the shop and saw two buildings. `noL` / `noR` leave out the whole side: when two blocks do not line up, draw the piece that shows (`left` / `right`). Both have one height and one blue edge now.
- The icon shows the C10 on 10th Street.

## v54: roads missing after a long drive, the interior ready at once
- The road buffers (`Arena` in pieces.js) had room in all but not in one stretch: after some drives the big square with Walkerton's bridge and main street was refused for good, so the ground, grass and river bed showed, and it was unpacked again every few frames. Now the best fitting gap is taken, pavement has 30 % spare, and what is farthest away makes way (`begin`). A refused square waits until something has gone; a damaged download is fetched again. Jumping to a place never shows this: test by driving a route with detours and count `PC.stats.full`.
- `readyCockpit`: the interior's shader was prepared for an empty mesh and built again at the first look inside. A mesh that gets its geometry later must have the real one (or one with the same attributes) before `warmUp`.

## The strip to the south
- The map is no longer square: z ends at `SOUTH`, not `HALF`. Never use one number for both directions: `HN` is the row stride, `NZ` the number of rows, `mapUV()` the place in a whole-map texture, `inEdge(x, z)` whether a point is on the map. On phones the coarse grids are folded into full texture rows (`fold` in `grids.js`), because a texture row is padded.
- `tools/hanover/south.py` made it, and leaves the old square as it was. The old builders only know squares, so with `FRAME=south` (`geo.py`) they run on a square moved 3072 m south in `data/south`, and south.py takes over only the rows and records past the old edge, in true coordinates. It always starts from the untouched old data in `data/south/base`.
- New roads, junctions, names, buildings and lanes go to the END of their lists: seeds, styles and hand corrections count on the numbers of the old ones. Old cells change only beside a new road or house.
- Order: `fetch_south.py`, `south.py prep`, `south.py all` (7 min), `FRAME=south lanes/maps.py`, `south.py frame`, `FRAME=south lanes/align_roads.py` (centrelines onto the photo), `lanes/south_lanes.py` (`w` = only tidy and write), `south.py all` again, `build_map.py`, bake. Set `FRAME` for the named scripts only, never for south.py.
- **The old scripts no longer own the game data.** build_surfaces.py, clear_roads.py and so on, run without `FRAME`, would write a square map over it. Change the inputs and run south.py.
- Corrections by hand, true coordinates: `lanes/edits_south.json` (also `wipe`, points, radius), `gone_south.json` (buildings that are not there), `added_south.json` (newer than the lidar), `silos_south.json`.
- `edge.mjs` turns planes round at all sides; `steps.mjs` reports one step of 0.25 m where a road is cut at the south edge.

## The strip to the east (Durham)
- `tools/hanover/east.py` is south.py sideways: new columns and new records past x = `HALF`, everything older stays as it was (base: `data/east/base`, the game data before the strip). `FRAME=east` is a square of 25.6 km whose middle lies at (6656, 1536), working files in `data/east`. West of x = 9000 its buildings, photo and trees are left empty to save memory.
- Order: `fetch_east.py` (dem, over, osm, crops, s2, ortho, town), `east.py prep`, `east.py all` (7 min), `FRAME=east lanes/maps.py`, `east.py frame`, `FRAME=east lanes/align_roads.py`, `lanes/east_lanes.py`, `east.py all`, `build_macro.py`, `build_map.py`, bake. **From now on east.py owns the game data**: a change to the southern strip means south.py, then a new `data/east/base`, then east.py.
- By hand, true coordinates: `lanes/{edits,gone,added,silos,porch}_east.json`, and `SITES` in east.py: ground dug or filled after the lidar flew.
- `height.bin`: each cell minus (west + north - northwest), in bands of 64 rows, unpacked while it arrives (`heights` in `ground.js`, `packed` in east.py). A quarter smaller than the difference to the west alone.
- Trees: 2.9 million, but a frame looks only at the 1.9 million around the camera. For that they lie in columns of cells on the graphics chip (`strip` in `trees.js`); the script's own arrays keep the order of the file.
## v55: Mildmay, a hand-made street and a hand-made crescent
- **Mildmay**: centre in `mildmay*.js` (see above), a hand-made street in `mildmay-street.js` (ground, trees, poles), `mildmay-homes.js` (its houses) and `mildmay-school.js` (the school that has since gone, as it stood in 2013). `mildmay-line.js` holds the street's middle; `toKerb` carries the drives to the real kerb. Houses are as in 2024.
- **A hand-made crescent in Hanover**: `crescent.js`, `crescent-street.js`, `crescent-house.js`. `SHAPE` in roads.js moves a road, its kerbs and junctions onto a line by hand before anything is built from them.
- `homekit.js`: `shrub` / `cloud` make bushes of leaves (single-sided cards of 4 corners, fewer on phones). About 40,000 triangles for a lot close up, 60,000 at most.
- **Kerbs**: the lawn covered their faces, because the ground was only cut away 16 cm inside the pavement. Beside a kerb it now ends under the kerb's top (terrain.js), within 35 to 50 m; farther off no kerb is drawn and the ground must reach under the pavement.
- **Yards**: `laneIn` and `farLanes` told inside from outside by the nearest edge in a tile's list, which holds only edges within `REACH`. Farther away paving could appear 40 m from its yard; there `within` asks the whole outline now.
- **Height above ground, never above a fixed level**: Mildmay lies 60 m higher than Hanover. homes.js took `p.y - 240` for the height of the eye, so on phones close detail never came there.
- `mayGo` (traffic.js): a car that has just left the ring is still listed at the junction; only those in a turn count. FSD stopped there with an error.

## v56
- **A claim (`d.go`) is for the junction entered next, never for the one behind it.** At the double crossing in Walkerton a driver at a red light held the second half, so its cross traffic stood through whole greens: longest wait 83 to 179 s before, 26 to 29 s now (`reds.js`).
- **`gateways.js`**: the welcome signs of Hanover, Walkerton, Neustadt, Ayton and Mildmay (as in 2009, not today's lit one), Stewart's Market's road sign and the block with The Beer Store in Walkerton. Own sheet, 2048 x 2048. `gate(frame, x, z, bearing the face looks to, fn, clear, mow)` puts one up; `shape(outline, paint)` with `cut` makes a board of any outline with painted faces and a real edge. Positions are measured from two street pictures (2 to 4 m); Hanover west and south, Walkerton west and the small blue ones from one (5 m or worse).
- `fn.big = 2` on a sign's paint function gives it twice the usual limit of pixels on a village sheet. Fonts go through `txt`, which puts quotes round the name: give one family, not a list.
- Mildmay's grocery is Stewart's Market as until 2014 (`mildmay-public.js`): the last third of the hall is only a roof on posts. The skate park (`SKM`) lies between the street and the arena, built from street pictures; `SM8` behind the clinic park's outfield is only a paved pad.
- Stop signs are real octagons with a bare metal back (`sign()` in props.js). They are baked.
- `mow` class 10 is bare gravel, not grass: lawns are 9 and 11.

## v57: Durham, the voice of the aeroplanes, parachutes
- **Aeroplane sound** (`build_plane_sound.py`, `flight()` and `voice()` in `audio.js`): two loops for each kind, the engine turning over (`plane`, `jet`) and the noise of its thrust (`planehi`, `jethi`). The lever moves the second far more. Loops are all of one loudness: every step has to come from `voice()`, and idle has to stay well below the limiter, which otherwise holds all settings at one loudness (that was the fault before v57). `node planesound.mjs [dir] [plane]` records five settings and fails if a step above 300 Hz, all that a phone plays, is under 0.8 dB.
- **Leaving an aeroplane in the air** (`parachute.js`): `P.air` is set from the jump to the landing and `P.car` is null; `fall()` stands in for `walk()`. The canopy opens by itself at 150 m. Under 25 m, or off the surveyed map, one cannot jump. Feet slide over roofs and off their edge, so nobody has to walk on a roof. The canopy is one mesh whose two colours are uniforms: giving a drawn mesh another geometry broke its pipeline.
- **The empty aeroplane** has `c.empty` and is flown by `pilotless()` in a slow descending turn; `stepEmpty()` puts it back on its stand (`c.stand`) when it is far from the player. `node jump.mjs` does the whole trip with each aeroplane.
- The aeroplanes stay a secret: every text about jumping is in class `fl` or shown only in the air.
- **Durham** (origin of the town about 16800, -2700): `durham.js` (Rockwood Terrace and the building site beside it), `durham-main.js` (Garafraxa Street and Lambton Street, frames GFA to GFI, the bridge), `durham-south.js` (Tim Hortons, Foodland, fuel, co-op), `durham-public.js`, `durham-churches.js`, `durham-schools.js` (also hospital, arena, curling club, memorial park), `durham-dams.js`. `dams.js` holds the river's levels at the three dams: the data slopes the water through them. Looks marked as guessed in the files are guesses. `node lots.mjs durham` drives the lots. Not built by hand: the Legion, the cemeteries, two soccer fields.
- The strip east of x = 11264 was made by `fetch_east.py` and its build steps from the same public sources as the rest. Its roads lie on the 1 m photo; the roofs of Durham have its colours where they could be measured. Durham's main street is 12.4 m wide with parking lanes: widths and parking lanes are set in `build_surfaces.py`, nowhere else, and frame GFH takes the middle of the street from the road. After a change to a road there, run `node handroad.mjs 16800,-2700 1600` (posts, parked cars and buildings standing in a road; `QS=raw=1` before the bake) and `porchroad.mjs` (houses reaching over a street or walk: `lanes/porch_east.json`), and build the lanes again.
- `mow(f, s0, s1, v0, v1, class, all)`: with `all` it also covers what the map calls a wood. `twin()` in `city.js` hides the windows of a wing whose wall lies in the plane of another wing's.
- **Flashes while driving** had three causes. `node drivflash.mjs outdir [seconds]` (AT="x,z,yaw") drives and compares every picture with its neighbours; `OLD=1` puts the first fault back.
  1. The exposure jumped to its goal whenever `U.frame` was under 2, and `U.frame` starts again every 64 pictures. `u.young` is the real first two pictures. `U.frame` is for noise patterns only.
  2. The chase camera flew through lamp posts and flower baskets: `kerbside()` in `play.js` slid it towards the middle of the road. Removed in v61: the car was up to a tenth of the picture off centre.
  3. It flew through branches: within `U.clear` metres of the camera leaves and twigs shrink to nothing in the vertex step (`open()` in `trees.js`), shadows stay.

## v58: less repeated work, 30 pictures a second on request
- The phone holds 60 and still gets hot: heat is work per second, and Auto quality only looks at the frame rate.
- **Unchanged numbers are not sent** (`HANOVER PATCH` in `updateBinding`): three.js sent every changed uniform by itself and resent whole blocks that had not changed. Now each block is compared with what the GPU has and one write goes from the first difference to the last. Downtown 440 writes a picture became 86. It relies on nobody else writing to those buffers.
- **Compute steps that follow each other share one pass** (`together()` in `fast.js`: trees, grass, crops): 34 submits a picture became 21 to 24. The list must keep its identity from frame to frame.
- `?lean=0` turns both off.
- **Frame rate** in the pause menu (`QL.half`, key `hanover-30`, `?half=1`): 30 pictures a second at any quality, apart from `QL.cap`, which is the last step of Auto. Off unless the player asks. meter.js judges against 26 instead of 52 then.
- Not done, on purpose: one submit for the whole picture. (Testing only the trees in reach was on this list; v91 does it, see there.)

## v59: all distant trees gone for a picture
- Every few seconds of driving, all distant trees vanished for one to a few pictures, on the iPhone. The picture count (`tick`) started again after 1024 pictures, and a tree hidden that long looked just seen: 50 000 hidden trees came back at once instead of 2000. Safari draws from counts that are two or three pictures old (`counts.js`), so there was no room and the visible trees fell out. Now a tree that stays hidden keeps the age `HOLD`, and the count starts again at 16384.
- Moving off after a stop makes the list six times as long within two pictures. For 14 pictures after moving off and 6 after a quick turn, the draw of the distant trees asks for at least 45 000 (`least` in `watch()`); not all the time while moving, which cost time for nothing.
- `stillflash.mjs` stands still and counts pictures that differ (must be 0; `TICK=15500` runs over the restart). `truth.mjs` drives in Safari's engine, then goes the same way again waiting at every place, and saves pictures where the two differ. "too few in pictures" must stay empty. People keep walking in it: a square with a person is no fault.
- Controller: A starts and stops FSD in the Model 3, D-pad down is the weather everywhere, D-pad up only the jet's smoke, the view changes with View alone. One button, one meaning.

## v60: how land vehicles drive and look while driving (planes and the map untouched)
- **Every wheel has its own speed and angle** (`w.om`, `w.a` in `physics.js`): it rolls, slows a little under anti-lock brakes, locks (old vehicles without them, the handbrake: rear only) or spins up. `w.skid` is how fast the rubber slides over the road, m/s; marks, smoke and squeal come from it. `body.ang` hands the four angles to `cars.js`; vehicles on rails (`traffic.js`) have none and use `body.spin`, metres. `w.om = null` means "rolling with the road", set whenever a car is put somewhere.
- **Springs by kind of vehicle** (`CHASSIS`, `KINDS`): swings per second front and rear, damping up and down, anti-roll share, electronics. A new vehicle not in `KINDS` rides as a family car. The body used to be frozen below 1.3 km/h and stood up to 8 mm too high after a stop; now only the tyres hold it and it settles. The slope under a wheel is asked for once a picture, not in each substep.
- `w.gap` is to the ground that is felt (with small invisible bumps), `w.see` to the ground that is seen: draw only from the second, or wheels leave the road.
- **`stills.js`** is written by `python calipers.py` (it reads `cars/*.bin`): which vertices are brake calipers, and what each rim looks like when it is a blur. **Run it again whenever a model file is built anew**, or the wrong vertices stand still.
- **Rims at speed**: `rings()` in `cars.js` adds flat rings (parts 140 + wheel) that do not turn and slide out in front of the spokes between 13 and 35 rad/s. No blending and no Discard: that would switch off early depth tests for all bodywork on a phone. The same function adds arch liners (`LINER`) and round tyres over many-sided ones (`ROUND`), all inside the existing draw calls. The motion vector of a wheel is cut to .35 rad: over a longer arc the blur ran along a chord, straight across the wheel.
- A record is 13 vec4 now (`REC`): 10 wheel angles, 11 the ones before, 12 how much of a blur.
- The tyre is flat where it stands (`FLAT`, 2 % of its radius) and `b.sus` carries the hub down by as much; whoever sets `b.sus` for a road vehicle has to include it.
- **`tyres.js`**: marks (a ring of quads, 2 minutes), smoke, gravel dust, spray. Two draw calls, none while there is nothing to see. The puffs are visible but empty for the first second so that `warm.js` builds their shader.
- `node bench.mjs` drives the real physics on a test track without a browser, `node studio.mjs out.jpg "script"` photographs vehicles without the world in seconds; both take `APP=` another copy to compare.
- Marks (`skids`): their mesh changes while playing, so `settle()` in `fast.js` must know its name; every named mesh it does not know is taken as never changing and stays empty. They lie at `w.see` under the wheel, not at the height of the body, which dives under the brakes. They are black and only take light away: a colour of their own shone at night.
- `WET=1 node fsd.mjs 2` drives the Model 3 on a wet road (18 % less grip).

## v61
- The start screen's help grows by several lines once a plane has been flown (`.fl`) and pushed the title off the top of a phone. After any change to it run `node titlefit.mjs out.jpg`: six phone sizes, with and without the flying lines.
- **The chase camera keeps the car in the middle.** `camcentre.js` (run with `JSF=`) measures how far off it is while driving: 0.1 % of the width, before 8 %.
- **Sky reflections are renewed in steps.** As the sun moves, the blurred reflection maps were rebuilt in one picture every 3 s, 69 submits instead of 24 and two to three times as long. `sky.js` now makes one face of one level per picture in a second map and copies it over when complete (`HANOVER_material` in the vendored three). All at once only at the start and after a leap in time or weather. Costs 4 MB.
- **Measure speed while driving, not standing** (`drivecost.js`): some costs do not show when standing. Two runs of the same build differ by up to 1 ms, so whole runs cannot tell apart anything smaller: take the thing away and put it back within one run. Measured so, all vehicles together cost 0.7 ms with the drawing of v59 and 1.0 with that of v60; skipping the wheel sums for points of the body saved nothing.
- **Debug info** in the pause menu (`src/debug.js`): a clock and numbers on the screen, and a report to copy: every second, every slow picture with what it did, and what slow pictures have in common. The clock on the screen is the clock of the report, so a time read off a video can be looked up. Off, it costs a few empty calls. A slow picture shows in the gap after it, so the report lists the work of the picture before. Safari's clock has steps of 1 ms. Every step of `H.frame` should end in a `DB.m('name')`. Test: `touch.mjs - shell`.

## v62
- v61's step-by-step sky reflections made their shaders and second map at the first step, a freeze of 0.3 s just after the start. `warmSky()` goes round once behind the loading screen. **Test a first start with `COLD=1 BARE=1 QS='play=1'`** (`phonecost.mjs`): with shaders in the cache, such a fault does not show.
- Debug info stays on between starts (`hanover-debug` in localStorage) and then records from the tap; "Copy debug report" stands in the menu while it is on. The report also has passes, draws, triangles and the events (files, sounds) just before slow pictures.
- **Stalls without script**: in Safari's engine a picture now and then takes 60 ms and more (262 on an iPhone 17 Pro) with nothing new made or drawn, and the picture after it is slow in every part. All signs point to Safari's full clean-up of script memory, which walks through everything kept: `kept.mjs` (`WHO=1` names the holders) counts 4.8 million things, a million of them small lists left over from building the world. An almost empty page on the same memory stalls too. Lists that are only needed while building should be let go, or be typed arrays.
- The working data of the tools (`data/`) may lie anywhere: `HANOVER_DATA`, or a path in the untracked `tools/hanover/data.path` (`datadir.py`).

## v63
- `slim.js`: when everything stands, lists that were only needed for building are let go and the rarely read ones are packed into plain numbers (`H.slim()` in `main.js`, off with `?slim=0`). A million small lists kept became 285 000 (`kept.mjs`). A lane or yard has its outline flat in `f`; `p` is made when asked for, so do not read `l.p` in a hot loop. `T.extra` starts empty again after packing, for posts of farms built while driving; the packed ones are in `T.old`. New lists for building belong in `H.slim` too.
- Checked with 40 000 random points before and after: roads, paving, lanes, obstacles identical.

## v64
- **What the remaining stalls are**: Safari's full clean-up of script memory. In its engine on a computer every slow picture of every test drive fell on one, to the hundredth of a second (about 27 ms, every 7 to 15 s). A million more kept objects add about 7 ms; 300 MB more of plain numbers add nothing. "Graphics" in the debug report looks long then, because that clock stops with the page.
- `node garbage.mjs` lists what is thrown away while driving, by function. 2 MB a picture became .8 (Chrome's count): no small functions, lists or `for (const [a, b] of …)` in anything that runs thousands of times a picture (`field()`, `one1`, `pieces.js`). That made the script a fifth faster; it did not make full clean-ups rarer.
- The debug report now says when full clean-ups happened and how long the page itself stood still.
- Tried and left out: passes sharing work lists (24 lists a picture down to 5). The pictures were the same, and so were the stalls.

## v65
- **Who gets the cars** (`portion()` in `traffic.js`): a phone has 45, fewer than its roads are due in town. Country roads come first (they are due next to nothing), then main streets, and side streets share the rest (at least a fifth). Before, side streets took half and 10th Street stood empty.
- `makeWay()`: with all cars in use, one that is over 420 m off, and behind a fast driver or on a street with too many, is let go so that another can come in ahead. No more cars than before.

## v66
- **Sounds from recordings** (`tools/hanover/build_recorded.py`, run after `build_engines.py` and `build_sounds.py`, which overwrite the same files): CC0 / public domain sources, kept outside git in `tools/hanover/sound-src/` of the main checkout (where they come from: head of the script). Firings are cut out one by one and set closer or further apart, so an engine revs without sounding like a tape played faster. Motorcycle and quads had no recording: modelled loops with the tone of real engines (`lend()`).
- How to judge without hearing: real engines have peaks of 3.5 to 5 times the mean and -9 to -15 dB above 1 kHz; the modelled ones had 2 and -30, a hum. Real tyres on grass are even (roughness .18) with a deep bottom; the modelled ones were choppy (.48) without one.
- `cabin`: the road as heard inside a closed car.
- **Tyres stood in the road**: traffic was level across a road that falls off to both sides, 2 cm in on one side, 2 cm up on the other. `pose()` in `traffic.js` now takes height, pitch and roll from the ground under the four wheels within 60 m. And the dark contact patch, drawn a little towards the eye, covered the foot of the tyre and cut it off flat: the foot now comes as far towards the eye (`lift` in `cars.js`).

## v67
- **When the graphics chip stops the game** (`guard.js`): one line a second is noted, the last twenty are kept in `hanover-stop` with the reason, the errors and how long ago the game was last left. "Copy what happened" on the stop screen, later "Copy debug report" (LAST STOP).
- A phone stopped v66 this way while flying the jet. Cause unknown: 13 minutes of hard flying in Safari's engine on a Mac (`tools/hanover/jetsafari.js`) never did, and graphics memory stayed level. Ask for the kept text before guessing.
- Traffic no longer moves cars ahead of anyone faster than 270 km/h.

## v68: smaller graphics process while loading
- An iPhone 13 Pro stopped while loading ("Unable to create buffer": Safari only throws that once its graphics process is gone; `lost` then says "destroyed", which means the process died, not that anybody called destroy()). Others found iOS ending that process at about 300 MB on an iPhone 13 (three.js issue 35903). Our footprint on a Mac is far higher, so the numbers do not compare one to one: measure before and after.
- `gpumem.mjs` counts buffers and textures only. The process itself (`footprint -p` on com.apple.WebKit.GPU) holds more: every shader module the page still refers to cost about 1 MB (200 of them, 220 MB of small pieces, now about 110). HANOVER PATCH in `createProgram`: `free()` when the pipeline is built, made again if needed.
- `calm()` (fast.js) waits for the graphics chip between big uploads while loading. Without it every upload, every picture being compressed and all 64 views of every tree model were held at once (+500 MB for two seconds). New things that send much while loading should be followed by one.
- Peak on a Mac, phone settings: 900 to about 780 MB, small phones (`lean=1`) 806 to about 750 (runs differ by 50).

## v69: the starter, portrait start, smaller second start
- **Updates** (`sw.js`, the starter at the end of `index.html`, `files.json`). The site stamps every file as new with every release, so the browser's own cache would fetch all 155 MB again and could mix versions. The device keeps its version on a shelf (cache `hanover-files`, keys `path?h=fingerprint`; `now` is the list of the version it plays) and `sw.js` hands files out from there. A newer version: the start screen asks (Play / Update with its size), in the game Update in the menu (`hanover-newer`). The update fetches all code and those data files the device has in an older form, checks each fingerprint, and only then changes `now`; one that broke off goes on where it was. Code of two versions never runs together (409), a data file may be newer. If the game does not start, the code is fetched anew once, the large files stay. Before the first start everything in `tools/hanover/first.json` (what every start asks for: `all`, `phone`, `desk`) is fetched by the page itself with a counter in MB; through the worker a slow line would run into the browser's time limit. When starts need new large files, add them there; `PHONE=1 MBIT=100 node shelf.mjs out.jpg` shows it on a slower line.
- **Last step of every release: `node files.mjs`** (after the version number and every other change), else devices keep or refuse files wrongly; `files.mjs --check` compares. On localhost the shelf is off unless `?sw=1`. Tests: `node starter.mjs` (stand-in game: releases, broken line, no network, a release that does not start; `SAFARI=1` for real Safari), `PHONE=1 node shelf.mjs` (the real game: MB per launch). The version is read with `/id="ver">(v\d+)</`: keep that markup, and keep the format of `now` and `files.json`.
- The start screen works in portrait; only `body.playing` shows "Turn your phone sideways". `Play.ready()` writes the last line.
- **Anything that takes taps outside the game's own controls needs class `ui`**: touch.js cancels all other touches, so the buttons of the stop screen never got a click. `node touch.mjs out upright` presses them with a finger.
- `hanover-small`: set when the graphics were lost on a small phone; the next starts are `FRAIL` (Low from the first picture, smaller tree pictures). `?frail=1` tries it. Small phones build shaders without helpers: each helper has a graphics device of its own (about 200 MB together during "Preparing graphics"), the first start after an update takes longer instead.
- Trees whose crown hangs over paving are moved to its edge; beside a wide plaza that pointed into the road. `T.driven` drops those.

## v70: signals checked against the street
- All 20 signal junctions were compared with the map's tags, the unclear ones with street pictures. A real junction has one signal point on the crossing itself or one on each approach. **A lone point on a side road, some metres before the junction, is suspect**: 10th Sideroad at Grey Road 4 was one (really a stop sign on a gravel road). `FALSE` in roads.js drops such points.
- `n.ped` (`CROSSING` in roads.js: Jackson and Napier in Walkerton, Elora and Church in Mildmay): lights only for people crossing the main street. The main street is green but for one crossing a minute, side streets have stop signs and `sigState` gives -1 for them. Anything that asks `n.sig` for an approach must cope with that.
- Puffs of dust, smoke and spray are cut away above the ground plan of the vehicle nearest to the camera (`BOX` in tyres.js): they face the camera and leaned over the open box of a pickup.
- Most ATVs in one place (four within 360 m, near 9647,2794): `gpumem.mjs '&spawn=9647,2794'` gives the same 45 MB for vehicles as downtown.

## v71: Rockwood Terrace's drive, Mildmay's skate park
- The drive and lots of `RKT` (durham.js) are traced from the aerial photo in the lot's own frame. A lot's yard must reach into the street (about 1 m past the kerb) or a strip of grass stays across its mouth. Narrow concrete walks drawn as yards get ragged edges: lay a `patch` over them.
- `facing(s, v, 'S')` has t along +s and o along +v; `it0` and `facing(…, 'N')` have both reversed. It matters for anything not symmetrical (ramps, stairs).
- A small share of the hand-placed trees gets dark red leaves; spruces (kind 7) and cedars (4) are left out of that in trees.js.

## v72: phones that hold little
- An iPhone 13 Pro lost its graphics (`destroyed`, no message: the browser's graphics process ended) in the first look round of `warm.js`, at 127 shapes and 80 pictures, 14 s after the first step of it. That is when everything sent before is used for the first time. Not proven, but memory fits and Safari's 3 s limit for one batch of drawing does not (three pictures were finished in the last 2 s).
- **`LESS`** (core.js, 0 to 2): ranges that decide what is *held*, not only drawn. 1 for iPhones 375, 390 and 428 wide from the first start, and for any small phone after a stop; 2 after another (`hanover-small` counts). `?lean=1&frail=1`, `&frail=2`. Shorter country roads and distant houses, shop sheet at half size, no finest shape for vehicles but the Model 3 (`slim`), ten kinds in traffic. A smaller picture alone saved hardly anything.
- **`paged.js`** (all `LEAN` phones): windows, trim, shop fronts and rooms made by hand wait gzipped in the page and go to the graphics chip only near you. Anything new made by hand in `near` or in `X` (facade.js) is covered by itself; what `MORE` adds is not.
- Aircraft are fetched within 1.8 km of the airfield on `LEAN` phones.
- three.js gave Safari the whole array of a layered picture for each layer: 4 MB of cloud noise sent as 536 MB. Patched (`HANOVER PATCH` in `_copyBufferToTexture` and `writeTextureLayer`); keep it when three.js is updated.
- The stop report: one clock (since the page opened), phone, version step, and `Held`, the memory given to the graphics chip as counted by `countHeld` (guard.js). In Safari's engine on a Mac, spawn: held 648 → 523 MB (`frail=1`), 517 (`frail=2`); footprint peak while loading 710 → 592 and 627 MB (it varies by tens of MB from run to run).

## v73: the C10's cab
- `cab10.js`, called by `build` in cockpit.js in place of the usual dash, seats and wheel: black gauge panel (`P0`, traced; x across from the middle of the truck, d down from the pad), radio, ashtray, key, heater, glove box, wheel with three spokes, bench with belts, doors, wipers, a dream catcher under the mirror that swings (it uses the part number of the altimeter). Its lettering is its own sheet (`sheet`), made at the first look inside; the dials take a speed in mph (`MPH`).
- Kind 9 in cockpit.js is brushed metal with a picture from the sheet. A black that must stay black in sunlight is kind 5 with colour 0: the cockpit casts no shadow, so the sun reaches under the dash.
- `loft` normals follow the order of rows and points: the doors of every vehicle were lit from outside until now (`flip: s > 0`). Look at both doors after changing one.
- No blue band on the windscreen: the sky is drawn after everything transparent, so a tinted pane colours houses but not the sky.
- `gpumem.mjs` books vehicle models on 'vehicles' by looking up who uses each buffer (before, about half of them counted as 'picture'); the two limits were divided anew, their sum is the same. `gpumem.mjs spots` measures five fixed places: run it for every release.

## v74: 12 to 14 MB less on the graphics chip
- The renderer is made with `depth: false`: three.js kept a depth buffer the size of the canvas for the last pass, a flat picture. Nothing with depth may be drawn straight to the canvas.
- The sheets for licence plates and farm names go through `squeeze` like the others. A new static canvas texture belongs there too; `gpumem.mjs` lists what is left as 'rgba8unorm ... target'.
- `gpumem.mjs spots` has to pass at all five places before a release. Vehicles at the Mildmay arena are at their limit (81 of 81 MB).

## v75: small phones look at one kind of thing after another
- An iPhone 13 Pro (Safari 27.2) stopped twice at the same moment, the first picture of the whole world, once holding about 600 MB and once 488. That picture adds only 12 MB, so one thing that breaks the graphics process is more likely than too much memory. Not proven.
- `oneByOne` in warm.js (with LESS, `?kinds=0` skips it): after the passes each material is drawn alone, its shader waited for, and drawn again. `Warm.part` names it (`=group/mesh attributes.number`), the stop report lists every step with times and memory.
- A stop during such a step puts the name into `hanover-leave` and the next start leaves that kind out, for this version only. If every kind passes alone and it still stops ('everything', 'own', 'turn'), it is the sum of them.

## v76: the blue Corolla
- Blue Streak Metallic (8T7), `0x175a8c` in `OWN` (traffic.js), compared with photos in the game's own daylight: a stronger blue turns purple in the picture. It replaces a grey-blue; about one Corolla in four.
- touch.mjs: the pad test lets go of the stick before its picture (it walked past the car), and logs every frame around the FSD press, which failed twice in 20 runs without a known cause.

## v77: a bare version for iPhones of the 12, 13 and 14 series
- v75 on a 13 Pro: every kind of thing passed alone, then the phone stopped with the whole world in the picture, at 483 and 533 MB, once after a few seconds of play. No single shader is the cause; whether it is memory, the work of one picture or the draws counted on the graphics chip is not known.
- `BARE` (LESS 3, core.js; `?lean=1&frail=3`): no grass, crops, river surfaces or mirrors, one tree in three, distant buildings to 1.3 km, five kinds of vehicle, 14 cars, 30 pictures a second at Low, about 410 MB. If it holds, add things back one at a time. If not, that phone is not supported.
- At most two pictures wait for the graphics chip with LESS (not on Androids: Chrome reports a finished picture late).
- The stop report says every second how many pictures were finished, how many wait and the longest wait. More than 3 s would be Safari's own limit for one job (Queue.mm).
- The trees are thinned after `landDone` (`T.trim`): the farms are laid out round all of them and the baked land is checked against that.

## v78
- **Disc golf in the Hanover Town Park** (`HOLES` in `discflight.js`, built in `civic.js`): nine tees and baskets from the course map on the town's sign, fitted to the aerial photo by the pavilion and four play areas (scale .656 m a pixel, within 2 m). Frame `TD` is world x and z. Two baskets and one tee stand a few metres inland of the map, because the game's bank is. Basket colour and the small tee signs are guessed.
- The pavilion's slab drooped at one corner: its `LEVEL` box must reach at least one 4 m ground cell past the slab.
- `gone()` clears buildings, `trees()` clears surveyed trees, but only inside a `ZONES` entry of the same frame.

## v79: disc golf can be played
- `discflight.js` holds the course and the flight (lift, drag, and a roll that depends on speed: right when fast, left when slow). It imports nothing, so node can run it. A full throw carries 97, 70 and 37 m with driver, midrange and putter; the white mark on the strength bar comes from `table()`, over level ground.
- `discgolf.js` is the round: `near()` in play.js offers it on foot at a tee, `Golf.step` replaces `walk`, `I.fire` is the throw (Space, mouse button, A, right trigger, the Throw button), use stops, view changes the disc. The river and roads cost a throw; trunks, walls, band and tray are hit in steps of 1/240 s; closer than 1.8 m a throw towards the basket drops in, because on a slope the disc met the band for ever.
- `tools/hanover/golfbot.js` plays whole rounds in seconds (its first line says how): 23 without errors, 26 to 33 with some, par is 30. `touch.mjs golf` tests touch and pad.

## v80: playing together
- Pause menu, "Play together": a room with a five-letter code, or a link with `?join=CODE`. `link.js` (`N`) is all the game loads for it; every hook asks `N.on` first. `net.js` is fetched when the panel is opened. `together.mjs` checks that nothing of it is loaded when playing alone.
- Server: the Space Flight rooms of the worker (`/sf/*`), unchanged. Only `rtc` messages are used, which it passes from any player to any other. It refuses players whose `PROTO` differs: change that when the messages change, not with every version. A room dies 45 minutes after it was made or last "started": `renew` starts and ends a race that nobody sees. The list the server sends right after somebody left still names them (`Z.left`).
- Each game simulates its own vehicle; the others' are Cars in `N.ghosts`, moved by `steer`: place, speed and turn rate of the last message carried on to this moment, corrected softly. Never call `step` on one. A vehicle somebody gets into is taken out of the other games (`took`), and one that was left can be taken over (`take`).
- Traffic: near another player (600 m) the first in the list leads. The others spawn nothing and `Tr.replay` puts real drivers on the roads the leader names. If the leader goes quiet, those drivers carry on by themselves.
- Clock, weather and traffic lights are the host's; anybody can change the first two. People on the sidewalks are not shared.
- Tests: `together.mjs` (two browsers, real server, about a minute and a half), `netbot.js` (one game, a pretended player over a bad line: smoothness).

## v81: parachutes in company
- `parachute.js`: `canopy()` makes one canopy, `spread` moves it, for the player's own and for each other player's (`sail` in net.js). It is made while they still fall, so that its material is ready when it opens.
- The state message has `a` (open, how far, bank, surge, which aeroplane) while somebody is under way to the ground. Older versions ignore it, so `PROTO` stays.
- A passenger who gets out of an aeroplane in the air jumps; if the pilot jumps, so do they.
- A parked vehicle another player took comes back to its stand (`away`) when its driver has another or has left, and nobody is near enough to see it.
- `?api=` is honoured on a local address only: in a link it would send players to somebody else's server.
- Test: `ONLY=jump node together.mjs`.

## v82: two houses that had been made up
- `homes.js`: 2701 and 2694 are now measured from photographs, 2734 is corrected (black, machines on the left side). Lawns, drives to the kerb, a street lamp and a staked tree; the bare lot now starts to their left. 2689 and 2676 are still made up.
- `plan.solid`: the walk beside the garage is a concrete slab with a side of its own, and the ground cover is cleared 13 m to each side. `plan.jw`: half the width of the joints in a drive.

## v83: Walmart after a new photograph
- Front: painted block in dark navy (`B`), no ribs and no grey foot, a thin dark cap instead of the blue one; the long west wall has no blue stripe. Gable light blue with flat shoulders and a white edge. Pickup bay: spark before the word. The second flagpole carries no flag.
- Lot: lamps 12 m with two floodlights at 7.6 m (`light` options `h`, `fl`), dark cart shelters without side boards or banners (`corral` option `open`), six Pickup signs on yellow posts, two yellow and four red.
- Not seen in the photograph, kept as they were: yellow lamp bases, garden centre, goods along the walls, ice and pop machines.

## v84: a 2013 Toyota RAV4
- `tools/hanover/build_rav4.py` -> `cars/rav4.bin`, on the machinery of `build_corolla.py` (whose lists of seams `FLUSH LIPS HOST PANES OPEN POCKET` and `write` are now open to other cars; the Corolla comes out byte for byte the same). It replaces the Hyundai Tucson everywhere: vehicle memory had no room for one more.
- The lines were read off four studio photographs whose cameras were solved together (34 points of a mirror-symmetric car, scaled by the wheelbase; 2 pixels off on average); drawn through the same cameras the outlines fall on the photographs. XLE: five broad spokes, roof rails, fog lamps, grey unpainted cladding (the regions in `CLAD`, a surface of their own 10 mm proud).
- Paints in `OWN` (traffic.js), black the most common. A black one stands behind the FJ Cruiser at the start, not on phones with little memory (`LEAN`). A player on an older version does not see it.
- cockpit.js: dash style 'rav4' (speedometer in the middle, framed vents beside the screen, two climate knobs, satin V in the wheel).
- `studio.mjs` works without Playwright: `cdp.mjs` speaks to Chrome directly.
- cars.js: models of fewer than 65,535 points keep their list of corners in 16 bits: about 4 MB less on a phone. A new model should stay below that.

## v85: the Corolla again, a white FJ Cruiser at the start

- `build_corolla.py`: the body was fitted to seven photographs with solved cameras (outlines and marked points, about 11 mm left over; before, the front corners were up to 7 cm short). The coefficients in `body0`, `NOSE`, `HALF`, `GLASSW`, `DECK`, `BT` come from that fit: change them only against photographs. Lamps, grille, intake, fog pocket, lip, badge and wing were traced onto the new skin.
- Side views alone hide how far shoulders fall away (boot lid 8 cm too low, no outline showed it): check with silver paint from above.
- The FJ parked at the start is white and the cars parked there are clean.

## v86: people in the cars, the roundabout as a ramp, corrections to the Corolla and the C10
- `src/riders.js`: the figures of the town (people.bin) sit in every driven vehicle near the camera (24 m on a phone, 48 m elsewhere): two seated clips (`SEATED` in `tools/hanover/people/clips.py`), hands that follow the wheel, glances, some passengers. Record slot 37 is 3 when such a figure is in the seat and hides the plain one that is part of the model. Farther away and in mirrors the plain one stays.
- The island of the roundabout is a hill (`HILL` in roundabout.js, `mound` in slabs.js: one profile for what is drawn and what is driven on). In the air a vehicle eases back to level (physics.js). `node ramp.mjs corvette` drives over it from all four sides and prints height, length and landing; steeper than this and cars land on their roofs.
- Corolla: the doors are one full curve (`DOOR`), the hollow under the windows is gone; badges are shapes with the maker's proportions (`glyph`, `badge`), the S is red.
- C10: the wheel houses in the box are domed pressings on a bolted flange (`tub`). It has wheel wells of its own, so it is not in `LINER` in cars.js.
- `node signroad.mjs` lists posts, signs, pumps and lamps that stand on a street. Anything placed in a straight frame along a bent street needs it. (Under .8 m is usually the parking strip, whose edge is drawn narrower than the road's width says.)
- Tyres: `scrub` (no note, from ordinary hard cornering) and `squeal` (only in a real slide) replace one steady 690 Hz tone.

## v87

- **Decks and stairs for people on foot** (`slabs.js` `deckAt`/`deckOn`, `play.js` `walk`): rectangles registered while a hand-made house is drawn (`h.tread`, `h.flight`, `h.steps` in `homekit.js`); the walker stands on the highest one no more than 0.42 m above the feet. Vehicles and the ground below know nothing of them. While on one, the house's collision boxes are ignored (they are rough and cover recessed porches), and the edges hold: `off()` in `walk` slides along them, last of all pushes. Footing reaches 3 cm past the line that holds, or rounding drops people at the edge. `soft`: 1 = a landing that ends at the wall, 2 = front steps.
- `h.flight` draws a real stair: sawn sides, risers, posts, rails. Roofed decks lie between walls: their stair starts from a landing in front.
- Only houses drawn at run time (`homes.js`, `crescent.js`) register these; the baked town's steps are still scenery.
- `node stairs.mjs` walks up and down behind every house of the street. Known: one front step on the street still cannot be climbed.
- **Wires came and went** because the clouds were painted over them: whatever writes no depth (wires, dust, smoke, rain) counts as sky in the `combine` pass (`post.js`). It is now laid over the sky *after* the clouds, by its alpha (the scene's colour there is already multiplied by it). Wires are also 1.5 pixels wide of the picture as drawn (`U.pix`), whatever its size, and fade by the square root of their coverage.

## v88

- Glass is back in every vehicle with a detailed driver (lost since v86). `data[o + 37]` in `cars.js` says how a vehicle is manned: 0 empty, .5 a figure from `riders.js`, 1 the model's own plain driver, 2 seen from the seat. The shader takes everything above 1.5 for "seen from the seat" (no glass, roof and dash cut open); v86 had used 3 for the figures. A new state must stay below 1.5.

## v89

- **1969 Camaro SS** (`camaro69`, replaces `hatch`) and **Amphicar** (`amphicar`, replaces `compact`): own models, `tools/hanover/build_camaro69.py`, `build_amphicar.py`. New cars replace old ones: the vehicle memory on phones is full.
- `SPEC.camaro69.loose` (`physics.js`): full steering and full throttle from slow keep the rear wheels spinning and the car pivots about its nose. `node donut.mjs` measures the seconds per turn with keys, controller and thumbs.
- `SPEC.amphicar.boat`: `Car.swim` floats and steers it by propeller; `BOAT` in `water.js` keeps the water out of the hull. `node boat.mjs` drives it in and out at several banks.
- **Parking lots are paved for a tyre** (`pavedAt > .2`): they had counted as grass.
- **Roofs** (`city.js` `roofAt`, `roofY`): what is well above the ground stands on the roof below it, on foot, on wheels or under a parachute. Hand-made shops used to have a collision box 9 m high whatever their height, an invisible wall above their roofs: `W.e`/`W.r` now come from the drawing. `Car.sink` lets a hard landing press the wheels below the roof before the springs answer. `node roofs.mjs`.
- **Fences fall** (`knock.js`): thin yard walls (chain link d < .12, boards .12) give way above an impact energy; `lay()` in `nearer()` bends whatever is drawn in the line of the fence, so nothing is rebuilt. Six stretches are remembered. TSL `If` needs an `Fn` round it, since `nearer` also runs outside one.
- **Campfire** (`campfire.js`): one instanced sheet for flames and embers in `post.over`; its light is a fourth colour in the signal-light list (`post.fires`, `sgD.w` = shines all round).
- **Drive-in cartoon** (`show.js`): drawn on a small canvas 12 (phone) to 18 times a second while the camera is within 900 m and the show is on (21:00 to 1:30); starts from the beginning for whoever arrives. The tune goes with the scenes (`note`).
- The dark patch under a vehicle (`contact.js`) is black by night: its grey was brighter than the unlit ground and every car seemed to float.
- `node lots.mjs mcdonalds` drives both lanes of the drive-thru, drawn after the aerial photo.

## v90

- **The 1969 Camaro can be driven.** The rules that make a donut (more push than grip, back tyres that let go when they spin, no straightening) held all the time, so with the keys it spun in 6 of 9 ordinary moves. They now follow `Car.wild` (physics.js), 0 to 1: it rises only with full lock and full gas held for more than half a circle, or after a tap of the handbrake below 32 km/h, and falls when either is let go. Otherwise it is a rear-driven car whose tail steps out a little; past `loose.tail` a torque eases it back. Other rear-driven cars have the same from 24 degrees on.
- `tools/hanover/tame.mjs`: twelve ordinary moves with the keys, paved and on grass (`WET=1` for rain), must end without a spin. Run it with `donut.mjs` after any change to tyres, engine or steering: each alone is easy to satisfy.
- Feet stay inside low cars and both light aeroplanes: `FLOOR` in riders.js, passed as a negative `eye[3]`, lifts whatever of a seated figure would be under the floor. A new low car needs a line there.
- together.mjs compares the shared aeroplane at equal times; it used to measure the delay between two questions.

## v91

- **The map reaches 5.1 km further west, to Formosa.** `tools/hanover/west.py` is east.py mirrored: new columns stand at the START of every row, `land()` works on grids turned round (u = -x). `FRAME=west` is a square of 25.6 km whose middle lies at (-3584, 1536), working files in `data/west`. Order: `fetch_west.py`, `west.py prep`, `FRAME=west lanes/maps.py`, `west.py frame`, `FRAME=west lanes/align_roads.py`, `lanes/west_lanes.py`, `west.py all`, `build_macro.py`, `build_map.py`, bake. **From now on west.py owns the game's map files.** By hand: `lanes/{edits,gone,added,moved,silos,porch}_west.json`; `moved` is [x, z, dx, dz].
- `macro` is 3264x2328 and the map picture 6528x4656: both sides must be multiples of 8, or phones fall back to an uncompressed texture.
- **Formosa** is built only where `core.WEST` reaches it. `formosa-main.js` (street), `formosa-public.js` (hall, recreation centre, apartments, creek, signs), `formosa-church.js` (church, grounds, rectory, convent, school, bell at 8, 12 and 18), `formosa-mill.js` and `formosa-brewery.js`. Frame names start with F and must be unique, or the game does not start. **Its south end is the 1960s on purpose**: do not correct mill and brewery to today's plant. Measured, seen and guessed parts are listed at the head of each file.
- **Inside the Formosa church**: `church.js` (loading, people, organ, candles), `churchplan.js` (walls, vault, galleries), `churchkit.js` (furniture), `churchart.js` (painting, glass). Built at run time beside the baked outside, so no bake; `?church=0` turns it off. It is drawn only with the camera inside or low in front of the doors. Columns, vault, altars, stations, organ and carpets follow photographs; the saints in the windows, some statues and the passage under the tower are guesses. A plaster skin stands behind the walls for the hairline gaps where pieces meet. Test: `node church.mjs` (`PHONE=1`; `HOLES=1` only looks for places where the sky shows, `SIZE=720`, `GRID=2.3`), `touch.mjs <out> church`, `ONLY=church node together.mjs -`.
- `looks.js`: wall, storeys and trim of ordinary houses by position (within 5 m). Material names are strings there, because houses.js imports it before city.js is ready.
- `kerb()` (formosa-church.js) and `drive()` (formosa-mill.js) find the road's edge themselves; only inside an item, because roads are not loaded when plots are laid out. `K.stone` code 5 is squared stone in courses.
- **Trees**: `reach()` hands the sorting pass only the stretches of each column of cells that the view or a shadow layer can touch; on phones the number found is then taken mod `MOST`. Its bounds must stay too wide. Whoever changes tree sizes, shadow layers or the map's edge must compare the lists with `?trees=all`.
- **Grass on phones**: blade models have two buckets, full and short (`CLUMP`, last number; `few()`). `?few=0` compares. The road mask is one record per stretch of road in 2 km squares.
- **Draw order**: 0 whole surfaces, .2 people, crops and signs, .25 trees and grass, .3 paving, .5 terrain. A new material with alphaTest or Discard belongs in `cutoutsLast`.
- **Building corners are 28 bytes**, packed by `dress()` and read by `undress()` (fast.js): colours 0 to 1, window heights to 16 m, the material kind in normal.w. Glass (10, 15) and signs (14) keep numbers in the colour; a new kind that does so must be added to both functions. Vehicle corners are 20 bytes, read through `corner(h)` in cars.js. Lamp light is read with `lampAt(place)`; `LM.tex` is an atlas.
- Phone shadow maps are 16 bit (5 cm steps along the light): do not make the shadow bias much smaller.
- **Roads**: `easeGrades` holds streets to 15 percent, so heights can differ from the survey on steep stretches. `signName` makes the name on signs, `raw` keeps the map's own for look-ups. `rowHouses` (city.js) turns long houses into rows with units; `STORES` lists long buildings that are not houses.
- **Traffic**: a driver's path is extended until 80 m or 13 pieces are known (`short()` in traffic.js); short pieces of road used to hide a red light.
- `P.left` is the car left last (never a plane); the maps and `goTo` use `mine()`, `P.home` stays the Model 3. A BLINK surface with a pale vertex colour is a clear lens that lights amber.
- `node paintground.mjs` lists stall marks that lie on grass (8 are known); `node frontsteps.mjs` walks up the front steps of the hand-made houses; `studio.mjs` uses `stubs.mjs`, where a new export that cars.js needs must be added.
- `node rush.mjs [phone]`: script time per picture on fixed fast drives. `APP=dir` for a control copy, `WHY=1` says what the slowest pictures did, `JSFLAGS=--jitless` for a computer without a compiler. Take old and new in turns.
- Ground tiles 10 or more tiles away are worked out in parts (`JOB` in field.js); the strip that a phone's field map needs next is gathered beforehand (`ahead` in grids.js).
- A mesh that fast.js marks `static` must have an identity matrix and must not swap buffers inside its geometry: the renderer no longer checks. Floors are found by 32 m squares (slabs.js): do not move a slab or mound after adding it.
- `Math.hypot` makes garbage in Chrome: use `Math.sqrt` in code that runs every picture.
- **Viper** (`viper`, 2008 SRT10 Coupe) replaces `sedan10`: `build_viper.py`, dials and wheel in `cabviper.js`. `SPEC.x.tops` holds a car's own gear steps; `loose` also lets the wheels spin on cars with ABS but no stability control (`elec === 1`); the `ten` engine is made from the V8 loops (`ten()` in audio.js). When reusing the Camaro toolkit, pass your own top line to `xz(SIDE, HS_, TOP)`.
- **Propellers of a boat** are parts 102 and 103 about the hubs in the header's `props`, turned by `b.prop` against each other. The Amphicar steers with its front wheels only, like the real one: do not steer it with the propellers.

## v92

- **The Viper's cabin** is all in `cabviper.js` (`cab()`); one line in cars.js hides the model's own interior from the seat. Keep 4 cm round the wheel rim, and nothing nearer than 20 cm to the eye (the camera's near plane is 12 cm).
- **Credits**: the title screen names OpenStreetMap, Overture and the two Open Government Licences (Ontario, Canada). They are conditions of the data: keep them. The full list is in CREDITS.md.
- **`bake.mjs --check` also starts the game as a phone**: a place whose random stream is used up differently on a phone puts its solids elsewhere, and the phone then refuses the baked map. Give positions a stream of their own (`grave` in formosa-church.js).
- FRAME=west tools count from the middle of their own square: coordinates read off the map must be moved first (`SET`, `PIN` in align_roads.py).

## v93

- D-pad up opens the map and closes it again, on foot and in everything but the jet, where it stays the smoke.

## v94

- **Gravel pit challenge** (`pit.js`, place in `pitplace.js`): only watches the vehicle, never changes how it drives; `G.hold` keeps it still during countdown and card. Air = no wheel down and gravity alone at work (`v.y` falling 7 to 13 m/s2), not from a roof, inside `BOX`. `GATES` were found by driving over the surveyed ground: change heights in the pit and they must be found again. `HANDICAP` evens out the classes: `node pit.mjs - tune`. Online: message kind `p` (`a`: o start planned, j joins, s score, q leaves), `r` names the run; online the clock is real time, alone it is game time. The flags are one mesh made at run time, not baked; board, drums and tyres are baked. The row of vehicles is `STAND`, put into `RIDES`.
- Bare gravel (class 10) grows weeds only in patches (`grass.js`: `cover()` and the herbs use the same noise).
- Test: `node pit.mjs [out] [solo phone two tune]`, `QS=raw=1` before baking. `spawn=` needs a road within 60 m or the game starts downtown: `3389,-2868` for the pit.
- `w.hang` (physics.js) is how far a wheel drops in the air: what its spring reaches, .15 m on quads. It was .25 m for everything, and cars stood on stilts.

## v95

- **High-voltage lines** (`power.js`, `data/power.json` from `tools/hanover/build_power.py`): two 500 kV lines from the Bruce, 230 kV, 115 kV on wooden frames, and the substation at (-330,-1790). Places, heights and sag come from the lidar, which shows every wire. Run `node lines.mjs` after any change to ground, roads or the data; it exits with 1 for its known leftovers: three spans over a field, one roof and four roadside poles.
- Bars and wires are ribbons at least 1.5 pixels wide that fade instead of thinning, without depth. They carry their own haze, because the haze pass has no distance for what stands before the sky. Towers within 150 m (phones 95) are solid too.
- The lidar took the wires for trees. `clearLines` fells them at start, before anything is laid out round trees.
- Tower legs are in `T.extra` and must not go through props, or the bake becomes stale. `struck()` is the test for aircraft only.
- `phonecost.mjs` and `stillflash.mjs` need the folder `tools/hanover/shots-map/wk` in a new worktree.
- Test loops that call `h.frame()` themselves must call `renderer._nodes.nodeFrame.update()` before each picture. Without it shadows and picture come apart whenever the loop runs ahead of the browser, and `drivflash.mjs` reported tower shadows blinking that never blink in play. `PICS=10,200` saves those pictures. A pressed button in `pit.mjs` is held until three pictures have passed.

## v96: the car radio

- `radio.js` plays the live stream of 101.7 The One in the vehicle one drives or rides in (not in planes, tractors, quads, on the Harley). On by default; key N or the pause menu, kept in `hanover-radio`. No controller button: all are taken.
- No media element: WebKit plays such a stream but hands the mixer silence (`createMediaElementSource`), and an iPhone ignores the element's volume. The MP3 frames are fetched and cut here and decoded 98 at a time by the browser; every piece is decoded with 10 frames before and 4 after and cut alike, so the seams are exact to the sample in Chrome and WebKit.
- The line is only open while it can be heard: closed 8 s after getting out, 20 s into a pause, at once when the page is hidden. After a failure it tries again after 4, 8, 16 ... 60 s and says nothing.
- The tests (`?test=1`) do not call the station; `&radio=1` turns it on: `node radio.mjs`, and `WK=1 node radio.mjs`, listen to what reaches the mixer.
- With the radio on, playing alone does contact a server: the station's. Nothing else does before "Play together".

## v97: the sleigh of Christmas Eve

- `sleigh.js`: on the real 24 and 25 December, at night in the game, a sleigh passes about every two minutes (`EVERY`), timed by the real clock so that all players in a room see it together. On other days nothing of it is built; `?sleigh=1` shows it, the tests leave it out. One mesh and one draw of sparks in `post.over`.

## v98: the TV tower and the masts

- `src/masts.js`, sources in `tools/hanover/masts_notes.md`: the 198 m TV tower near Formosa, seven smaller masts and a tower crane, one row each in `MASTS`. The lattice is one piece drawn many times (ribbons, with a solid version close by); beyond 0.6 to 1.5 km it is one ribbon per band of paint. Materials and shapes are shared with `power.js`; material 7 is a closed round shape (dishes).
- Solid parts are hidden per bar by their `mid` attribute, never per vertex.
- The lamps are drawn in `post.over` after the temporal pass, at a steady size in pixels and with nine depth samples, so they do not twinkle; `MS.clock` is their clock.
- `clearMasts` removes trees the lidar made out of masts. `mastHit` is the counterpart of `struck()`.
- The lidar's three "towers" of 126 to 145 m at (-4985,-3362), (-12867,-10924) and (-1345,-6999) are false returns in closed forest.

## v99: combines and harvesting

- `harvest.js` (models from `tools/hanover/build_combine.py`, 11 files in `cars/`): a combine is an ordinary car of physics.js plus a `rig` (head, auger, heaps, screen). Places are in `SITES`. Nothing loads until one is within 700 m. `?combine=0` switches it off.
- `cut.js` is a bit map of what has been cut (25 cm cells, 48 pages of 64 m, .4 MB). `mow()` cuts a quad, `cutAt` / `cutSoft` read it in shaders, `isCut` in scripts. It lasts for the session.
- `RIPE` in crops.js lists the field values that stand dry; `WAY` in harvest.js is the row direction of the four fields.
- `h.rs` in a model's header means rear steering. `c.ext` is a second collision box (the head). Lamps of such a vehicle sit on the roof (w = 2 in the headlight list in post.js).
- A mesh named 'cars' must place itself in its `positionNode`: its own matrix is ignored.
- Peers send five numbers (`tell` / `heard`); each game works out the other's cut from its movement.
- Tests: `combine.mjs [site ...]`, `touch.mjs - combine`, `ONLY=combine together.mjs`, `COMBINE=n` for drivflash.mjs and gpumem.mjs, `JSF=reapcost.js phonecost.mjs`. A new worktree needs `shots-memory/wk` (`swiftc -O wk.swift -o shots-memory/wk`) for `WK=1 safari.mjs`.
- Run calipers.py again after rebuilding the combine model; keep it below 65,535 points.

## v100: the insides of the three big stores

- `shop.js` life cycle and drawing, `shopkit.js` shelves, bins and counters, `shopplans.js` one plan per chain (Walmart, Independent, Food Basics), `shopfolk.js` people. The detail exists only near an entrance (62 m, phones 48 m); `S.show` in `stores.js` is the simple version seen from outside. `?shops=0` turns it off; BARE phones never load it.
- Goods, packages and signs are built by `node shop/build.mjs` (`tools/hanover/shop/`) into `data/shop*`. No copied artwork: every brand is invented.
- All goods are one mesh, sorted by shape and distance. Over `CAP`, `L.few` thins from nearer on; never drop goods, or shelves stand empty.
- `folk.js` owns `p.d`, `p.t`, `p.path`, `p.face`, `p.side`, `p.stuck`: people moved by another module need field names of their own (`shopfolk.js` uses `ta`, `da`, `track`, `aim`).
- `K(2).w` of a person: 1 sits in a closed car, 4 stands under store lamps (`indoors()`).
- `hideOutside` hides the groups in `OUT` round the render call only, when no window or door is in view. A new outdoor group belongs in that list.
- Pictures with a free camera must set `U.indoor` themselves (2.4 by day, .35 at night), or stores look dark by day and burnt out at night.
- Tests: `node shoptest.mjs` (`PHONE=1`), `SHOP=0|1|2 node gpumem.mjs`, `ONLY=shop node together.mjs`.

## v101: fishing

- `fishing.js` the game; `fishkinds.js` kinds, chances and the fight, imports nothing; `fishmesh.js` one mesh reshaped per kind; `rivers.js` names of the waters and dams. `near()` in play.js offers it on foot by water deep enough, after disc golf and the pit. It shares the touch set 'g' and `I.fire` with disc golf. The float drifts with `flowAt` (water.js). Records: `hanover-fish`.
- The mesh 'fish' must stay in the list of `settle()` (fast.js): its buffers are rewritten for each kind. Its normals come from the winding: turned inside out, the fish look dark in sunlight and glow underneath.
- `BARE` phones draw no river, so fishing lays its own sheet of water. Class `fl` is hidden until a plane has been flown: never use it for anything else.
- In `taa` things that move leave no flicker mark behind, or the rod draws copies of itself over glittering water.
- Test: `node fish.mjs [out] [fights touch pad keys kinds]` (`SPOT=x,z,yaw`). `H.Fish.show('pike', 80)` puts a fish into the hand.

## v102: the Hanover dam and four more, grain elevators, an earth station

- `dams.js` holds the levels and lines (`DAMS` = Durham, `FAR` = the rest: Hanover by the Town Park, Maple Hill, Ayton, two on the Rocky Saugeen). `SHEETS` are the slopes water runs down, `[metres below the crest, level, whiteness]`. `falls.js` draws them, `waterY` follows them and `current()` pushes whatever floats, so boats and swimmers go down and never up. A new dam needs an entry in `FAR` and one in `SHEETS`, its concrete in `country-dams.js` (Hanover's: `hanover-dam.js`), and a bake.
- `LANDS.push(put => ...)` shapes ground and water under a dam before anything is laid out.
- In the river mesh, a flow roughness above .885 means boiling white water. Natural riffles are capped at .88.
- `inTower(x, z)` in `power.js`: anything that places posts or bales asks it first.
- Real but not built: two small outlets of the Beatty Saugeen mill pond (18840,9634), Otter Creek weir (-8580,4677), a 1.2 m dam at (15456,-8279). Walkerton's Truax Dam was removed in 2019.
- `flowAt` exists twice: in `dams.js` (what a dam does to the surface, used by the mesh, imported there as `damFlow`) and in `water.js` (the current for whoever floats, dams included).
- **Steelwork** (`steelwork.js`): `works(name,x,z,r,fn)` builds bins, legs, spouts, catwalks and dishes at run time, not baked. Solid shapes within 230 m (130 on phones), silhouettes to 10 km (7 on phones). Bars share one buffer between ribbons and pipes. `worksHit` stops aircraft; posts and boxes stop cars.
- **Grain elevators and tall silos** (`elevators.js`), **earth station** (`earthstation.js`), **TV tower grounds** (`tvyard.js`): yards, sheds and cleared trees are baked `lot`s, so bake after a change. Heights and places come from lidar. Signs carry no company names.

## v103: hauling grain

- `haul.js` (wagons, unloading, scale, ticket, tally `hanover-grain`, net), `hitch.js` (drawbar physics: `Tow`, run inside the tractor's 200 Hz steps through `car.tow`), `haulplaces.js` (`POINTS`: two elevators, four farm bins; drawn at run time, not baked). harvest.js loads and calls them.
- F / A / Hitch hitches, U / X / Unload opens the gate. With the steering released in reverse, `drive` in haul.js straightens the wagon.
- The tractor is our own model: `build_tractor.py`; PIN in its header is the drawbar hole. Wagon, tongue and heaps: `build_combine.py`. Coarser heap levels must lie below the finer ones, or they cast dark patches on them.
- Peers send eight numbers for a wagon, five for a combine; an empty tail means unhitched.
- A pit and its scale lie on one line: move both together. Yards slope: lay flat things over the ground in small pieces.
- Tests: `haul.mjs [hitch turn back rough points loop long bump net]`, `touch.mjs - haul`, `ONLY=haul together.mjs`, `COMBINE=h0` for drivflash.mjs and gpumem.mjs. What a big store costs: `JSF=shopcost.js node phonecost.mjs`.

## v104: drive-thrus that work

- `drivelanes.js` holds the numbers of all nine lanes (path, order points, windows, floor height) for the builders, the game and the tests; change a lane only there, then bake and run `node tools/hanover/thru.mjs - lanes`. `thru()` and `hatchway()` in `strip.js` build boards and windows. `drivethru.js` is the exchange, the crew and the goods; orders are local, nothing goes over the net.
- `MENU` in `drivelanes.js` is the only list of what drive-thrus sell; `menuboards.js` draws it. A new item needs a picture in `ART`. `thru.mjs` picks items by position, so check it after a change.
- `GRIP` in `drivethru.js` holds the hand positions of the clip `garden` from `people.bin`; work it out again if people are rebuilt. `p.over` = 64 + clip + weight keeps an arm still in the clip's first picture.
- `thruqueue.js`: queue cars stay in `Tr.cars` with a made-up road piece (`d.thru`); `Tr.lane.hold/obs` are its two hooks. A car turns in only if the whole queue has room behind the window. `net.js` must skip `d.thru`. After changes: `thru.mjs - queue line` (`Queue.Q.force=1` makes everybody hungry).
- The big map has two pictures: `map.webp` for computers, `map_s.webp` (half the size) for phones, both from `build_map.py`. Unpacking the large one took 122 MB at once on a phone that is close to its limit. `tools/hanover/safmap.sh` measures the page while the map opens and closes.
- The starter in `index.html` keeps the files an update missed and asks only for those at the next start: `node tools/hanover/update.mjs` after any change to it.
- **`closeup.js`**: boards with words (`txt`) are drawn once more, large, when one stands before them: 4 at a time on a phone, 6 on a computer. `sign`, `blade` and a village sheet's `quad` tell it their boards by themselves; do not raise `ppm` or `big` only to make small words readable. A drawing must give the same picture when called again.
- The sign sheet is full: share draw functions between equal signs, and watch the bake output for "sign sheet full".
- Tests: `thru.mjs [prefix|-] [lanes play phone line queue two pics cars]`, MAX in ms, `QS=raw=1` before a bake.

### Also in v104: villages and cemeteries

- `neustadt.js` and `ayton.js` are drawn from street pictures. Their plots are OUTER, held only near the camera. `neustadt.js` exports kit helpers: striped, hood, rail, balcony, shutters, box1, basket, pot, over, quonset, mast.
- `graves.js` + `data/graves.bin` (built by `tools/hanover/build_graves.py`): stones detected in the aerial photo inside OSM cemetery outlines, drawn instanced through KIND in `farms.js`. Stones stay blank. Formosa is hand built. The skip list is in the script. The feet go deep on purpose: shadows start late near the ground, and shallow stones seem to float.
- `durham-fields.js`: frames DFS (soccer), DFP (play corner), DFL (Legion), DFC (cemetery board), DFB (pioneer cemetery). DSF belongs to `durham-south.js`.
- `height()` cannot be called while a plot is being defined; use a fixed floor number.
- Rebake after any plot edit before running tests. No phone or house numbers on signs.

## v105: baling hay

- `src/baler.js` (machine, work, bales, tally `hanover-bales`, net), `src/hay.js` (windrows and bales as drawn), `src/hayplaces.js` (the three fields; keep them clear of paddocks), `Pin` in `src/hitch.js` (ball joint at the drawbar). Models: `tools/hanover/build_baler.py`.
- Windrows use the cut map of the combines: `mow(..., got, swept)`. `swept` must be wider than the heap, or slivers stay behind.
- A bale is moved only by the player whose own machine touches it; the others get old and new place and let it glide. Machines of other players never push bales here. At most 30 bales; the oldest goes.
- Test with `node bale.mjs` (HAY=0..2), `ONLY=bale node together.mjs`, `node touch.mjs - bale`, `COMBINE=b0` for `drivflash` and `gpumem`.
- `haul.mjs` on real roads: one wagon wheel can be 22 cm in the ground for a moment (limit 20) when the parts run after one another; alone it passes.

## v106: animals

- `src/beasts.js` draws them (one draw per kind and level of detail, one material, joints from a storage buffer with this and the last pose; legs are worked out on the CPU from feet that stay where they stand), `src/herds.js` decides who is where and what they do. Shapes are tables in `tools/hanover/beasts/` (`build_beasts.py` and `kinds.py` write `data/beasts.bin`; `preview DIR` draws them).
- Where a farm animal wants to be follows from its number and `S.tod` alone, so two players see the same herd; reactions are local. No random numbers in `planOf`, `spot`, `lying`. `start()` must put a fresh animal where a watched one would be, including on its way to lie down.
- `src/herdplaces.js` is written by `node herdsites.mjs`, never by hand; it asks the running game (land class, crop, roads, buildings, trunks, water). `KEEP` in `herdsites.js` reads elevators, bins, combines, dams and cemeteries from their own files; after adding any, or changing land cover, roads or barns, run it again. `farms.js` puts the wire round the paddocks, `grass.js` keeps the grass in the two nearest short (`PENS`).
- Coat patterns, feathers and face marks are drawn in the shader from model coordinates and the animal's number. Cattle heads have a frame of their own in `kinds.py`: `H(a, d)`, a down the face from the poll, d towards the throat; if its origin or slope changes, change the same numbers in `beasts.js` (`face(...)`, the Hereford's eye patch, the tag's height). A coat name that does not exist draws magenta.
- The neck joint `JN[0]` decides whether an animal can graze: check the grazing pose after any change to neck or head.
- The sun's shadow bias swallows the last 60 cm above the ground: thin things that need a shadow there move their `castShadowPositionNode` half a metre towards the light.
- After changing animals: `node beasts.mjs [dbchs] [0|1|2]` (ten simulated minutes per herd, wild ones, deer crossings). `H.Herds.HD.all = 1` brings the wild ones out at any hour, `HD.on = false` removes all animals.
- When comparing costs of two versions, swap the order between runs: the second one can measure up to .3 ms dearer for no reason of its own.

## v107: harness racing

- `races.js` (always loaded, tiny) fetches `racenight.js` near the track; `racesim.js` and `racetrack.js` have no imports. Post times are in `POSTS`, 450 s apart (`SLOT`). Positions follow from `S.tod` and the date.
- After any change to `racesim.js` run `node racesim.mjs 300`; after changes to paths run `node race.mjs - probe` (nobody through anybody). Tests: `race.mjs`, `ONLY=race together.mjs`.
- `trotters.js` draws all teams; `Trot.take` hands them to the races. Shape: `build_trotter.py` writes `data/trotter.bin`.
- Riding uses the touch set `h`. Peers send `{k:'r'}`, checked in `hear()`.
- Horses' names are invented jokes; the later post times and that every day is race day are ours, the real track races on some Saturdays from 1:30 pm.
- Trees: `open()` in `trees.js` (leaves shrink away from the chase camera) must work on levels 0 and 1. Small trees change level inside that radius, and half a crown went in one picture.

## v108: canoes

- `paddle.js` is the small part that is always loaded (`SITES`); `canoe.js` (everything about canoes) and `riverlife.js` load near a canoe. `?canoe=0` turns it off.
- `Car.held` is the time in gear. A canoe in somebody's hands is `Car.carried`, and `overlap` skips it.
- The hole in the water (`PADDLE` in `water.js`) must match `hull()` in `build_canoe.py`. Uniforms that change every picture on static meshes must come from `fast.js`, or the river shows inside the hull.
- `people.js`: the extra live clips hold one picture each; add 64 in `p.over`, or the arm vanishes.
- `L.piers` in `riverlife.js` repeats the bridge columns of `bridge()` in `roads.js`: change both.
- Tests: `canoe.mjs [out|-] [sums river keys touch pad]`, `ONLY=canoe together.mjs`, `JSF=canoecost.js node phonecost.mjs`. In page scripts with `play=1`, set `P.on = true` or nobody walks.

## v109: storms and summer nights

- Sky events: uniforms in `skies.js` (`X`), run by `heaven.js`. `storm.js`, `fireflies.js` and `fireworks.js` load only when needed. Storm strokes and the firework programme are functions of seed and time, so two players agree; never use `Math.random` there.
- `?test=1` turns off sky events that come by themselves; `heaven=1` turns them on, `day=6` is Saturday, `north=1` gives the northern light.
- Flashes: at most 3 a second, and `X.calm` holds TAA and exposure still during one.
- The Saturday firework is invented, not a real Hanover event.
- Tests: `storm.mjs [out] [plan storm bow night mist flies show]`, `ONLY=storm together.mjs`, `touch.mjs - storm`. Cost: `JSF=stormcost.js` or `JSF=stormparts.js` with `phonecost.mjs`.

## v110: shopping

- `shopping.js` is the player's side and runs all tills (belt, scan, pay, slip, bags, mist, announcements). `shopfit.js` holds displays, racks and stands. `shopfolk.js` moves the people.
- Lines: `lane.who` is the order, `p.lined` means has really arrived, `shift(lane)` moves up those still walking. The player is in `who` as `B.me`; leave only through `quit()`. `floorPlan` opens the lane past each belt and keeps places at least .95 m apart.
- The Walmart's outer boxes reach into the room (t = .20 at the left, d = .6 at the pickup bay): inner walls must stand in front of them.
- Brands in `goods.mjs` are invented: check every new name against real ones. After a change run `node shop/build.mjs`.
- Tests: `node shopping.mjs` (`ONLY=0|1|2`, `PHONE=1`), `touch.mjs - shop` (`SHOP=n`), `JSF=shopinside.js node phonecost.mjs`.

## v118: dune buggy and wheelies

- `buggy` is a sand rail made by `build_atv.py`, driven by the rules for quads (`QUAD` in physics.js: `hang`, `stop` are its longer springs). It stands in the row at the gravel pit in place of the second utility quad. `SPEC.buggy.nos`: push, how long a bottle lasts and refills. It pushes only with a wheel on the ground. A on a controller, Shift, or the touch button `nos`, which also give full gas. In a run A stops the challenge only once the buggy stands still (`nosPit` in play.js).
- Wheelies (`Car.wheelie`, `QUAD.*.wheelie` = how steep, in radians): stick back, Shift, or the left thumb pulled down, with some gas. While it lasts the pitch is steered straight to the balance point, what the wheels do to it is taken out, the springs push along the ground's normal (along the body they braked and hopped), and yaw follows the stick because the front tyres are in the air. `c.up` is what the challenge counts.
- `b.rps` of a quad is how far the rider leans back, of the buggy how long the flames are; it travels to other players in the slot of the propeller. Part 119 are the flames, kind REV in a model with `flame`.
- Test: `node pit.mjs [out] machines`.

## v119: shaders that came late

- An iPhone stopped at 136 km/h, 11 m up in the buggy, with 650 MB held and less than a second after a normal picture ("unknown", no message). **Cause not known.** The same run in Safari's engine on a Mac (`JSF=buggysafari.js phonecost.mjs`: 18 laps, wild driving, new shaders, every graphics call checked by Metal) never stopped, and its graphics process stayed at 800 to 815 MB. Long freezes are not it: the last second was normal.
- Found on the way, in Safari: the first ride-on machine of a kind to come into view stopped the picture for 1.3 s, the first animal for 0.4 s. After loading, `helpers.js` now wakes one worker for a late shader (it goes after 20 idle seconds), and `warm.js` draws everything once more when all shaders are there, with one of each kind whose count is 0 (a count of 0 never reaches the chip). Now 0.04 and 0.01 s. Small phones do not get the second round.
- The stop report says how long before the end the last picture was sent and finished, and how many shaders were being built.
- Do not run WebKit with Metal's shader validation (`__XPC_MTL_SHADER_VALIDATION`): it resets the graphics chip for every program on the Mac. `__XPC_MTL_DEBUG_LAYER=1` alone is fine; its "Group Update Resources Failed" lines come from the sandbox.

## v120: small savings, no change to the picture
- See-through materials with `side: DoubleSide` are drawn twice by three.js, all backs and then all fronts. Everything flat (wires, towers, rain, smoke, dust, skids, contact shadows, painted marks) now says `forceSinglePass: true`; give it to every new one. Vehicle windows and store glass stay with two: there the order shows.
- `runs` (chunks.js): an instanced mesh whose list stays as it is, drawn in stretches that are in view and in reach (`_mergedDrawFirsts`, HANOVER PATCH). Used for distant wires and towers. `to` must not be less than the distance at which the shader has faded them out.
- `pieces` asks twelve neighbours at once before it asks each (`balls`), so a list handed to it must not change afterwards (one that does passes `most`).
- Measured in Safari's engine, five places, both orders: 1.4 to 2.8 % less per picture (`JSF=spots.js`, `APP=` for the other copy). Without the compiler 19.0 to 18.4 ms of script, one run each. `PROF=file` on cpu.mjs keeps the whole profile.
- Tried and left: joining the 54 to 92 small uploads and 23 submits of a picture. Twenty more of both cost 0.17 ms, so there is little to win.

## v121: less script without the compiler
- **Vehicles, trees, grass, crops and the mirrors' copies are marked `static` too** (`settled` in fast.js says when it is safe). three.js then no longer looks at their uniforms, textures and buffers. So on these meshes: uniforms only from `fast.js` (the shared group), no texture or buffer swapped after the first draw, and a list that changes is sent by hand (`R3.r._attributes.update`, as in `show` in cars.js). A per-object value would silently stay as it was. The vehicle one sits in (`own`) is not static: its cabin has screens.
- `pieces.js` looks through roads and poles in groups of eight (`balls`), `terrain.js` tests its squares without calls, three.js compares uniform blocks eight words a turn (HANOVER PATCH in `updateBinding`).
- Measured with `--jitless`, three runs each in turns, four places: 18.5 to 17.3, 19.3 to 17.6, 10.5 to 9.8, 13.9 to 12.6 ms of script. In Safari's engine with phone settings a whole picture takes as long as before.
- To check anything marked static: go away, change quality or size, come back, take a picture, call `refresh(6)`, draw 64 pictures with the clock standing still (the jitter repeats after 64), compare.

## v122: people and cars
- **Nobody stops a vehicle.** `startle.js`: `dodge` (notice, choose a side, run, leap at the last moment, or be bowled over), `tumble` (fall, dazed, get up, dust off, a sign to the driver), `stir` / `gawk` (whoever stands near turns round, one goes over). A bump takes 2 to 10 % of the speed by the vehicle's weight. How early somebody notices is `p.heed`; the horn, a car off the road and an earlier fright (`p.wary`) all help. About one in ten people run at by surprise is caught.
- **Slapstick, for all audiences**: no pain, no blood, nobody stays down. `guarded()` are never touched: children, whoever is with one or with a dog, older people, whoever mows. Keep both rules.
- Falls and gestures are not in `people.bin`: `python people/moves.py` writes `data/moves.bin` (56 kB) from key poses (`moves.py show out.png fall,dive` draws them). The first four (`FROZEN` in folk.js) play once and must not run on while they fade. While a person is in a sequence (`p.seq`) their hands are free (`p.held` keeps what they carried).
- A falling body needs room: `room` / `settle` turn it along a wall.
- Street life: both ways are looked at before crossing (`wait`), there must be time to get across (`clearRoad`), a raised hand for a driver who waits (`hail`), shop windows and shelter from rain (`stroll`), a hello or a word between two who meet (`meet`). Whoever leaves the sidewalk goes back the way they came (`p.spot`), or they cut through a corner of a shop.
- Players see only their own people; another player's car makes them jump here without slowing that car.
- Tests: `node people/knock.mjs` (must exit 0), `node people/check.mjs`, `node people/tumble.mjs out.jpg [speed] [heed]` for pictures.
- **Lost people**: a target exactly where somebody stood gave 0/0, and `avoid` handed the broken number on to whoever came near, until dozens were gone (old, also before v122). `move` now checks its result and notes the inputs in `F.lost`, which must stay empty: `node people/longdrive.mjs`, `node people/wild.mjs` (an hour in fast motion).

## v123: less script for each picture

Measured with the compiler off (`JSFLAGS=--jitless`, `tools/hanover/rush.mjs`), where script and not the graphics chip is the limit.

- **The short lane** (`_shortLane` in `vendor/three.webgpu.js`): a mesh marked `static` whose pass, geometry, material version and pipeline are the same as at its last draw goes straight to the draw call. So a static mesh must not have its material's settings, textures or numbers of its own changed without `userData.dirty`. `globalThis.HANOVER_LANE = false` turns it off for a comparison.
- **Shared numbers carry a version** (`nodeFrame.tick`, `look`, `updateSeen`): a block of uniforms is compared by version, not value by value. Shadow settings, the same few for every material, are read once per tick from one list.
- **Shadow layers leave out what throws no shadow** before looking at it (`project`), and so is anything hidden.
- **Roads** are looked up in flat 32 m cells (`cellAt` in `roads.js`); `paveSlow` is the old way and must give the same answer.
- **Trees**: the look at which kinds are in view is spread over about five pictures and works on the view as it was when it began. It may say yes too often, never no: `node tools/hanover/askcheck.mjs` must report 0 missing after any change to `ask`, `scan` or `one1`.
- **Finished blocks** go to the graphics chip in slices sized by measured speed (`PACE` in `fast.js`), and their bounds are worked out over several pictures (`marked` with `until`, which returns null for "call again"). A fixed slice of 393 KB took up to 55 ms without the compiler.
- Never keep a property called `at`, `fill` or the like on an array: `M.at || 0` found the built-in method, and the block came out without a single part.

## v124: every race has a result

In one race of forty a horse on the outside let the one inside go by while that one was held up behind it: both slowed to a stand, the field piled up behind them and the result, which waits for all eight, never came. `wait()` in `racesim.js`: whoever holds the other up drives on, and nobody waits below 11.6 m/s. After any change to how the drivers think: `node tools/hanover/racestuck.mjs` (exit 0) and `racesim.mjs` (times and odds).

## v125: Danny's Hotel, and what "unknown" means in a stop report
- `dannys.js`: the hotel on 7th Avenue, its lot and the mill's brown steel wall. Frame DH runs along the road, DNW along the wall. Outside only, with a plain sign. Frame names are shared by the whole game: `DW` is the drive-in's, and a second one of that name silently builds there. Search for `'XX'` before taking a name.
- The shop on the corner in Walkerton stood over both sidewalks: `front(..., { nv })` sets one front back from the row.
- **The reason in a stop report tells two things apart.** Safari's graphics process ended from outside (`kill -9` in a test, `lost` by memory on small iPhones): "destroyed". Work that came back from the graphics chip with an error: "unknown" (WebKit's Queue.mm; its watchdog of 3 s says the same). A full iPhone stopped v118 (buggy, in the air) and v122 (under the parachute) with "unknown", below the most each had held, so running out of memory as a whole is unlikely. **Cause still not known.**
- Not the cause: buffers let go while in use. In flight and under the parachute nothing is let go (0 of 3600 pictures); only a jump to another place does that. Each line of the report now gives how many buffers and pictures were made and let go in that second.
- `JSF=chutesafari.js phonecost.mjs` flies the jet over town, jumps and lands in Safari's engine along the run that stopped. It never did here.
