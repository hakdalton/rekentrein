#!/usr/bin/env python3
"""Waarvoor wordt een hoog pand gebruikt? Vraagt voor alle panden in data/pand en ~/lokaal/rekentrein-baan/rij vanaf 11 m hoog en 220 m2 het gebruiksdoel op bij de BAG (Kadaster via PDOK, openbaar, zonder sleutel)
en zet een cijfer in data/pand/*.bin (zevende waarde van een pand) en in ~/lokaal/rekentrein-baan/functie.json (voor tools/haal_rij.py pak).
gebruik: python3 tools/haal_functie.py      cijfers: 1 kantoor, school, winkel of zorg, 2 wonen, 3 industrie, 4 stadion"""
import collections, glob, gzip, json, os, time, urllib.request, concurrent.futures as cf
HIER = os.path.dirname(os.path.abspath(__file__)); PAND = os.path.join(HIER, '..', 'data', 'pand'); BAAN = os.path.expanduser('~/lokaal/rekentrein-baan'); U = 'https://service.pdok.nl/kadaster/bag/wfs/v2_0'


def opp(R): return abs(sum(a*d - b*c for (a, b), (c, d) in zip(R, R[1:] + R[:1])))/2


def ringen(f):
    R = f[3:]; U = []
    for r in (R if R and isinstance(R[0], list) else [R]):
        x = y = 0; Q = []
        for i in range(0, len(r), 2): x += r[i]; y += r[i+1]; Q.append((x/100, y/100))
        U.append(Q)
    return U


def vraag(L):
    f = ''.join(f'<fes:PropertyIsEqualTo><fes:ValueReference>identificatie</fes:ValueReference><fes:Literal>{i}</fes:Literal></fes:PropertyIsEqualTo>' for i in L)
    b = f'<?xml version="1.0" encoding="UTF-8"?><wfs:GetFeature service="WFS" version="2.0.0" count="1000" outputFormat="application/json" xmlns:wfs="http://www.opengis.net/wfs/2.0" xmlns:fes="http://www.opengis.net/fes/2.0" xmlns:bag="http://bag.geonovum.nl"><wfs:Query typeNames="bag:pand"><wfs:PropertyName>identificatie</wfs:PropertyName><wfs:PropertyName>gebruiksdoel</wfs:PropertyName><wfs:PropertyName>aantal_verblijfsobjecten</wfs:PropertyName><fes:Filter><fes:Or>{f}</fes:Or></fes:Filter></wfs:Query></wfs:GetFeature>'
    for p in range(4):
        try: return [(x['properties']['identificatie'], x['properties'].get('gebruiksdoel') or '', x['properties'].get('aantal_verblijfsobjecten') or 0) for x in json.loads(urllib.request.urlopen(urllib.request.Request(U, data=b.encode(), headers={'User-Agent':'python-urllib', 'Content-Type':'text/xml'}), timeout=90).read())['features']]
        except Exception as e: fout = e; time.sleep(2*(p + 1))
    raise SystemExit('FOUT ' + str(fout)[:200])


def cijfer(g, n):
    D = set(g.split(',')) - {'', 'overige gebruiksfunctie'}
    if not D: return 0
    if 'woonfunctie' in D: return 1 if D & {'kantoorfunctie', 'onderwijsfunctie', 'gezondheidszorgfunctie'} and n < 5 else 2
    return 3 if D == {'industriefunctie'} else 1


STADION = {'0772100000950002', '0153100000233174', '0222100000574507', '0014100010953806'}   # met de hand: een sportgebouw met een groot gat in het midden is niet altijd een stadion, en in de hoogtedata is de ring soms in stukken geknipt
H = {}; B = {}
for p in glob.glob(BAAN + '/rij/*.json.gz'):
    for k, ((bj, _, _, mv, _), F) in json.load(gzip.open(p, 'rt')).items():
        if mv is None or not F: continue
        h = max((f[0] or 0) - mv for f in F); o = sum(opp(f[2][0]) - sum(map(opp, f[2][1:])) for f in F); H[k.replace('NL.IMBAG.Pand.', '')] = [h, o, max([opp(g) for f in F for g in f[2][1:]] + [0])]
for p in glob.glob(PAND + '/*.bin'):
    d = B[p] = json.loads(gzip.decompress(open(p, 'rb').read()))
    for f in d['f']:
        q = d['p'][f[0]]; R = ringen(f); a = H.setdefault('p' + q[0], [0, 0, 0]); a[0] = max(a[0], ((f[1] or 0) - (q[4] or 0))/100); a[1] += opp(R[0]) - sum(map(opp, R[1:])); a[2] = max([a[2]] + [opp(g) for g in R[1:]])
I = {}
for k, (h, o, g) in H.items():
    if h >= 11 and o >= 220: k = k.lstrip('p'); I[k] = max(I.get(k, 0), g)
L = sorted(I); D = {}
with cf.ThreadPoolExecutor(6) as ex:
    for r in ex.map(vraag, [L[k:k+100] for k in range(0, len(L), 100)]):
        for i, g, n in r: D[i] = 4 if i in STADION else cijfer(g, n)
json.dump({k: v for k, v in D.items() if v}, open(BAAN + '/functie.json', 'w'), separators=(',', ':'))
t = 0
for p, d in B.items():
    for q in d['p']:
        c = D.get(q[0], 0); del q[6:]
        if c: q.append(c)
    g = gzip.compress(json.dumps(d, separators=(',', ':'), ensure_ascii=False).encode(), 9, mtime=0); t += len(g)
    with open(p + '.tmp', 'wb') as fh: fh.write(g)
    os.replace(p + '.tmp', p)
print(len(L), 'panden gevraagd', len(D), 'gevonden', collections.Counter(D.values()), 'stadions', [k for k, v in D.items() if v == 4], 'data/pand', t, 'bytes')
