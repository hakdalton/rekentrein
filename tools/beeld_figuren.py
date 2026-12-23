# Reizigers, koeien en schapen als plaatjes van acht kanten (zelfde licht en kijkrichtingen als beeld_boom.py).
# Mensen: MPFB-basismodel (MakeHuman, CC0), verzonnen lichamen, kleding als verdikte huid. Dieren: zelf gevormd.
# blender -b -P tools/beeld_figuren.py -- mens|dier [px] [alleen=<nr>]
import bpy, sys, os, math, random, bmesh
from mathutils import Vector, Matrix
import numpy as np
A = sys.argv[sys.argv.index('--')+1:]; WAT = A[0]; PX = int(A[1]) if len(A) > 1 else 320
ALLEEN = [int(a.split('=')[1]) for a in A if a.startswith('alleen=')]
D = os.path.expanduser('~/lokaal/rekentrein-beeld')
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene

def mat(naam, kleur, ruw=.8, ruis=0, schaal=60, bomp=0, kleur2=None, drempel=None):
    m = bpy.data.materials.new(naam); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = ruw; k = (*[c**2.2 for c in kleur], 1); b.inputs['Base Color'].default_value = k
    co = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = schaal; n.inputs['Detail'].default_value = 3
    nt.links.new(co.outputs['Object'], n.inputs['Vector'])
    if ruis or drempel is not None:
        r = nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(n.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs['Base Color'])
        if drempel is not None:
            r.color_ramp.elements[0].position = drempel; r.color_ramp.elements[1].position = drempel+.015
            r.color_ramp.elements[0].color = k; r.color_ramp.elements[1].color = (*[c**2.2 for c in kleur2], 1)
        else:
            r.color_ramp.elements[0].position = .3; r.color_ramp.elements[1].position = .7
            r.color_ramp.elements[0].color = (*[max(0, c-ruis)**2.2 for c in kleur], 1); r.color_ramp.elements[1].color = (*[min(1, c+ruis)**2.2 for c in kleur], 1)
    if bomp:
        n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = schaal if drempel is None else 40; nt.links.new(co.outputs['Object'], n2.inputs['Vector'])
        bu = nt.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = bomp; bu.inputs['Distance'].default_value = .02; nt.links.new(n2.outputs[0], bu.inputs['Height']); nt.links.new(bu.outputs[0], b.inputs['Normal'])
    return m

def maak(naam, vs, fs, m, dik=0, glad=0, sub=1):
    """Los onderdeel; dik = naar buiten schuiven, glad = plooien weghalen."""
    me = bpy.data.meshes.new(naam); me.from_pydata([tuple(v) for v in vs], [], fs); me.update(); o = bpy.data.objects.new(naam, me); sc.collection.objects.link(o); me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    if dik: d = o.modifiers.new('d', 'DISPLACE'); d.strength = dik; d.mid_level = 0
    if glad: s = o.modifiers.new('s', 'SMOOTH'); s.factor = .5; s.iterations = glad
    if sub: s = o.modifiers.new('u', 'SUBSURF'); s.levels = s.render_levels = sub
    return o

def blok(w, d, h, loc, m, rond=.05):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.scale = (w, d, h); bpy.ops.object.transform_apply(location=False)
    b = o.modifiers.new('b', 'BEVEL'); b.width = rond; b.segments = 5; o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    return o

def richt(rig, naam, d):
    pb = rig.pose.bones[naam]; M = rig.matrix_world @ pb.matrix; R3 = M.to_3x3().normalized(); cur = (R3 @ Vector((0,1,0))).normalized()
    q = cur.rotation_difference(Vector(d).normalized()); N = Matrix.Translation(M.translation) @ (q.to_matrix() @ R3).to_4x4() @ Matrix.Diagonal((*rig.scale, 1))
    pb.matrix = rig.matrix_world.inverted() @ N; bpy.context.view_layer.update()

