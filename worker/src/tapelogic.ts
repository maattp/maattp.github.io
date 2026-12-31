// Family Tape: pure validation and hashing (no Workers APIs beyond WebCrypto),
// so test/tape.test.mjs can run it under plain Node. Routes are in tape.ts.

export type TapeLine = { who?: string; zh: string; en: string };
export type TapePassage = {
  id: string; side: string; t0: number; t1: number;
  conf: "good" | "fair" | "poor";
  lines: TapeLine[];
  changed?: boolean;
  alts?: string[];
};
export type TapeQuestion = { id: string; passage: string | null; zh: string; en: string };
export type TapeSide = { id: string; label: string; duration: number; audio: string };
export type TapeDoc = {
  title: { zh: string; en: string };
  subtitle: { zh: string; en: string };
  sides: TapeSide[];
  passages: TapePassage[];
  questions: TapeQuestion[];
};

export type NoteInput = { side: string | null; t: number | null; question: string | null; kind: string; body: string; version: number };

export const NOTE_KINDS = ["speaker", "words", "name", "story", "other"];
export const MAX_NOTE = 8000;
export const AUDIO_NAME_RE = /^[a-z0-9][a-z0-9-]{0,39}$/;
export const NOTE_ID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;

const str = (v: unknown, max: number): v is string => typeof v === "string" && v.length <= max;
const num = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v) && v >= 0;
const bi = (v: any): boolean => !!v && str(v.zh, 2000) && str(v.en, 2000);

/** Returns an error message, or null when the document is safe to publish. */
export function docError(d: any): string | null {
  if (!d || typeof d !== "object") return "not an object";
  if (!bi(d.title) || !bi(d.subtitle)) return "title/subtitle";
  if (!Array.isArray(d.sides) || !d.sides.length) return "sides";
  const sides = new Map<string, number>();
  for (const s of d.sides) {
    if (!str(s?.id, 8) || !s.id || !str(s.label, 60) || !num(s.duration) || !AUDIO_NAME_RE.test(s.audio ?? "")) return "bad side";
    if (sides.has(s.id)) return `duplicate side ${s.id}`;
    sides.set(s.id, s.duration);
  }
  if (!Array.isArray(d.passages) || !d.passages.length || d.passages.length > 5000) return "passages";
  const ids = new Set<string>();
  const last = new Map<string, number>();
  for (const p of d.passages) {
    if (!str(p?.id, 20) || !p.id) return "passage id";
    if (ids.has(p.id)) return `duplicate passage ${p.id}`;
    ids.add(p.id);
    const dur = sides.get(p.side);
    if (dur === undefined) return `${p.id}: unknown side`;
    if (!num(p.t0) || !num(p.t1) || p.t1 <= p.t0 || p.t1 > dur + 1) return `${p.id}: bad times`;
    if (p.t0 < (last.get(p.side) ?? 0)) return `${p.id}: out of order`;
    last.set(p.side, p.t0);
    if (!["good", "fair", "poor"].includes(p.conf)) return `${p.id}: conf`;
    if (!Array.isArray(p.lines) || !p.lines.length) return `${p.id}: no lines`;
    for (const l of p.lines) if (!bi(l) || (l.who !== undefined && !str(l.who, 80))) return `${p.id}: bad line`;
    if (p.alts !== undefined && (!Array.isArray(p.alts) || !p.alts.every((a: unknown) => str(a, 4000)))) return `${p.id}: alts`;
  }
  if (!Array.isArray(d.questions)) return "questions";
  const qids = new Set<string>();
  for (const q of d.questions) {
    if (!str(q?.id, 40) || !q.id || qids.has(q.id) || !bi(q)) return "bad or duplicate question";
    qids.add(q.id);
    if (q.passage !== null && !ids.has(q.passage)) return `${q.id}: unknown passage`;
  }
  return null;
}

/** Rebuilds a note from known fields only; author is never read from the body. */
export function parseNote(b: any): NoteInput | null {
  if (!b || typeof b !== "object") return null;
  const body = typeof b.body === "string" ? b.body.trim() : "";
  if (!body || body.length > MAX_NOTE) return null;
  if (!NOTE_KINDS.includes(b.kind)) return null;
  if (!Number.isInteger(b.version) || b.version < 1) return null;
  const whole = b.side == null;
  if (whole !== (b.t == null)) return null; // a time needs a side, and the reverse
  if (!whole && (!str(b.side, 8) || !b.side || !num(b.t) || b.t > 86400)) return null;
  if (b.question != null && !str(b.question, 40)) return null;
  return {
    side: whole ? null : b.side, t: whole ? null : Math.round(b.t * 10) / 10,
    question: b.question ?? null, kind: b.kind, body, version: b.version,
  };
}

/** Bearer check against a SHA-256 published in wrangler.toml. The token is 256
 *  random bits, so its hash gives nothing away; an unset hash fails closed. */
export async function tokenHashMatches(header: string | undefined, expectedHex: string | undefined): Promise<boolean> {
  if (!/^[0-9a-f]{64}$/.test(expectedHex ?? "")) return false;
  const m = /^Bearer (.+)$/.exec(header ?? "");
  if (!m) return false;
  const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(m[1])));
  let diff = 0;
  for (let i = 0; i < 32; i++) diff |= digest[i] ^ parseInt(expectedHex!.slice(i * 2, i * 2 + 2), 16);
  return diff === 0;
}
