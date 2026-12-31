# Worker

Cloudflare Worker providing a KV storage API, the photos backend, the Fable
Kart / Mahjong multiplayer rooms, and the 75 Hard couples-tracker backend.
Built with Hono and deployed via Wrangler.

## Stack

- **Runtime:** Cloudflare Workers (default export is `{ fetch, scheduled }` —
  the `scheduled` cron handler lives in `src/hardcron.ts`)
- **Framework:** Hono
- **Storage:** KV (`KV`), D1 (`DB`, database `photos-db`), R2 (`PHOTOS`)
- **Realtime:** `Kart3Room`, `MahjongRoom`, `HardRoom` Durable Objects
  (SQLite-backed, WebSocket hibernation)
- **Auth:** Google ID token verified once at `POST /auth` → opaque session UUID
  in KV (1yr TTL); every authed request re-checks the `ALLOWED_EMAILS` allowlist

## API

All `/kv/*` routes require `Authorization: Bearer <google-id-token>`.

- `GET /` — health check
- `GET /kv/:key` — read a value
- `PUT /kv/:key` — write a value (body = raw text)
- `DELETE /kv/:key` — delete a value

### Fable Kart rooms (`/kart3/*` — NO Google auth by design)

The routes keep the pre-rename "kart3" name on purpose — shipped clients
point at them.

Friends join with a room code, so these routes are origin-gated
(polkiewicz.com / maattp.github.io / any localhost port) instead of
email-locked. The unguessable 5-char code is the credential.

- `POST /kart3/rooms` → `{code}` — create a room (spins up a `Kart3Room` DO)
- `GET /kart3/rooms/:code` → `{exists, phase, players}` — status probe
- `GET /kart3/rooms/:code/ws` — WebSocket into the room DO. **This route is
  registered BEFORE the cors middleware** — cors() mutates response headers
  and a 101 WebSocket response's headers are immutable. Keep it there.

The DO is a lobby (roster/chars/ready/host) + opaque message relay:
client `input` → host; host `snap`/`event` → everyone else (or one peer via
`msg.to`); `rtc` relays WebRTC signaling peer→peer; `pp` echoes for RTT.
At race start it stores `seats` (id+name) so a player who drops mid-race
can rejoin by name and reclaim their kart. Protocol lives in
`apps/fablekart/index.html` (`netHandle`) and `apps/fablekart/VISION.md`.
Rooms self-destruct via alarm after 45 min or when the last socket leaves.

### Space Flight rooms (`/sf/*` — same model as f51, EIGHT seats, no migration)

`SpaceRoom` (`src/sfroom.ts`) is another `Kart3Room` subclass in its own
namespace (`SF_ROOM`, migration `sf-room-v1`). Routes mirror f51:
`POST /sf/rooms`, `GET /sf/rooms/:code`, `GET /sf/rooms/:code/ws`. Plus
`GET /sf/turn`: ICE servers for the WebRTC fast path — STUN only unless the
`CF_TURN_KEY_ID` + `CF_TURN_API_TOKEN` secrets are set, in which case it mints
4-hour Cloudflare TURN credentials (Cloudflare dashboard → Calls → TURN key).
When the host disconnects the room simply ends (`host-left`); there is no
host migration by design.

### Fable51 Kart rooms (`/f51/*` — same model as kart3, EIGHT seats)

`Fable51Room` (`src/f51room.ts`) subclasses `Kart3Room` and only raises the
seat cap (`maxPlayers()` = 8). Own DO namespace + migration so codes never
collide with Fable Kart rooms and the two version gates stay independent.
Routes mirror kart3: `POST /f51/rooms`, `GET /f51/rooms/:code`,
`GET /f51/rooms/:code/ws` (registered before cors).

### Sichuan Mahjong rooms (`/mahjong/*` — NO Google auth, origin-gated like kart3)

Unlike `Kart3Room` (an opaque relay), `MahjongRoom` (`src/mahjongroom.ts`) is
**server-authoritative**: the DO runs the shared rules engine
(`src/mahjongCore.js` — the *same* file the browser inlines for local play) and
is the sole holder of hidden state. Each client is sent only its own redacted
`viewFor()` snapshot, so no client ever sees another player's concealed tiles
(the anti-cheat property a host-authoritative model can't give a hidden-info
game). Hibernation-safe: the whole engine state lives in DO storage as plain
JSON; every message loads → mutates → saves → broadcasts. Bots run server-side,
paced by the alarm. Disconnect → that seat is taken over by a bot so the hand
continues; the human can rejoin by name. 45-min idle TTL.

