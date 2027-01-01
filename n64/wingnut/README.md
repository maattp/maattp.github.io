# Wingnut 64

A kart racer for the Nintendo 64 in the modern style: jumps with tricks, gliders, roads that climb walls and roll upside down, drifts with
three stages of sparks, slipstreams, twelve kinds of item, two cups, and battles on courses with several floors. 1 to 4 players on one screen.
Built with libdragon (preview branch) and Tiny3D. **Goal: a locked 30 frames per second, with any number of players.**

ROM: `wingnut-vN.z64`, N being the build number. It saves to 4 Kbit EEPROM. **Target: an NTSC console with 8 MB (Expansion Pak).** 4 MB and PAL are not supported or tested.

![Screenshots](docs/screens.jpg)

## Playing

| Button | Does |
|---|---|
| Stick or D-pad | steer; in the air under a glider, forward dives and back floats |
| A | gas |
| B | brake, reverse |
| R | hop; hold it while steering to drift, let go for a boost (blue, orange, pink sparks) |
| R just before or after take-off, glider jumps too | trick, for a boost on landing |
| Z or L | use the item. Hold to trail hubcaps, an oil slick or a barrel behind the kart as a shield; stick forward or back aims the throw |
| C-up or C-down | look back |
| Start | pause |

Also: press gas on the "1" of the countdown for a rocket start; holding it from the "3" stalls the kart. Driving behind somebody for a while gives a slipstream. Nuts on the road make the kart a little faster, up to ten.

**Modes:** Grand Prix (two cups of four tracks), VS race, Battle, Time trial. Three speeds: 50cc, 100cc, 150cc. C-left and C-right on the track page set how many rivals race.
Left and right on the title screen set the number of players. Two players share the screen top and bottom or side by side (OPTIONS); three and four get a quarter each.
With three or four players a race has 6 karts unless you ask for more.

**Tracks:** every one but Cloudtop Circuit has a short cut behind a jump: look for a dirt track with a wooden ramp and something hanging across it, hit the ramp at speed and it saves one to six seconds; miss it and you are set back on the road. The short cuts are not on the map. Rings lead the way through the glides, with arrows where the way turns, and give a boost.

**Items:** names show when you get one. LIGHTNING makes everybody else small, a SUPER STAR makes you untouchable, a BUBBLE SHIELD takes one hit, a PAINT BOMB covers the screens of those in front. In battles every item pops balloons. When something of yours hits somebody, you are told who.

| | |
|---|---|
| Sunflower Run | farm country, a first jump and glide |
| Coconut Cove | beach and a sea cave |
| Copper Canyon | bridges over a canyon, a mine |
| Neon Nights | night city with a road up the walls |
| Frostbite Pass | ice, a tunnel, the longest glide |
| Mossy Ruins | jungle and temples |
| Magma Works | a factory over lava, steeply banked |
| Cloudtop Circuit | in the sky, with a full roll; two laps |

**Battle courses:** three balloons each, two and a half minutes, then sudden death: the boxes refill faster and the last one with a balloon wins. When you are out you watch the others; A changes whom.

| | |
|---|---|
| Block Party | four coloured forts in the sky, with bridges between their middle floors and between their tops, and a tower in the middle |
| Stacked Deck | three floors: under the deck, on it, and on the roof, with a hole in the middle to drop through |
| Crater Plaza | a sunken square |
| Rooftops | the city from above |

**Widescreen:** the game draws for a 16:9 TV by default. Set the TV to stretch the picture to full width ("wide", "full"
or 16:9), not zoom. For a 4:3 TV change OPTIONS > SCREEN.

## Frame rate and the benchmark

OPTIONS > SHOW FPS puts the frame rate on screen, or a full readout (processor, graphics chip, detail). Title screen > BENCHMARK drives all eight tracks, then 2, 3 and 4 players and
battles, then switches parts of the picture off one by one, about three and a half minutes, and ends on one page to photograph. OPTIONS > BENCHMARK RESULTS shows it again.

- **FPS / MISS**: MISS counts frames that came late. The aim is 0 on every row.
- **CPU, GPU, MAX**: milliseconds per frame; there are 33.3 to spend. MAX is the slowest frame, AT M is where on the track.
- **VIEW**: how much of the full detail was used, in percent. When frames get slow the game draws less far and simpler (the governor in `src/diag.c`) rather than late.
- **Bottom**: the graphics time with one part removed, raw fill and triangle speed, and each part timed apart.

