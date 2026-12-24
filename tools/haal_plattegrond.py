# Haalt per station de echte plattegrond op uit de Basisregistratie Grootschalige Topografie (BGT, CC0) via de open tegeldienst van PDOK
# en maakt er een klein vlakkenkaartje van: rood = rijbaan, groen = gras en groen, blauw = water, zwart = bestrating, erf en gebouwen.
# Uitvoer: data/grond/<CODE>.webp, 880 x 880 punten voor 1120 x 1120 m rond het stationspunt uit het spoornet (noord boven).
# Draaien: python3 tools/haal_plattegrond.py CODE ...   of   python3 tools/haal_plattegrond.py --alle (slaat over wat er al is)
import io, json, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageFilter

HIER = os.path.dirname(os.path.abspath(__file__)); UIT = os.path.join(HIER, '..', 'data', 'grond'); os.makedirs(UIT, exist_ok=True)
R, Z, PX = 560, 12, 880
RES, X0, Y0 = 3440.64 / 2 ** Z, -285401.92, 903401.92
net = json.loads(re.search(r'<script type="application/json" id="netwerk">(.*?)</script>', open(os.path.join(HIER, '..', 'index.html')).read(), re.S).group(1))
plek = {c: tuple(sum(net['knopen'][k][i] for k in ks) / len(ks) for i in (0, 1)) for c, _, _, ks in (s[:4] for s in net['stations'])}
# kleur op de kaart -> klasse: 0 bestrating, 1 rijbaan, 2 groen, 3 water, 4 erf
KL = np.array([[0xfd, 0xef, 0xf8], [0xd3, 0xd3, 0xd3], [0xef, 0xec, 0xf1], [0xff, 0xff, 0xff], [0xfd, 0xf6, 0xbb], [0xe1, 0xed, 0xdb], [0x9b, 0xcb, 0xe9], [0xf9, 0xf9, 0xe7]], 'i4')
SOORT = np.array([0, 0, 0, 1, 1, 2, 3, 4], 'u1'); RGB = [(0, 0, 0), (255, 0, 0), (0, 255, 0), (0, 0, 255), (0, 120, 0)]


def tegel(a):
    c, r = a; u = f'https://service.pdok.nl/lv/bgt/wmts/v1_0/achtergrondvisualisatie/EPSG:28992/{Z:02d}/{c}/{r}.png'
    for p in range(5):
        try:
            return a, Image.open(io.BytesIO(urllib.request.urlopen(u, timeout=30).read())).convert('RGB')
        except Exception:
            time.sleep(1.5 * 2 ** p)
    return a, None


def maak(code, ex):
    E, N = plek[code]; w = 256 * RES
    c0, c1, r0, r1 = int((E - R - X0) // w), int((E + R - X0) // w), int((Y0 - N - R) // w), int((Y0 - N + R) // w)
    im = Image.new('RGB', ((c1 - c0 + 1) * 256, (r1 - r0 + 1) * 256))
    for (c, r), t in ex.map(tegel, [(c, r) for c in range(c0, c1 + 1) for r in range(r0, r1 + 1)]):
        if t is None:
            return print(code, 'overgeslagen, tegel ontbreekt', flush=True)
        im.paste(t, ((c - c0) * 256, (r - r0) * 256))
    x, y, k = (E - R - X0 - c0 * w) / RES, (Y0 - N - R - r0 * w) / RES, 2 * R / RES
    a = np.asarray(im.crop((round(x), round(y), round(x + k), round(y + k))), 'i4')
    d = ((a[:, :, None, :] - KL) ** 2).sum(-1); kl = SOORT[d.argmin(-1)].copy(); weet = d.min(-1) < 90
    # weiland en akker zijn op deze kaart bijna wit (fefefe), de rijbaan is zuiver wit (ffffff): precies uit elkaar houden
    laag, hoog = a.min(-1), a.max(-1); kl[(laag == 254) & (hoog == 254)] = 2; weet &= ~((laag >= 250) & (hoog <= 253))
    # letters, lijnen en spoorblokjes weghalen: vul met de meest voorkomende bekende buur
    for r2 in (3, 6, 12, 24):
        if weet.all():
            break
        tel = []
        for s in range(5):
            m = np.pad(((kl == s) & weet).astype('i4'), r2 + 1).cumsum(0).cumsum(1); b = 2 * r2 + 1; n, q = kl.shape
            tel.append(m[b:b + n, b:b + q] - m[:n, b:b + q] - m[b:b + n, :q] + m[:n, :q])
        tel = np.array(tel); vul = ~weet & (tel.max(0) > 0); kl[vul] = tel.argmax(0)[vul]; weet |= vul
    g = Image.fromarray(kl).filter(ImageFilter.ModeFilter(5)).resize((PX, PX), Image.NEAREST)
    uit = np.array(RGB, 'u1')[np.asarray(g)]
    Image.fromarray(uit).save(os.path.join(UIT, code + '.tmp'), 'WEBP', lossless=True, quality=100, method=6); os.replace(os.path.join(UIT, code + '.tmp'), os.path.join(UIT, code + '.webp'))
    print(code, os.path.getsize(os.path.join(UIT, code + '.webp')) // 1024, 'kB', flush=True)


if __name__ == '__main__':
    codes = [c.upper() for c in sys.argv[1:] if not c.startswith('--')]
    if '--alle' in sys.argv:
        codes += [c for c in plek if c not in codes]
    codes = [c for c in codes if '--opnieuw' in sys.argv or not os.path.exists(os.path.join(UIT, c + '.webp'))]
    with ThreadPoolExecutor(6) as ex:
        for c in codes:
            maak(c, ex)