- `POST /mahjong/rooms` → `{code}` — create a room
- `GET /mahjong/rooms/:code` → `{exists, phase, players}` — status
- `GET /mahjong/rooms/:code/ws` — WebSocket (registered BEFORE cors, same as kart3)

Client protocol (`apps/mahjong/index.html`, `OnlineConnection`): `hello` →
`welcome`; lobby `ready`/`config`/`start`/`rematch`; in-game `action` → server
validates via the engine and replies `view` (redacted) or `reject`.

**Engine sync:** `src/mahjongCore.js` is the canonical engine. The identical
region (between `==CORE-START==`/`==CORE-END==`) is inlined into the app by
`node apps/mahjong/build-core.mjs`; `node tests/core-sync.mjs` asserts no drift.
Engine tests: `node worker/test/core.test.mjs`.

## Auth

Google ID tokens are verified using Google's public JWKS keys via the Web Crypto API at `POST /auth`, which then issues an opaque session UUID (KV, 1-year TTL). Verification checks:
- JWT signature
- Issuer (`accounts.google.com`)
- Audience (must match `GOOGLE_CLIENT_ID`)
- Expiry + `email_verified`
- Email must be in `ALLOWED_EMAILS` (comma-separated allowlist, re-checked on
  every session-authed request — removing an email locks out live sessions)

## 75 Hard (`/hard/*` — see `apps/75hard/`)

Two-person couples tracker. All routes session-gated except the WS upgrade.

