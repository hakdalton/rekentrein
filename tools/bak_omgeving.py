# Bakt data/omgeving.json in index.html als <script type="application/json" id="omgeving">, direct na het spoornet.
# Draaien: python3 tools/bak_omgeving.py
import os, re
HIER = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(HIER, '..', 'index.html')
s = open(p).read()
data = open(os.path.join(HIER, '..', 'data', 'omgeving.json')).read().strip()
assert '</script' not in data
blok = '<script type="application/json" id="omgeving">' + data + '</script>'
if 'id="omgeving">' in s:
    s, n = re.subn(r'<script type="application/json" id="omgeving">.*?</script>', lambda m: blok, s, count=1, flags=re.S)
else:
    m = re.search(r'<script type="application/json" id="netwerk">.*?</script>', s, re.S)
    s = s[:m.end()] + '\n' + blok + s[m.end():]
open(p, 'w').write(s)
print('omgeving ingebakken:', len(data) // 1024, 'kB')
