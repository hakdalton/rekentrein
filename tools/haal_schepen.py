#!/usr/bin/env python3
"""Zoekt per brede rivierbrug een plek waar een binnenvaartschip op het water past.

Bron: BGT waterdeel (PDOK, CC0). Het schip is 85 of 110 m lang; de plek ligt 60 tot 210 m naast het spoor en het
schip vaart van de brug af, over nog eens 60 m vrij water. Uitvoer: een regel per brug [brugnummer, E, N, koers, lengte].
Gebruik: python3 haal_schepen.py  (leest data/baan/lijst.json, schrijft data/schip.json)
"""
import json, math, os, urllib.request
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = json.load(open(W + '/data/baan/lijst.json'))['brug']
RD = 'http://www.opengis.net/def/crs/EPSG/0/28992'
def water(E, N, r):
    u = f'https://api.pdok.nl/lv/bgt/ogc/v1/collections/waterdeel/items?f=json&limit=1000&crs={RD}&bbox-crs={RD}&bbox={E-r},{N-r},{E+r},{N+r}'; P = []
    while u:
        d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'python-urllib'}), timeout=60))
        for f in d['features']:
            g = f['geometry']
            if f['properties'].get('eind_registratie') or f['properties'].get('eindRegistratie'): continue
            for p in ([g['coordinates']] if g['type'] == 'Polygon' else g['coordinates'] if g['type'] == 'MultiPolygon' else []): P.append(p)
        u = next((l['href'] for l in d.get('links', []) if l.get('rel') == 'next'), None)
    return P
def binnen(R, x, y):
    i = False
    for a in range(len(R)):
        (x1, y1), (x2, y2) = R[a][:2], R[a-1][:2]
        if (y1 > y) != (y2 > y) and x < (x2 - x1)*(y - y1)/(y2 - y1) + x1: i = not i
    return i
uit = []
for i, b in enumerate(D):
    br = math.hypot(b[5]-b[7], b[6]-b[8])
    if br < 70: continue
    E, N = (b[5]+b[7])/2, (b[6]+b[8])/2; tx, ty = (b[2]-b[0]), (b[3]-b[1]); L = math.hypot(tx, ty); tx, ty = tx/L, ty/L
    P = water(E, N, 420); mem = {}
    def nat(x, y):
        k = (round(x/3), round(y/3))
        if k not in mem: mem[k] = any(binnen(p[0], k[0]*3, k[1]*3) and not any(binnen(g, k[0]*3, k[1]*3) for g in p[1:]) for p in P)
        return mem[k]
    best = None
    for lang, breed in ((110, 11.4), (85, 9.5), (55, 6.6)):
        for z in (1, -1):
            for af in range(60, 215, 15):                        # meters naast het spoor (hart van het schip)
                for lg in range(-int(br/2), int(br/2)+1, 10):     # meters langs het spoor
                    x, y = E + tx*lg + ty*af*z, N + ty*lg - tx*af*z
                    if not nat(x, y): continue
                    for h in range(0, 360, 10):
                        hx, hy = math.sin(math.radians(h)), math.cos(math.radians(h))
                        if (hx*ty - hy*tx)*z < .5: continue       # vaart van de brug af
                        if af - lang/2*abs(hx*ty - hy*tx) < 22: continue
                        m = 0; ok = True
                        for l in range(-int(lang/2) - 6, int(lang/2) + 68, 6):
                            for d in (-breed/2 - 6, 0, breed/2 + 6):
                                if not nat(x + hx*l + hy*d, y + hy*l - hx*d): ok = False; break
                            if not ok: break
                        if not ok: continue
                        for d in range(12, 70, 6):                # ruimte links en rechts: hoe meer midden op het water, hoe beter
                            if all(nat(x + hx*l + hy*d*k, y + hy*l - hx*d*k) for l in (-lang/2, 0, lang/2 + 50) for k in (-1, 1)): m = d
                            else: break
                        sc = m*1.0 - abs(af - 105)*.35 - abs(lg)*.06 + (6 if lang > 100 else 0)
                        if best is None or sc > best[0]: best = (sc, round(x), round(y), h, lang, af*z, lg)
        if best: break
    print(i, round(br), b[10], len(P), 'vlakken', best, flush=True)
    if best: uit.append([i, best[1], best[2], best[3], best[4]])
# met de hand verlegd: Venlo ligt tussen de bruggen tegen een landtong (50 m verder de Maas af), Zwijndrecht dicht langs de kade (30 m naar het midden)
HAND = {80: [80, 208875, 375699, 220, 110], 15: [15, 104256, 425121, 30, 110]}
uit = [HAND.get(x[0], x) for x in uit]
json.dump(uit, open(W + '/data/schip.json', 'w'), separators=(',', ':')); print(json.dumps(uit, separators=(',', ':')))
