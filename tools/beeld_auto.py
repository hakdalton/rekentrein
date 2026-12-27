# Vijf gewone auto's (hatchback, hoge gezinsauto, stationwagen, stadsauto, bestelbus) voor langs het spoor. Zelf gevormd uit doorsneden, geen bestaand merk.
# blender -b --factory-startup -P tools/beeld_auto.py -- <uitmap> [soort]      maakt per soort vier aanzichten (zij, voor, achter, boven) in kleur en als lakmasker, plus een grove huid
# python3 tools/beeld_auto.py plak <uitmap> <map met beeld/>                   plakt ze tot beeld/auto.webp (lakmasker in alfa) en beeld/klein/auto.webp en maakt auto.json
import sys, os, json, math
import numpy as np
S = 112                      # beeldpunten per meter in de plaat
RAND = 6                     # beeldpunten rand om elk aanzicht
# maten in meter, voor = +y. boven: bovenlijn van de zijkant, riem: onderkant van de zijruiten
T = {
 'hatch': dict(L=4.2, w=.895, r=.60, drempel=.2, wiel=.315, as_=(1.32,-1.28), riem=[(1.2,.93),(-2.1,1.04)],
   boven=[(2.10,.50),(2.07,.68),(1.9,.79),(1.05,.965),(.98,.985),(.2,1.40),(-.3,1.475),(-1.2,1.44),(-1.68,1.37),(-1.98,.98),(-2.07,.86),(-2.1,.5)], voorruit=(1.0,.2), achter=(-1.68,-1.97),
   ruiten=[[(.78,.985),(.02,1.335),(-.36,1.365),(-.33,.985)],[(-.42,.985),(-.45,1.365),(-1.12,1.345),(-1.36,1.05),(-1.3,1.0)]], deur=[.86,-.38,-1.22]),
 'hoog': dict(L=4.45, w=.925, r=.64, drempel=.27, wiel=.35, as_=(1.38,-1.32), riem=[(1.2,1.06),(-2.2,1.15)],
   boven=[(2.22,.62),(2.2,.82),(2.0,.95),(1.12,1.09),(1.05,1.11),(.32,1.545),(-.2,1.635),(-1.3,1.61),(-1.85,1.53),(-2.12,1.1),(-2.2,.95),(-2.22,.6)], voorruit=(1.07,.32), achter=(-1.85,-2.11),
   ruiten=[[(.84,1.11),(.13,1.48),(-.33,1.515),(-.3,1.11)],[(-.39,1.11),(-.42,1.515),(-1.24,1.495),(-1.62,1.23),(-1.55,1.15)]], deur=[.92,-.35,-1.3]),
 'station': dict(L=4.66, w=.91, r=.61, drempel=.2, wiel=.325, as_=(1.46,-1.36), riem=[(1.3,.93),(-2.3,1.02)],
   boven=[(2.33,.48),(2.3,.66),(2.12,.77),(1.2,.955),(1.13,.975),(.32,1.40),(-.2,1.475),(-1.5,1.44),(-2.02,1.37),(-2.24,.98),(-2.31,.85),(-2.33,.5)], voorruit=(1.15,.32), achter=(-2.02,-2.23),
   ruiten=[[(.92,.98),(.14,1.335),(-.3,1.365),(-.27,.98)],[(-.36,.98),(-.39,1.365),(-1.18,1.35),(-1.2,.995)],[(-1.29,1.0),(-1.27,1.345),(-1.8,1.315),(-1.95,1.07),(-1.88,1.02)]], deur=[1.0,-.32,-1.24]),
 'stad': dict(L=3.6, w=.825, r=.575, drempel=.2, wiel=.29, as_=(1.18,-1.16), riem=[(1.0,.95),(-1.8,1.05)],
   boven=[(1.80,.55),(1.77,.74),(1.6,.84),(1.0,.99),(.94,1.01),(.3,1.42),(-.2,1.5),(-1.05,1.46),(-1.45,1.39),(-1.68,1.0),(-1.77,.86),(-1.8,.5)], voorruit=(.96,.3), achter=(-1.45,-1.67),
   ruiten=[[(.75,1.01),(.12,1.355),(-.3,1.385),(-.27,1.01)],[(-.36,1.01),(-.39,1.385),(-1.0,1.36),(-1.18,1.07),(-1.1,1.03)]], deur=[.8,-.32,-1.0]),
 'bus': dict(L=5.3, w=.985, r=.82, drempel=.28, wiel=.345, as_=(1.72,-1.55), riem=[(1.6,1.12),(-2.6,1.2)],
   boven=[(2.65,.6),(2.62,.86),(2.45,.99),(1.95,1.16),(1.88,1.19),(1.12,1.93),(.7,2.08),(-.6,2.12),(-2.5,2.1),(-2.62,2.02),(-2.645,1.2),(-2.65,.5)], voorruit=(1.9,1.12), achter=(-2.6,-2.64),
   ruiten=[[(1.7,1.24),(1.08,1.79),(.62,1.83),(.6,1.2),(1.55,1.2)]], deur=[1.75,.5,-.75]),
}
VOLG = ['hatch', 'hoog', 'station', 'stad', 'bus']
def maat(n):
    t = T[n]; h = max(z for _, z in t['boven']); return t['L'], 2*t['w'], h
