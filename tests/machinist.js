// Proefrijder voor de machinistenrit: rijdt één rit volgens de borden en geeft het oordeel terug.
// await import('/tests/machinist.js'); await proefrit('icm', 1, 'den haag centraal', 'gouda')
const N = n => __rt.NET.opNaam.get(n), RK = {icm:1.3, virm:1.3, sng:1.4, e320:1.9};
window.proefrit = async (type, niveau = 1, van = 'den haag centraal', naar = 'gouda', slordig = false) => {
  __rt.kiesRol('machinist', niveau); __rt.kiesReis(N(van), N(naar), type === 'sng' ? 'spr' : type === 'e320' ? 'es' : 'ic', 0, type); __rt.vertrek();
  const sp = __rt.spel, D = __rt.dienst().delen[0], sig = __rt.reis().trein === 'e320' ? 2100 : 700, rk = RK[type]*.8; let t = 0, stil = 0;
  while (sp.modus === 'rijden' && t < 900){
    const m = sp.mach, s = sp.s, v = sp.v; __rt.stap(.25, 40); t += .25; if (t % 10 === 0) await new Promise(r => setTimeout(r));
    if (m.fase === 'deuren'){ if (m.vertrek) __rt.doeActie(); continue; } if (m.fase === 'stil'){ stil = m.afw; __rt.doeActie(); break; }
    let mag = 999; for (const x of D.lim){ const d = x.s - s; if (d <= 0) mag = x.v; } for (const x of D.lim){ const d = x.s - s; if (d > 0) mag = Math.min(mag, 3.6*Math.sqrt((x.v/3.6)**2 + 2*rk*Math.max(0, d - 15))); }
    const stop = p => { const d = p - s; if (d < 400*(sig/700)*3) mag = Math.min(mag, d < 1 ? 0 : 3.6*Math.sqrt(2*rk*d)); };
    const rood = D.rood && !(__rt.sein(D.rood) === 'groen'); if (rood) stop(D.rood*sig - 25); if (m.geel) mag = Math.min(mag, Math.max(40, mag)); stop(D.B - .5);
    if (!slordig && D.toeter && m.toet === null && D.toeter - s < 200) __rt.toeterDruk();
    __rt.zetHendel(slordig ? 300 : mag < 5 && mag > 0 ? 5 : Math.floor(mag/5)*5); if (mag === 0) __rt.zetHendel(0);
  }
  const m = sp.mach; return {t:Math.round(t), modus:sp.modus, plan:D.tijd, rit:Math.round(m.rit), afw:+(m.afw||0).toFixed(1), teHard:m.teHard, door:m.door, toet:m.toet, vmax:Math.round(m.vmax), rood:D.rood, lim:D.lim.map(x => Math.round(x.s) + ':' + x.v).join(' '), B:D.B};
};