- **Files:** `src/hard.ts` (routes), `src/hardroom.ts` (`HardRoom` DO),
  `src/hardlogic.ts` (pure day-boundary/reset engine — **mirrored verbatim in
  the app's inline JS; keep both in sync**), `src/hardpush.ts` (Web Push),
  `src/hardcron.ts` (cron), `schema-hard.sql` (D1 tables, all `hard_`-prefixed).
- **Architecture:** D1 is the source of truth. Every mutation flows through the
  single `HardRoom` DO instance (`idFromName("couple")`) whose input gate
  serializes writes; it holds the WebSockets and broadcasts after commit. The DO
  stores nothing authoritative.
- **Sync:** `POST /hard/sync` takes batched client actions
  `{actionId, type, payload, date, localTimestamp, timezone}`; idempotent via
  the `hard_actions` ledger; per-action acks `applied|duplicate|late|rejected`.
  Day finalization (miss → reset, milestones, day-75 completion) runs lazily on
  every apply/state AND on the cron tick; team mode resets both partners in one
  `db.batch()`.
- **WS:** `GET /hard/ws?ticket=` — ticket from `POST /hard/ws-ticket` (60s,
  single-use, in KV). Registered BEFORE cors in index.ts (immutable 101
  headers, same as kart3).
- **Photos:** R2 keys `hard/original/<id>` + `hard/thumb/<id>`; metadata in
  `hard_photos`; partner can read only `shared=1` photos.
- **Push:** hand-rolled RFC 8291 (aes128gcm) + RFC 8292 (VAPID) directly on
  WebCrypto in `hardpush.ts` — deliberately no library: the available
  webcrypto packages emit the legacy `aesgcm` coding, and Apple's push
  service requires `aes128gcm`. `test/push.test.mjs` proves the round-trip
  by decrypting a payload with the subscriber's private key. Subs in
  `hard_push_subs` (endpoint PK); 404/410 responses prune the row; other
  failures are logged and dropped (push is best-effort by design).
- **Cron:** `*/15 * * * *` — per-user local-time reminders, bedtime nudge,
  at-risk partner warnings (exactly-once via `hard_notif_log` PK +
  `INSERT OR IGNORE`), finalization kick, table pruning.
- **Tests** (first three run in CI before every deploy):
  `node --experimental-strip-types worker/test/hard.test.mjs` (pure logic);
  `worker/test/hard-mirror.test.mjs` — **the enforcement of the client/server
  mirror invariant above** (extracts the app's `==MIRROR==` block and runs
  randomized vectors against hardlogic.ts — do not skip/disable it);
  `worker/test/push.test.mjs` (Web Push crypto round-trip);
  `worker/test/hard.integration.mjs` (manual, against `wrangler dev
  --test-scheduled`; see file header for KV session seeding); headless
  browser drills in `apps/75hard/test/` (manual, see its README).

## LLM (`/llm/*` — see `apps/llm/`)

Chat with the free models of OpenRouter and the Gemini API. All routes
session-gated (`ALLOWED_EMAILS`).
Code in `src/llm.ts`; tests `node --experimental-strip-types worker/test/llm.test.mjs` (CI).

- **Free models only — the rule that must not bend.** `OPENROUTER_API_KEY` is a
  real key; if it ever holds credits a paid model would spend them. `POST
  /llm/chat` checks the model against `freeModels()` (every quoted price zero
  AND text-only output) derived from OpenRouter's catalogue, and fails closed
  if the catalogue can't be fetched. `parseChat()` rebuilds the request from
  known fields only, so client-supplied `tools`/`provider`/etc. never reach OpenRouter.
- **Gemini** (`GEMINI_API_KEY`, optional; ids `gemini:<model>`). The API reports
  no prices, so free is the hand-kept `GEMINI_FREE_MODELS` (text models the
  pricing page marks free, each confirmed with a real free-tier request),
  narrowed to what the key can list. **It only stays free while the Google Cloud
  project has no billing account** — there is no price to check at runtime.
  `toGemini()` converts the OpenAI-style messages; `geminiEventToSse()` turns
  Gemini's SSE into OpenRouter-shaped chunks so the app has one stream parser;
  `geminiError()` maps rejected keys to 502 and shortens quota errors. On the
  free tier Google may use prompts to improve its products (the picker says so).
- `GET /llm/models` lists Gemini first, then OpenRouter. A provider whose list
  can't be fetched contributes no models, so `/chat` refuses its ids.
- `GET /llm/models` (free list, memoized 10 min per isolate), `GET /llm/usage`
  (free-request quota for the UTC day), `POST /llm/chat` (SSE passthrough).
  OpenRouter 401/403 are remapped to 502 so a bad key doesn't sign the user out.
- **Conversations** in KV at `__llm:conv:<session email>:<id>`, title/model/
  updatedAt in KV metadata (list without reading bodies). `GET/PUT/DELETE
  /llm/convs/:id`, `GET /llm/convs`. The email comes from the session, never
  the request. KV list is eventually consistent; the app merges its own writes.

## Ad-free podcasts (`/podcasts/*` — see `apps/podcasts/`)

A private RSS feed of Matt's podcasts with the ads cut out. The Mac mini does
the work (`~/dev/podcast_experiment/service/podcastd.py`, documented in that
folder's `service/README.md`); the Worker stores the results and serves the feed.

- **Files:** `src/podcasts.ts` (routes), `src/podroom.ts` (`PodRoom` DO, single
  instance `idFromName("pod")`), `src/podfeed.ts` (pure: cap planning, Range
  parsing, RSS, validation), `test/podcasts.test.mjs` (CI).
- **Storage:** R2 bucket `podcasts` (binding `PODCASTS`): `ep/<16 hex>.mp3`
  and `cover.png`. Subscriptions, the episode index, the feed token and the
  Mac's last status live in the DO's storage (`sub:`, `ep:`, `up:`, `meta:`).
- **The 5 GB cap — must not bend.** `CAP_BYTES` in `podfeed.ts`. Every upload
  starts with `POST /podcasts/mac/uploads/create {key,size}`; the DO lists the
  bucket, counts bytes promised to in-flight uploads, deletes orphans and then
  the oldest episodes until the new file fits, or answers 507. `complete`
  refuses an object bigger than the size declared at `create`. Part uploads
  (`PUT /podcasts/mac/uploads/part`, 32 MiB parts — Workers cap bodies at
  100 MB) are only accepted for uploads the DO admitted.
- **Three credentials:**
  - `/podcasts/api/*` — the app. Google session (`sessionEmail`) **and** email
    == `PODCAST_OWNER` (wrangler.toml var). Tingting's account gets 403.
  - `/podcasts/mac/*` and `GET /podcasts/mac/ws` — Bearer `PODCAST_MAC_TOKEN`
    (the Mac can also add shows: `POST /podcasts/mac/subs`, used by `podcastd.py add`)
    (secret; the Mac keeps it in `service/secrets.env`). The WS route is
    registered in index.ts BEFORE cors, like `/ring/ws`.
  - `/podcasts/feed/:token/{feed.xml,ep/<id>.mp3,cover.png}` — Downcast. The
    40-hex token lives in the DO (`meta:token`), compared in constant time,
    rotatable from the app (`POST /podcasts/api/token/rotate`). Wrong token → 404.
- **Push to the Mac:** the DO keeps the Mac's socket (hibernation; `ping` →
  `pong` via auto-response, so keepalives don't wake it). Any subscription
  change pushes `{"type":"subs",subs}`; "Check now" pushes `{"type":"poll"}`.
  The Mac reports `{"type":"status",status}` up the same socket. The Mac also
  polls `GET /podcasts/mac/state` itself, so a dropped socket only delays.
- **Episodes** are served with HTTP Range support (`parseRange`, 206/416);
  podcast apps need it to seek and resume. HEAD is supported.
- **Deploying PodRoom/podfeed changes:** the DO keeps running its old code while
  the Mac's hibernatable socket stays open (observed 2026-10-31: two deploys
  went by unnoticed). After deploying, bounce the Mac's connection:
  `launchctl kickstart -k gui/$(id -u)/com.matt.podcastd` on the Mac mini.
- Removing a show deletes its episodes from R2 and the feed. An upload that
  completes after its show was removed is aborted (410).

## Family Tape (`/tape/*` — see `apps/tape/`)

- **Files:** `src/tape.ts` (routes), `src/tapelogic.ts` (pure validation and token
  check), `test/tape.test.mjs` (CI).
- **Private, and the repo is public:** never commit tape content, not even in tests.
- **Storage:** D1 `tape_versions` (immutable JSON documents, numbered from 1),
  `tape_notes`, `tape_tickets`; audio in R2 `PHOTOS` at `tape/<name>.mp3` (names are
  never reused, because published versions point at them). The tables are created
  on first use (`ensureSchema`), so there is no schema file to apply.
- **Credentials:** `/tape/api/*` needs a session whose email is in `ALLOWED_EMAILS`
  **and** `CHAT_SENDERS`; the note's author comes from that, never the body.
  `/tape/audio/:name?ticket=` takes a 24 h ticket (an `<audio>` element can't send
  headers). `/tape/claude/*` takes Claude's bearer token; only its SHA-256 is stored
  (`TAPE_CLAUDE_SHA256` in wrangler.toml). The token and the publishing script are in
  the recording project on Matt's Mac (`site/tape.py`).
- **Publishing** (`POST /tape/claude/versions`) refuses a stale `base`, and in one
  transaction inserts the version and closes the notes it used. A note edited after
  Claude read it stays open. Editing a used note reopens it.

## Environment Variables

Set in `wrangler.toml`:
- `GOOGLE_CLIENT_ID` — Google OAuth client ID
- `ALLOWED_EMAILS` — comma-separated allowlist (the couple's two accounts)
- `VAPID_PUBLIC_KEY` / `VAPID_SUBJECT` — Web Push VAPID config
- `TAPE_CLAUDE_SHA256` — hash of Claude's Family Tape token (safe to publish)

Secrets (NOT in wrangler.toml):
- `VAPID_PRIVATE_KEY` — `wrangler secret put VAPID_PRIVATE_KEY` in production;
  `worker/.dev.vars` (gitignored) for local dev. The keypair was generated at
  setup; the public half is baked into `wrangler.toml` and `apps/75hard/index.html`.
- `OPENROUTER_API_KEY` — the LLM app's OpenRouter key (`wrangler secret put
  OPENROUTER_API_KEY`). Unset → `/llm/chat` and `/llm/usage` return 503.
- `GEMINI_API_KEY` — the LLM app's Gemini API key (`wrangler secret put
  GEMINI_API_KEY`). Unset → no Gemini models are offered.
- `PODCAST_MAC_TOKEN` — the Mac mini's credential for `/podcasts/mac/*`
  (`wrangler secret put PODCAST_MAC_TOKEN`; same value in
  `~/dev/podcast_experiment/service/secrets.env`). Unset → those routes 401.

## Development

```bash
cd worker
npm install
npm run dev       # local dev server
npm run deploy    # deploy to Cloudflare
npm run typecheck # type check
```

## Deployment

Auto-deploys on push to `master` when files in `worker/` change. See `../.github/workflows/deploy-worker.yml`. Requires `CLOUDFLARE_API_TOKEN` repo secret.