def vakken():   # plek van elk aanzicht in de plaat: x, y, breed, hoog in beeldpunten
    P = {}; y0 = 0
    for rij in (['hatch', 'hoog'], ['station', 'stad'], ['bus']):
        x = 0; hm = 0
        for n in rij:
            L, W, H = maat(n); b, h, w = [round(q*S) + 2*RAND for q in (L + .1, H + .06, W + .1)]; hb = round((W/2 + .05)*S) + 2*RAND
            P[n] = dict(zij=(x, y0, b, h), voor=(x + b, y0, w, h), achter=(x + b + w, y0, w, h), boven=(x, y0 + h, b, hb)); x += b + 2*w; hm = max(hm, h + hb)
        y0 += hm
    return P, y0

if 'plak' in sys.argv:
    from PIL import Image, ImageFilter
    D, B = sys.argv[sys.argv.index('plak') + 1:][:2]; P, hoog = vakken(); W9 = 2048; H9 = 1024; assert hoog <= H9, hoog
    at = np.zeros((H9, W9, 4), np.float32); uit = {}
    for n in VOLG:
        for k, (x, y, b, h) in P[n].items():
            a = np.asarray(Image.open(f'{D}/{n}_{k}.png').convert('RGBA')).astype(np.float32)/255; m = np.asarray(Image.open(f'{D}/{n}_{k}_m.png').convert('RGBA')).astype(np.float32)/255
            if k == 'boven': a = a[:h]; m = m[:h]      # helft: van de zijkant (boven in beeld) tot het midden
            assert a.shape[:2] == (h, b), (n, k, a.shape, h, b)
            al = a[..., 3:4]; kl = a[..., :3]; mk = m[..., 0]*m[..., 3]
            # lege punten vullen met de dichtstbijzijnde kleur; onder de auto donker
            vol = al[..., 0] > .97; c = kl*vol[..., None]; w = vol.astype(np.float32); mm = mk*w
            for _ in range(60):
                if (w > 0).all(): break
                c2 = sum(np.roll(c, s, ax) for ax in (0, 1) for s in (1, -1)); w2 = sum(np.roll(w, s, ax) for ax in (0, 1) for s in (1, -1)); m2 = sum(np.roll(mm, s, ax) for ax in (0, 1) for s in (1, -1)); q = (w == 0) & (w2 > 0); c[q] = c2[q]/w2[q][:, None]; mm[q] = m2[q]/w2[q]; w[q] = 1
            if k != 'boven':
                L, W, H = maat(n); onder = h - RAND - round((T[n]['drempel'] + .02)*S); g = ~vol; g[:onder] = False; c[g] = (.012, .013, .015); mm[g] = 0
            at[y:y + h, x:x + b, :3] = c; at[y:y + h, x:x + b, 3] = mm
        L, W, H = maat(n); uit[n] = dict(huid=json.load(open(f'{D}/{n}.json')), vak={k: [round(v, 5) for v in ((q[0] + RAND)/W9, 1 - (q[1] + q[3] - RAND)/H9, S/W9, S/H9)] for k, q in P[n].items()}, L=L, W=W, H=H)
    at = np.clip(at, 0, 1); im = Image.fromarray((at*255 + .5).astype(np.uint8), 'RGBA')
    for p, w in ((B + '/auto.webp', W9), (B + '/klein/auto.webp', W9//2)): im.resize((w, w//2), Image.LANCZOS).save(p, quality=84, method=6, exact=True); print(p, os.path.getsize(p))
    im.save(D + '/auto.png'); json.dump(uit, open(D + '/auto.json', 'w'), separators=(',', ':')); print(os.path.getsize(D + '/auto.json')); sys.exit()

import bpy, bmesh
arg = sys.argv[sys.argv.index('--') + 1:]; UIT = arg[0]; SOORT = arg[1:] or VOLG; os.makedirs(UIT, exist_ok=True)
def glad(P, x):   # vloeiende lijn door punten (monotoon, zonder uitschieters)
    P = sorted(P); X = np.array([p[0] for p in P], float); Y = np.array([p[1] for p in P], float); h = np.diff(X); d = np.diff(Y)/h; m = np.zeros(len(X)); m[0] = d[0]; m[-1] = d[-1]
    for i in range(1, len(X) - 1): m[i] = 0 if d[i-1]*d[i] <= 0 else (h[i-1] + h[i])*3/((2*h[i] + h[i-1])/d[i-1] + (h[i] + 2*h[i-1])/d[i])
    x = np.clip(x, X[0], X[-1]); i = np.clip(np.searchsorted(X, x) - 1, 0, len(X) - 2); t = (x - X[i])/h[i]
    return (2*t**3 - 3*t**2 + 1)*Y[i] + (t**3 - 2*t**2 + t)*h[i]*m[i] + (-2*t**3 + 3*t**2)*Y[i+1] + (t**3 - t**2)*h[i]*m[i+1]
def snede(t, y):   # halve doorsnede op lengte y: van onderaan het midden, via de flank, naar het midden van het dak
    L = t['L']/2; b = float(glad(t['boven'], y)); rm = float(np.interp(y, [t['riem'][1][0], t['riem'][0][0]], [t['riem'][1][1], t['riem'][0][1]])); e = 1 - abs(y)/L; bus = t is T['bus']
    voor = min(1, max(0, (L - y)/.62)); ach = min(1, max(0, (y + L)/(.16 if bus else .5))); w = t['w']*(.66 + .34*(1 - (1 - voor)**2.4))*((.93 if bus else .84) + (.07 if bus else .16)*(1 - (1 - ach)**2.2))
    g = min(1, max(0, (b - rm + .02)/.34)); g = g*g*(3 - 2*g); r = min(w*.9, t['r'] + (0 if bus else .02)); s = t['drempel'] + .1*max(0, 1 - e/.12)**2
    scho = min(rm, b - .07); C = (w*.84*(1 - g) + r*g, b - (.03*(1 - g) + (.12 if bus else .085)*g)); kn = .4
    return [(0, s), (w*.9, s), (w*.975, s + .05), (w*.996, s + .2), (w*.976, (s + scho)/2 + .01), (w, scho - .13), (w*.985, scho - .04), (w*.955, scho), C, (C[0]*.86, b - .012), (C[0]*.45, b + .008), (0, b + .012)]
def rond(P, n=2):
    for _ in range(n):
        Q = [P[0]]
        for a, b in zip(P, P[1:]): Q += [(a[0]*.75 + b[0]*.25, a[1]*.75 + b[1]*.25), (a[0]*.25 + b[0]*.75, a[1]*.25 + b[1]*.75)]
        P = Q + [P[-1]]
    return P
def verdeel(P, n):
    P = np.array(P); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; u = np.linspace(0, d[-1], n); return np.c_[np.interp(u, d, P[:, 0]), np.interp(u, d, P[:, 1])]
def in_(V, y, z):
    ok = False; j = len(V) - 1
    for i in range(len(V)):
        (a, b), (c, d) = V[i], V[j]
        if (b > z) != (d > z) and y < (c - a)*(z - b)/(d - b) + a: ok = not ok
        j = i
    return ok
def afst(V, y, z):
    m = 9
    for i in range(len(V)):
        (a, b), (c, d) = V[i], V[(i + 1) % len(V)]; l = (c - a)**2 + (d - b)**2; u = max(0, min(1, ((y - a)*(c - a) + (z - b)*(d - b))/l)); m = min(m, math.hypot(a + (c - a)*u - y, b + (d - b)*u - z))
    return m
def mat(n, kl, ruw=.5, met=0, glans=0, gloei=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (*kl, 1); p.inputs['Roughness'].default_value = ruw; p.inputs['Metallic'].default_value = met; p.inputs['Coat Weight'].default_value = glans; p.inputs['Coat Roughness'].default_value = .05
    if gloei: p.inputs['Emission Color'].default_value = (*kl, 1); p.inputs['Emission Strength'].default_value = gloei
    return m
MAT = ['lak', 'ruit', 'zwart', 'naad', 'koplamp', 'achterlicht', 'plaat', 'band', 'velg', 'chroom', 'wit']
def maak(n):
    bpy.ops.wm.read_factory_settings(use_empty=True); t = T[n]; L = t['L']/2; bus = n == 'bus'; sc = bpy.context.scene
    M = dict(lak=mat('lak', (.8, .8, .8), .32, 0, .6), ruit=mat('ruit', (.010, .014, .017), .04), zwart=mat('zwart', (.018, .019, .02), .55), naad=mat('naad', (.10, .10, .10), .8), koplamp=mat('koplamp', (.16, .18, .20), .12, .3, 1), achterlicht=mat('achterlicht', (.36, .008, .01), .18, 0, 1),
             plaat=mat('plaat', (.86, .55, .02), .5), band=mat('band', (.022, .022, .024), .85), velg=mat('velg', (.52, .54, .56), .3, .7), chroom=mat('chroom', (.6, .62, .64), .2, .9), wit=mat('wit', (.75, .75, .72), .4))
    M['ruit'].node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value = 2.3
    ny = int(t['L']/.0072) + 1; Y = L*np.sin(np.linspace(-1, 1, ny)*math.pi/2*.999)*.35 + np.linspace(-L, L, ny)*.65; nx = 250; V = []; F = []; mi = []; dek = 26
    Y = np.r_[[Y[0]]*dek, Y, [Y[-1]]*dek]; ny = len(Y)      # de eerste en laatste rijen maken neus en kont dicht
    for i, y in enumerate(Y):
        K = verdeel(rond(snede(t, y)), nx); f = min(1, i/dek, (ny - 1 - i)/dek); zm = (K[0][1] + K[-1][1])/2; f = f**.8; V += [(x*f, y, z) for x, z in K]
    V = np.array(V); RIJ = [dict(b=float(glad(t['boven'], y)), zt=float(np.interp(y, [t['riem'][1][0], t['riem'][0][0]], [t['riem'][1][1], t['riem'][0][1]])), c=float(snede(t, y)[8][0])) for y in Y]; G = lambda i, j: i*nx + j; zb = glad(t['boven'], Y); (v0, v1), (a0, a1) = t['voorruit'], t['achter']; h0 = float(glad(t['boven'], np.array([v0]))[0]); h1 = float(glad(t['boven'], np.array([v1]))[0]); k0 = float(glad(t['boven'], np.array([a0]))[0]); k1 = float(glad(t['boven'], np.array([a1]))[0]); rand = t['drempel']
    for i in range(ny - 1):
        for j in range(nx - 1):
            q = [G(i, j), G(i, j+1), G(i+1, j+1), G(i+1, j)]; p = V[q]; c = p.mean(0); nn = np.cross(p[1] - p[0], p[3] - p[0]); l = math.sqrt(nn@nn); nn = -nn/l if l > 1e-12 else np.array([0, 0, 1.]); x, y, z = c; RJ = RIJ[i]; vlak9 = i < dek or i >= ny - 1 - dek
            if vlak9: nn = np.array([0, 1. if y > 0 else -1., 0])
            if any((y - q9)**2 + (z - t['wiel'])**2 < (t['wiel'] + .055)**2 for q9 in t['as_']) and x > t['w']*.62: continue
            m = 'lak'; b = RJ['b']; boogd = min(math.hypot(y - q9, z - t['wiel']) - t['wiel'] - .055 for q9 in t['as_'])
            zijkant = nn[0] > .45
            if z < rand + .045 or (n == 'hoog' and (boogd < .05 or z < rand + .12) and x > t['w']*.6): m = 'zwart'
            if zijkant and x > .3:
                for R9 in t['ruiten']:
                    if in_(R9, y, z): m = 'ruit' if afst(R9, y, z) > .022 else 'zwart'
                if m == 'lak':
                    d = t['deur']; zt = RJ['zt']
                    for k9, yd in enumerate(d):
                        yy = yd + (.10*max(0, .55 - z) if k9 == 0 else 0) + (.32*max(0, .72 - z) if k9 == len(d) - 1 and not bus else 0)
                        if abs(y - yy) < .0085 and rand + .1 < z < (zt if not (bus and k9 == 2) else 1.95): m = 'naad'
                    if abs(z - (rand + .1)) < .0125 and d[-1] < y < d[0]: m = 'naad'
                    for yd in d[1:(3 if not bus else 2)]:   # deurgreep
                        if yd + .07 < y < yd + .22 and abs(z - (zt - .13)) < .016: m = 'naad'
                    if len(t['ruiten']) > 1 and abs(y - (t['ruiten'][1][0][0] + t['ruiten'][0][-1][0])/2) < .06 and zt + .02 < z < b - .13: m = 'zwart'   # middenstijl
            top = nn[2] > .12 or bus; cx = RJ['c']
            if top and v1 < y < v0 and h0 + .012 < z < h1 - .02 and x < cx - .035 and nn[1] > .2: m = 'ruit' if x < cx - .06 and h0 + .03 < z else 'zwart'
            if not bus and a1 < y < a0 and k1 + .03 < z < k0 - .03 and x < cx - .05 and nn[1] < -.2: m = 'ruit' if x < cx - .075 else 'zwart'
            if y > L - .62 and nn[1] > .12:   # neus: koplampen, rooster, luchthapper, kentekenplaat
                zk = (.71 if n in ('hatch', 'station') else .85 if n == 'hoog' else .77 if n == 'stad' else .9)
                zo = zk - .08 + .06*(x - .46); zu = zk + .045 + .05*(x - .46)
                if x > .44 + (z - zk)*.35 and zo < z < zu and x < t['w']*.985: m = 'zwart' if z < zo + .011 or z > zu - .011 or x < .458 + (z - zk)*.35 else 'wit' if z < zo + .03 else 'velg' if (x - .56)**2 + (z - zk + .012)**2 < .0011 or (x - .66)**2 + (z - zk + .008)**2 < .0009 else 'koplamp'
                if x < .43 and zk - .16 < z < zk - .035: m = 'zwart' if int((z - zk)/.016) % 2 else 'naad'
                if x < .60 and rand + .08 < z < rand + .19 and vlak9 + (nn[1] > .4): m = 'zwart'
                if x < .26 and rand + .2 < z < rand + .31: m = 'plaat'
            if bus and nn[1] < -.5:   # laadruimte: twee deuren met ruit
                if .07 < x < .68 and 1.3 < z < 1.85: m = 'ruit'
                if x < .008 and .5 < z < 2.0: m = 'naad'
                if x > .78 and .85 < z < 1.45: m = 'achterlicht'
                if .1 < x < .36 and .62 < z < .73: m = 'plaat'
            elif nn[1] < -.12 and y < -L + .6 and not bus:
                za = k1 - .1
                if x > .5 - (z - za)*.4 and za - .1 < z < za + .055: m = 'achterlicht' if abs(z - za + .02) > .008 else 'zwart'
                if x < .26 and za - .19 < z < za - .08: m = 'plaat'
                if x < .6 and z < rand + .17 and z > rand + .05: m = 'zwart'
                if abs(z - (za - .24)) < .007 and x < .72: m = 'naad'
            F.append(q); mi.append(MAT.index(m))
    alle = []; SP = []
    def mesh(naam, V9, F9, mi9):
        me = bpy.data.meshes.new(naam); me.from_pydata([tuple(map(float, v)) for v in V9], [], F9)
        for q9 in MAT: me.materials.append(M[q9])
        me.polygons.foreach_set('material_index', mi9); me.polygons.foreach_set('use_smooth', [True]*len(F9)); me.update(); o = bpy.data.objects.new(naam, me); sc.collection.objects.link(o); alle.append(o); return o
    mesh('rechts', V, F, mi); mesh('links', V*[-1, 1, 1], [f[::-1] for f in F], mi)
    def doos(x0, x1, y0, y1, z0, z1, m):
        W9 = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]; mesh('doos', W9, [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)], [MAT.index(m)]*6)
    doos(-t['w']*.66, t['w']*.66, -L*.9, L*.86, t['drempel'] + .02, t['drempel'] + .53, 'zwart')
    for z9 in (1, -1):   # wielen met vijf dubbele spaken, spiegels
        for ya in t['as_']:
            R9 = t['wiel']; V9 = []; F9 = []; m9 = []; nr, na = 26, 120; xb = t['w']*.985
            for i in range(nr + 1):
                u = i/nr; rr = R9*u; dx = 0 if u < .66 else 0; diep = (.045 if u < .63 else 0) + (.05*max(0, (u - .9)/.1)**2)
                for j in range(na): a = j/na*2*math.pi; V9.append((z9*(xb - diep), ya + rr*math.cos(a), R9 + rr*math.sin(a)))
            for i in range(nr):
                for j in range(na):
                    u = (i + .5)/nr; a = (j + .5)/na*5; f = abs((a % 1) - .5); sp = u < .2 or (.09 + .05*u < f < .22 + .04*u) or .57 < u < .645
                    F9.append((i*na + j, i*na + (j + 1) % na, (i + 1)*na + (j + 1) % na, (i + 1)*na + j)); m9.append(MAT.index('band' if u > .655 else 'velg' if sp and u > .05 else 'zwart'))
            n0 = len(V9)
            for j in range(na): a = j/na*2*math.pi; V9.append((z9*(xb - .22), ya + R9*math.cos(a), R9 + R9*math.sin(a)))
            for j in range(na): F9.append((nr*na + j, nr*na + (j + 1) % na, n0 + (j + 1) % na, n0 + j)); m9.append(MAT.index('band'))
            o = mesh('wiel', V9, F9, m9)
        ys = t['voorruit'][0] - .24; zs = float(np.interp(ys, [t['riem'][1][0], t['riem'][0][0]], [t['riem'][1][1], t['riem'][0][1]])) + .09; bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1, location=(z9*(t['w'] + .06), ys, zs)); o = bpy.context.object; o.scale = (.1, .07, .075 if not bus else .13); o.data.materials.append(M['lak']); bpy.ops.object.shade_smooth(); SP.append(o)
    # lucht: helder boven, iets donkerder naar de horizon met een rand huizen en bomen, donkere grond
    wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; nt = wd.node_tree; bg = nt.nodes['Background']; tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); cr = nt.nodes.new('ShaderNodeValToRGB'); mr = nt.nodes.new('ShaderNodeMapRange'); no = nt.nodes.new('ShaderNodeTexNoise'); ad = nt.nodes.new('ShaderNodeMath')
    nt.links.new(tc.outputs['Generated'], sx.inputs[0]); nt.links.new(tc.outputs['Generated'], no.inputs['Vector']); no.inputs['Scale'].default_value = 7; ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = .16; nt.links.new(no.outputs['Fac'], ad.inputs[0]); nt.links.new(sx.outputs['Z'], ad.inputs[2]); mr.inputs['From Min'].default_value = -1; mr.inputs['From Max'].default_value = 1; nt.links.new(ad.outputs[0], mr.inputs['Value']); nt.links.new(mr.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], bg.inputs[0])
    e = cr.color_ramp.elements; e[0].position = 0; e[0].color = (.30, .30, .29, 1); e[1].position = 1; e[1].color = (.98, 1.0, 1.04, 1)
    for p, k in ((.54, (.36, .37, .35, 1)), (.57, (.16, .18, .15, 1)), (.79, (.22, .25, .22, 1)), (.83, (.80, .85, .92, 1)), (.93, (.92, .97, 1.05, 1))): q = e.new(p); q.color = k
    bg.inputs[1].default_value = 1.0
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 96; sc.cycles.use_denoising = True; sc.render.film_transparent = True; sc.view_settings.view_transform = 'Standard'; sc.render.image_settings.color_mode = 'RGBA'
    H = max(z for _, z in t['boven']); W = 2*t['w']; cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; co = bpy.data.objects.new('c', cd); sc.collection.objects.link(co); sc.camera = co
    P, _ = vakken(); mg = RAND/S
    def neem(k, pos, rot, b, h):
        sc.render.resolution_x = b; sc.render.resolution_y = h; cd.ortho_scale = max(b, h)/S; co.location = pos; co.rotation_euler = rot
        sc.render.filepath = f'{UIT}/{n}_{k}.png'; bpy.ops.render.render(write_still=True)
    def alles(z9):
        x, y, b, h = P[n]['zij']; neem('zij' + z9, (-9, (b/S)/2 - mg - L, (h/S)/2 - mg), (math.pi/2, 0, -math.pi/2), b, h)
        x, y, b, h = P[n]['voor']; hz = (h/S)/2 - mg; [setattr(q9, 'hide_render', True) for q9 in SP]; neem('voor' + z9, ((b/S)/2 - mg - W/2, 9, hz), (math.pi/2, 0, math.pi), b, h); neem('achter' + z9, ((b/S)/2 - mg - W/2, -9, hz), (math.pi/2, 0, 0), b, h)
        x, y, b, h = P[n]['boven']; neem('boven' + z9, (-(W/2 + mg) + h/S/2, (b/S)/2 - mg - L, 9), (0, 0, -math.pi/2), b, h); [setattr(q9, 'hide_render', False) for q9 in SP]
    alles('')
    for q9, m in M.items():
        nt = m.node_tree; em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (1, 1, 1, 1) if q9 == 'lak' else (0, 0, 0, 1); nt.links.new(em.outputs[0], nt.nodes['Material Output'].inputs[0])
    sc.cycles.samples = 16; sc.cycles.use_denoising = False; sc.view_settings.view_transform = 'Raw'; alles('_m')
    # grove huid voor het spel: doorsneden op gekozen lengtes met zes punten per kant
    bo = t['boven']; Yk = [L*.999, L - .06, L - .36, v0 + .02, v1 - .02, (v1 + a0)/2, a0, a1 - .01, -L + .04, -L*.999]
    if bus: Yk = [L*.999, L - .06, L - .36, v0 + .02, v1 - .02, .3, -1.2, -2.5, -2.62, -L*.999]
    hd = []
    for y in Yk:
        K = snede(t, y); zs = K[1][1]; hd.append([[round(q9[0]*100), round(q9[1]*100)] for q9 in (K[1], K[3], K[7], K[8], K[9], (0, K[11][1]))])
    json.dump(dict(y=[round(float(y)*100) for y in Yk], p=hd, wiel=[round(t['wiel']*100), [round(q9*100) for q9 in t['as_']]]), open(f'{UIT}/{n}.json', 'w'))
for n in SOORT: maak(n)
