# Apex 64

A Gran Turismo-style racing game for the Nintendo 64. `apex64.z64` is the finished ROM: run it in an accurate
emulator (gopher64, ares) or from a flash cart. EEPROM 4K saves; no Expansion Pak needed.

![Screenshots](docs/screens.jpg)

- 8 original cars, 4 circuits (park, alps, coast at sunset, city at night), 6 cars on track
- Career with a dealership, tuning shop and 8 events; single race; time trial; replays with TV cameras
- Four-tyre combined-slip physics at 120 Hz, load transfer, FF/FR/MR/4WD, turbo lag, ABS/TCS/stability aids

**Controls:** stick or D-pad steer, A gas, B brake/reverse, Z handbrake, L/R shift (manual), C-up camera, C-down look back,
C-left put the car back on the road, Start pause.

## Tested on

gopher64 only (with and without the Expansion Pak). **It has not been run on a real console.** The frame rate is about
30 fps in emulated time, dipping to about 27 in the sections measured; real RDP timing may differ.

## Building

Needs libdragon (preview branch, built against 39d0d609), tiny3d (62e0695b), Python 3 with numpy and Pillow, and the Inter
fonts in `/usr/share/fonts/opentype/inter`.

    export N64_INST=/opt/libdragon T3D_INST=/path/to/tiny3d
    make -j4              # apex64.z64
    make TEST=1           # apex64_test.z64, boots into a scene chosen by tools/shoot.sh
    tools/sim.sh laps     # physics and AI on the PC: every car round every track in under a second

There are no binary assets: `tools/` generates every car, circuit, texture, sound and song.

| | |
|---|---|
| `tools/cargen.py` `trackgen.py` | car bodies and circuits, 3 and 2 detail levels, baked light, triangle strips (`meshlib.py`) |
| `tools/texgen.py` `audiogen.py` | textures, skins' reflection maps, panoramas; engines, effects, four songs |
| `src/phys.c` `road.c` `ai.c` `specs.c` | simulation, no rendering; also compiled by `tools/sim.c` |
| `src/track.c` `car.c` `fx.c` `gfx.c` | drawing |
| `src/race.c` `menu.c` `hud.c` `audio.c` `save.c` | the game around it |

The text is set in Inter (SIL Open Font License). Cars, makers and sponsors are fictional.
