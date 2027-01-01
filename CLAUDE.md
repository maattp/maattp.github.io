# CLAUDE.md

## Domain

**The site is served at `polkiewicz.com`.** The repository is named `maattp.github.io` for GitHub Pages routing, but that hostname is **not** the live site — do not assume `maattp.github.io` is the user-facing origin. When configuring CORS, `fetch` URLs, or anything origin-sensitive, the canonical origin is `https://polkiewicz.com`.

## Site Structure

Static personal site with a collection of self-contained web utilities.

```
/index.html              - Main site (resume/portfolio)
/apps/index.html         - Launcher (iOS home screen app)
/apps/[name]/index.html  - Individual utilities
/worker/                 - Cloudflare Worker backend (see worker/CLAUDE.md)
```

Each utility is a single self-contained `index.html` file (HTML + CSS + JS inline).

All apps live under `/apps/` so iOS standalone web apps can navigate between them without showing Safari UI (iOS treats same-path navigation as staying within the app).

When adding a new utility:
1. Create `/apps/[name]/index.html`
2. Add to launcher in `/apps/index.html`

## iOS PWA Patterns

All apps are designed to run as full-screen iOS Progressive Web Apps. Use these patterns:

### Required Meta Tags

```html
<meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=no, viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="theme-color" content="#1a1a2e">
```

- `viewport-fit=cover` extends content behind the notch/status bar
- `apple-mobile-web-app-capable` enables full-screen standalone mode
- `black-translucent` makes the status bar overlay the content with a translucent background
- `theme-color` sets the status bar background color

### Safe Area Handling

Use CSS environment variables to handle notch and home indicator areas:

```css
padding-top: env(safe-area-inset-top);
padding-bottom: env(safe-area-inset-bottom);
padding-left: env(safe-area-inset-left);
padding-right: env(safe-area-inset-right);

/* Or combine with other values */
padding-top: calc(env(safe-area-inset-top) + 20px);
```

### iOS-Specific CSS

```css
-webkit-overflow-scrolling: touch;  /* Smooth momentum scrolling */
-webkit-tap-highlight-color: transparent;  /* Remove tap highlight */
```

## Local Development

Preview the site locally:

```bash
python3 -m http.server 8000
```

Then open http://localhost:8000

## Feed App

### Version Management

**IMPORTANT:** Increment the version number in `/apps/feed/index.html` once per PR.

The version is displayed in the Home Screen header as `v1`, `v2`, etc.

Location: `<h1>Feed <span class="version">vX</span></h1>`

## Auto App

### Version Management

**IMPORTANT:** Increment the build number in `/apps/auto/index.html` once per
change, and move `CACHE` in `/apps/auto/sw.js` to match.

The build number is displayed on the launch screen, so a player can say which
build they are running — the first thing worth knowing when a fix looks like it
didn't land, because a stale service worker is indistinguishable from one.

Location: `<div id="build">vX</div>`, paired with `const CACHE = 'auto-vX';`.
See `apps/auto/CLAUDE.md` for why these are deliberately two literals.

### Map data

The Seattle in `/apps/auto/` is imported from OpenStreetMap and USGS elevation
data by the scripts in `/tools/`, into `/apps/auto/data/` (the Seattle Center
Monorail too: `tools/build_monorail.py`, driven in `src/monorail.js`; and
Link's 1 and 2 Lines: `tools/extract_rail.py` + `tools/build_link.py`, `src/link.js`; BNSF's
main line: `tools/build_freight.py`, `src/freight.js`; the Seattle-Bainbridge
ferry: `tools/extract_ferry.py` + `tools/build_ferry.py`, `src/ferry.js`). **OSM is ODbL, so the
attribution on the launch screen and in the pause menu is a licence condition —
don't remove it.** See `apps/auto/guide/map-import.md` for how to re-run the import.

## Auto KW App

### Version Management

**IMPORTANT:** Increment the build number in `/apps/autokw/index.html`
(`<div id="build">vN</div>`) once per change, and move `CACHE` in
`/apps/autokw/sw.js` (`autokw-vN`) to match.