The benchmark moves the karts the same distance every frame and, from build 4 on, always starts from the same throw of the dice, so that builds can be compared. (Before that, whether other karts were in front of the camera was luck, and that alone moved a row by milliseconds.)
GPU is counted from the start of the frame, so it includes the time the graphics chip waits for the game to move on, about 8 ms in the benchmark and less in play; RDP is its real work. FULL VIEW is the first track at full detail with the governor off. Emulators do not time the graphics chip like the real one does: only numbers from a real console count.

Build 7 on the console, the first with tall land along the road: 30 fps and MISS 0 everywhere except 4 players on Neon Nights, 28.7 fps and MISS 7 (GPU 34.9, RDP 34.6). VIEW fell from 21-70% in build 5 to 13-49% with one player, and ROAD rose from 11.4 to 16.0 ms though hardly more triangles were sent.
Our guess, to be settled by build 9's numbers: triangles that reach past the camera or far outside the picture have to be cut up by the chip. `tools/cost.sh` counts them ("cut"; "vain" are those that then show nothing), and before build 9 it did not, so it missed this. Build 9 fits the ground to the picture instead of drawing a grid around the camera, and lowers the land for 2 to 4 players: 39-53 cut per frame with 4 players, against 58-76 in build 6.

## Building

Needs `N64_INST` (libdragon preview, commit 39d0d609, with `tools/libdragon.patch`) and `T3D_INST` (Tiny3D, commit 62e0695b, with `tools/tiny3d.patch`).

```
make                  # wingnut-vN.z64
make TEST=1           # wingnut_test.z64, for tools/shoot.sh (not at the same time as make)
tools/sim.sh check    # track geometry: tight bends, crossings, clearance
tools/sim.sh race     # eight drivers race every track at every speed on the PC, same code as the console
tools/sim.sh battle 0 5
tools/sim.sh map OUT.png
tools/cost.sh 5 1 .5    # track, views, detail: what is sent to the graphics chip and how much of it shows, counted on the PC
tools/shoot.sh OUT "3 103 900 16 4" "12 20" 61    # screenshots from the gopher64 emulator; the script's first lines explain the numbers
tools/strict.sh OUT wingnut-vN.z64 "30"             # the same from ares, which stops on the maths errors a real console stops on
```

Nothing is downloaded: textures, faces, fonts, karts and icons come from `tools/gen.py`, the sounds from `tools/audiogen.py`. The music is written note by note in `tools/songs.py` and played by `tools/music.py` with FluidSynth and the recorded instruments of FluidR3 GM (Frank Wen and others, MIT licence): `apt-get install fluidsynth fluid-soundfont-gm`.

## Rules worth keeping

- Bump `BUILD` in `src/game.h` with every ROM handed out; it names the file and is printed on the title and the benchmark page. Commit the new ROM,
  `git rm` the old one, and update the link in the PR.
- The ends of a side road are placed by `merge()` and `level()` in `track.c`: in a lane of the main road, pointing along it, at its height and tilt. The control points only choose where (`a`, `b`) and from which side, so end the curve at a shallow angle. `tools/shoot.sh OUT "5 TRACK -75 16 1" "6.4 7.2 8"` drives through the join.
- A drift starts with a hop, so a computer driver that gives up drifts early looks as if it bounces. `calm` in `ai.c` keeps them apart.
- gopher64 lets a division by zero pass; a console stops. Build 1 crashed at power-on that way. So boot every ROM in ares (`tools/strict.sh`) before handing it over, and keep `-ftrapping-math`: without it the compiler divides ahead of the check.
- After touching `data.c`, `track.c`, `kart.c`, `items.c`, `ai.c` or `race.c` run `tools/sim.sh check`, `race` and `battle 0 5`. Those files know nothing of libdragon, on purpose.
- After touching anything a race uses, drive both cups to the podium: `tools/shoot.sh OUT "4 0 1800 528 1" "60 130"` and `"4 1 1800 528 3"`, and look for `CUP DONE` in the log.
  It is the only test that reaches the last lap of a race, the results and the podium; it found a crash nothing else did.
