/* Family Tape: document/note validation and Claude's token check.
 * Run: node --experimental-strip-types worker/test/tape.test.mjs */
import { createHash } from 'node:crypto';
import { docError, parseNote, tokenHashMatches } from '../src/tapelogic.ts';

let pass = 0; const failures = [];
const ok = (c, m) => { if (c) pass++; else failures.push(m); };

const doc = () => ({
  title: { zh: '一', en: 'a' }, subtitle: { zh: '', en: '' },
  sides: [{ id: 'A', label: 'Side A', duration: 100, audio: 'side-a-1' }],
  passages: [
    { id: 'p1', side: 'A', t0: 0, t1: 10, conf: 'good', lines: [{ zh: '一', en: 'one' }] },
    { id: 'p2', side: 'A', t0: 9.9, t1: 20, conf: 'poor', lines: [{ who: 'X', zh: '二', en: 'two' }], alts: ['二二'] },
  ],
  questions: [{ id: 'q1', passage: 'p2', zh: '？', en: '?' }, { id: 'q2', passage: null, zh: '？', en: '?' }],
});
const broken = (f) => { const d = doc(); f(d); return docError(d); };
ok(docError(doc()) === null, 'good doc');
ok(broken((d) => { d.passages[1].id = 'p1'; }), 'duplicate passage');
ok(broken((d) => { d.passages.reverse(); }), 'out of order');
ok(broken((d) => { d.passages[1].t1 = 200; }), 'past the end');
ok(broken((d) => { d.passages[0].side = 'B'; }), 'unknown side');
ok(broken((d) => { d.passages[0].lines = []; }), 'no lines');
ok(broken((d) => { d.questions[0].passage = 'nope'; }), 'question on a missing passage');
ok(broken((d) => { d.sides[0].audio = '../x'; }), 'audio path escape');
ok(docError(null), 'null doc');

const note = { side: 'A', t: 12.345, question: null, kind: 'speaker', body: ' hi ', version: 1 };
ok(parseNote(note)?.t === 12.3 && parseNote(note)?.body === 'hi', 'note is trimmed and rounded');
ok(!('author' in parseNote({ ...note, author: 'someone' })), 'author in the body is dropped');
ok(parseNote({ ...note, side: null, t: null })?.side === null, 'whole-tape note');
ok(!parseNote({ ...note, side: null }) && !parseNote({ ...note, t: null }), 'half a position is refused');
ok(!parseNote({ ...note, body: '  ' }) && !parseNote({ ...note, body: 'x'.repeat(8001) }), 'empty / huge body');
ok(!parseNote({ ...note, kind: 'zzz' }) && !parseNote({ ...note, version: 0 }) && !parseNote(null), 'bad kind / version / null');

const hash = createHash('sha256').update('secret').digest('hex');
ok(await tokenHashMatches('Bearer secret', hash), 'right token');
ok(!(await tokenHashMatches('Bearer secreT', hash)) && !(await tokenHashMatches(undefined, hash)), 'wrong / missing token');
ok(!(await tokenHashMatches('Bearer ' + hash, hash)), 'the public hash is not itself a credential');
ok(!(await tokenHashMatches('Bearer x', '')) && !(await tokenHashMatches('Bearer x', undefined)), 'unset hash fails closed');

console.log(`${pass} passed, ${failures.length} failed`);
if (failures.length) { console.error(failures.join('\n')); process.exit(1); }
