# Grave Shift

A first-person round-based zombies game for the Nintendo 64, set in a closed-down railway station at sunset.
`graveshift-vN.z64` is the finished ROM. **It needs the Expansion Pak** and saves to EEPROM 4K.

![Screenshots](docs/screens.jpg)

![Battle](docs/duel.jpg)

![High Line](docs/line.jpg)

- One map in six areas (waiting hall, platform, café, office, engine shed, yard) behind shutters you pay to open
- 12 guns, each with an overcharged version; wall guns, the Lost Property mystery box, grenades, a knife
- 5 perk machines, a power switch, the Overcharger, boarded windows to repair, 5 power-ups
- **Two players:** zombies together on a split screen, with last stand and revives; two to four controllers
- **Battle:** one against one on a split screen, or alone against the computer, with five styles and two maps of its own (Roundhouse, and Signal Hill for sniping)
- **High Line:** alone on a catwalk over a freight yard with a sniper rifle and a pistol, against raiders who storm it from cover to cover, up the ladders and off a passing train; endless waves
- **Night Express:** hold an open wagon at the back of a moving train, for points
- **Shooting Range:** Gun Run (60 seconds, a new gun every 5 hits) and free practice with every gun
- A hunt at round 5 and every 6 after it, with hounds among the zombies, and the Stationmaster from round 8, every fourth round

**Saves:** if the flash cart does not detect it, set the save type to EEPROM 4K. The version is in the ROM's file name, so a
flash cart that names saves after the ROM starts a new save with each version.

## Controls

LA is the A button on the left pad, RB the B button on the right pad, and so on.

| | Two controllers | One controller |
|---|---|---|
| Move / look | left stick / right stick | D-pad / stick |
| Aim / fire | **left Z / right Z** | L / Z |
| Reload | RB | A |
| Swap gun | RA | B |
| Use, buy, repair | LA | A |
| Knife | LB | C down |
| Grenade | right Start | C left |
| Pause | left Start | Start |
| Sprint | push the left stick fully forward | walk forward |

One controller is held by the left and middle grips: the left hand has the D-pad and L, the right hand the stick and Z, and the right thumb
reaches over for the rest.

With two controllers nothing needs the C buttons, D-pad, L or R: with a hand on each middle grip they are out of reach. Keep it that way.
A left button costs steering for a moment and a right one costs aiming, so each job sits on the hand that is not busy when it is wanted, and
the more frequent ones are on the easier button: B on the right pad, A on the left. While LA is held at a window you can turn round, shoot and reload.
The left thumb leaves the stick for the knife, so the player keeps moving for up to a second while LB is pressed. There is no jump or crouch.
Port 1 is the left hand; Options > Swap controllers reverses them. In menus A, B and the sticks work on either pad.
With two players each can have one pad or two, in any mix: Two Players > Controllers picks the split (2 + 2, 2 + 1, 1 + 2, 1 + 1) from the pads
plugged in, handed out in the order of the ports. Against a computer opponent both pads are player 1's.
Look speed, aim help and inverted look are in Options too.

## Frame rate and bug reports

- **Options > Show FPS:** FPS shows the average over the last second. Full adds CPU, GPU and RDP milliseconds, where the CPU's
  time went, triangles, the area and memory.
- **Benchmark** on the title screen runs for about two minutes: four areas, a crowd of 20, three split-screen scenes (co-op and both battle
  maps), then the platform again with one thing switched off per run. FLAT SCENERY is the map without textures. The results page is meant to be photographed. MAX is the longest frame in ms. RDP and USE come from
  hardware counters that emulators leave at 0.

If the game stops with a text screen, photograph that too: it names the line at fault.

**Balancing High Line:** the `line` mode of `tools/shoot.sh` with act 12 plays whole runs without drawing, with a made-up player of three strengths, and prints
time, damage, shots, climbers and grenades for each wave. Aim for runs of 4 to 8 minutes, ending around wave 4 for the weakest and 5 or later for the better ones, and
for at least 5 seconds between full health and the end. Act 9 checks that every waypoint can be reached and how much each piece of cover hides; act 14 looks at one thing at a time (a climber, a marksman, the upgrades).
Nothing on the screen explains the raiders, on purpose: each kind has its colour, and lasers, a glint and sounds do the warning.