A fork of Auto set in Waterloo Region, Ontario (Kitchener, Waterloo,
Cambridge), imported from OSM by `tools/kw/`. Its storage keys are all
`autokw-` prefixed because it shares an origin with Auto. Read
`apps/autokw/CLAUDE.md` first: no sea, a sloping river water field, heights
offset by 250 m.

## Claw App

### Version Management

**IMPORTANT:** Increment `const VERSION` in `/apps/claw/index.html` once per PR,
and bump `CACHE` in `/apps/claw/sw.js` (`claw-vN`) when a change must reach
installed players promptly.

The version renders bottom-right. **Portrait** claw machine, Three.js + Rapier.
See `apps/claw/CLAUDE.md` — the weak grip is the design, not a bug, and the grip
constants must be re-derived with `tools/clawgrip.mjs` after any physics change.

## Fable51 Kart App

### Version Management

**IMPORTANT:** Increment `APP_VER` in `/apps/fable51kart/index.html` once per
PR (it gates online rooms), and bump `CACHE` in `/apps/fable51kart/sw.js`
(`fable51kart-vN`) when a change must reach installed players promptly.

True-3D successor to Fable Kart: graph-of-splines tracks (forks, gaps,
helixes, tunnels), four maps, 8 humans online via the `Fable51Room` DO.
`apps/fable51kart/CLAUDE.md` has the engine laws and the verify recipe
(`node tools/f51verify.mjs`, `node tools/f51online.mjs`).

## Space Flight App

### Version Management

**IMPORTANT:** Increment `SF_VER` in `/apps/spaceflight/index.html` once per PR,
and bump `CACHE` in `/apps/spaceflight/sw.js` (`spaceflight-vN`) to match.

F-Zero-style anti-grav racer, **landscape-only**, Three.js r128. One shared
ENERGY meter is both health and boost fuel; walls, rivals, spike strips and
item hits drain it, the pink strips recharge it. Items: homing missile, 3-shot
laser, nitro. Physics run in track ribbon
coordinates (along/lateral), so machines can never leave the road. See
`apps/spaceflight/CLAUDE.md`; verify with `node tools/sfverify.mjs` and
`node tools/sfonline.mjs`. Online: 8 pilots via the `SpaceRoom` DO on `/sf/*`.

## Zombies App

### Version Management

**IMPORTANT:** Increment `const VERSION` in `/apps/zombies/index.html` once per
PR, and bump `CACHE` in `/apps/zombies/sw.js` (`zombies-vN`) when a change must
reach installed players promptly.

The version renders bottom-right on the title screen. **Landscape-only** — see
`apps/zombies/CLAUDE.md` for the rendering, navigation and character-model laws,
each of which cost a real debugging session.

## Chat App

### Version Management

**IMPORTANT:** Increment `VERSION` in `/apps/chat/index.html` once per PR, and
bump `CACHE` in `/apps/chat/sw.js` (`chat-vN`) to match.

Three-participant chat (Matt, Tingting, Claude) backed by `/chat/*` on the
worker. Design and invariants live in `/apps/chat/PLAN.md` — the one that must
not bend: **`sender` is assigned server-side from the credential, never from
the request body.** Message bodies render as text nodes only, never innerHTML.

## Visualizer App

### Version Management

**IMPORTANT:** Increment `VERSION` in `/apps/visualizer/index.html` once per PR,
and bump `CACHE` in `/apps/visualizer/sw.js` (`visualizer-vN`) to match.

Mic-driven, early-2000s-style music visualizer (Canvas 2D; the feedback presets
draw the previous frame back through a zoom/rotate). Thirteen presets, tap/swipe or
arrow keys to switch. Easter egg: hold the screen (or press G) and the current
preset becomes the sky of a rail shooter that spawns enemies on the beat.
Verify headlessly with `node tools/visverify.mjs` (fake mic, screenshots every
preset on desktop and phone viewports plus the game).

## Demo App

### Version Management

**IMPORTANT:** Increment `VERSION` in `/apps/demo/index.html` once per PR,
and bump `CACHE` in `/apps/demo/sw.js` (`demo-vN`) to match.

