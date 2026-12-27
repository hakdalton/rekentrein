# Bomen, koeien en een schaap recht van boven, voor de camerastand Boven. Zelfde modellen, licht en kader als beeld_boom.py en beeld_figuren.py.
# blender -b --factory-startup -P tools/beeld_boven.py -- boom|populier|struik   (LOD0 = de boom met blad)   en   blender -b -P tools/beeld_boven.py -- dier
# daarna: python3 tools/beeld_boven.py plak   (zet beeld/boven.webp en beeld/klein/boven.webp klaar; 8 vakken: boom, populier, struik, koe, koe, koe, schaap, leeg)
import sys, os
D = os.path.expanduser('~/lokaal/rekentrein-beeld'); HIER = os.path.dirname(os.path.abspath(__file__))
if 'plak' in sys.argv:
    from PIL import Image; import re, numpy as np
    from PIL import ImageFilter
    bron = open(HIER + '/beeld_maak.py').read(); i = bron.index('def smeer(im):'); exec(bron[i:bron.index('\nat=', i)])
    at = Image.new('RGBA', (2048, 256))
    for j, n in enumerate(['boom', 'populier', 'struik', 'dier0', 'dier1', 'dier2', 'dier3']): at.paste(smeer(Image.open(f'{D}/uit/boven_{n}.png').convert('RGBA').resize((256, 256), Image.LANCZOS)), (j*256, 0))
    for p, w in ((HIER + '/../beeld/boven.webp', 2048), (HIER + '/../beeld/klein/boven.webp', 1024)): at.resize((w, w//8), Image.LANCZOS).save(p, quality=80, method=6); print(p, os.path.getsize(p))
    sys.exit()
wat = sys.argv[sys.argv.index('--') + 1]
if wat == 'dier':
    b = open(HIER + '/beeld_figuren.py').read(); k = b.index('    for k in range(8):')
    b = b[:k] + "    c.location = (0, 0, 50); c.rotation_euler = (0, 0, 0); sc.render.filepath = f'{D}/uit/boven_{WAT}{i}.png'; bpy.ops.render.render(write_still=True)\n"
    sys.argv = sys.argv[:sys.argv.index('--') + 1] + ['dier', '256']
else:
    b = open(HIER + '/beeld_boom.py').read(); k = b.index('for k in range(n):')
    b = b[:k] + f"c.location = (mid.x, mid.y, 60); c.rotation_euler = (0, 0, 0); sc.render.filepath = f'{{D}}/uit/boven_{wat}.png'; bpy.ops.render.render(write_still=True)\n"
    sys.argv = sys.argv[:sys.argv.index('--') + 1] + ['tree_small_02', '256', '1', 'obj=tree_small_02_LOD0', 'vorm=' + wat]
exec(compile(b, 'boven', 'exec'))
