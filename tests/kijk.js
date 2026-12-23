// Hulpje voor schermafdrukken: kijk(trein, plek, camera [x,y,z,kijk naar x,y,z], van, naar); st(naam, trein, camera) zet de trein bij een station
const N = n => __rt.NET.opNaam.get(n);
function kaal(aan = true){ for (const e of document.getElementById('scene').parentElement.children) if (e.id !== 'scene' && e.tagName !== 'SCRIPT') e.style.visibility = aan ? 'hidden' : ''; }
window.kaal = kaal;
window.kijk = async (type, s, c, van = 'den haag centraal', naar = 'gouda') => { __rt.kiesReis(N(van), N(naar), type === 'sng' ? 'spr' : type === 'e320' ? 'es' : 'ic', 0, type); __rt.vertrek(); __rt.spel.s = s; __rt.stap(3); kaal(); __rt.foto(...c); return JSON.stringify([__rt.renderer.info.render, __rt.renderer.info.memory, __rt.bag(), __rt.spel.s]); };
// vrije camera op wereldplek; plaatje over het spel heen
window.vrij = (x, y, z, a, b, c) => { const k = __rt.camera; k.position.set(x, y, z); k.lookAt(a, b, c); k.updateMatrixWorld(); __rt.renderer.render(__rt.scene, k); let w = document.getElementById('__im'); if (!w){ w = document.createElement('img'); w.id = '__im'; w.style.cssText = 'position:fixed;inset:0;width:100%;z-index:99999'; document.body.append(w); } w.hidden = false; w.src = document.getElementById('scene').toDataURL('image/jpeg', .85); };
