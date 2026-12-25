#!/usr/bin/env python3
"""Spoorbruggen over de grote rivieren voor data/baan/lijst.json (sleutel brug): plaats, lengte en soort uit OpenStreetMap (bridge=*, bridge:structure), de hoofdgeul uit het bodemgebruik in data/baan.
   brug: [[E0, N0, E1, N1, soort, Wa, Na, Wb, Nb, hoogte, naam], ...]   begin en eind van de brug, soort (0 ligger, 1 vakwerk, 2 boog) en de oevers van het breedste water onder de brug, in m RD
   hoogte: spoor op de brug min het land ernaast, uit het AHN (hoogtekaart van Nederland, PDOK)
Draaien na haal_landgebruik.py (die schrijft lijst.json opnieuw): python3 tools/haal_rivierbruggen.py"""
import io, json, math, os, re, statistics, urllib.request, importlib.util
from PIL import Image
HIER = os.path.dirname(os.path.abspath(__file__)); sp = importlib.util.spec_from_file_location('landgebruik', HIER + '/haal_landgebruik.py'); H = importlib.util.module_from_spec(sp); sp.loader.exec_module(H)
D = HIER + '/../data/'; G = {}
def klas(E, N):
    k = (int(E//2500), int(N//2500))
    if k not in G:
        p = f'{D}baan/{k[0]}_{k[1]}.json'; s = ''
        if os.path.exists(p):
            for a, n in re.findall(r'([a-z.])([0-9A-Z]*)', json.load(open(p))['g']): s += a*(int(n, 36) if n else 1)
        G[k] = s
    s = G[k]; i = int((N - k[1]*2500)/12.5)*200 + int((E - k[0]*2500)/12.5); return s[i] if s else '?'
def ahn(laag, E, N, w=12):   # hoogtes in een vakje van w bij w meter
    u = f'https://service.pdok.nl/rws/ahn/wcs/v1_0?service=WCS&version=2.0.1&request=GetCoverage&coverageId={laag}&format=image/tiff&subset=x({E-w/2:.0f},{E+w/2:.0f})&subset=y({N-w/2:.0f},{N+w/2:.0f})'
    try: im = Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'rekentrein-data/1.0'}), timeout=30).read())); return [v for v in im.getdata() if -20 < v < 400]
    except Exception as e: print('ahn', e); return []
W = []
for e in json.load(open(H.OSM + '/rail.json'))['elements']:
    t = e.get('tags', {})
    if t.get('bridge') and t['bridge'] != 'no': W.append(([H.rd(q['lat'], q['lon']) for q in e['geometry']], t))