- The world steps at 60 Hz, twice a frame. A late frame runs more steps, so a slow console never slows the clock.
- Triangles are what the graphics time goes on, not pixels. Build 3 sent about 3100 a frame to show 700. So the CPU, which idles half the time, now leaves out what cannot show: road and scenery are kept in `Piece`s that know the planes of their triangles (`world.c`), and karts have a list of triangles for each of 8 ways of looking at them, made by `tools/gen.py` with `tools/vis.c`. Neither may change a pixel. `tools/cost.sh` counts triangles by what they belong to and can write a picture.
- Speed has to be felt, not only driven: in `cam_step` the view widens and drops with the kart's real speed (so 150cc looks faster than 50cc); `chunk_posts` puts posts and lamps at the edge of the road every 6 m (1 and 2 players, near only, 10 to 13% of the triangles with one player); `fx.c` draws streaks at the edge of the picture in a boost; `snd.c` adds wind.
- The governor in `diag.c` holds the whole frame under about 30 ms. Going a little over costs nothing by itself: with three pictures a frame may take twice as long now and then before one is missed (build 2 had peaks of 42 ms and no miss).
- Karts have four levels of detail, road and scenery two or three, all chosen per view, and the distances shrink with more players.
- One-cycle rendering only: no mipmaps, no two-cycle fog. Haze is the blender and the shade alpha.
- A full-screen layer costs 1.0 ms without the depth buffer and 3.35 ms with it on a real console; an emulator shows no difference. Sky and ground are drawn without.
- Modes, textures and the sky are recorded once as blocks; pieces and karts are sent directly, since what is sent changes with the camera.
- The sound needs at least 33 ms ready at every picture, so keep the five buffers (`snd_init`, `snd_update`). Up to build 5 there were three, the music had a gap in every frame, and only a real console let anybody hear it.
- A track has to run through a place, not across a plain. `land_plan` in `world.c` raises something from both edges of every road (corn, canyon, street fronts, snow banks, overgrown rock, lava rock), lowers it where karts come flying in, and keeps it out of other roads; `scene_prop` then stands on it. It hides the distance, so it costs little more than it saves. With 3 and 4 players check `tools/cost.sh TRACK 4 0` (lowest detail, where the console really runs): there is nothing spare.
- A trick is one flat turn (`pose_kart`), and always runs to its end. Up to build 9 no player ever saw it: pictures come once per two game steps, and the turn only began for a trick exactly one step old. Anything drawn from an event must compare with the last picture, not count steps. `FILM=0 tools/cost.sh 1 1 1 1 OUT` draws a player's trick picture by picture (FILM: how many jumps to let pass first).
- `tools/cost.sh TRACK 0 1` looks for scenery, walls and cliffs standing in a road. Only the ramps of jumps ("sign", 2 m from the middle) may be listed. Run it after touching a track or `world.c`.
- A short cut opens with a gap `cut` metres in (`Branch`), a ramp, pads and a box that `track_build` places by itself. `tools/sim.sh cuts` times one kart by the road and by the short cut: the short cut has to win by a second or more in every class, without walls or falls. If it lands in a bend, move `cut`.
- Music is stereo and takes two mixer channels, `CH_MUS` and the one after it.
- One symbol, one meaning, also by colour at 20 pixels: bolt is lightning, star is invincible, blue cans are boost, red is what explodes. Anything that animates in a race counts with `anim_no`, which stands still in a pause, not with `frame_no`.
- A boost pad that works both ways feels wrong. In battles there are only lanes, on bridges, and each boosts one way.
- A sound channel must not play faster than its limit in `snd_init`, or the console stops.
- Ramps in the battle courses have their own texture (`tx_ramp`, blue arrows that point uphill). Nothing else there is blue on white; keep it so, or they vanish into the floor again.
- Battle courses are text in `data.c`: heights, ramps and things, and decks above the ground. `arena_h` needs to know how high the one asking is, since a tile with a deck has two floors.
- Keep text and gauges 20 pixels from the sides and 15 from top and bottom: TVs crop.

## Benchmark on a real N64 (NTSC, 8 MB)

**Build 5:** 30 fps, no missed frame in all 14 rows. View detail, build 2 in brackets: Sunflower 64% (47), Coconut 66 (43), Copper 34 (9), Neon 21 (9), Frostbite 66 (6), Mossy 39 (5), Magma 40 (4), Cloudtop 70 (3), 2 players 15 (2), 3 players 12 (1), 4 players 4 (1), 4P Neon 1 (1), battle 97 (68), 4P battle 2 (1). GPU 27 to 29 ms with one player, 29 with 2 and 3, 31 to 32 with 4; RDP 20 to 22, 22 to 23, 26 to 29. Full view on Sunflower takes 28.1 ms.

**Build 2:** 
30 fps and no missed frame in all 14 rows. GPU ms, average / worst, and view detail: one player 23.7-27.6 / 38.7, 3-47%; 2 players 29.9 / 34.9, 2%; 3 players 27.8 / 33.6, 1%; 4 players 30.4 / 38.0, 1%; 4P Neon 32.1 / 38.9, 1%; battle 22.6 / 40.9, 68%; 4P battle 32.3 / 42.4, 1%. There is next to nothing spare with 4 players (a frame has 33.3 ms), and most rows get there on the lowest detail. 1000 triangles cost 10.1 ms, four full-screen layers 7.5, with Z 16.9.
