# Haalt de heuvels van Zuid-Limburg op en schrijft ze klein weg: data/heuvel/zl.bin (gzip van JSON).
#   E, N    linkeronderhoek in Rijksdriehoek (m)
#   c, n    maaswijdte van de hoogtes (m) en aantal punten per kant; h = hoogte in halve meters NAP, per rij van zuid naar noord, twee tekens per keer dat het verschil met de voorspelling
#           (links + onder - linksonder) buiten 45 valt, anders een teken (zie codeer)
#   lc, ln  maaswijdte en aantal cellen per kant van het landgebruik; l = letter + aantal (36-tallig, weggelaten bij 1): o bos, a bebouwd, k akker, g gras, w water
# Bronnen: hoogte AHN (DTM 0,5 m) van Rijkswaterstaat via de WCS van PDOK (CC0); landgebruik CBS Bestand Bodemgebruik 2017 (CC BY 4.0, dus met naamsvermelding in het spel) en RVO gewaspercelen (publiek domein) via PDOK.
# Buiten Nederland zijn er geen gegevens: daar loopt de hoogte vanaf de grens vloeiend uit (geschat) en is het land gras en akker met bos waar het steil is (geschat).
# Draaien: python3 tools/haal_heuvels.py     (tussenbestanden buiten iCloud: ~/lokaal/rekentrein-baan/heuvel)
import gzip, io, json, math, os, time, urllib.parse, urllib.request
import numpy as np
from PIL import Image

HIER = os.path.dirname(os.path.abspath(__file__)); UIT = os.path.join(HIER, '..', 'data', 'heuvel'); os.makedirs(UIT, exist_ok=True)
CACHE = os.path.expanduser('~/lokaal/rekentrein-baan/heuvel'); os.makedirs(CACHE, exist_ok=True)
E0, N0, B = 172000, 304000, 34000            # het gebied: 34 bij 34 km
C, FIJN = 100, 25                             # maaswijdte hoogtes, en waarop wordt opgehaald
LN = 512; LC = B/LN                           # landgebruik: 512 cellen van 66,4 m
VER = 5600                                    # verder dan dit van een spoorlijn wordt de hoogte grof
AHN_ZUID = 306250                             # hier begint de hoogtekaart
AZ = ''.join(chr(i) for i in range(35, 127) if chr(i) != '\\')   # 91 tekens


def haal(u, naam):
    pad = os.path.join(CACHE, naam)
    if not os.path.exists(pad):
        for p in range(5):
            try:
                d = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'python-urllib'}), timeout=120).read(); break
            except Exception as e:
                fout = e; time.sleep(2*2**p)
        else: raise RuntimeError(f'{fout} bij {u[:140]}')
        open(pad, 'wb').write(d)
    return Image.open(pad)


