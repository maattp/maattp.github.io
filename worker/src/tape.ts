// Family Tape: REST routes, mounted at /tape by index.ts (after cors).
//
// The recording, transcript and notes are private family material. This repo is
// public, so NONE of it belongs here: audio is in R2, everything else in D1.
//
// Three credentials:
//   /tape/api/*      Matt and Tingting — Google session, and the email must also
//                    be in CHAT_SENDERS, which names the note's author
//   /tape/audio/:n   a 24 h ticket in the query (an <audio> element can't send
//                    headers), minted by a session; the email is re-checked
//   /tape/claude/*   Claude — bearer token whose SHA-256 is TAPE_CLAUDE_SHA256

import { Hono } from "hono";
import { sessionEmail } from "./session.ts";
import { parseSenderMap } from "./chat.ts";
import { serveObject } from "./podcasts.ts";
import { AUDIO_NAME_RE, NOTE_ID_RE, docError, parseNote, tokenHashMatches } from "./tapelogic.ts";

export type TapeBindings = {
  DB: D1Database;
  KV: KVNamespace;
  PHOTOS: R2Bucket;
  ALLOWED_EMAILS: string;
  CHAT_SENDERS: string;
  TAPE_CLAUDE_SHA256: string;
};
type C = { Bindings: TapeBindings; Variables: { who: string; email: string } };

const TICKET_MS = 24 * 3600 * 1000;
const MAX_AUDIO = 95 * 1024 * 1024; // Workers cap request bodies at 100 MB
const audioKey = (name: string) => `tape/${name}.mp3`;

// Created on first use rather than by hand: deploys go out from CI, which has
// no step for applying D1 schema files. All statements are IF NOT EXISTS.
const SCHEMA = [
  `CREATE TABLE IF NOT EXISTS tape_versions (
     version INTEGER PRIMARY KEY, created_at INTEGER NOT NULL,
     summary TEXT NOT NULL, doc TEXT NOT NULL)`,
  `CREATE TABLE IF NOT EXISTS tape_notes (
     id TEXT PRIMARY KEY, author TEXT NOT NULL, side TEXT, t REAL, question TEXT,
     kind TEXT NOT NULL, body TEXT NOT NULL, version INTEGER NOT NULL,
     created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL, deleted_at INTEGER,
     status TEXT NOT NULL DEFAULT 'open', reply TEXT, used_in INTEGER)`,
  `CREATE TABLE IF NOT EXISTS tape_tickets (
     ticket TEXT PRIMARY KEY, email TEXT NOT NULL, expires_at INTEGER NOT NULL)`,
];
let ready: Promise<unknown> | null = null;
function ensureSchema(db: D1Database): Promise<unknown> {
  ready ??= db.batch(SCHEMA.map((s) => db.prepare(s))).catch((e) => { ready = null; throw e; });
  return ready;
}

const NOTE_COLS = "id, author, side, t, question, kind, body, version, created_at, updated_at, status, reply, used_in";
const liveNotes = (db: D1Database) =>
  db.prepare(`SELECT ${NOTE_COLS} FROM tape_notes WHERE deleted_at IS NULL ORDER BY created_at`);
const versionList = (db: D1Database) =>
  db.prepare("SELECT version, created_at, summary FROM tape_versions ORDER BY version DESC");

async function loadVersion(db: D1Database, n: number | null) {
  const row = n === null
    ? await db.prepare("SELECT * FROM tape_versions ORDER BY version DESC LIMIT 1").first<any>()
    : await db.prepare("SELECT * FROM tape_versions WHERE version = ?").bind(n).first<any>();
  return row ? { version: row.version, created_at: row.created_at, summary: JSON.parse(row.summary), doc: JSON.parse(row.doc) } : null;
}
const parseSummary = (rows: any[]) => rows.map((r) => ({ ...r, summary: JSON.parse(r.summary) }));

export const tapeApp = new Hono<C>();

tapeApp.use("*", async (c, next) => {
  await ensureSchema(c.env.DB);
  await next();
  c.header("Cache-Control", c.res.headers.get("Cache-Control") ?? "private, no-store");
});

