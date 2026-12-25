# Haalt voor het hele spoornet op wat er in het echt langs de baan ligt en schrijft dat compact weg per vak van 2,5 bij 2,5 km:
#   data/baan/<X>_<Y>.json   X = oost // 2500, Y = noord // 2500 (Rijksdriehoek)
# Inhoud van een vak:
#   g  bodemgebruik in cellen van 12,5 m (200 x 200, rij 0 = zuid) tot 330 m van het spoor: letter + aantal (36-tallig, weggelaten bij 1), '.' = te ver weg
#      a wonen, b bedrijf, c centrum en voorziening, w water, o bos, g gras, k akker, t bollen, s kas, u volkstuin, p park en sport,
#      h droge natuur, n natte natuur, r spoorterrein, v hoofdweg, x bouwterrein en overig, e overig agrarisch (erf)
#   b  gebouwen: 10 tekens per gebouw (zie codeer), tot 150 m van het spoor, hoge gebouwen tot 330 m
#   v  grote gebouwen met een grillige vorm: [hoogte, soort, x0, y0, dx, dy, ...] in dm
#   l  lijnen [soort, breedte, x, y, dx, dy, ...] in m: A snelweg, N hoofdweg, W vaart, H hoogspanning, G geluidsscherm, T tram of metro, S straat (3 = fietspad)
#   k  kruisingen met het spoor [soort, x, y, hoek van de weg in graden, breedte, rangtal]: B brug over het spoor, W water onder het spoor, U snelweg onder het spoor, O overweg
#   p  punten [soort, x, y, hoogte]: M molen, T windturbine, K kerk, W watertoren, S schoorsteen
# Bronnen: bodemgebruik CBS Bestand Bodemgebruik 2017 (CC0) en RVO gewaspercelen (publiek domein), beide via PDOK; gebouwen 3DBAG (CC BY 4.0, 3DGI/TU Delft);
# straten Nationaal Wegenbestand van Rijkswaterstaat (CC0) via PDOK; hoofdwegen, water, kruisingen en punten OpenStreetMap (ODbL) via Overpass. Alles open data, zonder sleutel.
# Draaien: python3 tools/haal_landgebruik.py [--proef E N] [--opnieuw]   (tussenbestanden buiten iCloud: ~/lokaal/rekentrein-baan)
import collections, io, json, math, os, re, sys, time, urllib.parse, urllib.request
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw

HIER = os.path.dirname(os.path.abspath(__file__)); UIT = os.path.join(HIER, '..', 'data', 'baan'); os.makedirs(UIT, exist_ok=True)
CACHE = os.path.expanduser('~/lokaal/rekentrein-baan'); OSM = os.path.join(CACHE, 'osm')
V, C, N = 2500, 12.5, 200
VER, HUIS = 330, 150
AZ = ''.join(chr(i) for i in range(35, 127) if chr(i) != '\\')   # 91 tekens
B = len(AZ)
KL = {(0,0,0):'r', (255,85,0):'v', (168,56,0):'x', (255,170,0):'a', (255,127,127):'c', (230,152,0):'c', (255,115,223):'c', (115,38,0):'b', (130,130,130):'x', (52,52,52):'x', (215,215,158):'p',
      (204,204,204):'x', (214,157,188):'x', (178,178,178):'x', (199,215,158):'p', (76,230,0):'u', (205,245,122):'p', (152,230,0):'p', (158,187,215):'s', (233,255,190):'e', (38,115,0):'o', (255,255,115):'h',
      (0,168,132):'n', (190,232,255):'w', (190,232,250):'w', (0,197,255):'w', (0,92,230):'w', (115,223,255):'w'}
KN = np.array(list(KL), 'i4'); KS = np.array([ord(c) for c in KL.values()], 'u1')
WFS = 'https://api.3dbag.nl/latest/wfs?service=WFS&version=2.0.0&request=GetFeature&outputFormat=application/json&srsName=EPSG:28992&typeNames=BAG3D:lod12&count=20000&propertyName=geom,identificatie,b3_z_dak_70p,b3_z_dak_min,b3_z_nok,b3_z_maaiveld,b3_dak_type,b3_is_glas_dak,b3_kas_warenhuis,oorspronkelijkbouwjaar'


