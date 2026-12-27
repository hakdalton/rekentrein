#!/usr/bin/env python3
"""Haalt per station de panden uit de 3DBAG (3DGI, CC BY 4.0) en bewaart ze klein in data/pand/<CODE>.bin (ingepakte JSON).
gebruik: python3 tools/haal_panden.py stations.json data/pand [CODE ...]
Zelfde vraag en zelfde velden als het spel zelf stelde (LoD 1.3), dus het beeld blijft gelijk. Maten in hele centimeters."""
import gzip, json, sys, time, os, urllib.request, urllib.parse, concurrent.futures as cf
S, U = sys.argv[1:3]; ALLEEN = set(sys.argv[3:]); os.makedirs(U, exist_ok=True)
VELDEN = 'geom,identificatie,b3_z_dak_70p,b3_z_dak_min,b3_z_nok,b3_z_maaiveld,b3_dak_type,b3_is_glas_dak,oorspronkelijkbouwjaar'
M = 644
def vraag(b):
    q = urllib.parse.urlencode({'service':'WFS','version':'2.0.0','request':'GetFeature','outputFormat':'application/json','srsName':'EPSG:28992','typeNames':'BAG3D:lod13','bbox':','.join(map(str, b)) + ',EPSG:28992','count':20000,'propertyName':VELDEN})
    with urllib.request.urlopen(urllib.request.Request('https://api.3dbag.nl/latest/wfs?' + q, headers={'User-Agent':'python-urllib', 'Accept-Encoding':'gzip'}), timeout=120) as r:
        d = r.read(); 
        if r.headers.get('Content-Encoding') == 'gzip': d = gzip.decompress(d)
        return json.loads(d)
cm = lambda v: None if v is None else round(v*100)
def pak(st):
    p = f'{U}/{st["c"]}.bin'
    if os.path.exists(p) and not ALLEEN: return st['c'], 'was er al', os.path.getsize(p)
    r = st['r']; b = [round(st['x'] + r[0] - M), round(st['y'] + r[1] - M), round(st['x'] + r[2] + M), round(st['y'] + r[3] + M)]
    for poging in range(4):
        try: d = vraag(b); break
        except Exception as e:
            if poging == 3: return st['c'], 'FOUT ' + str(e)[:90], 0
            time.sleep(4*(poging + 1))
    F = d.get('features') or []
    if d.get('numberMatched', len(F)) > len(F): return st['c'], f'FOUT afgekapt {len(F)} van {d.get("numberMatched")}', 0
    E, N = round(st['x']), round(st['y']); P, PI, D, L = [], {}, [], []
    for f in F:
        q, g = f['properties'], f['geometry']; dt = q.get('b3_dak_type')
        if dt not in D: D.append(dt)
        v = [(q.get('identificatie') or '').replace('NL.IMBAG.Pand.', ''), q.get('oorspronkelijkbouwjaar'), D.index(dt), 1 if q.get('b3_is_glas_dak') else 0, cm(q.get('b3_z_maaiveld')), cm(q.get('b3_z_nok'))]
        s = json.dumps(v)
        if s not in PI: PI[s] = len(P); P.append(v)
        for pl in ([g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']):
            R = []
            for ring in pl:
                c = [(round((p[0] - E)*100), round((p[1] - N)*100)) for p in ring]
                if len(c) > 1 and c[0] == c[-1]: c = c[:-1]
                o = []; vx = vy = 0
                for x, y in c: o += [x - vx, y - vy]; vx, vy = x, y
                R.append(o)
            L.append([PI[s], cm(q.get('b3_z_dak_70p')), cm(q.get('b3_z_dak_min'))] + (R[0] if len(R) == 1 else R))
    t = json.dumps({'v':1, 'x':E, 'y':N, 'd':D, 'p':P, 'f':L}, separators=(',', ':'), ensure_ascii=False)
    g = gzip.compress(t.encode(), 9, mtime=0)
    with open(p + '.tmp', 'wb') as fh: fh.write(g)
    os.replace(p + '.tmp', p); time.sleep(.3)
    return st['c'], f'{len(P)} panden {len(L)} delen', len(g)
A = [s for s in json.load(open(S)) if not ALLEEN or s['c'] in ALLEEN]; tot = 0; fout = 0
with cf.ThreadPoolExecutor(2) as ex:
    for n, (c, w, g) in enumerate(ex.map(pak, A), 1):
        tot += g; fout += w.startswith('FOUT'); print(n, c, w, g, flush=True)
json.dump({'bron':'Panden: 3DBAG door 3DGI (CC BY 4.0)', 'st':sorted(f[:-4] for f in os.listdir(U) if f.endswith('.bin'))}, open(U + '/lijst.json', 'w'), separators=(',', ':'), ensure_ascii=False)
print('KLAAR', len(A), 'stations', tot, 'bytes', fout, 'fouten')