## Building

Needs libdragon (preview branch, built against 39d0d609), tiny3d (62e0695b), Python 3 with numpy, scipy and Pillow, and the Inter fonts
in `/usr/share/fonts/opentype/inter`.

    export N64_INST=/opt/libdragon T3D_INST=/path/to/tiny3d
    make -j4              # graveshift-vN.z64, N being BUILD in src/game.h
    make TEST=1           # graveshift_test.z64, boots into a scene chosen by tools/shoot.sh

`tools/shoot.sh` takes screenshots in an emulator; its `sim` mode plays rounds without drawing. `stuck` and `chase` check that every zombie finds
its way to the player; run them after any change to the walking grid, `think` or `node_follow`. Flag 4 runs the RDP validator; keep it free of warnings, because printing many of them trips libdragon's 200 ms
RSP watchdog and looks like a crash.

There are no binary assets: `tools/` generates every model, texture, sound and tune.

| | |
|---|---|
| `tools/mapgen.py` with `station.py` `arena.py` `hill.py` `line.py` | the maps (`twice.py` has the helpers for the two symmetrical battle maps): geometry, baked light, rooms and openings, collision, walking grid |
| `tools/vis.c` | which parts of the map, and which parts of the sky, can be seen from each half-metre square, run by `mapgen.py` |
| `tools/gunvis.c` | which triangles of a gun can ever be seen, run by `gungen.py`; it copies the movements in `weapon_draw`, so change both together |
| `tools/zombiegen.py` `gungen.py` `texgen.py` `audiogen.py` | zombies and their animation, guns, textures and fonts, sounds and music |
| `src/world.c` | drawing the map room by room, collision, the way to the player |
| `src/zombie.c` `weapon.c` `player.c` | enemies, guns, movement, controls and aim help |
| `src/game.c` | rounds, doors, machines, power-ups |
| `src/range.c` `train.c` | Shooting Range, Night Express |
| `src/line.c` | High Line: the raiders, how they advance, waves, upgrades, the train. Its waypoints, cover, roof vents and ladders belong to the layout in `tools/line.py` |
| `src/duo.c` | two players: whose turn it is, pads, the body the other one sees, co-op rules |
| `src/duel.c` | the battle mode: shields, damage, pickups, styles, the computer opponent, results |
| `tools/soldiergen.py` | that body: upper half and legs are animated apart and joined at the hips |
| `src/diag.c` | frame timing, readout, benchmark |

**Visibility table:** a change to `tools/mapgen.py` or `tools/vis.c` rebuilds the maps, which takes about 4 minutes. Afterwards run the `hide` mode of
`tools/shoot.sh`: it draws random views with and without the table and reports pictures that differ. Single stray pixels are expected, holes are not.

**Two players:** `pl`, `wp`, `in`, `cam` and `my` always belong to the current player, and `ply(i)` swaps them, so the code that looks after "the player"
serves both. Anything else that is per player goes in `Mine`, never in a static. With one player nothing is swapped. The world is simulated once and drawn
twice (`view_set`); use `view`, not the screen size, for anything drawn inside a player's half. 2D drawing switches perspective off and `view_set` puts it
back. Test with `coop` in `tools/shoot.sh`; about 1 MB of memory is left while two play.

**Battle:** one map is in memory at a time. `world_use` swaps them, and `lv` points at the tables of the current one; `CELL`, `SOLID` and the like in
`map_gen.h` are the station's only. Going back to the menu must put the station back. Against the computer there is one view, so nothing may depend on
player 2 having been drawn (`gfx_look` works out where they aim). Test with `duel` in `tools/shoot.sh`, and run `hide` with each map.

