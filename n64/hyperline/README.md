# Hyperline 64

A fast time-trial racer for the Nintendo 64, in the spirit of Trackmania: twenty short tracks (14 to 28 seconds each) in six settings,
loops, jumps, wall rides, drifting, road blocks, some of them sliding, magnetic road, ice and boosts, an instant restart, and ghosts to chase.
Built with libdragon (preview branch) and Tiny3D. **Goal: a locked 60 frames per second.**

ROM: `hyperline-vN.z64`, N being the build number (build 1 is plain `hyperline.z64`). It needs a flash cart with 256 Kbit SRAM saves. **Target: an NTSC console with 8 MB (Expansion Pak).** 4 MB and PAL are not supported or tested.

![Screenshots](docs/screens.jpg)

## Playing

| Button | Does |
|---|---|
| Stick or D-pad | steer |
| A or R | gas |
| B | brake |
| tap B in a bend, gas held | drift: a clean slide turns tighter and keeps your speed |
| Z | the same drift on one button |
| B in the air | stop turning and level the car |
| L | restart the run at once |
| C-up | change camera |
| Start | pause |
| C-left, C-right (track list) | car paint |

Leaving the road ends the run and puts you straight back at the start. Landing on another piece of road is fine: short cuts are allowed,
as long as every gate is passed.

Medals: bronze, silver, gold, and author. One ghost drives at the pace of the next medal you need, the other is your best run.
Each gate shows the gap to your best, or to that medal until you have a time.

**Cups:** four tracks in a row on one clock. A fall or a restart costs the time already spent. Cups have medals too.

**2 players:** split screen, one above the other or side by side (OPTIONS > 2 PLAYER SPLIT), both on the road at once (the cars pass through each other). First to the finish wins the round.
Here leaving the road costs about a second and puts the car back at its last gate, already rolling.

**Paint:** medals are worth 1 (bronze) to 4 (author) points, and points open seven more colours for the car (`PAINT_AT` in `src/race.c`).

Sliding blocks move the same way in every run, counted from the start, so their timing can be learned.

**Widescreen:** the game draws for a 16:9 TV by default. Set the TV to stretch the picture to full width ("wide", "full"
or 16:9), not zoom. For a 4:3 TV change OPTIONS > SCREEN.

## The benchmark

Title screen > BENCHMARK. It drives ten of the tracks by itself and then switches parts of the picture off one by one
(about two and a half minutes), ending on one page to photograph. OPTIONS > BENCHMARK RESULTS shows it again.

- **FPS / MISS**: MISS counts frames that came late. The aim is 0 on every row.
- **CPU, GPU, MAX**: milliseconds per frame. There are 16.7 to spend. MAX is the slowest frame, AT M is where on the track.
- **VIEW**: how much of the full view distance was used, in percent. When frames get close to the limit the game shortens the view
  and simplifies distant road rather than drop a frame, so a low number means "held 60 by drawing less".
- **Bottom half**: one part removed at a time, plus raw fill and triangle speed. The top table's 2P rows are the split screen, in the layout chosen in OPTIONS. The blue line is PARTS APART, which
  makes the graphics chip finish each part before the next; that is slower in total, but shows what each part costs.

Emulators do not time the graphics chip like the real one does. Numbers from a real console are the only ones that count.

## Status

The autopilot finishes all twenty tracks, on the PC and with the console's own arithmetic in the gopher64 emulator.
On a real console: build 1 ran at 58.4 to 59.8 fps with almost no view distance. Build 5, with the world painted without a depth buffer, **missed no frame on ten tracks**
at 12.0 to 12.8 ms of graphics time, with the view at 7 to 54%. Build 7: no misses on eight single player tracks (12.4 to 13.5 ms, view 10 to 38%); 2 players 0 misses on FIRST GEAR and **2 on NIGHT SHIFT** (15.5 ms, view 1%).
Build 8 steers the view by the average frame instead of single slow ones, and draws lighter cars, ground and straight road; **not yet measured**.
One car costs about 3 ms. Two players at full view took 21 ms in build 5.

## Building

Needs `N64_INST` (libdragon preview) and `T3D_INST` (Tiny3D).

```
make                  # hyperline-vN.z64
make TEST=1           # hyperline_test.z64, for tools/shoot.sh (run after make, not at the same time)
tools/sim.sh check    # track geometry: gaps, crossings, clearance
tools/sim.sh laps     # the autopilot drives every track on the PC, same physics code
tools/sim.sh opt 9000 # recompute racing lines and author times into src/lines.c
```

`src/gen.c` comes from `tools/gen.py` (textures, fonts, car); sounds and music from `tools/audiogen.py`. Nothing is downloaded.

## Rules worth keeping

- Bump `BUILD` in `src/game.h` with every ROM handed out; it names the file and is printed on the benchmark page. Commit the new ROM,
  `git rm` the old one, and update the link in the PR.
- After any change to `src/phys.c` or `src/track.c`: run `tools/sim.sh check`, `opt`, `laps`, and bump `PHYS_VER` (it clears times and ghosts,
  which would otherwise be from a different game).
- Physics always step at 60 Hz. A late frame runs extra steps, so a slow console never slows the clock.
- One-cycle rendering only: no mipmaps, no two-cycle fog. Haze is baked into vertex colours or done in one blender pass.
- osd 512 tells the view control that frames take 1.65 times as long as in the emulator. That reproduced build 7's console view and triangle counts for 2 players.
- Look at scenery with osd 256, the short view a console ends up with. At the emulator's own view distance nothing pops and everything looks fine.
- **No Z-buffer for the world.** On the console a full-screen layer costs 1.0 ms without depth and 3.35 ms with it; an emulator shows no difference.
  The world is painted far to near (`world_draw`); only the player's car uses depth, in a cleared box around it.
  After changing scenery or tracks, run `tools/shoot.sh OUT "4 FIRST COUNT 0" 50` and read `SUM` in the log: it draws every place both ways and counts pixels that differ.
- `tools/shoot.sh OUT "6 0 0 0" 25` drives every autopilot lap with the console's arithmetic: the medal ghosts depend on it.
- Modes and textures that change often are recorded once as blocks; setting them up live cost 3 ms of CPU a frame.
- Two players share the world code but not the race loop: `race_duel` and `draw2` in `src/race.c`. Both cameras are worked out first,
  because the depth buffer can only be cleared before anything is drawn. `"8 TRACK STEP 0"` is a round between two autopilots; the second falls off at STEP.
- `tools/shoot.sh OUT "7 CUP 750 0" "70"` plays a whole cup by autopilot.
- Saves: 20 ghosts of 1600 bytes fill the cartridge's 32 KB. Another track means smaller ghosts.
- The picture is 320x240 in both screen modes; 16:9 only changes the projection.
