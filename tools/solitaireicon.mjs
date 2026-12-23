// Draws the Solitaire home-screen icons (needs Playwright). Full bleed and
// opaque: iOS rounds the corners itself.
//   node tools/solitaireicon.mjs
import { createRequire } from 'node:module';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
const { chromium } = createRequire(import.meta.url)('playwright');
const dir = fileURLToPath(new URL('../apps/solitaire/', import.meta.url));
const html = readFileSync(dir + 'index.html', 'utf8');
const grab = (name) => new Function(`return ${html.match(new RegExp(`const ${name} = (\\[[\\s\\S]*?\\n\\]);`))[1]}`)();
const SUIT = grab('SUIT'), A = grab('RANKS')[0][1];
const cardArt = (x, y, turn, fill, inner) => `<g transform="translate(${x} ${y}) rotate(${turn})"><g filter="url(#sh)"><rect x="-128" y="-178" width="256" height="356" rx="30" fill="#fffefb"/></g><g fill="${fill}">${inner}</g></g>`;
const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="100%" height="100%" style="display:block">
<defs><radialGradient id="g" cx=".5" cy=".32" r=".85"><stop offset="0" stop-color="#2fa06d"/><stop offset=".6" stop-color="#157049"/><stop offset="1" stop-color="#0c4a2f"/></radialGradient>
<filter id="sh" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="9" stdDeviation="11" flood-color="#03150d" flood-opacity=".5"/></filter></defs>
<rect width="512" height="512" fill="url(#g)"/>
${cardArt(178, 262, -15, '#d3121f', `<g transform="translate(-112 -158) scale(.92)"><path d="${SUIT[1]}"/></g>`)}
${cardArt(302, 268, 9, '#15171c', `<g transform="translate(-104 -154) scale(.74)"><path d="${A}"/></g><g transform="translate(-92 -62) scale(1.84)"><path d="${SUIT[0]}"/></g>`)}
</svg>`;
const b = await chromium.launch();
for (const s of [180, 192, 512]) {
  const p = await b.newPage({ viewport: { width: s, height: s } });
  await p.setContent(`<body style="margin:0">${svg}</body>`);
  await p.screenshot({ path: `${dir}icon-${s}.png` });
  await p.close();
}
await b.close();
