// Headless check of apps/solitaire on an iPhone 13 Pro screen, portrait and
// landscape, with the notch insets a home-screen app gets. Needs Playwright.
//   python3 -m http.server 8000 &
//   node tools/solitaireverify.mjs     # then look at tools/data/solitaireshots/
import { createRequire } from 'node:module';
import { mkdirSync } from 'node:fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const URL_ = process.env.SOL_URL || 'http://localhost:8000/apps/solitaire/', OUT = 'tools/data/solitaireshots';
mkdirSync(OUT, { recursive: true });
let fail = 0;
const check = (ok, msg) => { console.log((ok ? 'ok   ' : 'FAIL ') + msg); if (!ok) fail++; };
const browser = await chromium.launch();
const INSET = { portrait: [47, 0, 34, 0], landscape: [0, 47, 21, 47] };
const errors = [];

await Promise.all(['portrait', 'landscape'].flatMap((mode) => [1, 3].map(async (draw) => {
  const port = mode === 'portrait', tag = `${mode}-draw${draw}`;
  const ctx = await browser.newContext({ viewport: port ? { width: 390, height: 844 } : { width: 844, height: 390 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true, serviceWorkers: 'block' });
  const page = await ctx.newPage();
  page.on('pageerror', (e) => errors.push(tag + ': ' + e.message));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(tag + ': ' + m.text()); });
  const insets = (m) => page.evaluate(([t, r, b, l]) => { for (const [k, v] of [['--sat', t], ['--sar', r], ['--sab', b], ['--sal', l]]) document.documentElement.style.setProperty(k, v + 'px'); relayout(); }, INSET[m]);
  const shot = (n) => page.screenshot({ path: `${OUT}/${tag}-${n}.png` });
  const boot = async () => { await page.goto(URL_); await insets(mode); await page.waitForTimeout(1300); };
  // where a player would touch the top card of a pile, clear of the notch and of other cards
  const spot = (p) => page.evaluate((p) => { const c = p < 7 ? last(S.t[p]) : p === WASTE ? card(S.q, S.p - 1) : -1, o = c < 0 ? { x: L.at[p][0], y: L.at[p][1], k: L.at[p][2] } : cards[c]; return [o.x + L.w * o.k / 2, o.y + L.h * o.k * .6]; }, p);
  const onScreen = () => page.evaluate(([t, r, b, l]) => { const W = innerWidth, H = innerHeight; return [...document.querySelectorAll('.card,.slot,#bar button')].filter((e) => e.offsetParent).every((e) => { const q = e.getBoundingClientRect(); return q.left >= Math.max(0, l - 12) - .5 && q.right <= W - Math.max(0, r - 12) + .5 && q.top >= t - .5 && q.bottom <= H - Math.max(0, b - 8) + .5; }); }, INSET[mode]);

  await page.goto(URL_);
  await page.evaluate((d) => { localStorage.clear(); localStorage.setItem('solitaire-opts', JSON.stringify({ draw: d })); addEventListener = () => {}; S = null; }, draw);
  await boot();
  check(await page.evaluate((d) => draw === d && counted === false && downs(S) === 21 && S.q.length === 24, draw), `${tag}: fresh deal`);
  check(await onScreen(), `${tag}: everything inside the safe area`);
  await shot('deal');

  // The deck, undo, resume
  await page.touchscreen.tap(...await spot(12));
  check(await page.evaluate((d) => S.p === d && hist.length === 1, draw), `${tag}: tapping the deck turns ${draw}`);
  await page.waitForTimeout(350);
  await page.tap('#bUndo');
  check(await page.evaluate(() => S.p === 0 && hist.length === 0), `${tag}: undo`);

  // Follow the hints with real taps or drags for a while
  let taps = 0, drags = 0, cardTaps = 0;
  for (let i = 0; i < 26; i++) {
    const m = await page.evaluate(() => nextMove());
    if (!m) break;
    const before = await page.evaluate(() => hist.length);
    if (m[0] === 12) await page.touchscreen.tap(...await spot(12));
    else if (drags > cardTaps && m[0] < 8 && m[1] === 1) { await page.touchscreen.tap(...await spot(m[0])); cardTaps++; }
    else {
      const [a, b] = await page.evaluate(([f, n, t]) => { const o = cards[movingCard(S, f, n)], [X, Y, k] = L.at[t], z = t < 7 && S.t[t] ? cards[last(S.t[t])].y : Y; return [[o.x + L.w * o.k * .5, o.y + 9], [X + L.w * k * .5, z + 24]]; }, m);
      await page.mouse.move(...a); await page.mouse.down(); await page.mouse.move((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, { steps: 3 }); await page.mouse.move(...b, { steps: 3 });
      if (!drags) await shot('drag');
      await page.mouse.up(); drags++;
    }
    await page.waitForTimeout(260);
    if (await page.evaluate(() => hist.length) !== before + 1) { check(false, `${tag}: move ${JSON.stringify(m)} did not land`); break; }
    taps++;
  }
  check(taps === 26, `${tag}: ${taps} moves made by touch, ${drags} drags and ${cardTaps} card taps among them`);
  await shot('play');
  check(await onScreen(), `${tag}: still inside the safe area mid-game`);
  const state = await page.evaluate(() => encode(S));
  await boot();
  check(await page.evaluate(() => encode(S)) === state, `${tag}: game resumes after closing the app`);
  await page.tap('#bHint'); await page.waitForTimeout(300);
  check(await page.evaluate(() => document.querySelectorAll('.hl').length > 0), `${tag}: hint lights something up`);
  await shot('hint');
  await page.evaluate(() => clearHint());

  // A bad tap and a bad drop must change nothing
  const n0 = await page.evaluate(() => hist.length);
  const c = await page.evaluate(() => { for (let i = 0; i < 7; i++) if (S.t[i]) return i; }), at = await spot(c);
  await page.mouse.move(...at); await page.mouse.down(); await page.mouse.move(at[0] + 12, at[1] + 60, { steps: 4 }); await page.mouse.up();
  check(await page.evaluate(() => hist.length) === n0, `${tag}: dropping on nothing puts the card back`);

  // The longest column there can be: six backs under King to Ace
  await page.evaluate(() => { window.keep = S; const run = []; for (let r = 12; r >= 0; r--) run.push(chr((r << 2) | (r & 1))); const used = new Set(run), rest = [...Array(52).keys()].map(chr).filter((x) => !used.has(x)); S = { t: [...['', '', '', '', ''].map(() => ''), '', rest.splice(0, 6).join('') + run.join('')], d: [0, 0, 0, 0, 0, 0, 6], f: [0, 0, 0, 0], q: rest.join(''), p: 9 }; render(); });
  await page.waitForTimeout(400);
  check(await onScreen(), `${tag}: a 19-card column fits`);
  await shot('longest');
  await page.evaluate(() => { S = window.keep; render(); });

  // Turning the phone mid-game
  await page.setViewportSize(port ? { width: 844, height: 390 } : { width: 390, height: 844 });
  await insets(port ? 'landscape' : 'portrait'); await page.waitForTimeout(500);
  check(await page.evaluate((p) => L.port === !p, port), `${tag}: turning the phone lays the table out again`);
  await page.setViewportSize(port ? { width: 390, height: 844 } : { width: 844, height: 390 });
  await insets(mode); await page.waitForTimeout(300);

  for (const [id, n] of [['#bMenu', 'menu'], ['[data-a=how]', 'how']]) { await page.tap(id); await page.waitForTimeout(150); check(await page.evaluate(() => sheet.scrollHeight <= sheet.clientHeight + 1), `${tag}: ${n} sheet fits without scrolling`); await shot(n); }
  await page.tap('[data-a=x]');
  await page.evaluate(() => showStats()); await shot('scores'); await page.evaluate(() => closeSheet());

  // Play the winning line; the last real move must set the game finishing by itself
  const left = await page.evaluate(() => {
    for (let k = 1; k < 3000; k++) {
      const m = nextMove();
      if (!m) return -1;
      if (finishLine(apply(S, m, draw), draw)) { doMove(m); return k; }
      hist.push(encode(S)); step(m);
    }
  });
  check(left > 0 && await page.evaluate(() => busy && !won), `${tag}: following hints leads to the automatic finish (${left} more moves)`);
  const mid = await page.evaluate(() => encode(S));
  await page.waitForTimeout(300); await shot('finish');
  await boot(); // closed and reopened just then: it must carry on
  check(await page.evaluate((e) => encode(S) !== e && (busy || won), mid), `${tag}: a reopened game finishes too`);
  await page.waitForFunction(() => won, null, { timeout: 15000 });
  await page.waitForTimeout(3000); await shot('cascade');
  await page.waitForSelector('#modal.on'); await page.waitForTimeout(500); await shot('win');
  check(await page.evaluate(() => stats.won === 1 && stats.played === 1), `${tag}: win counted once`);
  await page.tap('[data-a=new]'); await page.waitForTimeout(200);
  check(await page.evaluate(() => !won && hist.length === 0 && founds(S) === 0), `${tag}: new game after a win`);
  await ctx.close();
})));