HUID = [(.86,.68,.57),(.80,.60,.48),(.62,.43,.31),(.42,.28,.20),(.90,.73,.63)]
HAAR = [(.12,.08,.05),(.33,.21,.12),(.62,.47,.28),(.05,.04,.04),(.55,.53,.50),(.45,.22,.10)]
#        man   leeftijd gewicht jas              broek            haar(kort/lang) extra     houding
WIE = [(1,.50,.50,(.12,.17,.28),(.13,.14,.17),'kort','rug','sta'),   (0,.45,.45,(.62,.16,.15),(.16,.22,.34),'lang','tas','sta'),
       (1,.72,.62,(.35,.34,.30),(.27,.25,.22),'kort','','tel'),      (0,.42,.42,(.80,.76,.68),(.10,.11,.13),'lang','','tel'),
       (1,.38,.40,(.16,.30,.24),(.20,.26,.38),'kort','rug','loop'),  (0,.60,.55,(.18,.20,.33),(.13,.13,.15),'kort','koffer','loop'),
       (1,.55,.70,(.10,.10,.11),(.22,.24,.27),'kort','koffer','sta'),(0,.35,.45,(.85,.62,.16),(.17,.22,.33),'lang','rug','loop'),
       (1,.19,.45,(.16,.38,.62),(.19,.23,.33),'kort','','sta'),      (0,.17,.45,(.70,.25,.42),(.20,.22,.30),'lang','rug','sta'),
       (1,.45,.45,(.44,.45,.47),(.14,.16,.21),'kort','tas','loop'),  (0,.78,.60,(.36,.18,.30),(.24,.22,.22),'kort','tas','sta')]