// ---------- the app ----------

tapeApp.use("/api/*", async (c, next) => {
  const email = await sessionEmail(c.env.KV, c.req.header("Authorization"), c.env.ALLOWED_EMAILS);
  if (!email) return c.json({ error: "unauthorized" }, 401);
  const who = parseSenderMap(c.env.CHAT_SENDERS).get(email);
  if (!who) return c.json({ error: "forbidden" }, 403);
  c.set("email", email);
  c.set("who", who);
  await next();
});

tapeApp.get("/api/state", async (c) => {
  const [current, versions, notes] = await Promise.all([
    loadVersion(c.env.DB, null), versionList(c.env.DB).all(), liveNotes(c.env.DB).all(),
  ]);
  return c.json({ me: c.get("who"), current, versions: parseSummary(versions.results), notes: notes.results });
});

// Light poll: what's newest, and everyone's notes.
tapeApp.get("/api/notes", async (c) => {
  const [versions, notes] = await Promise.all([versionList(c.env.DB).all(), liveNotes(c.env.DB).all()]);
  return c.json({ versions: parseSummary(versions.results), notes: notes.results });
});

tapeApp.get("/api/versions/:n", async (c) => {
  const n = Number(c.req.param("n"));
  const v = Number.isInteger(n) ? await loadVersion(c.env.DB, n) : null;
  return v ? c.json(v) : c.json({ error: "not found" }, 404);
});

tapeApp.post("/api/ticket", async (c) => {
  const ticket = crypto.randomUUID();
  const now = Date.now();
  await c.env.DB.batch([
    c.env.DB.prepare("DELETE FROM tape_tickets WHERE expires_at < ?").bind(now),
    c.env.DB.prepare("INSERT INTO tape_tickets (ticket, email, expires_at) VALUES (?, ?, ?)").bind(ticket, c.get("email"), now + TICKET_MS),
  ]);
  return c.json({ ticket, expires_at: now + TICKET_MS });
});

// Create or edit. The id is made by the client, so a retry after a dropped
// connection can't leave two copies. Only the author can edit, and changing a
// note that was already used puts it back in Claude's queue.
tapeApp.put("/api/notes/:id", async (c) => {
  const id = c.req.param("id");
  const n = parseNote(await c.req.json().catch(() => null));
  if (!NOTE_ID_RE.test(id) || !n) return c.json({ error: "bad note" }, 400);
  const now = Date.now();
  const same = "(body = excluded.body AND kind = excluded.kind AND side IS excluded.side AND t IS excluded.t)";
  const r = await c.env.DB.prepare(
    `INSERT INTO tape_notes (id, author, side, t, question, kind, body, version, created_at, updated_at)
     VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9, ?9)
     ON CONFLICT (id) DO UPDATE SET
       status = CASE WHEN ${same} THEN status ELSE 'open' END,
       updated_at = CASE WHEN ${same} THEN updated_at ELSE excluded.updated_at END,
       side = excluded.side, t = excluded.t, kind = excluded.kind, body = excluded.body
     WHERE author = excluded.author AND deleted_at IS NULL
     RETURNING ${NOTE_COLS}`
  ).bind(id, c.get("who"), n.side, n.t, n.question, n.kind, n.body, n.version, now).first();
  return r ? c.json(r) : c.json({ error: "not yours, or deleted" }, 409);
});

tapeApp.delete("/api/notes/:id", async (c) => {
  await c.env.DB.prepare("UPDATE tape_notes SET deleted_at = ?1, updated_at = ?1 WHERE id = ?2 AND author = ?3 AND deleted_at IS NULL")
    .bind(Date.now(), c.req.param("id"), c.get("who")).run();
  return c.json({ ok: true });
});

// ---------- audio ----------

