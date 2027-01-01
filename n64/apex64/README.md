# Apex 64

A Gran Turismo-style racing game for the Nintendo 64. `apex64-v15.z64` is the finished ROM (the number is the build): run it in an accurate
emulator (gopher64, ares) or from a flash cart. EEPROM 4K saves; needs the 8 MB Expansion Pak.

![Screenshots](docs/screens.jpg)

- 8 original cars, 7 circuits (park, alps, coast at sunset, city at night, Lake Louise, Seattle, Sauble Beach), 6 cars on track
- Career with a dealership, tuning shop and 11 events; single race; time trial; split-screen race for two players, with or without two rivals; replays with TV cameras
- Four-tyre combined-slip physics at 120 Hz, load transfer, FF/FR/MR/4WD, turbo lag, ABS/TCS/stability aids

**Saves** go to the cartridge's EEPROM, so no memory card is needed. If a flash cart does not detect it, set the save type to
EEPROM 4K; some older ones only write it to the SD card when Reset is pressed.
Records for the newer circuits and events sit at byte 384, outside eepfs, so saves from older builds still load (`save.c`).

**Controls:** stick or D-pad steer, A gas, B brake/reverse, Z handbrake, L/R shift (manual), C-up camera, C-down look back (R too with the automatic gearbox),
C-left put the car back on the road, Start pause. The second player uses controller socket 2.

## Tested on

Benchmark on a real N64 (NTSC, Expansion Pak, flash cart), six cars, limited by the graphics chip:

| fps | Hartfield | Alps | Coast | City |
|---|---|---|---|---|
| Build 2 | 18.4 | 15.7 | 15.1 | 13.6 |
| Build 4 | 22.9 | 18.7 | 18.1 | 17.4 |
| Build 5 | 23.0 | 19.8 | 19.1 | 18.3 |
| Build 8 | 25.3 | 22.0 | 21.6 | 20.8 |
| Build 9 | 27.2 | 23.0 | 23.1 | 22.0 |
| Build 10 | 27.0 | 22.4 | 23.2 | 22.0 |

Build 10 also: Lake Louise 25.2, Seattle 22.5, Sauble Beach 23.5, two players at Hartfield 23.7 (Build 9: 25.8, 22.5, 23.6, 24.1).
Build 10 draws the ground that was missing from the hillsides, which is what it lost at the Alps and Lake Louise.
In Build 9 at Hartfield (36.6 ms) the sky is worth 2.8, trees 2.6, instruments 1.8, reflections 1.6, five rivals 5.2.
What one thing was worth in Build 8, in ms of graphics chip per frame at Hartfield (39.2 in all; 30 fps needs under 33): sky 5.0, instruments 3.3,
reflections 2.0, 256 wide picture 1.9, ground colour 1.4, second depth buffer nothing, five rivals 6.6. Drawing only a quarter of
the picture still takes 33.7, so pixels alone are not the limit: set-up and triangles count as much.

Build 3 hung the graphics chip during the benchmark; Build 4 has completed it once. The gopher64 emulator shows 29-30 fps
because it charges nothing for drawing pixels.

**Crashes:** libdragon's crash screen frees the display's pictures; ours are not from malloc, so `surface_free` is wrapped (`gfx.c`), or the
screen stays black. The mixer stops the game when a channel is asked for more than its limit in `snd_init`, so `loop` in `audio.c` clamps.

**The RDP hang at Sauble Beach** (Builds 11 to 13 on a console, off the road at the first corner). A photograph of Build 13's crash page (`crash.c`,
shown before libdragon's) has the RDP stopped some 200 bytes after a `SYNC_FULL`. The RDP hangs if it is given more commands before a
`SYNC_FULL` is over. libdragon holds them back for that reason, but only until `DP_STATUS_BUSY` goes low, which can be too early.
`tools/libdragon.patch` makes `RSPQCmd_RdpSetBuffer` wait for the interrupt as well. No emulator has this hang; on the console it seems gone since.
Both libraries must be rebuilt after the patch: the shared RSP code moves, and tiny3d patches its own by address.

**Visibility:** `tools/pvs.c` works out at build time which materials of which sections can be seen from each section of road, and the game
skips the rest, hidden rivals included (`pvs_find` in `track.c`). It copies the fog distances, detail limits and camera height range from the
game: change them in both. `build/gen/pvs build/gen/trk/seattle.trk check 600` tries random places and reports anything wrongly missing.

**Memory:** the upper 4 MB holds three pictures and two depth buffers, each picture in a megabyte of its own, and the replay (`gfx.c`).

**Widescreen:** 16:9 is the default, with the television set to stretch the picture to full width. Options > Screen has 4:3.

## Frame rate and bug reports

Options > Diagnostics. The readout setting is saved and works in every screen.

- **Readout: FPS** shows the average over the last second and its longest frame. **Full** adds:
  CPU and GPU ms per frame (GPU is the whole graphics chip, RSP and RDP), RDP ms drawing / RDP ms occupied, where the CPU's
  time went, triangles, memory, and the place on the circuit. DRAW and HUD include time spent waiting for the graphics chip.
- **Benchmark** drives itself for about four minutes: each circuit, then Hartfield again with one thing changed per run, then two players,
  then once with every part timed apart. The results page is meant to be photographed. SLOW is the share of frames over 40 ms.
  RDP and BUSY come from hardware counters that emulators usually leave at 0.