**Comparing benchmarks:** frames wait for the TV, so a change of half a millisecond can show up as 1.5 ms or as nothing, and two builds that do the same
work differ by up to 5% in a row. Compare `cpu=` and its parts as well as `ms=`, and do not trust one build: a debug print was once enough to hide or make
a "slowdown". Sound costs 1.5 to 3 ms of processor time.

**What the graphics chip costs** (real N64, v11 benchmark, `USE`): about 6 ms a frame, plus 12.3 µs a triangle, plus 0.058 µs a pixel drawn or hidden.
That gives eight one-player scenes to within 2 ms. v13 on the console: co-op crowd 53.4 ms (52 predicted), Roundhouse 44.1 (47), Signal Hill 36.8 (45), so
split screen costs the same or less. Textures cost next to nothing (FLAT SCENERY 30.4 against 31.0): what counts is triangles and pixels drawn twice. `bench` with flag 512 in `tools/shoot.sh` counts both. Tiny triangles
cost too, so anything that can be far away needs a light version: guns have a flat outline (`gunNf.msh`) for more than 10 m.

**Films:** `tools/film.sh OUT SECONDS "play 9.5 0 9.3 180 0 0 6 0 0 17"` has the game play itself through two make-believe pads (`src/demo.c`, test build only)
and records it, then `tools/film.py OUT film.mp4` adds the two controllers underneath, moving as the log says they did. Run `node tools/film/pads.mjs` once first: it
draws the controllers.

**Joins:** where a tall panel meets a shorter one, both need a corner at the same spot, or hairline slits flicker along the edge (`riser_side` in `tools/mapgen.py`).

**Crashes on the console** (open): v3 crashed twice on a real N64, never in the emulator: on the results page after some minutes, and
right after Start (PC and RA both 0). The cause is unproven. v4 removes two suspects, compressed sound (unpacked through a buffer on the
stack) and USB logging, and adds a crash page (`src/crash.c`) that fits on one photo: registers, stack, and where each chip was last
writing. Keep the ELF of every release, its addresses are needed to read that page. `loop` in `tools/shoot.sh` starts and quits shifts.

**Command queue:** libdragon's default queue of graphics commands (two 2 KB halves) fills in the middle of a frame, and then the CPU stands still
until the graphics chip catches up. Apply `tools/libdragon-queue.patch` (two 32 KB halves) to libdragon and `make install` before building.

**Flat things on walls** (signs, posters, gun outlines, bullet marks) are 1-2 cm off the wall, closer than the depth buffer can tell apart.
Draw them with `mnear` / `BL_WALL` (see `near_matrix` in `world.c`), or they flicker.

**Difficulty:** `fight` in `tools/shoot.sh` plays one round over and over with a player who turns at a human pace, backs off and can die. The same
round varies from 5 to 80 hits taken, so compare several fights. After a blow the player has half a second in which other zombies cannot hurt them
(the Stationmaster can); without it a crowd killed from full health in under 0.3 s.

**What a frame costs on the console** (v10 benchmark, one player): the graphics chip is the limit, not the processor. Its time is close to
**12 microseconds for each triangle drawn plus 0.065 for each pixel**: that gives 35 ms for the platform (34.7 measured), 43.5 for the crowd of 20
(42.4) and 26 for the hall (28.4). One triangle costs as much as 180 pixels, so leave out specks and parts nobody can see before worrying about size.
To count both, run `bench` in `tools/shoot.sh` with flag 512 and the first row as y: the log gets `COST` lines for each row and stage, and `CMAT`
lines for each material of the map.

**Drawing laws**, learned on a real console by Apex 64: every pixel in one RDP cycle, so no hardware mipmaps (`world.c` picks a
texture size by distance) and no fog together with antialiasing or blending; fill mode only to clear the screen at the start of a frame.
The map is cut into 6 x 5 m sections, split again by the way each surface faces, so sections out of view and walls seen from behind
are never sent to the graphics chip.

The text is set in Inter (SIL Open Font License). Names are fictional.
