# Working on Hanover on a machine without a graphics chip (Claude Code cloud container)
Learned while making v59 on 4 cores, 15 GB, no GPU. The game needs WebGPU with 26 sampled textures in a stage; it can be made to run on the processor. Good for looking at things and for checking that nothing throws; **frame times say nothing about a real graphics chip**, they only compare two copies of the game.

## What to use for what
| Question | Tool | Time |
|---|---|---|
| Handling, springs, braking, cost of physics.js | `node bench.mjs [car...]` (`COST=1`): Node only, real `physics.js` on a stub track | seconds |
| How a vehicle or a wheel looks | `node studio.mjs out.jpg "script"`: the real `cars.js` without the world; the script drives `ST` (studio.html) and calls `await shot()` | 5 to 20 s |
| What vehicles cost to draw | `node studio.mjs - "$(cat studio_perf.js)"` | 25 s |
| The game itself | `shot.mjs` with `SCENES` as below | 75 s to start, then about 1 s a picture at 960 x 540 |

All take `APP=` another copy. For before and after: `git worktree add --detach /tmp/x/base <commit>`, `APP=/tmp/x/base/apps/hanover`, and `git worktree remove` at the end.

## Setup
```
cd tools/hanover
. cpunode/setup.sh /tmp/x/gpu                          # sets CHROME, CHROMEFLAGS, BOOT, MAX in this shell; again in every new one
sh cpunode/fast.sh ../../apps/hanover /tmp/x/fast      # copy without the building of all shaders
APP=/tmp/x/fast W=960 H=540 QS="quality=medium&people=0&raw=tex&play=1" SCENES=cpunode/drive.scenes.js node shot.mjs /tmp/x/pic
```
Run it in the background and read the output; a scenes file is blocks that start with `//--name`, each the body of an async function; one that returns `__pic()` is saved as `pic_name.jpg`.

## Why each oddity is there
- **SwiftShader** (what the ready-made Chromium uses) gives 16 textures a stage, the ground wants 26. **Lavapipe** (`/opt/lavapipe`, already installed) gives 48.
- Chrome refuses WebGPU on any software driver but SwiftShader ("No available adapters"), and one that calls itself an integrated chip as well. `cpunode/shim.c` hands everything on to lavapipe and only reports SwiftShader's numbers (0x1AE0, 0xC0DE, type CPU).
- `/opt/pw-browsers/.../chrome` is a wrapper script that chooses its own driver. `setup.sh` copies the real browser beside it (345 MB) and deletes its SwiftShader so that only the shim is found.
- As root Chrome stops at once and silently without `--no-sandbox`; `shot.mjs` then waits for ever. Only open our own pages with it.
- **`raw=tex` is a must**: the game's texture compression on the graphics chip never finishes on lavapipe. The page hangs without a message, all cores busy.
- **warm.js** builds every shader before the start: more than 15 minutes here. `fast.sh` leaves it out; then a thing's first picture is slow. Check the untouched warm.js by reading, or on a real chip.
- **Screenshots of the canvas are black**: without a screen it is never shown. `cpunode/present.js` reads the pixels back (`__pic()`), `studio.mjs` has its own way.
- `performance.now()` has steps of 0.1 ms in the page: time a loop of 100 calls, not one.
- Stop the frame loop (`renderer.setAnimationLoop(null)`) and call `__h.frame(t)` with t 16.7 ms further each time. Left alone, a picture takes a second and the game takes 0.1 s steps.
- Skipping `post.render` between pictures makes simulating fast, but call its argument (the callback), or vehicles and mirrors are never updated.

## Finding out why it hangs
`LIVE=1` prints messages as they come. Hook `GPUQueue.prototype.submit` in `PRE` and log a number, the pipelines' labels and `onSubmittedWorkDone`: the last one without an answer is the culprit. `top -H -p <gpu process>`: `llvmpipe-N` threads busy means a shader is running, not being compiled.

## Measuring
- Only with nothing else running, new and old in turns, at least twice each; one run differs from the next by 10 to 20 %.
- Node numbers: throw away the first 100 rounds. V8 takes longest over the biggest functions, and a slow start looked like a fourfold slowdown.
- Fetches of other hosts are refused by the proxy (Chrome's own calls to google.com show up as noise in the output).
