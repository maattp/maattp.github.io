// Four small churches: Salvation Army, New Apostolic, Hanover Missionary and Hope Community. Plans, ridges and eaves from the lidar and the aerial photo; the fronts are plain guesses
import { K } from './city.js';
import { txt, bg } from './facade.js';
import { DK, WH, HN, AV, GE } from './downtown.js';
import { within, ZONES, stalls, pave, lawn, letters, gone, WHT, YEL, dumps } from './strip.js';
import { unit } from './bigstores.js';
import { site, block, rows, exit, lobby, roofed, wallSign, bar, tri3, quad3 } from './places.js';
const BR = [.135, .092, .066], TAN = [.25, .165, .115], SL = [.075, .08, .09], ST = [.50, .47, .41], W3 = { fr: [.56, .55, .52], sill: ST };
const cross = (F, t, y, o, h = 1.8, c = [.62, .6, .55]) => { bar(F, [t, y, o], [t, y + h, o], .06, c); F.box(t - h * .28, t + h * .28, y + h * .62, y + h * .62 + .11, o - .05, o + .05, K.trim, c); };
const base = (G, c = ST) => G.box(-.02, G.L + .02, -.6, .5, -.02, .06, K.concrete, c, 61), card = (a, b, c = '#f4f1e8', f = '#27324a') => (g, w, h) => { bg(g, w, h, c); txt(g, a, w / 2, h * .38, h * .27, GE, f, { max: w * .9, w: 700 }); txt(g, b, w / 2, h * .72, h * .15, AV, f, { max: w * .84, w: 600 }); };

// ==== The Salvation Army, 12th Street: a low steep-topped hall between slate-roofed aisles, a shed behind
site('SA', 857, -421, -9); ZONES.push(['SA', -28, 11, -20, 26]);
within('SA', 'SAq', () => {
  const Y = 280.95, B = [.29, .125, .085], he = 2.8, yb = 4.3, yr = 6.9, a = -9, d = 10, m = .5, vb = -4.7, vd = 5.9, s0 = -12.2, s1 = 8;
  block('SA', Y, s0, s1, a, d, he, K.redBrick, B, { N: G => { base(G); rows(G, -8.6, 5, 5, 1.5, 1, 2.3, 2, W3); }, S: G => { base(G); rows(G, -9, 0, 4, 1.5, 1, 2.3, 2, W3); exit(G, 6, DK);
    const P = (s, y, v, e = 0) => G.p(G.t(s) + e, y, v - d); for (const [p, y0, q, y1, c] of [[a - .4, he - .05, vb, yb, SL], [vb, yb, m, yr, BR], [m, yr, vd, yb, BR], [vd, yb, d + .4, he - .05, SL]]) quad3(G.B, P(s0 - .4, y0, p), P(s0 - .4, y1, q), P(s1 + .4, y1, q), P(s1 + .4, y0, p), K.shingle, c);
    for (const s of [s0, s1]) { const L = [[a, he], [vb, yb], [m, yr], [vd, yb], [d, he]].map(([v, y]) => P(s, y - .04, v)), t = (p, q, r) => s === s1 ? tri3(G.B, p, q, r, K.siding, [.56, .53, .46]) : tri3(G.B, r, q, p, K.siding, [.56, .53, .46]); t(L[0], L[1], L[4]); t(L[1], L[3], L[4]); t(L[1], L[2], L[3]); } },
    W: G => { base(G); const t = G.t(-2); lobby(G, -3.6, -.4, 2.5, { dw: 2, fr: DK, d: 4 }); roofed(G, t - 2.6, t + 2.6, 2.7, .25, 2.2, WH); rows(G, 4, 7.6, 2, 1.2, 1, 2.3, 1, W3); cross(G, G.t(.5), 4.1, .12, 1.9); letters(G, G.t(.5), 3.3, .5, 'THE SALVATION ARMY', '#b3161c', { f: HN, w: 7, out: .1, lit: .8 }); }, E: G => { base(G); rows(G, -5, 6, 3, 1.4, 1, 2.3, 2, W3); } }, { noroof: 1 });
  block('SA', 280.5, -1.5, 6.5, 10.6, 17.8, 3.4, K.siding, [.55, .53, .47], { S: G => G.box(1.2, 4.4, .05, 2.5, -.02, .05, K.garage, WH), W: G => exit(G, 12.4, DK) }, { sideGable: [3.4, 4.8, BR] });
  gone(-13.4, 9, -10.4, 19); pave(-28, -19.6, -17, 25); pave(-19.6, 10.6, 10.4, 25); pave(-16.4, -12.4, -11.6, 1.8); lawn(-19.2, -16.6, -10.6, 9.8); wallSign(-17.6, -15.4, 'N', 2.4, 1.1, card('The Salvation Army', 'ALL ARE WELCOME', '#f4f1e8', '#8e1218'), { c: B }); stalls('SA', -28, -8, -28, 22, -5, { c: WHT, fill: .25 }); dumps(-24, 23.6, 'S', 1);
});

