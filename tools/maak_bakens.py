#!/usr/bin/env python3
"""Herkenbare hoge gebouwen (kerktorens, bijzondere bouwwerken en hoogbouw) voor data/bakens.json.
python3 tools/maak_bakens.py [werkmap]     de werkmap bewaart de opgehaalde kaarten; standaard een map in de tijdelijke map
Bronnen, alle zonder sleutel: 3DBAG (grondvlak en hoogte), AHN via PDOK (hoogtekaart 0,5 m), OpenStreetMap en Wikipedia (plek en hoogte).
tools/bakens/  kerken_spec.py  de kerktorens: geledingen, kleur en bron van de hoogte per toren
               hoog_spec.py    de bijzondere bouwwerken: Euromast, Erasmusbrug, Rembrandttoren, Hoftoren en andere
               flats.py, flatsuit.py  alle panden van meer dan 38 m bij een station; daarvan de hoogbouw die je van het spoor ziet, als blok
               maat.py, schip.py      breedte per hoogte, stand en kerkschip uit de hoogtekaart
               kerken.json     per toren de gemeten plek, stand en breedte per hoogte (invoer voor kerken_spec.py)
Nodig: python3 met numpy en Pillow. Eerste keer ongeveer een kwartier (geschat), daarna uit de werkmap."""
import json,os,re,shutil,subprocess,sys,tempfile
HIER=os.path.dirname(os.path.abspath(__file__)); WORTEL=os.path.dirname(HIER); W=os.path.abspath(sys.argv[1] if len(sys.argv)>1 else os.path.join(tempfile.gettempdir(),'rekentrein-bakens')); os.makedirs(W,exist_ok=True)
net=json.loads(re.search(r'<script type="application/json" id="netwerk">(.*?)</script>',open(os.path.join(WORTEL,'index.html'),encoding='utf8').read(),re.S).group(1))
json.dump(net,open(os.path.join(W,'netwerkT.json'),'w')); k=net['knopen']; json.dump([[c,n,round(sum(k[i][0] for i in q)/len(q)),round(sum(k[i][1] for i in q)/len(q)),t] for c,n,t,q in net['stations']],open(os.path.join(W,'stations.json'),'w')); shutil.copy(os.path.join(HIER,'bakens','kerken.json'),os.path.join(W,'kerken2.json'))
def doe(m,*a): print('==',m,flush=True); subprocess.run([sys.executable,os.path.join(HIER,'bakens',m+'.py'),*a],cwd=W,check=True)
if not os.path.exists(os.path.join(W,'flats.json')): doe('flats')
doe('flatsuit'); doe('schrijf',os.path.join(WORTEL,'data','bakens.json'))