L = lambda P: sum(math.dist(a, b) for a, b in zip(P, P[1:]))
def bij(P, q): return min(math.dist((a[0] + (b[0]-a[0])*i/20, a[1] + (b[1]-a[1])*i/20), q) for a, b in zip(P, P[1:]) for i in range(21))
R = {}
for P, t in W:   # het midden van elke spoorbrug van 30 m of langer
    l = L(P); s = 0
    if l < 30: continue
    for a, b in zip(P, P[1:]):
        m = math.dist(a, b)
        if s + m >= l/2: f = (l/2 - s)/(m or 1); q = (a[0] + (b[0]-a[0])*f, a[1] + (b[1]-a[1])*f); R.setdefault((q[0]//40, q[1]//40), q); break
        s += m
uit = []
for q in R.values():
    K = sorted((w for w in W if bij(w[0], q) < 45), key=lambda w: -L(w[0]))
    if not K: print('geen brug bekend bij', *map(round, q)); continue
    P, t = list(K[0][0]), dict(K[0][1]); los = [w for w in W if w is not K[0]]; door = True
    while door:   # aansluitende delen van dezelfde brug
        door = False
        for w in los:
            for S in (w[0], w[0][::-1]):
                if math.dist(P[-1], S[0]) < 1: P += S[1:]
                elif math.dist(P[0], S[-1]) < 1: P = S[:-1] + P
                else: continue
                for k, v in w[1].items(): t.setdefault(k, v)
                los.remove(w); door = True; break
            if door: break
    n = int(L(P)//5); F = []; 
    for a, b in zip(P, P[1:]):
        m = max(1, int(math.dist(a, b)//5)); F += [(a[0] + (b[0]-a[0])*i/m, a[1] + (b[1]-a[1])*i/m) for i in range(m)]
    F.append(P[-1]); best = (0, 0, 0); a = None
    for i, p in enumerate(F + [None]):
        dx, dy = (F[min(len(F)-1, i+1)][0]-F[max(0, min(i, len(F)-1)-1)][0], F[min(len(F)-1, i+1)][1]-F[max(0, min(i, len(F)-1)-1)][1]) if p else (0, 0); l = math.hypot(dx, dy) or 1
        nat = p and sum(klas(p[0] + dy/l*o, p[1] - dx/l*o) == 'w' for o in (-45, -30, 30, 45)) >= 3
        if nat and a is None: a = i
        if not nat and a is not None:
            if i - a > best[0]: best = (i - a, a, i - 1)
            a = None
    ln = L(P); m = {'truss': 1, 'arch': 2}.get(t.get('bridge:structure'), 0); naam = t.get('bridge:name') or t.get('name', '')
    if ln >= 30 and best[0]*5 < 25:   # kruist de rivier schuin, dan ligt het water links en rechts niet op dezelfde plek: neem het midden van beide
        Z = []
        for k in (-40, 40):
            r, a = [], None
            for i, p in enumerate(F + [None]):
                if p: c, d = F[max(0, i-1)], F[min(len(F)-1, i+1)]; l = math.dist(c, d) or 1; nat = klas(p[0] + (d[1]-c[1])/l*k, p[1] - (d[0]-c[0])/l*k) == 'w'
                if p and nat and a is None: a = i
                if (not p or not nat) and a is not None:
                    if i - a > 4: r.append((a, i - 1))
                    a = None
            Z.append(r)
        for a, b in Z[0]:
            for c, d in Z[1]:
                if abs(a + b - c - d) < 30 and (b - a + d - c)/2 > best[0]: best = ((b - a + d - c)/2, (a + c)//2, (b + d)//2)
    if ln < 30 or best[0]*5 < 25: continue
    if any(math.dist(u[:2], P[0]) < 200 or math.dist(u[:2], P[-1]) < 200 or math.dist(((u[0]+u[2])/2, (u[1]+u[3])/2), ((P[0][0]+P[-1][0])/2, (P[0][1]+P[-1][1])/2)) < 250 for u in uit): continue
    A, B = F[best[1]], F[best[2]]; dek = []; land = []
    for q0, z in ((P[0], P[1]), (P[-1], P[-2])):
        l = math.dist(q0, z) or 1; ux, uy = (z[0]-q0[0])/l, (z[1]-q0[1])/l; v = sorted(ahn('dsm_05m', q0[0] + ux*8, q0[1] + uy*8, 6)); dek += [statistics.median(v)] if v else []
        for o in (-110, -80, 80, 110): v = ahn('dtm_05m', q0[0] + uy*o - ux*15, q0[1] - ux*o - uy*15); land += [statistics.median(v)] if v else []
    h = round(max(dek) - statistics.median(land), 1) if dek and land else None
    uit.append([*map(round, (*P[0], *P[-1])), m, *map(round, (*A, *B)), h, naam]); print('brug', naam, *map(round, q), round(ln), 'm, hoogte', h, 'dek', [round(x,1) for x in dek], 'land', [round(x,1) for x in land], 'm, water', round(math.dist(A, B)), ['ligger', 'vakwerk', 'boog'][m])
p = D + 'baan/lijst.json'; d = json.load(open(p)); d['brug'] = uit; open(p, 'w').write(json.dumps(d, separators=(',', ':'), ensure_ascii=False)); print(len(uit), 'bruggen')
