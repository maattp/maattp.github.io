# Hanover

A realistic 1:1 open world of Hanover, Ontario and 11 km around it. Chrome or Safari with WebGPU (Mac, and iPhone in landscape); tuned for an M4 Max, developed on an M2 Pro.
Summer. Drive any vehicle, fly from the real airport, walk. Everything is written from scratch: no code from Auto.

## Frame of reference
Metres, x east, z south, y elevation. Origin UTM 17N (497713, 4888721) = 44.1517, -81.0286. `HALF` = 11264. Heightfield 5632^2 at 4 m.
Vehicles: nose at -z, x right, origin on the ground midway between axles.

## Modules (`src/`)
core (shared uniforms `U`, state `S`, loaders) · ground (CPU height/class) · terrain (CDLOD mesh) · sky, clouds · water · roads (graph `R`, `roadAt`, `surface`) · airport ·
city (buildings, material kinds `K`) · houses (period styles) · trees (GPU-culled models and impostors) · grass (scatter engine: blades, flowers, forest floor; `flatten(x, z, r)` presses plants down) · crops (rows, bales, `cropGround` tint used by terrain) · props (poles, wires, signs, lamps, lamp-light map) · cars (instanced renderer) · physics · traffic · play (player, camera, HUD, pause menu) · pad, touch (controller and on-screen controls; keyboard, pad and touch all fill `I` in play.js, one-off actions go through `act`) · audio · post (AO, haze, night light, temporal upscale, bloom, grade) · main (boot and loop)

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
- Far shadow layers are drawn 18% oversize and only every 3rd/6th frame; a turning view must not force them all to redraw at once (`Cascades`).
- `contact.js` draws the dark patch under each vehicle; without it cars look as if they hover. The chase camera has its own vertical spring, so the body is seen to dive and squat.
- From the driver's seat a vehicle's own pillars, roof and glass are cut away and `cockpit.js` draws them. Its mirrors are traced in the shader (own flank, six nearest vehicles as boxes, a road map drawn on the CPU); nothing is rendered twice.
- `PHONE` (core.js, `?phone=1` to force) picks smaller textures, shadows and plant ranges. `meter.js` shows the frame rate and lowers the resolution when frames are slow.
- Vendored three.js carries two edits marked `HANOVER PATCH` (three.nodes.js, three.webgpu.js); reapply them on any upgrade.

## Checking (from `tools/hanover/`)
`node corner.mjs` steady cornering · `node hill.mjs` undriven cars on a slope · `node pan.mjs` frame time while turning the view · `node flash.mjs dir x,z,yaw,speed` then `flash.py dir` finds things that blink · `node quick.mjs` frame time (`JSFLAGS=--jitless` for a Chrome without its compiler)

`node shot.mjs out "x,z,up,yaw,pitch,tod"` headless pictures · `node hview.mjs out era n` houses from the street · `node play.mjs out foot drive fly climb night` the game itself · `node park.mjs out model...` vehicles · `node drive.mjs` physics, flight and traffic numbers · `node quad.mjs` quads: places, fields, ditches · `node revlamp.mjs` reverse and brake lamps while driving · `node cabview.mjs out car...` the driver's seat with traffic in the mirrors, and the turn signals · `node prof.mjs` frame cost.
`node touch.mjs out [title touch pad shell keys]` plays by real touch events, a pretend controller and the keyboard, and asserts (`LOOK=1` adds night and dusk)
Look at the pictures. Run one Chrome per task; timings are only valid with nothing else on the GPU.

## Data (`tools/hanover/`)
Order: fetch_*.py, build_buildings.py, build_ground.py (also airport), build_trees.py, pack_city.py, build_surfaces.py (after pack_city), build_land.py, build_flow.py, build_groundtex.py, build_noise.py; plants: fetch_plants.py, build_foliage.py, build_herbs.py, grow_trees.py, build_fields.py; vehicles with build_cars.py, then floor_pans.py, then lamps.py (working lamps from a table of outlines read off ortho.py; `lampcheck.py` fails when a side or level of detail lacks one), then cabins.py (windscreen, eye point and door mirrors for the driver's seat), quads with build_atv.py (parts 105 bars, 110..118 rider, 130..134 suspension). 
Farm lanes and country roads (`lanes/`, after build_surfaces.py): lanes/align_roads.py moves rural centrelines onto the photo, then build_surfaces.py, clear_roads.py, clear_phantoms.py (`lanes/gone.json`: map buildings that are not in the photo), add_buildings.py (`lanes/added.json`), lanes/build_lanes.py (finds everything, 40 min; `w` = only tidy and write), build_land.py, build_fields.py, lanes/reshape.py (heights under moved roads and steep lanes, trees). Corrections by hand go into `lanes/edits.json` (`add`, `del`, `cut`), never into lanes.json.gz. `node lanedrive.mjs 40` drives lanes in and out and scans all of them for walls, trunks and steps.
Raw data is gitignored in `data/`.
