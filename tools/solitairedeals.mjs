// Regenerates the winnable-deal lists in apps/solitaire/index.html (DEALS).
// Keeps a seed only if the app's own solver wins it, in all eight suit
// relabellings, well inside the budget the app gives a hint -- so a hint taken
// from the first move always leads to a win. Re-run after changing deal(),
// apply() or solve(). About a minute on four cores.
//
//   node tools/solitairedeals.mjs          # rewrites the DEALS line in place
import { readFileSync, writeFileSync } from 'node:fs';
import { once } from 'node:events';
import { availableParallelism } from 'node:os';
import { Worker, isMainThread, parentPort } from 'node:worker_threads';
import { fileURLToPath } from 'node:url';

const FILE = new URL('../apps/solitaire/index.html', import.meta.url);
const COUNT = 1000, BUDGET = 10000, BATCH = 16;
const html = readFileSync(FILE, 'utf8');

if (!isMainThread) {
  const src = html.split('/*CORE-START*/')[1].split('/*CORE-END*/')[0];
  const { deal, solve } = new Function(src + '; return { deal, solve };')();
  parentPort.on('message', ({ draw, from }) => {
    const good = [];
    for (let s = from; s < from + BATCH; s++) {
      let ok = true;
      for (let v = 0; v < 8 && ok; v++) ok = !!solve(deal(s * 8 + v), draw, BUDGET);
      if (ok) good.push(s);
    }
    parentPort.postMessage(good);
  });
} else {
  const workers = Array.from({ length: availableParallelism() }, () => new Worker(fileURLToPath(import.meta.url)));
  // A list is one base-36 digit per deal: the gap from the previous winnable seed.
  const list = async (draw) => {
    const found = [];
    let next = 1;
    await Promise.all(workers.map(async (w) => {
      while (found.length < COUNT) { // every batch handed out is waited for, so no seed is skipped
        const from = next; next += BATCH;
        w.postMessage({ draw, from });
        const [good] = await once(w, 'message');
        found.push(...good);
      }
    }));
    const seeds = found.sort((a, b) => a - b).slice(0, COUNT);
    console.log(`draw ${draw}: ${COUNT} winnable of the first ${seeds.at(-1)} seeds`);
    return seeds.map((s, i) => {
      const gap = s - (i ? seeds[i - 1] : 0);
      if (gap > 35) throw new Error('gap too long for one digit');
      return gap.toString(36);
    }).join('');
  };
  const line = `const DEALS = { 1: '${await list(1)}', 3: '${await list(3)}' };`;
  if (!/const DEALS = \{.*\};/.test(html)) throw new Error('DEALS line not found');
  writeFileSync(FILE, html.replace(/const DEALS = \{.*\};/, line));
  await Promise.all(workers.map((w) => w.terminate()));
}