If the game stops with a text screen (assertion, exception, RSP crash), photograph that too: it names the line at fault.

## Rendering rules

An emulator shows none of these going wrong.

- **One cycle per pixel everywhere.** rdpq silently switches to two cycles, half the fill rate, for any mipmap mode and for its
  own fog. So each chunk of track uses the texture size its distance calls for (`mat_key`), and fog is a plain blend with the fog colour.
- **Blending reads the picture back, so it costs about double.** The main band of clouds is mixed with the sky in the combiner, in
  one opaque pass (`build_sky`); only where clouds fade are they blended over it. Hill pictures are drawn no higher than their hills, and the
  flat ground under everything starts where the sky ends. It cannot go: hairline gaps between pieces of track show it now and then.
- **Instruments are drawn in three steps**: pictures, plain shapes, text. Between `txt_hold` and `txt_flush` text is only collected, then drawn
  one letter sheet at a time in one mode. Left to itself libdragon sets the mode, loads the sheet and draws a clear box for every label.
- **No fill mode during a frame.** Flat rectangles are drawn in the standard mode. Build 3 used fill mode for the ground
  and the map markers, and is the build that hung.
- **Nothing may wait.** CPU, RSP and RDP are meant to work side by side, up to a frame apart. `rdpq_clear_z` makes the RSP wait for
  the RDP to finish the previous frame, so `gfx_clear_z` alternates two depth buffers instead. `rspq_wait` belongs in loading code only.
  The stock queues are short (2 KB of commands, 64 KB of triangles, about 370 of them), which couples the three again; the patches below enlarge them.
- **Load each texture once per frame.** A change of texture or mode costs the RSP about 60 us, as much as 30 triangles. `track_draw`
  deals all pieces into lists per texture; sections rising out of the haze join them with a matrix of their own. Drawn one by
  one, as up to Build 4, they cost up to 4 ms more.
- **Neighbouring sections are drawn at different detail.** If one of them leaves out a ring of ground that the other has, a step opens and the sky
  shows through the hillside. `trackgen.py` leaves a ring out only where the ground moves less than `tol` at either end. Three more ways to see through a hill, all
  handled there: two roads' land must overlap inside a bend (`LAP`) and hang a skirt from the cut edge (`SKIRT`), and a twisted patch must turn
  each of its two triangles to the sky by itself, or the back-face cull removes it. Looking from above is no test: cast rays from the driver's seat.
- **Pieces are not free either**: splitting the track finer, to skip what is off screen, cost as much as it saved.
- **Cars are sent in groups that can be seen** from the camera's direction and distance (`facing` in `tools/cargen.py`).
- **No lens narrower than 30 degrees.** The zoom multiplies coordinates, and large pieces of road overflow 16 bits and vanish.
- **Two players draw everything twice**, so each half (`view` in `race.c`) has half the sight, coarser detail and simpler cars. All of it hangs on
  `view.split`: alone, the same triangles are drawn as before the mode existed. Check that with a `MEAN` comparison after touching it.
- To compare two versions, use `osd` 2: the clock then advances by the same step every frame, so both draw identical pictures,
  and the log gets a `MEAN` line with microseconds per part (order: `PROF` numbers).
- To check, run a test scene with `osd` 4 (libdragon's RDP validator) and log a frame with `rdpq_debug_log`.

## Building

Needs libdragon (preview branch, built against 39d0d609), tiny3d (62e0695b), Python 3 with numpy and Pillow, and the Inter
fonts in `/usr/share/fonts/opentype/inter`. Apply `tools/libdragon.patch` and `tools/tiny3d.patch` (longer queues, and the `SYNC_FULL` wait) and build both again:
the two must agree on the size, so never apply just one.

    export N64_INST=/opt/libdragon T3D_INST=/path/to/tiny3d
    make -j4              # apex64-vN.z64, N being BUILD in src/game.h
    make TEST=1           # apex64_test.z64, boots into a scene chosen by tools/shoot.sh
    tools/sim.sh fuzz     # a maniac driving every car on every track: revs and positions must stay in range
    tools/sim.sh laps     # physics and AI on the PC: every car round every track in under a second

To add a circuit: a theme and control points in `trackgen.py` (landmarks in `landmarks()`), panorama, facades and reflection map in
`texgen.py`, a row in `TRACKS` (`track.c`, `look` picks the textures), `NTRACKS`, and a row in `tools/sim.c`.

There are no binary assets: `tools/` generates every car, circuit, texture, sound and song.

| | |
|---|---|
| `tools/cargen.py` `trackgen.py` | car bodies and circuits, 3 and 2 detail levels, baked light, triangle strips (`meshlib.py`) |
| `tools/texgen.py` `audiogen.py` | textures, skins' reflection maps, panoramas; engines, effects, four songs |
| `src/phys.c` `road.c` `ai.c` `specs.c` | simulation, no rendering; also compiled by `tools/sim.c` |
| `src/track.c` `car.c` `fx.c` `gfx.c` | drawing |
| `src/diag.c` | frame timing, readout, benchmark |
| `src/race.c` `menu.c` `hud.c` `audio.c` `save.c` | the game around it |

The text is set in Inter (SIL Open Font License). Cars, makers and sponsors are fictional.
