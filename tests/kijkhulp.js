// Hulpje om stations te bekijken in de preview: await import('/tests/kijkhulp.js') en daarna KH.start('van','naar'), KH.bij('CODE'), KH.F(...)
const w = ms => new Promise(r => setTimeout(r, ms));
window.KH = { k:0,
  start(van, naar, tr = 'spr'){ const r = window.__rt, N = r.NET.opNaam; r.kiesReis(N.get(van), N.get(naar), tr); r.kiesRol('machinist', 0); document.getElementById('kInstap').click(); return r.reis().stops.map((s, k) => s.code + ' ' + Math.round(r.reis().S[k])).join(', '); },
  async bij(code, wacht = 8000){ const r = window.__rt, R = r.reis(), k = R.stops.findIndex(s => s.code === code); if (k < 0) return 'niet op de route: ' + R.stops.map(s => s.code); this.k = k; r.foto(); r.spel.s = R.S[k] - 60; r.spel.v = 0; for (let i = 0; i < 5; i++) r.update(.05); await w(wacht); for (let i = 0; i < 5; i++) r.update(.05); const g = r.GEBOUWEN.get(k); return {k, S:R.S[k], klaar:g && g.klaar, fout:g && (g.omFout || g.fout) || null}; },
  // camera: langs het spoor t.o.v. de stopplek, dwars (positief = rechts), hoogte; daarna hetzelfde voor het kijkpunt
  F(ds, off, y, ds2, off2, y2){ const r = window.__rt, S = r.reis().S[this.k], s0 = r.spel.s; r.foto(-off, y, S + ds - s0 + 2, -off2, y2, S + ds2 - s0 + 2); r.update(.01); },
  meet(n = 300){ const r = window.__rt, t = performance.now(); for (let i = 0; i < n; i++) r.update(.016); return ((performance.now() - t)/n).toFixed(3) + ' ms per update'; } };
// het gewone beeld bij stilstand op het perron (zoals de speler het ziet): await KH.stil('haarlem','amsterdam centraal','ASD')
KH.stil = async (a, b, c) => { KH.start(a, b); const u = await KH.bij(c, 11000), r = window.__rt; r.spel.vasteCam = null; r.spel.v = 0; r.spel.wisselCam = true; for (let i = 0; i < 60; i++) r.update(.03); await w(1500); return [u, r.plek()]; };
