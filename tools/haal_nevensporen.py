#!/usr/bin/env python3
"""Alle echte sporen naast de lijn (emplacementen, opstelsporen, inhaalsporen) uit OpenStreetMap (ODbL), per vak van 2,5 bij 2,5 km:
  data/zijspoor/<X>_<Y>.json = [[vlag, x, y, dx, dy, ...], ...]   in dm ten opzichte van de linkeronderhoek van het vak (Rijksdriehoek)
  vlag: 1 zijspoor (opstel, inhaal, aansluiting), 2 bovenleiding, 4 begin loopt dood, 8 eind loopt dood, 16 wissel of overloopspoor
  data/zijspoor/lijst.json = de vakken die er zijn
Bron: Overpass, eenmalig opgehaald naar ~/lokaal/rekentrein-baan/osm/rail.json met  way["railway"="rail"](50.7,3.3,53.6,7.3); out tags geom;
Draaien: python3 tools/haal_nevensporen.py
"""
import collections, json, math, os
import importlib.util
HIER = os.path.dirname(os.path.abspath(__file__))
sp = importlib.util.spec_from_file_location('landgebruik', HIER + '/haal_landgebruik.py'); H = importlib.util.module_from_spec(sp); sp.loader.exec_module(H)
V, VER, UIT = 2500, 130, os.path.join(HIER, '..', 'data', 'zijspoor'); os.makedirs(UIT, exist_ok=True)

lijn = collections.defaultdict(list)   # het spoornet van het spel in hokken van 200 m, om te ver weg liggend spoor over te slaan
for P in H.spoor():
    for a, b in zip(P, P[1:]):
        n = max(1, int(math.dist(a, b)//60))
        for i in range(n + 1): q = (a[0] + (b[0]-a[0])*i/n, a[1] + (b[1]-a[1])*i/n); lijn[(int(q[0]//200), int(q[1]//200))].append(q)

def bij(p):
    i, j = int(p[0]//200), int(p[1]//200)
    return any((q[0]-p[0])**2 + (q[1]-p[1])**2 < (VER + 35)**2 for a in (-1, 0, 1) for b in (-1, 0, 1) for q in lijn.get((i+a, j+b), ()))

wegen = json.load(open(os.path.join(H.OSM, 'rail.json')))['elements']; graad = collections.Counter()
for w in wegen:
    g = w['geometry']
    for i, q in enumerate(g): graad[(q['lat'], q['lon'])] += 1 if i in (0, len(g)-1) else 2
vak = collections.defaultdict(list); n = 0
for w in wegen:
    t = w.get('tags', {}); g = w['geometry']
    if t.get('tunnel') in ('yes', 'building_passage') and t['tunnel'] == 'yes' or t.get('layer', '0').startswith('-') or t.get('usage') == 'tourism' and t.get('service'): continue
    P = [H.rd(q['lat'], q['lon']) for q in g]; s = t.get('service')
    f = (1 if s else 0) | (2 if t.get('electrified') == 'contact_line' else 0) | (16 if s == 'crossover' else 0); d0 = 4 if graad[(g[0]['lat'], g[0]['lon'])] == 1 else 0; d1 = 8 if graad[(g[-1]['lat'], g[-1]['lon'])] == 1 else 0
    P = H.dp(P, .12); deel = []; oud = 0
    # stukken van hoogstens 200 m, elk stuk in het vak van zijn midden
    F = [P[0]]
    for a, b in zip(P, P[1:]):
        k = max(1, math.ceil(math.dist(a, b)/200)); F += [(a[0] + (b[0]-a[0])*i/k, a[1] + (b[1]-a[1])*i/k) for i in range(1, k+1)]
    for i, (a, b) in enumerate(zip(F, F[1:])):
        m = ((a[0]+b[0])/2, (a[1]+b[1])/2); k = (int(m[0]//V), int(m[1]//V)) if bij(a) or bij(b) else None
        if k != oud: deel.append([k, [a], i == 0, False]); oud = k
        deel[-1][1].append(b); deel[-1][3] = i == len(F) - 2
    for k, q, begin, eind in deel:
        if not k: continue
        I = [(round((x - k[0]*V)*10), round((y - k[1]*V)*10)) for x, y in q]; r = [f | (d0 if begin else 0) | (d1 if eind else 0), *I[0]]
        for a, b in zip(I, I[1:]): r += [b[0]-a[0], b[1]-a[1]]
        vak[k].append(r); n += 1
# alleen vakken met meer dan het gewone dubbelspoor zijn nuttig, maar het spel heeft de doorgaande sporen nodig om te zien welke van ons is
tot = 0; namen = []
for k, L in sorted(vak.items()):
    s = json.dumps(L, separators=(',', ':')); tot += len(s); namen.append(f'{k[0]}_{k[1]}'); open(f'{UIT}/{k[0]}_{k[1]}.json', 'w').write(s)
open(UIT + '/lijst.json', 'w').write(json.dumps({'bron': 'Sporen: OpenStreetMap-bijdragers (ODbL)', 'vakken': namen}, separators=(',', ':')))
print(len(vak), 'vakken', n, 'stukken spoor', tot//1000, 'kB')
