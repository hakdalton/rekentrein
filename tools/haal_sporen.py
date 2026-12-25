#!/usr/bin/env python3
"""Echte spoornummers per station uit OpenStreetMap (ODbL), naar data/sporen.json.
Per station: [[nummer, x, y], ...] met x en y in meters ten opzichte van het station (Rijksdriehoek).
Gebruik: python3 tools/haal_sporen.py [--opnieuw]   (ruwe antwoorden in ~/lokaal/rekentrein-baan/sporen_osm.json)"""
import json, math, os, re, sys, time, urllib.parse, urllib.request
MAP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.expanduser('~/lokaal/rekentrein-baan/sporen_osm.json')
VRAAG = '''[out:json][timeout:170];area["ISO3166-1"="NL"][admin_level=2]->.a;
(node["railway"="stop"](area.a);node["railway"="platform_edge"](area.a);way["railway"="platform_edge"](area.a);way["railway"="platform"](area.a);way["public_transport"="platform"]["train"="yes"](area.a););out tags center;'''

def rd(lat, lon):
    dF, dL = .36*(lat - 52.15517440), .36*(lon - 5.38720621)
    R = [(0,1,190094.945),(1,1,-11832.228),(2,1,-114.221),(0,3,-32.391),(1,0,-.705),(3,1,-2.340),(1,3,-.608),(0,2,-.008),(2,3,.148)]
    S = [(1,0,309056.544),(0,2,3638.893),(2,0,73.077),(1,2,-157.984),(3,0,59.788),(0,1,.433),(2,2,-6.439),(1,1,-.032),(0,4,.092),(1,4,-.054)]
    return 155000 + sum(c*dF**p*dL**q for p, q, c in R), 463000 + sum(c*dF**p*dL**q for p, q, c in S)

def haal():
    if os.path.exists(CACHE) and '--opnieuw' not in sys.argv: return json.load(open(CACHE))
    for url in ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter'] * 2:
        try:
            q = urllib.request.Request(url, urllib.parse.urlencode({'data': VRAAG}).encode(), {'User-Agent': 'treinspel-data/1.0'})
            d = json.load(urllib.request.urlopen(q, timeout=200)); assert d['elements']
            json.dump(d, open(CACHE, 'w')); return d
        except Exception as e: print(url, e); time.sleep(8)
    sys.exit('geen antwoord van Overpass')

def main():
    net = json.loads(re.search(r'id="netwerk">(.*?)</script>', open(MAP + '/index.html').read(), re.S)[1])
    d = haal(); P = []
    for e in d['elements']:
        t = e.get('tags', {}); lat, lon = (e['lat'], e['lon']) if 'lat' in e else (e['center']['lat'], e['center']['lon'])
        if t.get('subway') == 'yes' or t.get('tram') == 'yes' or t.get('light_rail') == 'yes' and t.get('train') != 'yes': continue
        soort = 0 if t.get('railway') == 'stop' else 1 if t.get('railway') == 'platform_edge' else 2
        for v in ([t['railway:track_ref']] if t.get('railway:track_ref') else [t.get('local_ref') or t.get('ref') or '']):
            nrs = [int(m) for m in re.findall(r'(?<!\d)(\d{1,2})(?!\d)\s*[a-z]?', v)]
            if nrs: P.append((*rd(lat, lon), soort, sorted(set(nrs))))
    uit, zonder = {}, []
    for s in net['stations']:
        x, y = STATION(s); per = {}
        for E, N, so, nrs in P:
            if math.hypot(E - x, N - y) > 420: continue
            if so == 2 and len(nrs) > 1: continue          # een eilandperron heeft twee nummers: het midden zegt niet welk spoor waar ligt
            for n in nrs: per.setdefault(n, {}).setdefault(so, []).append((E - x, N - y))
        L = []
        for n, q in sorted(per.items()):
            p = q[min(q)]; L.append([n, round(sum(a for a, _ in p)/len(p)), round(sum(b for _, b in p)/len(p))])
        if L: uit[s[0]] = L
        else: zonder.append(s[0])
    open(MAP + '/data/sporen.json', 'w').write(json.dumps({'bron': 'Spoornummers: OpenStreetMap-bijdragers (ODbL)', 'st': uit}, separators=(',', ':')))
    print(len(uit), 'stations met nummers,', len(zonder), 'zonder:', ' '.join(zonder))

def STATION(s, K=[]):
    if not K: K.extend(json.loads(re.search(r'id="netwerk">(.*?)</script>', open(MAP + '/index.html').read(), re.S)[1])['knopen'])
    return sum(K[k][0] for k in s[3])/len(s[3]), sum(K[k][1] for k in s[3])/len(s[3])

main()
