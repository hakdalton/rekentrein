// Geluid proefluisteren zonder luidspreker: speelt een stukje rit versneld af in een OfflineAudioContext
// en stuurt de opname als WAV naar een ontvanger op deze computer. Laden: await import('/tests/geluid.js')
export async function opname(naam, duur, voorbereiding, perStap, ontvanger = 'http://127.0.0.1:8999/'){
  const g = __rt.geluid, ctx = new OfflineAudioContext(2, Math.round(duur*44100), 44100), fps = 30;
  if ('speechSynthesis' in window) speechSynthesis.speak = () => {};
  g.los(); voorbereiding(); g.klok(0); g.geluidAan(ctx); __rt.spel.pauze = false; const log = [];
  for (let i = 0; i < duur*fps; i++){ g.klok(i/fps); if (perStap) perStap(i/fps, __rt.spel); __rt.update(1/fps); if (i%30 === 0) log.push(Math.round(__rt.spel.v*3.6)); }
  __rt.spel.pauze = true; const b = await ctx.startRendering(); g.los();
  const L = b.getChannelData(0), Rr = b.getChannelData(1), uit = new Int16Array(L.length*2); let piek = 0; for (let i = 0; i < L.length; i++){ piek = Math.max(piek, Math.abs(L[i]), Math.abs(Rr[i])); uit[2*i] = Math.max(-1, Math.min(1, L[i]))*32767; uit[2*i+1] = Math.max(-1, Math.min(1, Rr[i]))*32767; }
  await fetch(ontvanger + naam, {method:'POST', mode:'no-cors', body:new Blob([uit])}); return {naam, piek:+piek.toFixed(2), kmu:log.join(' ')};
}