tapeApp.on(["GET", "HEAD"], "/audio/:name", async (c) => {
  const name = c.req.param("name");
  const ticket = c.req.query("ticket") ?? "";
  if (!AUDIO_NAME_RE.test(name) || !NOTE_ID_RE.test(ticket)) return c.json({ error: "forbidden" }, 403);
  const row = await c.env.DB.prepare("SELECT email FROM tape_tickets WHERE ticket = ? AND expires_at > ?")
    .bind(ticket, Date.now()).first<{ email: string }>();
  const allowed = c.env.ALLOWED_EMAILS.split(",").map((e) => e.trim().toLowerCase());
  if (!row || !allowed.includes(row.email) || !parseSenderMap(c.env.CHAT_SENDERS).has(row.email)) return c.json({ error: "forbidden" }, 403);
  return serveObject(c.env.PHOTOS, c.req.raw, audioKey(name), "audio/mpeg");
});

// ---------- Claude ----------

tapeApp.use("/claude/*", async (c, next) => {
  if (!(await tokenHashMatches(c.req.header("Authorization"), c.env.TAPE_CLAUDE_SHA256))) return c.json({ error: "unauthorized" }, 401);
  await next();
});

tapeApp.get("/claude/state", async (c) => {
  const [current, versions, notes] = await Promise.all([
    loadVersion(c.env.DB, null), versionList(c.env.DB).all(), liveNotes(c.env.DB).all(),
  ]);
  return c.json({ current, versions: parseSummary(versions.results), notes: notes.results });
});

tapeApp.put("/claude/audio/:name", async (c) => {
  const name = c.req.param("name");
  const len = Number(c.req.header("Content-Length") ?? NaN);
  if (!AUDIO_NAME_RE.test(name) || !(len > 0 && len <= MAX_AUDIO)) return c.json({ error: "bad request" }, 400);
  // Published versions point at audio by name, so a name is never reused.
  if (await c.env.PHOTOS.head(audioKey(name))) return c.json({ error: "exists" }, 409);
  const o = await c.env.PHOTOS.put(audioKey(name), c.req.raw.body, { httpMetadata: { contentType: "audio/mpeg" } });
  return c.json({ size: o?.size, etag: o?.etag });
});

// Publish a transcript version and close the notes that went into it, in one
// transaction. `base` must still be the newest version. A note edited since
// Claude read it (updated_at moved) is left open.
tapeApp.post("/claude/versions", async (c) => {
  const b = (await c.req.json().catch(() => null)) as any;
  const bad = docError(b?.doc);
  if (bad) return c.json({ error: bad }, 400);
  if (typeof b.summary?.zh !== "string" || typeof b.summary?.en !== "string" || !Number.isInteger(b.base)) return c.json({ error: "summary/base" }, 400);
  const notes = b.notes ?? [];
  if (!Array.isArray(notes) || !notes.every((n: any) => NOTE_ID_RE.test(n?.id ?? "") && ["used", "asked"].includes(n.status) && typeof n.reply === "string" && Number.isInteger(n.updated_at))) {
    return c.json({ error: "notes" }, 400);
  }
  for (const s of b.doc.sides) if (!(await c.env.PHOTOS.head(audioKey(s.audio)))) return c.json({ error: `no audio ${s.audio}` }, 400);
  const top = await c.env.DB.prepare("SELECT MAX(version) AS v FROM tape_versions").first<{ v: number | null }>();
  if ((top?.v ?? 0) !== b.base) return c.json({ error: "conflict", latest: top?.v ?? 0 }, 409);
  const version = b.base + 1;
  const res = await c.env.DB.batch([
    c.env.DB.prepare("INSERT INTO tape_versions (version, created_at, summary, doc) VALUES (?, ?, ?, ?)")
      .bind(version, Date.now(), JSON.stringify(b.summary), JSON.stringify(b.doc)),
    ...notes.map((n: any) => c.env.DB.prepare(
      "UPDATE tape_notes SET status = ?, reply = ?, used_in = ? WHERE id = ? AND updated_at = ? AND deleted_at IS NULL"
    ).bind(n.status, n.reply, version, n.id, n.updated_at)),
  ]);
  const skipped = notes.filter((_: any, i: number) => !res[i + 1].meta.changes).map((n: any) => n.id);
  return c.json({ version, skipped });
});