// ==== New Apostolic Church, 11th Street at 13th Avenue: one small gabled hall, its end to the street
site('NA', 664, -381, -13); ZONES.push(['NA', -8, 12, -18, 33]);
within('NA', 'NAq', () => {
  const Y = 279.45, B = [.47, .40, .285];
  block('NAq', Y, -7.2, 11.2, -3.1, 6.3, 4.7, K.yellowBrick, B, { W: G => { base(G); const t = G.L / 2; lobby(G, 0, 3.2, 2.7, { dw: 2, fr: DK, d: 3 }); roofed(G, t - 2.2, t + 2.2, 2.85, .22, 1.8, WH); cross(G, t, 3.9, .12, 2.1); for (const e of [-3.3, 3.3]) G.win(t + e, 1, .8, 2.4, W3); }, S: G => { base(G); rows(G, -4.4, 8.6, 5, 1.1, 1.1, 3.4, 1, W3); }, N: G => { base(G); rows(G, -4.4, 8.6, 5, 1.1, 1.1, 3.4, 1, W3); }, E: G => { base(G); exit(G, 4.6, DK); } }, { sideGable: [4.7, 7.5, BR] });
  gone(-7.4, 4.2, -8, 12); pave(-3.2, -.8, -18, -8.8); pave(-7.6, 11.4, 12, 32.6); lawn(-9, -3.4, -18, -7.6); lawn(4, 11, -18, 10.4); stalls('NA', 11.2, 13.4, 11.2, 31.6, -5.2, { c: YEL, fill: .2 }); stalls('NA', -7.4, 16.8, -7.4, 31.6, 5.2, { c: YEL, fill: .2 }); wallSign(6.6, -14, 'N', 2.2, 1, card('New Apostolic Church', 'ALL ARE WELCOME'), { c: B });
});

// ==== Hanover Missionary Church, 11th Street: a square hall under a pyramid roof, flat wings round it
site('MC', 1028, -409, -13); ZONES.push(['MC', -21, 11, -16, 31]);
within('MC', 'MCq', () => {
  const Y = 282, B = [.30, .15, .10], FL = { rc: [.14, .105, .085], cap: [.2, .15, .12] };
  block('MC', Y, -12.2, 6.2, -11, 8.9, 5, K.redBrick, B, { N: G => { base(G); rows(G, -9, 3, 4, 1.2, 1.4, 3.8, 1, W3); }, E: G => { base(G); rows(G, 3, 6, 2, 1.2, 1.4, 3.8, 1, W3); } }, { hip: 8.7, rc: TAN });
  block('MC', Y, -17.8, -1, 8.9, 16.8, 3.8, K.redBrick, B, { S: G => { base(G); const t = G.t(-11.6); lobby(G, -14.6, -8.6, 2.9, { dw: 2, fr: DK, d: 5 }); roofed(G, t - 4.6, t + 4.6, 3, .4, 3.2, [.5, .47, .4], { pk: K.redBrick, pc: B }); rows(G, -5.6, -3, 2, 1.4, 1, 2.6, 2, W3); letters(G, t, 3.04, .32, 'HANOVER MISSIONARY CHURCH', '#3a2a20', { f: GE, w: 7, out: 3.26, lit: .7 }); }, W: G => { base(G); rows(G, 11, 15, 2, 1.4, 1, 2.6, 2, W3); } }, FL);
  block('MC', Y, -1, 8.8, 8.9, 14.6, 3.7, K.redBrick, B, { S: G => { base(G); rows(G, 1, 7, 3, 1.4, 1, 2.6, 2, W3); }, E: G => { base(G); exit(G, 11, DK); unit(G, 3.7, 3, 2, 1.8, 1.6, 1.1); } }, FL); block('MC', Y, 6.2, 9, -9.6, -3.2, 3.2, K.redBrick, B, { E: G => { base(G); exit(G, -6, DK); } }, FL);
  block('MC', Y, -18.4, -12.2, -6.8, 8.9, 3.8, K.redBrick, B, { N: G => { base(G); exit(G, -15, DK); }, W: G => base(G) }, FL);
  gone(-19.4, 9.8, -12, 17.6); pave(-18.6, 11, 19.4, 28); pave(1, 10, 15.4, 19.4); stalls('MC', 1.4, 15.8, 10, 15.8, 5.2, { c: WHT, fill: .3, acc: [0, 1, 2] }); wallSign(5, 30, 'S', 2.8, 1.2, card('Hanover Missionary', 'CHURCH'), { c: B });
});

