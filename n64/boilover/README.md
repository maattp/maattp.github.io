# Boilover 64

A co-op kitchen scramble for 1 to 4 players on the Nintendo 64. `boilover-v4.z64` is the finished ROM (the number is the build): run it
in an accurate emulator (gopher64, ares) or from a flash cart. EEPROM 4K saves; needs the 8 MB Expansion Pak. NTSC.

![Screenshots](docs/screens.jpg)

- **Cook together:** 12 kitchens, 1 to 4 players, with CPU helper chefs for empty places if you want them. Alone you run two chefs and swap between them
- **Versus:** 3 mirrored kitchens, one against one or two against two. Both sides get the same orders. CPU chefs fill a missing side
- Chop, boil, fry, plate, serve, wash up. 11 dishes: salads, soups, burgers, fish and chips
- Kitchens that misbehave: a road through the middle, conveyor belts, ice, floating halves, fire vents, a gap to throw food across
- 8 chefs, a tune for each setting that hurries up for the last 30 seconds, all sounds made by `tools/audiogen.py`

## Controls

| | |
|---|---|
| Stick or D-pad | walk |
| A | pick up, put down, serve |
| B at a board or sink | chop or wash: one press, and the chef carries on until moved |
| B holding food | throw it, to a chef, a board or a pot |
| B holding the extinguisher | spray while held |
| B with empty hands | shout |
| Z or R | dash |
| C or L | swap chef (playing alone) |
| Start | pause, start over, options |

Serve the oldest order first and the tip grows to x4. A lost order costs 15 points and the streak. Food left on the heat is ready
(OK), then warns (!), then catches fire ten seconds after it was ready. One star opens the next kitchen; Options can open all of them.

**Widescreen:** 16:9 is the default, with the television set to stretch the picture to full width. Options has 4:3.

**Saves** go to the cartridge's EEPROM. If a flash cart does not detect it, set the save type to EEPROM 4K.

## Frame rate and bug reports

Options > Show FPS: **FPS**, or **FULL** with CPU and GPU ms and where the time went. **Benchmark** on the title screen plays six kitchens
with four CPU chefs, then the busiest with one thing left out at a time, in about two minutes. Its page is meant to be photographed.
If the game stops with a text screen, photograph that too: it names the line at fault.

On a real N64 (NTSC, Expansion Pak, flash cart), four chefs:

| fps | Diner | Ship | Street | Ice | Lava | Space |
|---|---|---|---|---|---|---|
| Build 1 | 40.4 | 41.8 | 37.7 | 42.3 | 38.7 | 36.0 |
| Build 3 | 59.8 | 59.7 | 59.8 | 58.2 | 49.1 | 46.3 |

Since Build 2 the room is drawn once and kept (`room_keep_begin` in `gfx.c`); ROOM THE OLD WAY still gives 36.4 in Build 3. Build 2 stopped with a black screen partway through the benchmark; Build 3 finished it.
In Build 3 the RDP idled while the CPU did rules and sound (NO ROOM: 10.8 ms of work in a 19.1 ms picture), so Build 4 sends the room first. Build 4 has not run on a console yet. Emulators charge little or nothing for pixels.
The rules always run at 60 steps a second, so a slow frame never slows the game.

## Rules for changes

- **Everything from `n64/apex64` and its relatives applies:** one cycle per pixel, no fill mode, no waiting for the RDP inside a frame, no lens under 30 degrees, no flat thing exactly on another.
- **The room is only what the camera can see.** `tools/thin.py` leaves out every triangle hidden in all positions of the moving parts. So the camera must not move, turn or zoom; change `camera()` in `tools/levels.py` and rebuild instead.
- **Each picture starts with `rdpq_fence`.** Build 1 waited for the RDP there, because clearing the depth does; Build 2 did not, and is the build that stopped. Don't remove it without a run on a console.
- **Send the room first** (`draw_room`), before the rules and the sound, and send its tiles live, not as recorded blocks: a change of block makes the RSP wait for the RDP, and the sound waits with it.
- **Depth is only put back where something was drawn.** `gfx_push` marks the tiles a model can reach, `gfx_reach` being its radius (.8; cars 2.1). After adding anything larger run `play` in every kitchen with flag 16384: it must say 0 pixels wrong.
- **The error pages are ours** (`crash.c`, through `--wrap`). libdragon's begin by closing the display, which went wrong once the pictures had moved to the upper 4 MB, so a hang showed only black. Flags 2048 and 4096 in `tools/shoot.sh` bring them up. The benchmark also saves its row, and the title page names it after a power cycle.
- **Run every ROM in ares too** (`tools/strict.sh`), with the benchmark at full length, and keep `-ftrapping-math`.
- **The room is a picture.** Floor, counters and scenery that stand still are drawn once per kitchen into a picture with its depth; both are copied in at the start of a frame. Nothing in them can be animated: whatever moves belongs in a group of its own or in `draw.c`. Flat things on the floor test the depth, so counters hide them. To check a change, compare `still` scenes with flags 1024 and 1536 in `tools/shoot.sh`: they must match to the pixel.
- **Triangles are the budget.** Moving things and kitchens are built with `LOD` .65; only the lobby uses the full chefs (`hchef*`).
- **`src/sim.c` and `src/bot.c` know nothing of the console.** `tools/sim.sh` plays them on a PC with CPU chefs. After changing rules or kitchens run `tools/levels.py check`, `tools/sim.sh`, then `tools/stars.sh`, which works out what a star costs.
- **One CPU chef plans per step**: a plan is the most expensive thing the game does on the processor.
- Kitchens are text in `tools/levels.py`. A build stops if a station cannot be reached or a dish cannot be made.

## Building

Needs libdragon (preview branch, built against 39d0d609), tiny3d (62e0695b), Python 3 with numpy and Pillow, and the Inter font in
`/usr/share/fonts`. Apply `tools/libdragon.patch` and `tools/tiny3d.patch` (longer queues) and build both again; never apply just one.

    export N64_INST=/opt/libdragon T3D_INST=/path/to/tiny3d
    make -j4              # boilover-vN.z64, N being BUILD in src/game.h
    make TEST=1           # boilover_test.z64, boots into a scene chosen by tools/shoot.sh
    tools/sim.sh -1 0 3   # every kitchen, 2 to 4 CPU chefs, 3 rounds each, about 10 s

No art or sound files: `models.py`, `levels.py`, `texgen.py` and `audiogen.py` in `tools/` make all of it. The display font is
[Lilita One](https://fonts.google.com/specimen/Lilita+One) by Juan Montoreano (SIL Open Font License).
