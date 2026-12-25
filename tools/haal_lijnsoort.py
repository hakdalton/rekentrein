#!/usr/bin/env python3
"""Per baanvak uit data/netwerk.json: ligt er bovenleiding en hoeveel sporen liggen er naast elkaar? Uit OpenStreetMap (rail.json, tags electrified, usage en service).
   Uitvoer: een korte tekst voor LIJNSOORT in index.html, een letter per lijn met het aantal keren erachter:
   a = dubbelspoor met draad, b = enkelspoor met draad, c = dubbelspoor zonder draad, d = enkelspoor zonder draad.
Draaien: python3 tools/haal_lijnsoort.py            (drukt de tekst en een controle af)
         python3 tools/haal_lijnsoort.py --zet      (zet hem ook in index.html)"""
import json, math, os, re, statistics, sys, importlib.util
from itertools import groupby
HIER = os.path.dirname(os.path.abspath(__file__)); sp = importlib.util.spec_from_file_location('landgebruik', HIER + '/haal_landgebruik.py'); H = importlib.util.module_from_spec(sp); sp.loader.exec_module(H)
G = {}; C = 40
for n, e in enumerate(json.load(open(H.OSM + '/rail.json'))['elements']):
    t = e.get('tags', {})
    if t.get('railway') != 'rail' or t.get('usage') in ('industrial', 'military', 'test', 'tourism') and t.get('electrified') != 'contact_line': continue
    P = [H.rd(q['lat'], q['lon']) for q in e['geometry']]
    for a, b in zip(P, P[1:]):
        s = (n, a, b, t.get('electrified') == 'contact_line', 'service' in t)
        for x in range(int(min(a[0], b[0])//C), int(max(a[0], b[0])//C) + 1):
            for y in range(int(min(a[1], b[1])//C), int(max(a[1], b[1])//C) + 1): G.setdefault((x, y), []).append(s)
def soort(P):
    L = sum(math.dist(a, b) for a, b in zip(P, P[1:])); n = max(1, min(40, int(L//30))); draad, sporen = [], []; D = [L*(i + .5)/n for i in range(n)]; acc = 0; i = 0
    for a, b in zip(P, P[1:]):
        l = math.dist(a, b)
        while i < n and D[i] <= acc + l and l:
            f = (D[i] - acc)/l; x, y = a[0] + (b[0]-a[0])*f, a[1] + (b[1]-a[1])*f; ux, uy = (b[0]-a[0])/l, (b[1]-a[1])/l; O = []; i += 1
            for u in (-1, 0, 1):
                for w in (-1, 0, 1):
                    for nr, p, q, el, dienst in G.get((int(x//C)+u, int(y//C)+w), ()):   # waar kruist de dwarslijn hier een spoor
                        pa = (p[0]-x)*ux + (p[1]-y)*uy; qa = (q[0]-x)*ux + (q[1]-y)*uy
                        if pa == qa or pa*qa > 0: continue
                        t = pa/(pa - qa); o = -((p[0]-x) + (q[0]-p[0])*t)*uy + ((p[1]-y) + (q[1]-p[1])*t)*ux
                        if abs(o) < 14: O.append((o, el, dienst))
            if not O: continue
            draad.append(min(O, key=lambda v: abs(v[0]))[1]); V = sorted(o for o, _, d in O if not d); k = sum(1 for j, o in enumerate(V) if j == 0 or o - V[j-1] > 2.2); sporen.append(max(1, k))
        acc += l
    if not draad: return None
    return 'abcd'[(0 if sum(draad)*2 >= len(draad) else 2) + (1 if sum(k == 1 for k in sporen)*2 > len(sporen) else 0)]
if __name__ == '__main__':
    N = H.spoor(); S = [soort(P) for P in N]; km = {}
    for s, P in zip(S, N): km[s] = km.get(s, 0) + sum(math.dist(a, b) for a, b in zip(P, P[1:]))/1000
    print('km per soort', {k: round(v) for k, v in km.items()}, 'onbekend', S.count(None)); tekst = ''.join(k + (str(n) if n > 1 else '') for k, g in groupby(s or 'a' for s in S) for n in [len(list(g))]); print(len(tekst), 'tekens')
    if '--zet' in sys.argv:
        p = HIER + '/../index.html'; h = open(p).read(); h, n = re.subn(r"const LIJNSOORT = '[^']*'", "const LIJNSOORT = '" + tekst + "'", h); assert n == 1; open(p, 'w').write(h); print('gezet')
