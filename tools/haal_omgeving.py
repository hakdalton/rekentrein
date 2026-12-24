# Haalt voor een paar stations de echte omgeving op uit OpenStreetMap (ODbL): wegen, snelwegen,
# tram- en RandstadRail-sporen, loopbruggen en water binnen 650 m van het station.
# Uitvoer: data/omgeving.json, in hele meters RD. Daarna: python3 tools/bak_omgeving.py
# Draaien: python3 tools/haal_omgeving.py [CODE ...]   (zonder codes: de lijst STATIONS hieronder)
# Heel Nederland: python3 tools/haal_omgeving.py --alle   schrijft per station data/omgeving/<CODE>.json (het spel haalt die
# pas op als je er komt), slaat over wat er al is en bewaart de ruwe antwoorden niet.
import csv, json, os, re, subprocess, sys, tempfile, time, math


def wgs_naar_rd(lat, lon):   # benadering van Schreutelkamp en Strang van Hees, ruim binnen een meter
    dphi, dlam = 0.36 * (lat - 52.15517440), 0.36 * (lon - 5.38720621)
    x = (190094.945 * dlam - 11832.228 * dphi * dlam - 114.221 * dphi**2 * dlam - 32.391 * dlam**3
         - 0.705 * dphi - 2.340 * dphi**3 * dlam - 0.608 * dphi * dlam**3 - 0.008 * dlam**2 + 0.148 * dphi**2 * dlam**3)
    y = (309056.544 * dphi + 3638.893 * dlam**2 + 73.077 * dphi**2 - 157.984 * dphi * dlam**2 + 59.788 * dphi**3
         + 0.433 * dlam - 6.439 * dphi**2 * dlam**2 - 0.032 * dphi * dlam + 0.092 * dlam**4 - 0.054 * dphi * dlam**4)
    return 155000 + x, 463000 + y


def dp(pts, tol):   # Douglas-Peucker, iteratief
    houd = [False] * len(pts); houd[0] = houd[-1] = True
    stapel = [(0, len(pts) - 1)]
    while stapel:
        i0, i1 = stapel.pop()
        a, b = pts[i0], pts[i1]
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy) or 1e-9
        best, bi = -1, 0
        for i in range(i0 + 1, i1):
            d = abs(dy * (pts[i][0] - a[0]) - dx * (pts[i][1] - a[1])) / n
            if d > best:
                best, bi = d, i
        if best > tol:
            houd[bi] = True
            stapel += [(i0, bi), (bi, i1)]
    return [p for p, h in zip(pts, houd) if h]


HIER = os.path.dirname(os.path.abspath(__file__))
BRON = os.path.join(HIER, '..', 'data', 'bron')
UIT = os.path.join(HIER, '..', 'data', 'omgeving.json')
STATIONS = ['GVC', 'LAA', 'GVM', 'VB', 'YPB', 'ZTM', 'ZTMO', 'LLZM']
R = 650
WEG = {'motorway': 'S', 'motorway_link': 'L', 'trunk': 'S', 'trunk_link': 'L', 'primary': 'P', 'secondary': 'P',
       'tertiary': 'T', 'residential': 'W', 'unclassified': 'W', 'living_street': 'W',
       'cycleway': 'F', 'footway': 'F', 'path': 'F', 'pedestrian': 'F'}

ALLE = '--alle' in sys.argv
LOS = os.path.join(HIER, '..', 'data', 'omgeving')
os.makedirs(LOS, exist_ok=True)
LOKAAL = '--lokaal' in sys.argv   # niet opnieuw ophalen, alleen de bewaarde antwoorden opnieuw verwerken
codes = [c.upper() for c in sys.argv[1:] if not c.startswith('--')] or STATIONS
if ALLE:   # alle stations die het spel kent, behalve wat al ingebakken of al opgehaald is
    net = json.loads(re.search(r'<script type="application/json" id="netwerk">(.*?)</script>', open(os.path.join(HIER, '..', 'index.html')).read(), re.S).group(1))
    codes = [s[0] for s in net['stations'] if s[0] not in STATIONS and not os.path.exists(os.path.join(LOS, s[0] + '.json'))]
    print(len(codes), 'stations op te halen')
plek = {}
for r in csv.DictReader(open(os.path.join(BRON, 'stations-rdt-2023-09.csv'))):
    if r['code'] in codes and r['country'] == 'NL':
        plek[r['code']] = (float(r['geo_lat']), float(r['geo_lng']))
ontbreekt = [c for c in codes if c not in plek]
if ontbreekt and ALLE:
    print('niet in de stationslijst:', ', '.join(ontbreekt)); codes = [c for c in codes if c in plek]
elif ontbreekt:
    raise SystemExit('Onbekende stationscode: ' + ', '.join(ontbreekt))