def haal(u, soort='json', pogingen=6):
    for p in range(pogingen):
        try:
            d = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'rekentrein-data/1.0'}), timeout=60).read()
            return json.loads(d) if soort == 'json' else Image.open(io.BytesIO(d)).convert('RGB')
        except Exception as e:
            fout = e; time.sleep(1.5 * 2 ** p)
    raise RuntimeError(f'{fout} bij {u[:160]}')


def rd(lat, lon):
    a, b = 0.36 * (lat - 52.15517440), 0.36 * (lon - 5.38720621)
    return (155000 + 190094.945*b - 11832.228*a*b - 114.221*a*a*b - 32.391*b**3 - .705*a - 2.340*a**3*b - .608*a*b**3 - .008*b*b + .148*a*a*b**3,
            463000 + 309056.544*a + 3638.893*b*b + 73.077*a*a - 157.984*a*b*b + 59.788*a**3 + .433*b - 6.439*a*a*b*b - .032*a*b + .092*b**4 - .054*a*b**4)


def spoor():
    d = json.load(open(os.path.join(HIER, '..', 'data', 'netwerk.json'))); uit = []
    for l in d['lijnen']:
        x, y = l[3], l[4]; P = [(x, y)]
        for i in range(5, len(l) - 1, 2):
            x += l[i]; y += l[i+1]; P.append((x, y))
        uit.append(P)
    return uit


def masker(S, X, Y, straal, px):   # welke cellen liggen binnen de straal van het spoor
    n = int(V / px); im = Image.new('1', (n, n)); d = ImageDraw.Draw(im); w = max(1, round(2*straal/px)); r = straal/px
    for P in S:
        q = [((x - X)/px, (y - Y)/px) for x, y in P]; d.line(q, fill=1, width=w)
        for x, y in q:
            d.ellipse((x - r, y - r, x + r, y + r), fill=1)
    return np.asarray(im)


def dp(p, tol):
    if len(p) < 3: return p
    a, b = p[0], p[-1]; L = math.dist(a, b) or 1e-9; m, k = -1, 0
    for i in range(1, len(p) - 1):
        d = abs((b[1]-a[1])*(p[i][0]-a[0]) - (b[0]-a[0])*(p[i][1]-a[1]))/L if L > .01 else math.dist(a, p[i])
        if d > m: m, k = d, i
    return dp(p[:k+1], tol)[:-1] + dp(p[k:], tol) if m > tol else [a, b]


def lg(v, a, f):   # logaritmische maat in een teken
    return AZ[max(0, min(B - 1, round(math.log(max(v, a)/a)/math.log(f))))]


