# Bovenaanzicht van de zes boomsoorten van beeld_boom6.py, voor de camerastand Boven. Zelfde model, licht en kader als het zijaanzicht.
# blender -b --factory-startup -P tools/beeld_boven6.py -- eik|populier|wilg|berk|den <uitmap>
# daarna: python3 tools/beeld_boven6.py plak <uitmap>   (12 vakken: eik, populier, struik, wilg, berk, den, koe, koe, koe, schaap, leeg, leeg; struik en dieren komen uit beeld_boven.py)
import sys, os
HIER = os.path.dirname(os.path.abspath(__file__)); D = os.path.expanduser('~/lokaal/rekentrein-beeld')
if 'plak' in sys.argv:
    from PIL import Image, ImageFilter; import numpy as np
    M = sys.argv[2]; b = open(HIER + '/beeld_maak.py').read(); i = b.index('def smeer(im):'); exec(b[i:b.index('\nat=', i)])
    b = open(HIER + '/beeld_boom6_vel.py').read(); i = b.index('def dekking('); exec(b[i:b.index('\nat=', i)]); i = b.index('G=dict('); exec(b[i:b.index('\nfor j,p', i)])
    at = Image.new('RGBA', (3072, 256)); klein = lambda p: Image.open(p).convert('RGBA').resize((256, 256), Image.LANCZOS)
    for j, n in enumerate(['eik', 'populier', None, 'wilg', 'berk', 'den']):
        if n: at.paste(dekking(smeer(klein(f'{M}/boven6_{n}.png')), F[n], G[n]), (j*256, 0))
    for j, n in enumerate(['struik', 'dier0', 'dier1', 'dier2', 'dier3']): at.paste(smeer(klein(f'{D}/uit/boven_{n}.png')), ((2 if j == 0 else 5 + j)*256, 0))
    for p, w in ((HIER + '/../beeld/boven6.webp', 3072), (HIER + '/../beeld/klein/boven6.webp', 1536)): at.resize((w, w//12), Image.LANCZOS).save(p, quality=80, method=6); print(p, os.path.getsize(p))
    sys.exit()
a = sys.argv[sys.argv.index('--') + 1:]; b = open(HIER + '/beeld_boom6.py').read(); k = b.index('for k in range(n):')
b = b[:k] + f"c.location = (0, 0, 80); c.rotation_euler = (0, 0, 0); sc.render.filepath = f'{{UIT}}/boven6_{{soort}}.png'; bpy.ops.render.render(write_still=True)\n"
sys.argv = sys.argv[:sys.argv.index('--') + 1] + [a[0], '256', '48', '1', a[1]]
exec(compile(b, 'boven6', 'exec'))