def mens(i):
    from bl_ext.blender_org.mpfb.services.humanservice import HumanService
    from bl_ext.blender_org.mpfb.services.targetservice import TargetService
    man, lft, gew, jas, broek, haar, extra, houding = WIE[i]; r = random.Random(i*31+5); kind = lft < .25
    d = TargetService.get_default_macro_info_dict(); d['gender'] = float(man); d['age'] = lft; d['weight'] = gew; d['muscle'] = .5; d['height'] = .5 + r.uniform(-.12,.12)
    hu = HUID[[0,4,1,3,0,2,1,0,4,2,3,0][i]]; ha = HAAR[4] if lft > .7 else HAAR[[0,1,4,3,2,3,1,2,2,0,3,4][i]]
    me = HumanService.create_human(macro_detail_dict=d); rig = HumanService.add_builtin_rig(me, 'default'); bpy.context.view_layer.update()
    for pb in rig.pose.bones: pb.rotation_mode = 'QUATERNION'
    stap = .30 if houding == 'loop' else .05
    for k, z in (('L',1),('R',-1)):
        for b in ('upperarm01','upperarm02'): richt(rig, f'{b}.{k}', (z*.20, -(-stap*.8*z) , -1))
        on = (z*-.15, -.95, .30) if houding == 'tel' and k == 'R' else (z*.10, -.28 + stap*.6*z, -1)
        for b in ('lowerarm01','lowerarm02'): richt(rig, f'{b}.{k}', on)
        for b in ('upperleg01','upperleg02'): richt(rig, f'{b}.{k}', (z*.05, -stap*z, -1))
        for b in ('lowerleg01','lowerleg02'): richt(rig, f'{b}.{k}', (z*.02, (-stap*.75 if z > 0 else stap*1.5) if houding == 'loop' else .03, -1))
        richt(rig, f'foot.{k}', (z*.15, -1, -.45 if houding != 'loop' or z > 0 else -.95))
    for pb in rig.pose.bones:   # losse, licht gekromde hand
        if pb.name.startswith('finger') and not pb.name.startswith('finger1'): pb.rotation_quaternion = Matrix.Rotation(.42,3,'X').to_quaternion()
    if houding == 'tel': richt(rig, 'head', (0,-.25,1))
    for m in me.modifiers:
        if m.type == 'MASK': m.show_viewport = False
        if m.type == 'SUBSURF': m.show_viewport = False
    bpy.context.view_layer.update(); ev = me.evaluated_get(bpy.context.evaluated_depsgraph_get()); em = ev.to_mesh(); W = me.matrix_world
    vs = [W @ v.co for v in em.vertices]; rust = [v.co.copy() for v in (me.data.shape_keys.key_blocks[0].data if me.data.shape_keys else me.data.vertices)]
    namen = {g.index: g.name for g in me.vertex_groups}; bot = set(b.name for b in rig.data.bones)
    G = [{namen[g.group]: g.weight for g in v.groups} for v in me.data.vertices]
    fs = [tuple(p.vertices) for p in em.polygons]
    print('GROEPEN', sorted(n for n in set(namen.values()) if n not in bot and not n.startswith('joint'))[:40]) if i == 0 else None
    zwaar = [max(((w,n) for n,w in g.items() if n in bot), default=(0,''))[1] for g in G]
    def groep(n): return [n in g for g in G]
    def deel(naam, test, m, **k):
        ff = [f for f in fs if all(test(v) for v in f)]; idx = sorted({v for f in ff for v in f}); h = {v:j for j,v in enumerate(idx)}
        if not ff: print('LEEG', naam); return None
        return maak(naam, [vs[v] for v in idx], [tuple(h[v] for v in f) for f in ff], m, **k)
    lijf = groep('body'); lx = [v for v in range(len(vs)) if lijf[v]]; bodem = min(vs[v].z for v in lx); top = max(vs[v].z for v in lx); H = top - bodem
    mh, mj, mb, mhaar = mat('huid',hu,.55,.02,30), mat('jas',jas,.85,.035,25,.35), mat('broek',broek,.9,.03,40,.3), mat('haar',ha,.5,.06,90,.6)
    ms = mat('schoen',r.choice([(.08,.08,.09),(.85,.85,.83),(.25,.16,.10)]),.5); mk = mat('knoop',(.05,.05,.05),.4)
    BEEN = ('upperleg','lowerleg','pelvis','root','foot'); VOET = ('foot','toe'); ARM = ('upperarm','lowerarm','shoulder','clavicle'); ROMP = ('spine','breast','clavicle','shoulder','pelvis','root')
    deel('lijf', lambda v: lijf[v], mh)
    for n in ('helper-l-eye','helper-r-eye'):
        e = groep(n); deel(n, lambda v: e[v], mat('oog',(.2,.15,.12),.2))
    ARMEN = ('shoulder','upperarm','lowerarm','wrist','finger','metacarpal','thumb')
    deel('broek', lambda v: lijf[v] and not zwaar[v].startswith(ARMEN) and bodem + H*.035 < vs[v].z < bodem + H*.60, mb, dik=.016, glad=5)
    deel('schoen', lambda v: lijf[v] and (zwaar[v].startswith(VOET)), ms, dik=.013, glad=4)
    handen = ('wrist','finger','metacarpal','thumb'); lijn = bodem + H*(.44 if i in (3,6,11) else .485)
    jb = lambda v: lijf[v] and zwaar[v] and not zwaar[v].startswith(handen+('neck','head','lowerleg','foot','toe','jaw','eye','oris','levator','risorius','tongue','temporalis','orbicularis','special','oculi')) and vs[v].z > lijn
    deel('jas', jb, mj, dik=.029, glad=7)
    deel('kraag', lambda v: lijf[v] and zwaar[v].startswith(('neck01','spine01','clavicle')), mj, dik=.036, glad=2)
    nk = [vs[v] for v in lx if zwaar[v].startswith('neck01')]; nc = sum(nk, Vector())/len(nk)
    bpy.ops.mesh.primitive_torus_add(location=(nc.x, nc.y+.005, nc.z-.012), major_radius=.068*H/1.7, minor_radius=.024, rotation=(.28,0,0)); o = bpy.context.object; o.scale = (1.05,1.1,1.5); o.data.materials.append(mat('sjaal', r.choice([jas,(.75,.72,.66),(.22,.22,.26)]), .9, .03, 40, .4)); [setattr(p,'use_smooth',True) for p in o.data.polygons]
    sk = groep('scalp') if any('scalp' in g for g in G) else [False]*len(vs)
    hz = groep('helper-hair')
    if haar == 'lang':   # volle bos haar achter en naast het gezicht
        sc_ = [vs[v] for v in lx if G[v].get('scalp',0) > .3]; hx = sum((p.x for p in sc_))/len(sc_); y0, y1 = min(p.y for p in sc_), max(p.y for p in sc_); zt = max(p.z for p in sc_); q = H/1.7; dl = []
        def bol(x,y,z,a,b,c):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, location=(x,y,z)); o = bpy.context.object; o.scale = (a,b,c); dl.append(o)
        ym = y1 - .075*q
        for t in range(9): f = t/8; bol(hx, ym+.012-.0*f, zt-(.08+.27*f)*q, (.090+.012*math.sin(f*3))*q, (.075-.028*f)*q, .06*q)
        for k in (-1,1):
            for t in range(8): f = t/7; bol(hx+k*(.074+.012*f)*q, ym-(.035-.02*f)*q, zt-(.09+.25*f)*q, .022*q, (.040-.008*f)*q, .045*q)
        bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in dl]; bpy.context.view_layer.objects.active = dl[0]; bpy.ops.object.join(); o = bpy.context.object; bpy.ops.object.transform_apply()
        m_ = o.modifiers.new('r','REMESH'); m_.mode = 'VOXEL'; m_.voxel_size = .007; m_.use_smooth_shade = True; m_ = o.modifiers.new('s','SMOOTH'); m_.iterations = 4; o.data.materials.clear(); o.data.materials.append(mhaar)
    deel('kruin', lambda v: lijf[v] and G[v].get('scalp',0) > .3, mhaar, dik=.02, glad=3)
    me.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear(); 
    hand = {k: (rig.matrix_world @ rig.pose.bones[f'wrist.{k}'].tail) for k in 'LR'}; rug = rig.matrix_world @ rig.pose.bones['spine01'].head
    bpy.data.objects.remove(me); bpy.data.objects.remove(rig)
    s = H/1.7; kl = mat('extra', r.choice([(.12,.13,.15),(.10,.28,.30),(.45,.12,.12),(.25,.24,.20)]), .7, .03, 50, .3)
    if extra == 'rug': 
        ry = max(v.y for v in vs if abs(v.x) < .08 and abs(v.z-(rug.z-.10*s)) < .12); blok(.28*s,.15*s,.40*s,(0,ry+.085*s,rug.z-.10*s),kl,.055); blok(.22*s,.06*s,.18*s,(0,ry+.17*s,rug.z-.17*s),kl,.025)
        for k in (-1,1): blok(.045*s,.035*s,.30*s,(k*.105*s,min(v.y for v in vs if abs(v.x-k*.1) < .03 and abs(v.z-(rug.z-.04)) < .1)-.012,rug.z-.05*s),kl,.012)
    if extra == 'tas':
        h = hand['L']; blok(.10*s,.30*s,.24*s,(h.x+.03,h.y,h.z-.26*s),kl,.03)
        for dy in (-.07,.07): blok(.012,.012,.17*s,(h.x+.02,h.y+dy,h.z-.08*s),mk,.004)
    if extra == 'koffer':
        h = hand['L']; blok(.22,.36,.52,(h.x+.10,h.y+.12,bodem+.32),kl,.05)
        for dy in (-.1,.1): blok(.014,.014,.34,(h.x+.10,h.y+.12+dy,bodem+.70),mk,.004)
        blok(.02,.22,.02,(h.x+.10,h.y+.12,bodem+.87),mk,.006)
        for dy in (-.13,.13): blok(.05,.05,.06,(h.x+.10,h.y+.12+dy,bodem+.03),mk,.02)
    if houding == 'tel': h = hand['R']; o = blok(.075,.012,.15,(h.x,h.y-.05,h.z+.05),mk,.004); o.rotation_euler = (-.7,0,0)
    for o in sc.objects: o.location.z -= bodem
    return 2.0, .5, 1.75