def codeer(x, y, hoek, b, d, goot, nok, soort):   # x en y in 0,31 m; hoek in 2 graden; b en d vanaf 1,5 m met 6 %; hoogtes vanaf 2 m met 5 %
    i, j = min(B*B - 1, round(x/.31)), min(B*B - 1, round(y/.31))
    return AZ[i//B] + AZ[i % B] + AZ[j//B] + AZ[j % B] + AZ[int(round((hoek % 180)/2)) % 90] + lg(b, 1.5, 1.06) + lg(d, 1.5, 1.06) + lg(goot, 2, 1.05) + lg(nok, 2, 1.05) + AZ[soort]


def rechthoek(p):   # kleinste rechthoek om een omtrek, langs een van de zijden
    q = np.array(p); e = np.diff(np.vstack([q, q[:1]]), axis=0); l = np.hypot(e[:, 0], e[:, 1]); e = e[l > .4]; l = l[l > .4]
    if not len(e): return None
    best = None
    for u in {(round(a, 3), round(b, 3)) for a, b in e / l[:, None]}:
        s, t = q @ np.array(u), q @ np.array((-u[1], u[0])); b, d = np.ptp(s), np.ptp(t)
        if best is None or b*d < best[0]: best = (b*d, u, (s.max() + s.min())/2, (t.max() + t.min())/2, b, d)
    o, u, s, t, b, d = best
    return o, u[0]*s - u[1]*t, u[1]*s + u[0]*t, math.degrees(math.atan2(u[1], u[0])), b, d


def raster(X, Y, m):
    k = 1000   # 2,5 m per punt, daarna het midden van elke cel
    def wms(basis, laag): return np.asarray(haal(f'{basis}?request=GetMap&service=WMS&version=1.3.0&crs=EPSG:28992&format=image/png&styles=&layers={laag}&bbox={X},{Y},{X+V},{Y+V}&width={k}&height={k}', 'png'), 'i4')[::-1]
    a = wms('https://service.pdok.nl/cbs/bestandbodemgebruik/2017/wms/v1_0', 'bestandbodemgebruik_2017_categorie'); s = k//N
    st = np.stack([a[s//2 + dy::s, s//2 + dx::s][:N, :N] for dy in (-1, 0, 1) for dx in (-1, 0, 1)], 2)   # negen punten per cel, de meerderheid wint
    d = ((st[:, :, :, None, :] - KN)**2).sum(-1); kl = KS[d.argmin(-1)]; ok = d.min(-1) < 40
    g = np.full((N, N), ord('x'), 'u1'); top = np.zeros((N, N), 'i4')
    for c in set(KS.tolist()):
        n = ((kl == c) & ok).sum(-1); w = n > top; g[w] = c; top[w] = n[w]
    # gewaspercelen: gras, akker, bollen, water
    im = Image.new('L', (N*2, N*2)); dr = ImageDraw.Draw(im); boer = np.isin(g, [ord(c) for c in 'ehnxgp'])
    if (boer & m).any():
        u = 'https://api.pdok.nl/rvo/gewaspercelen/ogc/v1/collections/brpgewas/items?' + urllib.parse.urlencode({'f': 'json', 'limit': 1000, 'crs': 'http://www.opengis.net/def/crs/EPSG/0/28992', 'bbox-crs': 'http://www.opengis.net/def/crs/EPSG/0/28992', 'bbox': f'{X},{Y},{X+V},{Y+V}'})
        while u:
            f = haal(u); u = next((l['href'] for l in f.get('links', []) if l['rel'] == 'next'), None)
            for q in f['features']:
                p, geo = q['properties'], q['geometry'];
                if not geo: continue
                gw, cat = (p.get('gewas') or '').lower(), p.get('category') or ''
                s1 = 'w' if gw.startswith(('sloot', 'water')) else 't' if any(x in gw for x in ('tulp', 'narcis', 'hyacint', 'bloembol', 'lelie', 'dahlia', 'gladio', 'krokus')) else 'g' if cat == 'Grasland' or 'gras' in gw else 'k' if cat == 'Bouwland' else 'o' if any(x in gw for x in ('bos', 'hout', 'bomen')) else 'h' if cat == 'Natuurterrein' else None
                if not s1: continue
                for pl in (geo['coordinates'] if geo['type'] == 'MultiPolygon' else [geo['coordinates']]):
                    dr.polygon([((x - X)/C*2, (y - Y)/C*2) for x, y, *_ in pl[0]], fill=ord(s1))
        b = np.asarray(im)[::2, ::2]; w = boer & (b > 0) & ~((b == ord('g')) & np.isin(g, [ord('h'), ord('n')])); g[w] = b[w]
    g[g == ord('e')] = ord('e'); g[~m] = ord('.')
    uit = []; vl = bytes(g.ravel()).decode(); i = 0
    while i < len(vl):
        j = i
        while j < len(vl) and vl[j] == vl[i]: j += 1
        n = j - i; t = ''
        while n: t = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'[n % 36] + t; n //= 36
        uit.append(vl[i] + ('' if t == '1' else t)); i = j
    return ''.join(uit)


def gebouwen(X, Y, m150, m330):
    blok = [(i, j) for j in range(5) for i in range(5) if m330[j*100:(j+1)*100, i*100:(i+1)*100].any()]; uit, vorm, gezien = [], [], set(); vraag = []
    for i, j in blok:   # rijen van aansluitende blokken van 500 m in een vraag
        if vraag and vraag[-1][1] == j and vraag[-1][0] + vraag[-1][2] == i and vraag[-1][2] < 3: vraag[-1][2] += 1
        else: vraag.append([i, j, 1])
    for i, j, n in vraag:
        for f in haal(f'{WFS}&bbox={X+i*500},{Y+j*500},{X+(i+n)*500},{Y+(j+1)*500},EPSG:28992').get('features', []):
            p, geo = f['properties'], f['geometry']
            if not geo or p['identificatie'] in gezien: continue
            gezien.add(p['identificatie']); pl = geo['coordinates'][0] if geo['type'] == 'MultiPolygon' else geo['coordinates']; ring = [q[:2] for q in pl[0][:-1]]
            r = rechthoek(ring) if len(ring) > 2 else None
            if not r: continue
            opp_r, x, y, h, b, d = r; a, c = int((x - X)//5), int((y - Y)//5)
            if not (0 <= a < 500 and 0 <= c < 500): continue
            opp = abs(sum(ring[k][0]*ring[k-1][1] - ring[k-1][0]*ring[k][1] for k in range(len(ring))))/2; mv = p.get('b3_z_maaiveld') or 0
            H = (p.get('b3_z_dak_70p') or mv + 5) - mv; H = max(2.3, min(200, 3 + 2.6*math.sqrt(opp), H))
            if opp < 22 or not (m150[c, a] or H > 24 and m330[c, a]): continue
            nk, mn = p.get('b3_z_nok'), p.get('b3_z_dak_min'); schuin = p.get('b3_dak_type') == 'slanted' and nk and mn and nk - mn > 1 and min(b, d) < 24 and H < 19
            nok = max(3, nk - mv) if schuin else H; goot = max(2.3, min(nok - .6, mn - mv)) if schuin else H
            if schuin and goot > nok - 1: schuin = False
            jr = p.get('oorspronkelijkbouwjaar') or 1965; kas = bool(p.get('b3_kas_warenhuis') or p.get('b3_is_glas_dak') and opp > 400 and H < 9)
            soort = (1 if schuin else 0) + 2*(0 if jr < 1945 else 1 if jr < 1975 else 2 if jr < 1997 else 3) + (8 if kas else 0) + (16 if opp > 700 else 0)
            if opp > 300 and opp < .8*opp_r and not kas:
                k0 = max(range(len(ring)), key=lambda k: math.dist(ring[k], ring[0])); q = dp(ring[:k0+1], 1.2)[:-1] + dp(ring[k0:] + ring[:1], 1.2)[:-1]
                if 4 <= len(q) <= 40:
                    q = [(round((a - X)*10), round((c - Y)*10)) for a, c in q]; vorm.append([round(H, 1), soort] + [z for k, t in enumerate(q) for z in (t if not k else (t[0] - q[k-1][0], t[1] - q[k-1][1]))]); continue
            uit.append(codeer(x - X, y - Y, h, b, d, goot, nok, soort))
    return ''.join(uit), vorm


def geo_osm():   # lijnen, kruisingen en punten van heel Nederland, per vak
    lees = lambda n: json.load(open(os.path.join(OSM, n + '.json')))['elements']; S = spoor(); Lj, Kr, Pt = (collections.defaultdict(list) for _ in range(3))
    G = collections.defaultdict(list)
    for P in S:
        for a, b in zip(P, P[1:]):
            n = int(math.dist(a, b)//100) + 1
            for i in range(n + 1): G[int((a[0] + (b[0]-a[0])*i/n)//100), int((a[1] + (b[1]-a[1])*i/n)//100)].append((a, b))
    dicht = set()
    for (i, j) in G:
        for u in range(-4, 5):
            for v in range(-4, 5): dicht.add((i + u, j + v))
    ruim = {(i + u*4, j + v*4) for (i, j) in dicht for u in (-1, 0, 1) for v in (-1, 0, 1)}
    bij = lambda p, z=dicht: (int(p[0]//100), int(p[1]//100)) in z
    pad = lambda w: [rd(g['lat'], g['lon']) for g in w.get('geometry', []) if g]
    def lijn(soort, br, P, tol=1.5):   # alleen de stukken bij het spoor, in vakken geknipt met overlap van een punt
        P = [P[0]] + [q for a, b in zip(P, P[1:]) for n in [int(math.dist(a, b)//200) + 1] for i in range(1, n + 1) for q in [(a[0] + (b[0]-a[0])*i/n, a[1] + (b[1]-a[1])*i/n)]] if soort != 'H' else P
        st = []; vak = None
        def af():
            if len(st) > 1:
                q = [(round(x), round(y)) for x, y in (st if soort == 'H' else dp(st, tol))]
                Lj[vak].append([soort, br, q[0][0], q[0][1]] + [z for a, b in zip(q, q[1:]) for z in (b[0]-a[0], b[1]-a[1])])
        for p in P:
            if not bij(p, ruim if soort == 'H' else dicht): af(); st = []; vak = None; continue
            v = (int(p[0]//V), int(p[1]//V))
            if vak is not None and v != vak: st.append(p); af(); st = [st[-2]]
            vak = v; st.append(p)
        af()
    getal = lambda t, k, d: float(t.get(k, d)) if str(t.get(k, d)).replace('.', '', 1).isdigit() else d
    def snij(P, over):   # waar kruist deze lijn het spoor
        for a, b in zip(P, P[1:]):
            L = math.dist(a, b); n = int(L//60) + 1; doe = set()
            for i in range(n + 1):
                c = (int((a[0] + (b[0]-a[0])*i/n)//100), int((a[1] + (b[1]-a[1])*i/n)//100))
                for u in (-1, 0, 1):
                    for v in (-1, 0, 1): doe.update(G.get((c[0]+u, c[1]+v), ()))
            for c, d in doe:
                rx, ry, sx, sy = b[0]-a[0], b[1]-a[1], d[0]-c[0], d[1]-c[1]; q = rx*sy - ry*sx
                if abs(q) < 1e-6: continue
                t = ((c[0]-a[0])*sy - (c[1]-a[1])*sx)/q; u = ((c[0]-a[0])*ry - (c[1]-a[1])*rx)/q
                if 0 <= t <= 1 and 0 <= u <= 1: over(a[0] + rx*t, a[1] + ry*t, math.degrees(math.atan2(ry, rx)))
    def kruis(soort, br, rang):
        gez = []
        def f(x, y, h):
            v = (int(x//V), int(y//V)); Kr[v].append([soort, round(x), round(y), round(h) % 180, round(br, 1), rang])
        return f
    SB = collections.defaultdict(list)   # bruggen in het spoor
    for w in lees('spoorbrug'):
        P = pad(w)
        for a, b in zip(P, P[1:]):
            n = int(math.dist(a, b)//10) + 1
            for i in range(n + 1): q = (a[0] + (b[0]-a[0])*i/n, a[1] + (b[1]-a[1])*i/n); SB[int(q[0]//30), int(q[1]//30)].append(q)
    def spoorhoog(x, y): return any(math.dist((x, y), q) < 12 for u in (-1, 0, 1) for w in (-1, 0, 1) for q in SB.get((int(x//30)+u, int(y//30)+w), ()))
    for w in lees('snel'):
        t = w['tags']; P = pad(w)
        if len(P) < 2 or t.get('tunnel') == 'yes': continue
        br = getal(t, 'lanes', 2 if t['highway'] == 'motorway' else 1)*3.5 + (3.5 if t['highway'] == 'motorway' else 1); lijn('A' if t['highway'] == 'motorway' else 'N', round(br), P)
        if t.get('bridge') and t['bridge'] != 'no': snij(P, kruis('B', br, 3 if t['highway'] == 'motorway' else 2))
        elif t['highway'] in ('motorway', 'trunk'): snij(P, lambda x, y, h, br=br: spoorhoog(x, y) and kruis('U', br, 3)(x, y, h))   # het spoor gaat over de snelweg heen
    for w in lees('hoofd'):
        t = w['tags']; P = pad(w)
        if len(P) > 1 and t.get('tunnel') != 'yes': lijn('N', round(getal(t, 'lanes', 2)*3.3), P, 2)
    RB = {'primary': 2, 'secondary': 2, 'tertiary': 2, 'motorway_link': 2, 'trunk_link': 2, 'unclassified': 1, 'residential': 1, 'cycleway': 0, 'service': 0, 'footway': -1}
    for w in lees('wegbrug'):
        t = w['tags']; P = pad(w)
        if len(P) > 1 and t.get('bridge') != 'no': snij(P, kruis('B', {2: 9, 1: 7, 0: 4.5, -1: 3}[RB[t['highway']]], RB[t['highway']]))
    for w in lees('water'):
        t = w['tags']; P = pad(w)
        if len(P) < 2 or t.get('tunnel') in ('yes', 'culvert'): continue
        br = getal(t, 'width', 40 if t['waterway'] == 'river' else 12)
        if t['waterway'] == 'river' or br >= 9: lijn('W', round(br), P, 3)
        snij(P, kruis('W', br, 3 if t['waterway'] == 'river' and br > 60 else 2 if br > 20 else 1))
    for w in lees('spoorweg'):
        P = pad(w)
        if len(P) > 1: lijn('T', 1 if w['tags'].get('bridge') or getal(w['tags'], 'layer', 0) > 0 else 0, P)
    for w in lees('stroom'):
        P = pad(w); v = max([int(x) for x in w['tags'].get('voltage', '').replace(',', ';').split(';') if x.strip().isdigit()] or [110000])
        if len(P) > 1: lijn('H', 60 if v > 300000 else 45 if v > 140000 else 30, P)
    if os.path.exists(os.path.join(OSM, 'scherm.json')):
        for w in lees('scherm'):
            P = pad(w)
            if len(P) > 1: lijn('G', round(max(1.5, min(8, getal(w['tags'], 'height', 3)))), P)
    for n in lees('overweg'):
        x, y = rd(n['lat'], n['lon']); best = None
        for u in (-1, 0, 1):
            for v in (-1, 0, 1):
                for a, b in G.get((int(x//100)+u, int(y//100)+v), ()):
                    L = math.dist(a, b) or 1; t = max(0, min(1, ((x-a[0])*(b[0]-a[0]) + (y-a[1])*(b[1]-a[1]))/L/L)); d = math.dist((x, y), (a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t))
                    if best is None or d < best: best = d
        if best is not None and best < 4: Kr[int(x//V), int(y//V)].append(['O', round(x), round(y), 0, 6, 1])
    def punt(soort, e, h):
        c = e.get('center', e)
        if 'lat' not in c: return
        x, y = rd(c['lat'], c['lon'])
        if bij((x, y), ruim): Pt[int(x//V), int(y//V)].append([soort, round(x), round(y), round(h)])
    for e in lees('molen'): punt('M', e, getal(e['tags'], 'height', 0))
    for e in lees('punt'):
        t = e['tags']
        if t.get('generator:source') == 'wind': punt('T', e, getal(t, 'height:hub', getal(t, 'height', 0)*.67) or 80)
        elif t.get('building') in ('church', 'cathedral'): punt('K', e, getal(t, 'height', 0))
        elif t.get('man_made') == 'water_tower': punt('W', e, getal(t, 'height', 0) or 40)
        elif t.get('man_made') == 'chimney': punt('S', e, getal(t, 'height', 0) or 45)
    # dubbele kruisingen (vier sporen naast elkaar) samenvoegen: binnen 25 m en dezelfde soort is er een
    for v, L in Kr.items():
        L.sort(key=lambda k: -k[5]); houd = []
        for k in L:
            if not any(q[0] == k[0] and q[5] == k[5] and math.dist(q[1:3], k[1:3]) < 3 for q in houd): houd.append(k)
        Kr[v] = houd
    return {f'{a}_{b}': {n: d[a, b] for n, d in (('l', Lj), ('k', Kr), ('p', Pt)) if (a, b) in d} for a, b in set(Lj) | set(Kr) | set(Pt)}


def straten(X, Y, S, lijnen):
    # gewone straten en fietspaden uit het Nationaal Wegenbestand (PDOK) tot 165 m van het spoor; de breedte staat er niet in en is geschat (straat 5,5 m, fietspad 3 m)
    pad = os.path.join(CACHE, f'straat_{int(X//V)}_{int(Y//V)}.json')
    if os.path.exists(pad): R = json.load(open(pad))
    else:
        m = masker(S, X, Y, 165, 5); R = []; st = 0
        while m.any():
            f = haal(f'https://service.pdok.nl/rws/nwbwegen/wfs/v1_0?service=WFS&version=2.0.0&request=GetFeature&typeNames=nwbwegen:wegvakken&outputFormat=application/json&srsName=EPSG:28992&propertyName=geom,wegbehsrt,bstCode&count=1000&startIndex={st}&bbox={X},{Y},{X+V},{Y+V},EPSG:28992')['features']; st += 1000
            for q in f:
                e = q['properties']; geo = q['geometry']
                if e.get('wegbehsrt') == 'R' or e.get('bstCode') in ('VP', 'VZ', 'VD') or not geo: continue
                for P in (geo['coordinates'] if geo['type'] == 'MultiLineString' else [geo['coordinates']]):
                    nu = []
                    for (a, b) in zip(P, P[1:]):   # in stukjes, alleen wat dichtbij ligt en in dit vak
                        n = max(1, int(math.dist(a[:2], b[:2])//25))
                        for i in range(n):
                            x, y = a[0] + (b[0]-a[0])*i/n, a[1] + (b[1]-a[1])*i/n; x2, y2 = a[0] + (b[0]-a[0])*(i+1)/n, a[1] + (b[1]-a[1])*(i+1)/n; cx, cy = (x+x2)/2 - X, (y+y2)/2 - Y
                            if 0 <= cx < V and 0 <= cy < V and m[int(cy//5), int(cx//5)]: nu = nu or [(x, y)]; nu.append((x2, y2))
                            elif nu: R.append([3 if e.get('bstCode') in ('FP', 'BU') else 5.5, dp(nu, .8)]); nu = []
                    if nu: R.append([3 if e.get('bstCode') in ('FP', 'BU') else 5.5, dp(nu, .8)])
            if len(f) < 1000: break
        json.dump(R, open(pad, 'w'), separators=(',', ':'))
    G = collections.defaultdict(list)   # wat al als hoofdweg uit de kaart komt niet dubbel
    for l in lijnen:
        if l[0] not in 'AN': continue
        x, y = l[2:4]
        for i in range(4, len(l), 2):
            n = int(math.hypot(l[i], l[i+1])//6) + 1
            for j in range(n + 1): px, py = x + l[i]*j/n, y + l[i+1]*j/n; G[int(px//10), int(py//10)].append((px, py))
            x += l[i]; y += l[i+1]
    def dubbel(a, b): c = ((a[0]+b[0])/2, (a[1]+b[1])/2); return any(math.dist(c, q) < 9 for u in (-1, 0, 1) for w in (-1, 0, 1) for q in G.get((int(c[0]//10)+u, int(c[1]//10)+w), ()))
    uit = []
    for br, P in R:
        nu = []
        for a, b in zip(P, P[1:]):
            if dubbel(a, b):
                if len(nu) > 1: uit.append((br, nu))
                nu = []
            else: nu = nu or [a]; nu.append(b)
        if len(nu) > 1: uit.append((br, nu))
    L = []
    for br, P in uit:
        q = [(round(x), round(y)) for x, y in P]; w = ['S', br, *q[0]]
        for a, b in zip(q, q[1:]):
            if a != b: w += [b[0]-a[0], b[1]-a[1]]
        if len(w) > 4: L.append(w)
    return L


SP = None
def vak(a):
    global SP
    (i, j), osm, opnieuw = a; pad = os.path.join(CACHE, f'vak_{i}_{j}.json')
    try:
        SP = SP or spoor(); X, Y = i*V, j*V; S = [P for P in SP if max(p[0] for p in P) > X - 400 and min(p[0] for p in P) < X + V + 400 and max(p[1] for p in P) > Y - 400 and min(p[1] for p in P) < Y + V + 400]
        if os.path.exists(pad) and not opnieuw: d = json.load(open(pad))
        else:
            m = masker(S, X, Y, VER, C); g = raster(X, Y, m); b, v = gebouwen(X, Y, masker(S, X, Y, HUIS, 5), masker(S, X, Y, VER, 5)); d = {'g': g, 'b': b, 'v': v}
            json.dump(d, open(pad, 'w'), separators=(',', ':'))
        osm = {**osm, 'l': osm.get('l', []) + straten(X, Y, S, osm.get('l', []))}
        d = {k: x for k, x in {**d, **osm}.items() if x}; t = json.dumps(d, separators=(',', ':')); open(os.path.join(UIT, f'{i}_{j}.json'), 'w').write(t); return i, j, len(t), len(d.get('b', ''))//10, None
    except Exception as e:
        return i, j, 0, 0, str(e)


def lijst(osm):
    # hl: plekken langs de lijn die het spel graag laat zien (R rivier, B snelweg over het spoor, U snelweg onder het spoor, V vaart, O overweg, M molen, T windturbine), in m RD
    # of een water echt breed is (R) volgt uit het bodemgebruik: binnen 50 m van de kruising is meer dan de helft water
    kaart = {}
    def nat(x, y):
        k = (int(x//V), int(y//V))
        if k not in kaart:
            pad = os.path.join(CACHE, f'vak_{k[0]}_{k[1]}.json'); g = json.load(open(pad))['g'] if os.path.exists(pad) else ''
            kaart[k] = ''.join(m[0]*int(m[1] or '1', 36) for m in re.findall(r'([a-z.])([0-9A-Z]*)', g))
        i = int((y - k[1]*V)/C)*N + int((x - k[0]*V)/C); return kaart[k][i:i+1] == 'w'
    def breed(x, y):
        P = [(u, w) for u in range(-50, 51, 10) for w in range(-50, 51, 10) if u*u + w*w <= 2500]; return sum(nat(x+u, y+w) for u, w in P) > .52*len(P)
    onder = []; hl = {}; naam = sorted(f[:-5] for f in os.listdir(UIT) if f[0].isdigit())
    for n in naam:
        d = osm.get(n, {})
        for k in d.get('k', []):
            so = 'R' if k[0] == 'W' and k[5] >= 2 and breed(k[1], k[2]) else 'V' if k[0] == 'W' and k[5] == 2 else 'B' if k[0] == 'B' and k[5] == 3 else 'U' if k[0] == 'U' else 'O' if k[0] == 'O' else None
            if so == 'U': onder.append(k)
            elif so: hl.setdefault(so, []).append(k[1:3])
        for k in d.get('p', []):
            if k[0] in 'MT': hl.setdefault(k[0], []).append(k[1:3])
    for so, L in hl.items():
        G, uit = {}, []
        for x, y in L:
            c = (x//50, y//50)
            if any(math.dist((x, y), q) < (200 if so in 'RU' else 50) for u in range(-4, 5) for w in range(-4, 5) for q in G.get((c[0]+u, c[1]+w), ())): continue
            G.setdefault(c, []).append((x, y)); uit += [x, y]
        hl[so] = uit
    # snelweg onder het spoor: beide rijbanen samen, met [x, y, hoek van de weg, breedte dwars op de weg]
    U = []
    while onder:
        k = onder.pop(0); bij = [k] + [q for q in onder if math.dist(q[1:3], k[1:3]) < 75 and min(abs(q[3]-k[3]), 180-abs(q[3]-k[3])) < 25]; onder = [q for q in onder if q not in bij]
        h = math.radians(k[3]); dw = [(q[1]-k[1])*-math.sin(h) + (q[2]-k[2])*math.cos(h) for q in bij]; m = (max(dw) + min(dw))/2; la = sum((q[1]-k[1])*math.cos(h) + (q[2]-k[2])*math.sin(h) for q in bij)/len(bij)
        U += [round(k[1] + la*math.cos(h) - m*math.sin(h)), round(k[2] + la*math.sin(h) + m*math.cos(h)), k[3], round(max(dw) - min(dw) + max(q[4] for q in bij))]
    hl['U'] = U
    json.dump({'g': V, 'vakken': naam, 'hl': hl}, open(os.path.join(UIT, 'lijst.json'), 'w'), separators=(',', ':'))
    print('lijst', len(naam), 'vakken', {so: len(v)//2 for so, v in hl.items()}, os.path.getsize(os.path.join(UIT, 'lijst.json'))//1024, 'kB')


if __name__ == '__main__':
    if '--lijst' in sys.argv: lijst(geo_osm()); sys.exit()
    t0 = time.time(); S = spoor(); vakken = set()
    for P in S:
        for a, b in zip(P, P[1:]):
            n = int(math.dist(a, b)//100) + 1
            for i in range(n + 1):
                x, y = a[0] + (b[0]-a[0])*i/n, a[1] + (b[1]-a[1])*i/n
                vakken |= {(int((x + u)//V), int((y + w)//V)) for u in (-VER, 0, VER) for w in (-VER, 0, VER)}
    vakken = sorted(vakken, key=lambda v: math.dist((v[0]*2.5, v[1]*2.5), (105, 460)))   # de Randstad eerst
    if '--proef' in sys.argv:
        q = sys.argv.index('--proef'); vakken = [(int(float(sys.argv[q+1])//V), int(float(sys.argv[q+2])//V))]
    osm = geo_osm(); print('kaartlijnen klaar', round(time.time() - t0), 's;', len(vakken), 'vakken', flush=True)
    tot = fout = 0
    with ProcessPoolExecutor(5) as ex:
        for n, (i, j, l, b, e) in enumerate(ex.map(vak, [(v, osm.get(f'{v[0]}_{v[1]}', {}), '--opnieuw' in sys.argv) for v in vakken])):
            tot += l; fout += bool(e)
            if e or n % 25 == 0 or len(vakken) < 5: print(n, f'{i}_{j}', l//1024, 'kB', b, 'gebouwen', e or '', round(time.time() - t0), 's', flush=True)
    lijst(osm)
    print('klaar', len(vakken), 'vakken', tot//1024, 'kB', fout, 'fout', round(time.time() - t0), 's')
