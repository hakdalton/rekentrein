#!/usr/bin/env python3
"""De eerste rij langs het spoor: haalt uit de 3DBAG (3DGI, CC BY 4.0) de echte panden in een strook langs de baan en bewaart ze klein per vak van 1 km:
   data/rij/<X>_<Y>.bin (X = oost // 1000, Y = noord // 1000, Rijksdriehoek) en data/rij/lijst.json met de vakken die er zijn.
gebruik: python3 tools/haal_rij.py haal [--straal m] [--min n] [--stad CODE:km,...]     ruwe panden per blok van 500 m naar ~/lokaal/rekentrein-baan/rij (wat er al is blijft staan)
         python3 tools/haal_rij.py pak [--max MB]                                       de vakken voor het spel maken uit wat er is opgehaald
Zelfde velden als tools/haal_panden.py (LoD 1.3). Een vak is ingepakte JSON {v:2, x, y, p:[[bouwjaar, glas (0 of 1) + 2 keer het gebruik uit tools/haal_functie.py, deel, deel, ...], ...]}; alle maten in decimeters, x en y vanaf de hoek linksonder van het vak.
Een deel is [hoogte, dak, (goot, nok), x0, y0, dx, dy, ...] of, met een binnenplaats, [hoogte, dak, (goot, nok), [ring], [gat], ...]. dak: 0 = plat, 1 = schuin met de nok langs de eerste (langste) zijde, 2 = schuin met de nok dwars daarop;
goot en nok staan er alleen bij een schuin dak. lijst.json: v = de vakken die er zijn, b = de blokken van 500 m die zijn opgehaald (alleen daar vervallen de verzonnen huizen)."""
import collections, gzip, json, math, os, sys, time, urllib.parse, urllib.request, concurrent.futures as cf
HIER = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HIER, '..', 'data'); UIT = os.path.join(DATA, 'rij'); CACHE = os.path.expanduser('~/lokaal/rekentrein-baan/rij')
VELDEN = 'geom,identificatie,b3_z_dak_70p,b3_z_dak_min,b3_z_nok,b3_z_maaiveld,b3_dak_type,b3_is_glas_dak,oorspronkelijkbouwjaar'
BL, VK = 500, 1000
STEDEN = [(120900, 488300), (91700, 437700), (82000, 455000), (135900, 455700), (104100, 488900), (161300, 383600), (93200, 464500), (84100, 447300), (233700, 581100), (190500, 444600), (187300, 428400)]   # Amsterdam, Rotterdam, Den Haag, Utrecht, Haarlem, Eindhoven, Leiden, Delft, Groningen, Arnhem, Nijmegen
arg = lambda n, d: type(d)(sys.argv[sys.argv.index(n) + 1]) if n in sys.argv else d
STRAAL = arg('--straal', 130.0)


def spoor():   # de lijnen van het spoornet, in Rijksdriehoek
    for l in json.load(open(os.path.join(DATA, 'netwerk.json')))['lijnen']:
        x, y = l[3], l[4]; P = [(x, y)]
        for i in range(5, len(l) - 1, 2):
            x += l[i]; y += l[i+1]; P.append((x, y))
        yield P