def dier(i):
    delen = []
    def bal(x,y,z,rx,ry,rz):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, location=(x,y,z)); o = bpy.context.object; o.scale = (rx,ry,rz); delen.append(o)
    def buis(p, q, r0, r1, plat=1):
        p, q = Vector(p), Vector(q); n = 26
        for k in range(n+1): t = k/n; c = p.lerp(q,t); r = r0+(r1-r0)*t; bal(c.x,c.y,c.z,r*plat,r,r)
    def klaar(naam, m, voxel, glad):
        bpy.ops.object.select_all(action='DESELECT')
        for o in delen: o.select_set(True)
        bpy.context.view_layer.objects.active = delen[0]; bpy.ops.object.join(); o = bpy.context.object; bpy.ops.object.transform_apply(); delen.clear()
        q = o.modifiers.new('r','REMESH'); q.mode = 'VOXEL'; q.voxel_size = voxel; q.use_smooth_shade = True; s = o.modifiers.new('s','SMOOTH'); s.iterations = glad; s.factor = .5
        o.data.materials.clear(); o.data.materials.append(m); return o
    graas = i == 2
    if i < 3:   # koe, kop naar -Y
        patroon = mat('vacht',(.055,.05,.05),.7,0,[1.15,1.3,1.0][i],.15,(.90,.88,.84),[.50,.49,.47][i]); patroon.node_tree.nodes['Noise Texture'].inputs['Detail'].default_value = 1.2
        if i == 1: patroon.node_tree.nodes['Color Ramp'].color_ramp.elements[0].color = (.16,.05,.018,1)
        bal(0,.05,1.02,.33,.72,.36); bal(0,.62,1.10,.29,.36,.30); bal(0,-.48,1.03,.29,.36,.37); bal(0,.1,.88,.31,.55,.28); buis((0,-.62,1.36),(0,.80,1.36),.075,.09); buis((-.2,.66,1.30),(.2,.66,1.30),.07,.07)
        kop = Vector((0,-1.45,.34)) if graas else Vector((0,-1.32,1.42)); nek = Vector((0,-.70,1.12))
        buis(nek,kop+Vector((0,.10,.05)),.25,.135,.62); snuit = kop + (Vector((0,-.18,-.24)) if graas else Vector((0,-.36,-.20)))
        buis(kop,snuit,.135,.085,.85)
        for x in (-1,1):
            buis((x*.12,kop.y+.06,kop.z+.06),(x*.30,kop.y+.09,kop.z+.03),.045,.028); bal(x*.23,kop.y+.08,kop.z+.03,.09,.025,.05)
            buis((x*.19,-.55,.90),(x*.18,-.56,.52),.12,.062); buis((x*.18,-.56,.52),(x*.18,-.55,.12),.052,.045); bal(x*.18,-.56,.50,.062,.065,.075)
            buis((x*.20,.68,1.02),(x*.20,.62,.62),.19,.085); buis((x*.20,.62,.62),(x*.20,.78,.50),.075,.062); buis((x*.20,.78,.50),(x*.20,.74,.12),.055,.045)
        klaar('koe',patroon,.022,7)
        zw, ro = mat('hoef',(.10,.09,.08),.6), mat('uier',(.82,.60,.55),.6)
        for x in (-1,1):
            blok(.11,.13,.09,(x*.18,-.57,.045),zw,.03); blok(.11,.13,.09,(x*.20,.72,.045),zw,.03)
        bal(0,.42,.66,.18,.22,.14); [bal(x,y,.52,.022,.022,.05) for x in (-.07,.07) for y in (.34,.48)]; klaar('uier',ro,.02,3)
        bal(snuit.x,snuit.y-.02,snuit.z-.01,.075,.06,.065); klaar('neus',mat('neus',(.35,.27,.25),.35),.012,3)
        for x in (-1,1): bal(x*.105,kop.y-.07,kop.z+.03,.02,.025,.025); 
        klaar('oog',mat('oog',(.03,.02,.02),.15),.006,1); buis((0,.96,1.28),(0,1.04,.75),.028,.018); buis((0,1.04,.75),(0,1.03,.52),.03,.05); klaar('staart',patroon,.012,3)
        blok(.075,.012,.06,(.27,kop.y+.055,kop.z+.02),mat('oormerk',(.95,.75,.05),.4),.005)
        [setattr(o,'location',o.location+Vector((0,.22,0))) for o in sc.objects]; return 2.75, 1, 1.5
    wol = mat('wol',(.80,.76,.66),.95,.07,14,1.0); r = random.Random(4); zw = mat('kop',(.10,.09,.085),.7)
    for _ in range(150):
        a, b = r.uniform(0,6.283), r.uniform(-1,1); q = math.sqrt(1-b*b); bal(.25*q*math.cos(a),.46*b+.03,.62+.24*q*math.sin(a),.085,.095,.085)
    bal(0,.03,.62,.26,.48,.25); buis((0,-.42,.72),(0,-.58,.86),.15,.11); klaar('wol',wol,.016,2)
    buis((0,-.60,.90),(0,-.80,.78),.085,.055)
    for x in (-1,1):
        buis((x*.07,-.60,.93),(x*.19,-.60,.90),.028,.018); buis((x*.13,-.27,.45),(x*.13,-.27,.02),.042,.03); buis((x*.13,.33,.45),(x*.13,.35,.02),.045,.03)
    klaar('kop',zw,.012,3); [setattr(o,'location',o.location+Vector((0,.14,0))) for o in sc.objects]; return 1.45, 1, .9

