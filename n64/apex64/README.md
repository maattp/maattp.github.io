# Apex 64

A Gran Turismo-style racing game for the Nintendo 64. `apex64.z64` is the finished ROM: run it in an accurate
emulator (gopher64, ares) or from a flash cart. EEPROM 4K saves; no Expansion Pak needed.

![Screenshots](docs/screens.jpg)

- 8 original cars, 4 circuits (park, alps, coast at sunset, city at night), 6 cars on track
- Career with a dealership, tuning shop and 8 events; single race; time trial; replays with TV cameras
- Four-tyre combined-slip physics at 120 Hz, load transfer, FF/FR/MR/4WD, turbo lag, ABS/TCS/stability aids

**Saves** go to the cartridge's EEPROM, so no memory card is needed. If a flash cart does not detect it, set the save type to
EEPROM 4K; some older ones only write it to the SD card when Reset is pressed.

**Controls:** stick or D-pad steer, A gas, B brake/reverse, Z handbrake, L/R shift (manual), C-up camera, C-down look back,
C-left put the car back on the road, Start pause.

## Tested on

gopher64 only (with and without the Expansion Pak). **It has not been run on a real console.** In emulated time a six-car
start averages 26-29 fps depending on the circuit, with single frames up to 53 ms; a lone car holds 30. The emulator charges
nothing for drawing pixels (the benchmark's quarter-size picture is no faster), so a console will be slower than that.

## Frame rate and bug reports

Options > Diagnostics. The readout setting is saved and works in every screen.

- **Readout: FPS** shows the average over the last second and its longest frame. **Full** adds:
  CPU and GPU ms per frame (GPU is the whole graphics chip, RSP and RDP), RDP ms drawing / RDP ms occupied, where the CPU's
  time went, triangles, memory, and the place on the circuit. DRAW and HUD include time spent waiting for the graphics chip.
- **Benchmark** drives itself for about two minutes: each circuit, then Hartfield again with one thing switched off per run,
  then once with every part timed apart. The results page is meant to be photographed. SLOW is the share of frames over 40 ms.
  RDP and BUSY come from hardware counters that emulators usually leave at 0.

If the game stops with a text screen (assertion, exception, RSP crash), photograph that too: it names the line at fault.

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
| `src/diag.c` | frame timing, readout, benchmark |
| `src/race.c` `menu.c` `hud.c` `audio.c` `save.c` | the game around it |

The text is set in Inter (SIL Open Font License). Cars, makers and sponsors are fictional.