// ==== Hope Community Church, 24th Avenue: one big hipped roof, a covered drive before the doors
site('HP', 1202, -65, -12); ZONES.push(['HP', -22, 42, -20, 34]);
within('HP', 'HPq', () => {
  const Y = 288.3, B = [.40, .27, .19], he = 4.4;
  block('HP', Y, -12.6, 31.3, -13.1, 9.1, he, K.redBrick, B, { S: G => { base(G); rows(G, -10, -3.6, 3, 1.5, 1.1, 3, 2, W3); rows(G, 10.6, 28, 6, 1.5, 1.1, 3, 2, W3); }, N: G => { base(G); rows(G, -9, 28, 10, 1.5, 1.1, 3, 2, W3); exit(G, 5.4, DK); }, W: G => { base(G); exit(G, -2, DK, { n: 2, glass: 1 }); rows(G, -10, -6, 2, 1.5, 1.1, 3, 2, W3); rows(G, 2.4, 6.4, 2, 1.5, 1.1, 3, 2, W3); cross(G, G.L / 2, 2.6, .12, 1.5); }, E: G => { base(G); exit(G, 4, DK); G.box(G.t(-9), G.t(1), -.3, 1.8, 4.2, 4.3, K.siding, [.4, .36, .3]); unit(G, 0, G.t(-6.6), -2.2, 2, 2, 1.7); unit(G, 0, G.t(-3), -2.2, 2, 2, 1.7); } }, { hip: 10.1, rc: TAN });
  block('HPq', Y, 9.1, 13, -7.2, .8, 3.4, K.redBrick, B, { E: G => { base(G); lobby(G, -5.6, -.8, 2.8, { dw: 2, fr: DK, d: 3 }); const L = G.L, D = 7, P = (t, y, v) => G.p(t, y, v), e = .3, m = L / 2, ye = 3.4, yr = 5.8; quad3(G.B, P(-e, ye, -5), P(-e, ye, D), P(m, yr, D - 3.4), P(m, yr, -5), K.shingle, TAN); quad3(G.B, P(L + e, ye, D), P(L + e, ye, -5), P(m, yr, -5), P(m, yr, D - 3.4), K.shingle, TAN); tri3(G.B, P(-e, ye, D), P(L + e, ye, D), P(m, yr, D - 3.4), K.shingle, TAN); roofed(G, -e, L + e, 3, .42, D, WH, { pk: K.redBrick, pc: B }); letters(G, m, 3.06, .34, 'HOPE COMMUNITY CHURCH', '#3a2a20', { f: GE, w: 6.4, out: D + .06, lit: .7 }); } }, { noroof: 1 });
  gone(-13.8, 36.6, -16.4, 21); pave(-16.4, 41, 12.6, 33); lawn(-21, -14.4, -12, 10); lawn(-20, 2, 25.6, 33.6); const o = { c: WHT, fill: .25 }; stalls('HP', 16, 21, 27, 21, 5.2, o); stalls('HP', 41, 16, 41, 33, -5.4, o); wallSign(-19.6, 14.6, 'W', 2.8, 1.2, card('Hope Community', 'CHURCH'), { c: B });
});