{ // rules and stuck detection, against the page's own core
  const page = await browser.newPage(); await page.goto(URL_);
  const r = await page.evaluate(() => {
    const out = {}, A = deal(80);
    out.unique = new Set(A.t.join('') + A.q).size === 52;
    const lost = decode('0' + chr(0 * 4 + 1 + 4) + '|0|0|0|0|0|0~0,0,0,0~0~');
    out.stuck = JSON.stringify(progress(lost, 1)) === '[]';
    out.lists = Object.values(DEALS).every((l) => l.length === 1000);
    out.slow = 0;
    for (const d of [1, 3]) { let s = 0; for (let i = 0; i < 40; i++) { s += parseInt(DEALS[d][i], 36); const t = performance.now(); if (!solve(deal(s * 8 + i % 8), d, HINT_NODES)) out.unsolved = s; out.slow = Math.max(out.slow, performance.now() - t); } }
    return out;
  });
  check(r.unique, 'a deal holds 52 different cards'); check(r.stuck, 'a dead position is recognised'); check(r.lists && !r.unsolved, `listed deals are winnable (slowest first hint ${Math.round(r.slow)} ms)`);
  await page.close();
}
{ // a home-screen launch as iOS does it: no safe areas yet, page short by the status bar
  const ctx = await browser.newContext({ viewport: { width: 390, height: 797 }, screen: { width: 390, height: 844 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true, serviceWorkers: 'block' });
  await ctx.addInitScript(() => { Object.defineProperty(navigator, 'standalone', { value: true }); });
  const page = await ctx.newPage(); page.on('pageerror', (e) => errors.push('launch: ' + e.message));
  await page.goto(URL_); await page.waitForTimeout(1400);
  const box = () => page.evaluate(() => ({ status: $('status').getBoundingClientRect().top, cards: slots[FOUND].getBoundingClientRect().top, bar: bar.getBoundingClientRect().bottom, fit: document.querySelector('meta[name=viewport]').content.includes('viewport-fit=cover') }));
  const a = await box();
  check(a.status >= 58 && a.cards > a.status && a.bar <= 797 && a.bar >= 785 && a.fit, `launch without safe areas: clear of the clock, buttons low ${JSON.stringify(a)}`);
  await page.screenshot({ path: `${OUT}/launch.png` });
  await page.evaluate(() => { document.documentElement.style.setProperty('--sat', '47px'); document.documentElement.style.setProperty('--sab', '34px'); });
  await page.waitForTimeout(200);
  const b = await box();
  check(b.status === a.status - 3, `safe areas that arrive late are picked up ${JSON.stringify(b)}`);
  await page.setViewportSize({ width: 390, height: 844 }); await page.waitForTimeout(300);
  const c = await box();
  check(c.bar > b.bar + 10 && c.bar <= 844 - 26, `buttons move down when the page gets its full height ${JSON.stringify(c)}`);
  await ctx.close();
}
{ // offline
  const ctx = await browser.newContext(), page = await ctx.newPage();
  await page.goto(URL_); await page.evaluate(() => navigator.serviceWorker.ready); await page.waitForTimeout(500);
  await ctx.setOffline(true); await page.reload(); await page.waitForTimeout(500);
  check(await page.evaluate(() => typeof S === 'object' && document.querySelectorAll('.card').length === 52), 'plays offline');
  await ctx.close();
}
check(!errors.length, 'no page errors ' + errors.join(' | '));
await browser.close();
console.log(fail ? `${fail} FAILED` : 'all good'); process.exit(fail ? 1 : 0);