def hoogte():
    nx, ny = B//FIJN, (N0 + B - AHN_ZUID)//FIJN
    a = np.array(haal(f'https://service.pdok.nl/rws/ahn/wcs/v1_0?service=WCS&version=2.0.1&request=GetCoverage&coverageId=dtm_05m&format=image/tiff&subset=x({E0},{E0+B})&subset=y({AHN_ZUID},{N0+B})&scaleSize=x({nx}),y({ny})', 'ahn25.tif'), 'f8')[::-1]
    a[a > 1e30] = np.nan; h = np.full((B//FIJN, nx), np.nan); h[(AHN_ZUID - N0)//FIJN:] = a
    # punten om de 100 m: het gemiddelde van wat er binnen 62 m gemeten is (huizen en water ontbreken in het AHN)
    n = B//C + 1; f = C//FIJN; g = np.full((n, n), np.nan); p = np.pad(h, f, constant_values=np.nan)
    som = np.zeros((n, n)); tel = np.zeros((n, n))
    for dy in range(-3, 3):
        for dx in range(-3, 3):
            w = math.exp(-((dx + .5)**2 + (dy + .5)**2)/6.); v = p[f + dy:f + dy + n*f, f + dx:f + dx + n*f][::f, ::f]; ok = ~np.isnan(v); som[ok] += v[ok]*w; tel[ok] += w
    ok = tel > 1.2; g[ok] = som[ok]/tel[ok]; return g, ok


def vul(g, ok):   # gaten en het buitenland: eerst het dichtstbijzijnde punt, daarna gladstrijken tot het vloeiend aansluit
    n = g.shape[0]; x = g.copy(); open_ = ~ok
    while np.isnan(x).any():
        s = np.zeros_like(x); t = np.zeros_like(x)
        for dy, dx in ((0,1),(0,-1),(1,0),(-1,0),(1,1),(-1,-1),(1,-1),(-1,1)):
            q = np.roll(np.roll(x, dy, 0), dx, 1); m = ~np.isnan(q)
            if dy == 1: m[0] = False
            if dy == -1: m[-1] = False
            if dx == 1: m[:, 0] = False
            if dx == -1: m[:, -1] = False
            s[m] += q[m]; t[m] += 1
        nu = np.isnan(x) & (t > 0); x[nu] = s[nu]/t[nu]
    for _ in range(900):
        q = np.pad(x, 1, mode='edge'); x[open_] = ((q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:])/4)[open_]
    return x


def spoorafstand(n, c):   # afstand van elk punt tot de dichtstbijzijnde spoorlijn
    d = json.load(open(os.path.join(HIER, '..', 'data', 'netwerk.json'))); P = []
    for l in d['lijnen']:
        x, y = l[3], l[4]; Q = [(x, y)]
        for i in range(5, len(l) - 1, 2):
            x += l[i]; y += l[i+1]; Q.append((x, y))
        for a, b in zip(Q, Q[1:]):
            k = max(1, int(math.dist(a, b)//200)); P += [(a[0] + (b[0] - a[0])*i/k, a[1] + (b[1] - a[1])*i/k) for i in range(k + 1)]
    P = np.array([p for p in P if E0 - 6000 < p[0] < E0 + B + 6000 and N0 - 6000 < p[1] < N0 + B + 6000]); P = np.unique((P/200).round(), axis=0)*200
    y, x = np.mgrid[0:n, 0:n]*c; uit = np.full((n, n), 1e9)
    for q in P: uit = np.minimum(uit, np.hypot(x + E0 - q[0], y + N0 - q[1]))
    return uit


KL = {(255,170,0):'a', (255,127,127):'a', (230,152,0):'a', (255,115,223):'a', (115,38,0):'a', (130,130,130):'a', (52,52,52):'a', (168,56,0):'a', (0,0,0):'a', (255,85,0):'g', (204,204,204):'g', (214,157,188):'k', (178,178,178):'k', (215,215,158):'g', (199,215,158):'g',
      (76,230,0):'g', (205,245,122):'g', (152,230,0):'g', (158,187,215):'a', (233,255,190):'e', (38,115,0):'o', (255,255,115):'g', (0,168,132):'g', (190,232,255):'w', (190,232,250):'w', (0,197,255):'w', (0,92,230):'w', (115,223,255):'w', (255,255,255):'.'}


def land(h, ok):
    k = 4; a = np.asarray(haal(f'https://service.pdok.nl/cbs/bestandbodemgebruik/2017/wms/v1_0?request=GetMap&service=WMS&version=1.3.0&crs=EPSG:28992&format=image/png&styles=&layers=bestandbodemgebruik_2017_categorie&bbox={E0},{N0},{E0+B},{N0+B}&width={LN*k}&height={LN*k}', 'bbg.png').convert('RGB'), 'i4')[::-1]
    kn = np.array(list(KL), 'i4'); d = np.stack([np.abs(a - q).sum(2) for q in kn]); i = d.argmin(0); s = np.array(list(KL.values()))[i]; s[d.min(0) > 40] = 'e'
    def percelen():   # gewaspercelen: gras of akker, als plaatje van de kaartdienst
        pad = os.path.join(CACHE, 'gewas.npy')
        if os.path.exists(pad): return np.load(pad)
        try:
            q = np.asarray(haal(f'https://service.pdok.nl/rvo/brpgewaspercelen/wms/v1_0?request=GetMap&service=WMS&version=1.3.0&crs=EPSG:28992&format=image/png&styles=&layers=BrpGewas&bbox={E0},{N0},{E0+B},{N0+B}&width={LN*k}&height={LN*k}', 'gewas.png').convert('RGB'), 'i4')[::-1]; np.save(pad, q); return q
        except Exception as e:
            print('gewaspercelen niet gelukt:', str(e)[:120]); return None
    q = percelen()
    if q is not None:
        u, n = np.unique(q.reshape(-1, 3), axis=0, return_counts=True); print('kleuren percelen', [(tuple(map(int, u[j])), int(n[j])) for j in np.argsort(-n)[:8]])
    uit = np.full((LN, LN), 'g'); hl = np.gradient(h, C); helling = np.hypot(*hl); y, x = np.mgrid[0:LN, 0:LN]; hi = helling[np.clip(((y + .5)*LC/C).round().astype(int), 0, h.shape[0]-1), np.clip(((x + .5)*LC/C).round().astype(int), 0, h.shape[0]-1)]
    for y in range(LN):
        for x in range(LN):
            t = s[y*k:y*k+k, x*k:x*k+k].ravel(); v, n = np.unique(t, return_counts=True); m = dict(zip(v.tolist(), n.tolist())); o, d9, w = m.get('o', 0), m.get('a', 0), m.get('w', 0)
            if m.get('.', 0) > 8: c = 'o' if hi[y, x] > .13 else '?'
            elif o >= 7: c = 'o'
            elif d9 >= 7: c = 'a'
            elif w >= 9: c = 'w'
            elif m.get('e', 0) + m.get('k', 0) >= 7: c = '?'
            else: c = 'g'
            if c == '?':
                c = 'g' if hi[y, x] > .085 else 'k'   # terugval: op de vlakke delen akker, op de hellingen gras (geschat)
                if q is not None:
                    p = q[y*k:y*k+k, x*k:x*k+k].reshape(-1, 3); gr = int(((p[:, 1] > p[:, 0] + 18) & (p[:, 1] > p[:, 2] + 18)).sum()); ak = int((~((p[:, 1] > p[:, 0] + 18) & (p[:, 1] > p[:, 2] + 18)) & (p.min(1) < 236)).sum())
                    if gr + ak >= 6: c = 'g' if gr >= ak else 'k'
            uit[y, x] = c
    return uit


def codeer(v):   # hoogtes in halve meters: verschil met de voorspelling, een teken als het binnen 44 blijft, anders '~' gevolgd door twee tekens
    n = v.shape[0]; uit = []
    for j in range(n):
        for i in range(n):
            a = int(v[j, i-1]) if i else 0; b = int(v[j-1, i]) if j else 0; c = int(v[j-1, i-1]) if i and j else 0; p = a + b - c if i and j else a or b; d = int(v[j, i]) - p
            if -44 <= d <= 44: uit.append(AZ[d + 44])
            else: d += 4000; uit.append(AZ[89] + AZ[d//91] + AZ[d % 91])
    return ''.join(uit)


def rl(a):
    uit = []; t = ''.join(a.ravel().tolist()); i = 0
    while i < len(t):
        j = i
        while j < len(t) and t[j] == t[i]: j += 1
        n = j - i; s = ''
        while n: s = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'[n % 36] + s; n //= 36
        uit.append(t[i] + ('' if j - i == 1 else s)); i = j
    return ''.join(uit)


if __name__ == '__main__':
    g, ok = hoogte(); h = vul(g, ok); n = h.shape[0]; print('hoogte', h.shape, round(h.min(), 1), round(h.max(), 1), 'gemeten', round(ok.mean(), 3))
    af = spoorafstand(n, C); ver = af > VER   # ver van het spoor: per blok van 800 m een waarde, dat scheelt ruimte
    q = np.pad(h, 4, mode='edge'); grof = sum(q[4 + a:4 + a + n, 4 + b:4 + b + n] for a in (-4, 0, 4) for b in (-4, 0, 4))/9
    j, i = np.mgrid[0:n, 0:n]; h2 = np.where(ver, grof[np.clip(j//8*8 + 4, 0, n-1), np.clip(i//8*8 + 4, 0, n-1)], h); v = np.round(h2*2).astype(int)
    l = land(h, ok); y, x = np.mgrid[0:LN, 0:LN]; vl = ver[np.clip(((y + .5)*LC/C).round().astype(int), 0, n-1), np.clip(((x + .5)*LC/C).round().astype(int), 0, n-1)]; l[vl] = 'g'
    d = {'E': E0, 'N': N0, 'c': C, 'n': n, 'h': codeer(v), 'lc': LC, 'ln': LN, 'l': rl(l)}
    t = json.dumps(d, separators=(',', ':')).encode(); z = gzip.compress(t, 9, mtime=0); open(os.path.join(UIT, 'zl.bin'), 'wb').write(z); print('geschreven', len(t)//1024, 'kB,', len(z)//1024, 'kB ingepakt; landgebruik', {a: int((l == a).sum()) for a in np.unique(l)})