w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(f'{D}/hdri/lucht_2k.hdr'); bg = nt.nodes['Background']; nt.links.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.0
def camera(maat, breed):
    zon = bpy.data.lights.new('zon','SUN'); zon.energy = 3.2; zon.angle = .05; zon.color = (1,.94,.85); zo = bpy.data.objects.new('zon',zon); sc.collection.objects.link(zo)
    el = math.radians(42); h = Vector((-90,-70,0)).normalized(); zo.rotation_euler = Vector((h.x*math.cos(el),h.y*math.cos(el),math.sin(el))).to_track_quat('Z','Y').to_euler()
    bpy.ops.mesh.primitive_plane_add(size=60); g = bpy.context.object; g.is_holdout = True
    cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cd.ortho_scale = maat; c = bpy.data.objects.new('c',cd); sc.collection.objects.link(c); sc.camera = c; cd.clip_end = 500
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 40; sc.cycles.use_denoising = True
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
        for d in pr.devices: d.use = True
        sc.cycles.device = 'GPU'
    except Exception as e: print(e)
    sc.cycles.max_bounces = 4; sc.render.film_transparent = True; sc.render.resolution_x = int(PX*breed); sc.render.resolution_y = PX; sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = -.35
    return c
for i in ALLEEN or range(12 if WAT == 'mens' else 4):
    for o in list(sc.objects): bpy.data.objects.remove(o)
    maat, breed, hoog = (mens if WAT == 'mens' else dier)(i); c = camera(maat, breed); print('MAAT', WAT, i, maat)
    for k in range(8):
        a = k/8*2*math.pi; ri = Vector((math.sin(a), -math.cos(a), .06)).normalized(); c.location = Vector((0,0,maat/2-.01)) + ri*100; c.rotation_euler = ri.to_track_quat('Z','Y').to_euler()
        sc.render.filepath = f'{D}/uit/{WAT}{i}_{k}.png'; bpy.ops.render.render(write_still=True)