"SOCKS OFF", a 2000s-style demoscene production (Three.js r160 + raymarched
fragment shaders), ~3 minutes, looping. The soundtrack is a 138 BPM trance tune
synthesized note by note in WebAudio, and **the music scheduler is the demo's
clock**: `PARTS` / `CUTS` / `TITLES` are in song bars, kick/clap envelopes come
from the same `kickOn`/`clapOn` rules the arrangement uses. All render targets
are 8-bit (no HalfFloat — iOS). Resolution adapts per frame class (`Q` for
geometry, `RMQ` for raymarched scenes); `?q=` / `?rmq=` pin it, `?bar=N`
starts at a bar. Verify with `AUTO_GPU=1 node tools/demoverify.mjs` (needs
`python3 -m http.server 8000`; `DEMO_PERF=1` adds frame times — headless rAF
pacing is not real, time `__demo.frameAt` instead), then look at the shots in
`tools/data/demoshots/`.

## Fishing App

### Version Management

**IMPORTANT:** Increment `VERSION` in `/apps/fishing/index.html` once per PR,
and bump `CACHE` in `/apps/fishing/sw.js` (`fishing-vN`) to match.

Cute, **landscape-only** Canvas 2D fishing arcade. Hold to lower the hook and
slide to steer the boat; release to reel, tap to reel faster. Each round has a
60 s clock and a points quota; meeting the quota ends the round with a time
bonus, missing it ends the game. Things to avoid: the purple Stinker fish costs
points, boots waste time, jellies zap the line, puffers pop it, and from round 3
a shark eats whatever is on the hook. All audio is WebAudio synthesis (no assets);
there is deliberately **no vibration**. Verify headlessly with
`node tools/fishverify.mjs` (needs `python3 -m http.server 8000`), then look at
the shots in `tools/data/fishshots/`.

## Solitaire App

### Version Management

**IMPORTANT:** Increment `VERSION` in `/apps/solitaire/index.html` once per PR,
and bump `CACHE` in `/apps/solitaire/sw.js` (`solitaire-vN`) to match.

Klondike, draw 1 or 3, made for Matt's mom on an iPhone 13 Pro as its own
home-screen app: **big and easy to read comes first**. DOM cards with outline art
(no fonts or emoji suits, so every device draws the same card), portrait and
landscape layouts in `layout()`. Every deal is winnable: `DEALS` lists seeds the
app's own solver wins, written by `node tools/solitairedeals.mjs`. **Re-run it
after any change to `deal`, `apply` or `solve`** (the block between the `CORE`
markers), or hints and the "every game can be won" promise break. Verify with
`node tools/solitaireverify.mjs` (needs `python3 -m http.server 8000` and
Playwright), then look at the shots in `tools/data/solitaireshots/`. Icons:
`node tools/solitaireicon.mjs`.

## Solar App

### Version Management

**IMPORTANT:** Increment `VERSION` in `/apps/solar/index.html` once per PR,
and bump `CACHE` in `/apps/solar/sw.js` (`solar-vN`) to match.

Solar-system flight sim (Three.js r160 modules). Planets ride real JPL J2000
elements with real periods, so the date shown is the real date and the planets
are where they really are; the ship flies patched-conic two-body physics
(universal-variable propagator, RK4 only while thrusting). The world is
compressed: 1 AU = 1000 units, Earth radius = 2, moon orbits pulled in by a
power law, and each planet's GM is *derived* (escape-velocity ratio vs. local
heliocentric speed, bumped so every moon fits inside the SOI) — don't hand-edit
GMs. Verify headlessly with `node tools/solarverify.mjs` (needs
`python3 -m http.server 8000`), then look at the shots in `tools/data/solarshots/`.

## Family Tape App

### Version Management

**IMPORTANT:** Increment `VERSION` in `/apps/tape/index.html` once per PR.