oud = json.load(open(UIT)) if os.path.exists(UIT) else {}
def vraag(groep):   # één vraag voor een groepje stations; het knippen per station gebeurt hieronder
    regels = []
    for c in groep:
        lat, lon = plek[c]; a = f'(around:{R},{lat},{lon})'
        regels.append(f'''  way["highway"~"^(motorway|motorway_link|trunk|trunk_link|primary|secondary|tertiary|residential|unclassified|living_street)$"]{a};
  way["highway"~"^(cycleway|footway|path|pedestrian)$"]["bridge"]{a};
  way["railway"~"^(tram|light_rail|subway)$"]{a};
  way["natural"="water"]{a};
  way["waterway"~"^(canal|river)$"]{a};
  way["building"~"^(transportation|train_station|roof)$"](around:420,{lat},{lon});''')
    return '[out:json][timeout:170];\n(\n' + '\n'.join(regels) + '\n);\nout tags geom qt;'


GROEP = 6 if ALLE else 1
SPIEGELS = ['https://overpass-api.de/api/interpreter', 'https://maps.mail.ru/osm/tools/overpass/api/interpreter']
voorraad = {}
for nr, code in enumerate(codes):
    lat, lon = plek[code]
    if code in voorraad:
        d = voorraad.pop(code)
    else:
        groep = codes[nr:nr + GROEP]
        doel = os.path.join(tempfile.gettempdir(), 'rt_omgeving.json') if ALLE else os.path.join(BRON, f'osm_omgeving_{code}.json')
        d = None
        if LOKAAL and os.path.exists(doel):
            d = json.load(open(doel))
        else:
            for poging in range(6):
                subprocess.run(['curl', '-s', '--max-time', '200', '-A', 'Rekentrein-leerspel/1.0', '--data-urlencode', 'data=' + vraag(groep),
                                SPIEGELS[poging % 2], '-o', doel + '.nieuw'])
                try:
                    d = json.load(open(doel + '.nieuw')); os.replace(doel + '.nieuw', doel)
                    if 'elements' in d:
                        break
                    d = None
                except (ValueError, OSError):
                    d = None
                print('Overpass bezet, opnieuw over', 8 * 2 ** poging, 's', flush=True); time.sleep(8 * 2 ** poging)
            if d is None and not ALLE:
                raise SystemExit('Overpass gaf geen geldig antwoord voor ' + code)
            time.sleep(2)
        for c in groep[1:]:
            voorraad[c] = d
    if d is None or 'elements' not in d:
        print(code, 'overgeslagen', flush=True); continue
    cx, cy = wgs_naar_rd(lat, lon)
    uit = {'weg': [], 'tram': [], 'water': [], 'dak': []}
    for w in d['elements']:
        t = w.get('tags', {})
        pts = [wgs_naar_rd(p['lat'], p['lon']) for p in w.get('geometry', [])]
        if len(pts) < 2:
            continue
        # knippen op de straal: alleen het stuk binnen R + 60 m houden (aaneengesloten delen)
        delen, nu = [], []
        for p in pts:
            if math.hypot(p[0] - cx, p[1] - cy) <= R + 60:
                nu.append(p)
            elif nu:
                delen.append(nu); nu = []
        if nu:
            delen.append(nu)
        laag = int(t.get('layer', '0') or 0) if (t.get('layer', '0') or '0').lstrip('-').isdigit() else 0
        if t.get('bridge') and t.get('bridge') != 'no' and laag < 1:
            laag = 1
        if t.get('tunnel') and t.get('tunnel') != 'no' and laag > -1:
            laag = -1
        for deel in delen:
            if len(deel) < 2:
                continue
            if deel[0] == deel[-1] and len(deel) > 4:   # gesloten vorm: in twee helften vereenvoudigen, anders blijft er niets over
                h = len(deel) // 2
                kort = dp(deel[:h + 1], 0.8)[:-1] + dp(deel[h:], 0.8)
            else:
                kort = dp(deel, 0.8)
            vlak = [v for xy in kort for v in (round(xy[0]), round(xy[1]))]
            if 'building' in t:   # stationshal (met hoogte) of een los dak, als gesloten omtrek
                try:
                    hoog = float(str(t.get('height', '0')).split()[0].replace(',', '.'))
                except ValueError:
                    hoog = 0
                if len(delen) == 1 and deel[0] == deel[-1]:
                    uit['dak'].append(['r' if t['building'] == 'roof' else 'h', hoog, vlak])
            elif 'highway' in t:
                try:
                    banen = int(float(t.get('lanes', '0').split(';')[0]))
                except ValueError:
                    banen = 0
                rij = [WEG[t['highway']], banen, laag, 1 if t.get('oneway') == 'yes' or t['highway'].startswith('motorway') else 0, vlak]
                if laag > 0 and t.get('name'):   # naam van een brug, met * als hij overdekt is
                    rij.append(t['name'] + ('*' if t.get('covered') == 'yes' else ''))
                uit['weg'].append(rij)
            elif 'railway' in t:
                uit['tram'].append([t['railway'][0], laag, vlak])
            elif t.get('natural') == 'water':
                if deel[0] == deel[-1] or len(delen) == 1:
                    uit['water'].append(['v', vlak])
            else:
                uit['water'].append(['l', vlak])
    json.dump(uit, open(os.path.join(LOS, code + '.json'), 'w'), separators=(',', ':'))
    if not ALLE:
        oud[code] = uit
    print(code, {k: len(v) for k, v in uit.items()}, flush=True)

if not ALLE:
    json.dump(oud, open(UIT, 'w'), separators=(',', ':'))
    print('omgeving.json', os.path.getsize(UIT) // 1024, 'kB')