def punten(stap=20):   # om de zoveel meter een punt op het spoor
    for P in spoor():
        for a, b in zip(P, P[1:]):
            n = int(math.dist(a, b)//stap) + 1
            for i in range(n + 1): yield a[0] + (b[0]-a[0])*i/n, a[1] + (b[1]-a[1])*i/n


def nabij(stap=10):   # raster van 10 m: ligt een plek binnen de straal van het spoor?
    G = set(); r = int(STRAAL//10) + 1; schijf = [(u, v) for u in range(-r, r + 1) for v in range(-r, r + 1) if math.hypot(u, v)*10 <= STRAAL]; gehad = set()
    for x, y in punten(stap):
        c = (int(x//10), int(y//10))
        if c in gehad: continue
        gehad.add(c); G.update((c[0] + u, c[1] + v) for u, v in schijf)
    return G


def dichtheid(G):   # hoeveel gebouwen staan er volgens data/baan in de strook, per blok van 500 m
    AZ = ''.join(chr(i) for i in range(35, 127) if chr(i) != '\\'); W = {c: i for i, c in enumerate(AZ)}; T = collections.Counter(); D = os.path.join(DATA, 'baan')
    for f in os.listdir(D):
        if not f[0].isdigit(): continue
        X, Y = [int(v)*2500 for v in f[:-5].split('_')]; q = json.load(open(os.path.join(D, f))); b = q.get('b', '')
        for i in range(0, len(b), 10):
            x = X + (W[b[i]]*91 + W[b[i+1]])*.31; y = Y + (W[b[i+2]]*91 + W[b[i+3]])*.31
            if (int(x//10), int(y//10)) in G: T[int(x//BL), int(y//BL)] += 1
        for v in q.get('v', []):
            x = X + v[2]/10; y = Y + v[3]/10
            if (int(x//10), int(y//10)) in G: T[int(x//BL), int(y//BL)] += 3
    return T


def vraag(i, j):
    q = urllib.parse.urlencode({'service':'WFS','version':'2.0.0','request':'GetFeature','outputFormat':'application/json','srsName':'EPSG:28992','typeNames':'BAG3D:lod13','bbox':f'{i*BL},{j*BL},{(i+1)*BL},{(j+1)*BL},EPSG:28992','count':20000,'propertyName':VELDEN})
    with urllib.request.urlopen(urllib.request.Request('https://api.3dbag.nl/latest/wfs?' + q, headers={'User-Agent':'python-urllib', 'Accept-Encoding':'gzip'}), timeout=120) as r:
        d = r.read()
        if r.headers.get('Content-Encoding') == 'gzip': d = gzip.decompress(d)
        return json.loads(d)


GG = None
def haal_blok(ij):
    i, j = ij; p = os.path.join(CACHE, f'{i}_{j}.json.gz')
    if os.path.exists(p): return ij, 'was er al'
    for poging in range(4):
        try: d = vraag(i, j); break
        except Exception as e:
            if poging == 3: return ij, 'FOUT ' + str(e)[:90]
            time.sleep(4*(poging + 1))
    F = d.get('features') or []
    if d.get('numberMatched', len(F)) > len(F): return ij, f'FOUT afgekapt {len(F)}'
    P = {}   # alleen panden waarvan een hoekpunt in de strook ligt
    for f in F:
        q, g = f['properties'], f['geometry']
        if not g: continue
        u = P.setdefault(q.get('identificatie'), {'e':[q.get(k) for k in ('oorspronkelijkbouwjaar', 'b3_dak_type', 'b3_is_glas_dak', 'b3_z_maaiveld', 'b3_z_nok')], 'f':[], 'in':0})
        for pl in ([g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']):
            R = [[[round(c[0], 2), round(c[1], 2)] for c in ring] for ring in pl]; u['f'].append([q.get('b3_z_dak_70p'), q.get('b3_z_dak_min'), R])
            if not u['in'] and any((int(c[0]//10), int(c[1]//10)) in GG for c in R[0]): u['in'] = 1
    uit = {k: [v['e'], v['f']] for k, v in P.items() if v['in']}
    with gzip.open(p + '.tmp', 'wt') as fh: json.dump(uit, fh, separators=(',', ':'))
    os.replace(p + '.tmp', p); return ij, f'{len(uit)} van {len(P)}'


def haal():
    global GG
    os.makedirs(CACHE, exist_ok=True); GG = nabij(); T = dichtheid(GG)
    print('strook', len(GG)//100, 'ha,', len(T), 'blokken met gebouwen', flush=True)
    kies = [b for b, n in T.items() if n >= arg('--min', 10)]   # eerst de grote steden (tot 7 km van het midden), daarna de rest, dichtste bebouwing eerst
    orde = lambda b: (min((k for k, (x, y) in enumerate(STEDEN) if math.hypot((b[0] + .5)*BL - x, (b[1] + .5)*BL - y) < 7000), default=99), -T[b]); kies.sort(key=orde)
    print(len(kies), 'blokken te halen', flush=True); t0 = time.time(); fout = 0
    with cf.ThreadPoolExecutor(4) as ex:
        for n, (ij, w) in enumerate(ex.map(haal_blok, kies), 1):
            fout += w.startswith('FOUT')
            if w.startswith('FOUT') or n % 25 == 0: print(n, ij, w, round(time.time() - t0), 's', flush=True)
    print('KLAAR', len(kies), 'blokken', fout, 'fouten', round(time.time() - t0), 's', flush=True)


# ---------- inpakken ----------
def dp(p, tol):   # punten weglaten die vrijwel op de lijn liggen
    if len(p) < 3: return p
    a, b = p[0], p[-1]; L = math.dist(a, b); m, k = -1, 0
    for i in range(1, len(p) - 1):
        d = abs((b[1]-a[1])*(p[i][0]-a[0]) - (b[0]-a[0])*(p[i][1]-a[1]))/L if L > .01 else math.dist(a, p[i])
        if d > m: m, k = d, i
    return dp(p[:k+1], tol)[:-1] + dp(p[k:], tol) if m > tol else [a, b]


def opp(R): return abs(sum(R[i-1][0]*R[i][1] - R[i][0]*R[i-1][1] for i in range(len(R))))/2


def dun(R, tol):   # een gesloten omtrek vereenvoudigen; het beginpunt is het punt dat het verst van het midden ligt
    R = [tuple(c) for i, c in enumerate(R) if i == 0 or math.dist(c, R[i-1]) > .05]
    if len(R) > 1 and math.dist(R[0], R[-1]) < .05: R = R[:-1]
    if len(R) < 4: return R
    mx, my = sum(c[0] for c in R)/len(R), sum(c[1] for c in R)/len(R); k = max(range(len(R)), key=lambda i: math.dist(R[i], (mx, my))); R = R[k:] + R[:k]
    h = max(range(len(R)), key=lambda i: math.dist(R[i], R[0])); return dp(R[:h+1], tol)[:-1] + dp(R[h:] + R[:1], tol)[:-1]


def inR(R, x, y):
    q = False
    for i in range(len(R)):
        a, b = R[i], R[i-1]
        if (a[1] > y) != (b[1] > y) and x < (b[0]-a[0])*(y-a[1])/(b[1]-a[1]) + a[0]: q = not q
    return q


klem = lambda v, a, b: max(a, min(b, v))
def pak():
    P = {}; blok = sorted(f for f in os.listdir(CACHE) if f.endswith('.json.gz'))
    for f in blok:
        for k, v in json.load(gzip.open(os.path.join(CACHE, f), 'rt')).items():   # een pand op de grens van twee blokken staat in allebei, elk met zijn eigen delen
            if k in P: P[k][1].extend(d for d in v[1] if d not in P[k][1])
            else: P[k] = v
    print(len(blok), 'blokken', len(P), 'panden', flush=True)
    FN = os.path.expanduser('~/lokaal/rekentrein-baan/functie.json'); FN = json.load(open(FN)) if os.path.exists(FN) else {}   # waarvoor een hoog pand wordt gebruikt, zie tools/haal_functie.py
    D = []; W = collections.defaultdict(list)   # alle delen, en waar ze staan (raster van 12 m) om de buren te vinden
    for k, ((jaar, dak, glas, mv, nok), delen) in P.items():
        mv = mv or 0; L = []
        for h, mn, R in delen:
            o = opp(R[0][:-1]) if len(R[0]) > 3 else 0
            if o >= 1: L.append([(h if h is not None else mv + 6) - mv, (mn if mn is not None else mv + 6) - mv, R, o])
        som = sum(q[3] for q in L)
        if som < 9: continue
        # de hoogte van het pand: een deel van een paar vierkante meter dat uitsteekt is een dakopbouw en geen toren (zelfde regel als in het spel)
        L.sort(key=lambda q: -q[0]); t = 0; top = 0
        for q in L:
            t += q[3]
            if t >= min(60, som*.12): top = q[0]; break
        mx = min(200, 3 + (2.6 if som < 150 else 5)*math.sqrt(som), top + 4); uit = []
        for h, mn, R, o in L:
            if h < 1.6 or o < 3.5 and len(L) > 1: continue   # terras, kelder of snipper
            H = klem(h, 2.5, max(3, mx)); G = dun(R[0], .22)
            if len(G) < 3: continue
            nk = (nok - mv) if nok is not None else None; schuin = 0; goot = H
            if dak == 'slanted' and H < 19:
                e = mn + klem((h - mn)/.7, 0, 7)
                if nk is None or len(L) > 1 and h < top - 1.2: nk = e if e - mn > 1.3 else None
                if nk is not None and .4 < nk - mn < 11:
                    n = klem(nk, 3, max(3.5, mx + 3)); goot = klem(mn, 2.5, n - .5); schuin = 1; nk = n
            uit.append(dict(H=H, goot=goot, nok=nk if schuin else H, schuin=schuin, R=G, gat=[q for q in (dun(r, .3) for r in R[1:]) if len(q) > 2 and opp(q) > 14], o=o, id=k, jaar=jaar or 0, glas=glas, top=top))
        for u in uit:
            D.append(u); xs = [c[0] for c in u['R']]; ys = [c[1] for c in u['R']]; u['b'] = (min(xs), min(ys), max(xs), max(ys))
            for i in range(int(u['b'][0]//12), int(u['b'][2]//12) + 1):
                for j in range(int(u['b'][1]//12), int(u['b'][3]//12) + 1): W[i, j].append(u)
    def buur(x, y, u, h): return any(q is not u and q['id'] != u['id'] and q['goot'] > h*.7 and inR(q['R'], x, y) for q in W.get((int(x//12), int(y//12)), ()))
    V = collections.defaultdict(dict); nd = 0; M = {}
    for u in D: a = M.get(u['id']); b = u['b']; M[u['id']] = b if a is None else (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))
    for u in D:
        R = u['R']; n = len(R); k = max(range(n), key=lambda i: math.dist(R[i], R[(i+1) % n])); R = u['R'] = R[k:] + R[:k]   # de langste zijde voorop
        if u['schuin']:
            a, b = R[0], R[1]; l = math.dist(a, b); e = ((b[0]-a[0])/l, (b[1]-a[1])/l); v = (-e[1], e[0]); A = [c[0]*e[0] + c[1]*e[1] for c in R]; B = [c[0]*v[0] + c[1]*v[1] for c in R]; ha, hb = (max(A) - min(A))/2, (max(B) - min(B))/2; ma, mb = (max(A) + min(A))/2, (max(B) + min(B))/2
            w = hb; u['schuin'] = 1   # nok langs de langste zijde; staat er een buurman aan de lange kant en niet aan de korte, dan loopt de nok mee met de rij
            op = lambda p, q: buur(e[0]*(ma + p) + v[0]*(mb + q), e[1]*(ma + p) + v[1]*(mb + q), u, u['H'])
            if ha < 9 and (op(0, hb + .8) or op(0, -hb - .8)) and not op(ha + .8, 0) and not op(-ha - .8, 0): u['schuin'] = 2; w = ha
            if not 1.5 < w < 13: u['schuin'] = 0; u['nok'] = u['goot'] = u['H']
            else: g = u['goot']; u['goot'] = klem(u['nok'] - (u['nok'] - u['H'])/.3, max(g, u['nok'] - 1.1*w), max(g, u['nok'] - .5*w))
        c = M[u['id']]; V[int((c[0] + c[2])/2//VK), int((c[1] + c[3])/2//VK)].setdefault(u['id'], []).append(u); nd += 1
    os.makedirs(UIT, exist_ok=True); tot = 0; dm = lambda x: int(round(x*10)); grens = arg('--max', 25.0)*1e6; klaar = []
    for (i, j), Q in V.items():
        X, Y = i*VK, j*VK; p = []
        def plat(R):
            o = []; vx = vy = 0
            for x, y in R: x, y = dm(x - X), dm(y - Y); o += [x - vx, y - vy]; vx, vy = x, y
            return o
        for id_, L in Q.items():
            q = [L[0]['jaar'], (1 if L[0]['glas'] else 0) + 2*FN.get(id_.replace('NL.IMBAG.Pand.', ''), 0)]
            for u in L:
                kop = [dm(u['H']), u['schuin']] + ([dm(u['goot']), dm(u['nok'])] if u['schuin'] else [])
                q.append(kop + (plat(u['R']) if not u['gat'] else [plat(u['R'])] + [plat(g) for g in u['gat']]))
            p.append(q)
        t = json.dumps({'v':2, 'x':X, 'y':Y, 'p':p}, separators=(',', ':')); g = gzip.compress(t.encode(), 9, mtime=0); klaar.append((i, j, g, len(p)))
    for i, j, g, n in klaar:
        pad = os.path.join(UIT, f'{i}_{j}.bin')
        with open(pad + '.tmp', 'wb') as fh: fh.write(g)
        os.replace(pad + '.tmp', pad); tot += len(g)
    lijst = sorted(f'{i}_{j}' for i, j, _, _ in klaar)
    json.dump({'bron':'Panden langs het spoor: 3DBAG door 3DGI (CC BY 4.0)', 'straal':STRAAL, 'vak':VK, 'blok':BL, 'v':lijst, 'b':[f[:-8] for f in blok]}, open(os.path.join(UIT, 'lijst.json'), 'w'), separators=(',', ':'))
    print('KLAAR', len(klaar), 'vakken', nd, 'delen', round(tot/1e6, 2), 'MB; lijst', len(lijst))


if __name__ == '__main__':
    if sys.argv[1:2] == ['haal']: haal()
    elif sys.argv[1:2] == ['pak']: pak()
    else: print(__doc__)