A private recording with its transcript, for Matt and Tingting only: listen,
leave notes at a moment, and Claude folds the notes into the next transcript
version. **This repo is public: no names, transcript text, questions or audio may
be committed.** They live in D1/R2 behind the login (`/tape/*`, see the Family
Tape section of `worker/CLAUDE.md`). Transcript versions are separate from the
app's `VERSION`. Transcript and note text renders as text nodes, never innerHTML.

## LLM App

### Version Management

**IMPORTANT:** Increment `VERSION` in `/apps/llm/index.html` once per PR, and
bump `CACHE` in `/apps/llm/sw.js` (`llm-vN`) to match.

ChatGPT-style chat with the free models of OpenRouter and the Gemini API, behind
Google sign-in (both `ALLOWED_EMAILS` accounts; each sees only their own chats).
Backend is `/llm/*` on the worker — see the LLM section of `worker/CLAUDE.md`.
**Free models only: the worker enforces it, never the app.** Gemini reports no
prices, so its free list is the hand-kept `GEMINI_FREE_MODELS` in
`worker/src/llm.ts` — confirm a model answers on the free tier before adding it. Model output is rendered as markdown
through DOMPurify; user text renders as text nodes. Local testing:
`?api=http://localhost:8787` (honoured only on localhost) against `wrangler dev`.

## Hanover App

### Version Management

**IMPORTANT:** Increment the version in `/apps/hanover/index.html`
(`<span id="ver">vN</span>`) once per PR.

Desktop-only (Chrome, WebGPU, no fallback) open world of Hanover, Ontario at
1:1 scale: drive, fly from CYHS, walk. Three.js r188 + TSL, vendored. Terrain,
buildings, trees and roads are built from lidar and OSM by `tools/hanover/`.
Shares nothing with Auto. Read `apps/hanover/CLAUDE.md` first.

## PWA App

### Version Management

**IMPORTANT:** Increment `VERSION` in `/apps/pwa/index.html` once per PR, and
bump `CACHE` in `/apps/pwa/sw.js` (`pwa-vN`) to match.

Capability probe, not a product: run it pinned to the iPhone home screen and in
a Safari tab, then compare, to see which 3D-racer / P2P features
(WebGPU, WebGL2, wasm SIMD/threads, SAB, WebRTC, audio, sensors…) work in standalone mode.
**No fallbacks — a failure is reported, never worked around.** GitHub Pages can't
send headers, so `sw.js` adds COOP/COEP to every same-origin response (`?coi=0`
turns that off for a comparison run); the first launch reloads once to come
under the SW. "Copy results" puts a plain-text report on the clipboard.
v2 adds benchmarks (GPU fill/draw calls/compute, CPU scaling, storage, downloads)
and interactive tests (touch, background/resume, 30 s sustained GPU, memory
stress, and a two-phone P2P pair test that signals through the `/sf/*` relay
room on the worker — no worker changes needed).
**`apps/pwa/CAPABILITIES.md` records what the iPhone PWA can do, with measured
numbers — read it before building a performance-sensitive game or app here.**

## Apex 64 (N64 game)

`/n64/apex64/` is a Nintendo 64 racing game, not a web app: it is not in the launcher.
C with libdragon + tiny3d; `apex64-vN.z64` (N = `BUILD`) is the one committed ROM, so **rebuild
it, `git mv` it to the new name and commit it with any source change**. It needs the patched
libraries (`tools/*.patch`) and 8 MB. All assets are generated by `tools/*.py`. Three
laws: geometry is RSP-bound, so static draws are recorded as rspq blocks; mesh offsets
are relative to the blob after the header; mixer channels assert above the limit set in
`snd_init`. After changing physics, AI or tracks run `tools/sim.sh laps` and
`tools/sim.sh feel` (no slides, offs or hits on the solo laps), then look at the
game with `tools/shoot.sh`. **Bump `BUILD` in `src/game.h` with every released ROM**:
it is on the diagnostics screens, so a photo says which ROM it came from. See its `README.md`.

## Photos App

### Known Limitations

**Memory usage on large libraries:** The photo grid accumulates blob URLs and DOM nodes as you scroll (infinite scroll, no virtualization). Fine for hundreds of photos; may need virtualized scrolling if the library grows to thousands.
