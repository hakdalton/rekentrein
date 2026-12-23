# Bomen en gras uit Poly Haven-modellen (CC0) als plaatjes rond de boom: 8 kijkrichtingen, zon vast in de wereld.
# blender -b --factory-startup -P tools/beeld_boom.py -- <model> <maat> <kijkrichtingen> <px>
import bpy,sys,os,math
from mathutils import Vector
naam,px,n=sys.argv[sys.argv.index('--')+1],int(sys.argv[sys.argv.index('--')+2]),int(sys.argv[sys.argv.index('--')+3])
D=os.path.expanduser('~/lokaal/rekentrein-beeld')
bpy.ops.wm.open_mainfile(filepath=f'{D}/modellen/{naam}/{naam}.blend')
sc=bpy.context.scene
obs=[o for o in sc.objects if o.type=='MESH' and not o.hide_render]
print('OBJ',[(o.name,[round(v,2) for v in o.dimensions],[round(v,2) for v in o.location],len(o.data.polygons)) for o in obs])
kies=[a.split('=')[1] for a in sys.argv if a.startswith('obj=')]
if kies:
    for o in obs:
        if o.name!=kies[0]: o.hide_render=True
    obs=[o for o in obs if o.name==kies[0]]
# vorm=boom|struik|populier: volle kroon uit meerdere gedraaide exemplaren
vorm=([a.split('=')[1] for a in sys.argv if a.startswith('vorm=')] or [''])[0]
if vorm:
    import random; random.seed(3); b=obs[0]; b.hide_render=True; obs=[]
    P=dict(boom=[(0,0,0,1,1,0),(.12,.05,-.15,1,1,2.1),(-.1,.1,-.3,.95,1,4.2),(0,-.15,-.55,.9,.95,1.1),(.05,.1,-.75,.85,.9,3.3)],
      struik=[(random.uniform(-.9,.9),random.uniform(-.9,.9),-1.7-random.uniform(0,1.1),.8,1,random.uniform(0,6.3)) for _ in range(11)],
      populier=[(0,0,-1.9+i*.62,.62-.045*abs(i-2.5),1.15,i*2.4) for i in range(8)])[vorm]
    for x,y,z,sx,sz,rz in P:
        ko=bpy.data.objects.new('k',b.data); ko.location=(x,y,z); ko.scale=(sx,sx,sx*sz); ko.rotation_euler=(0,0,rz); sc.collection.objects.link(ko); obs.append(ko)
    for x in list(sc.objects):
        if x not in obs: bpy.data.objects.remove(x)
    if vorm!='boom':
        bpy.ops.mesh.primitive_plane_add(size=60,location=(0,0,0)); g=bpy.context.object; g.is_holdout=True
for o in list(sc.objects):
    if o.type in('LIGHT','CAMERA'): bpy.data.objects.remove(o)
bpy.context.view_layer.update()
P=[o.matrix_world@Vector(c) for o in obs for c in o.bound_box]
P=[p for p in P if p.z>-.01] if vorm else P
lo=Vector([min(p[i] for p in P) for i in range(3)]); hi=Vector([max(p[i] for p in P) for i in range(3)])
mid=(lo+hi)/2; r=max(math.hypot(p.x-mid.x,p.y-mid.y) for p in P); lo.z=0 if vorm else lo.z; hoog=hi.z-lo.z; maat=max(hoog,2*r)*1.02
if vorm: maat=dict(boom=5.3,populier=4.72,struik=4.6)[vorm]
print('MAAT',naam,'hoog',round(hoog,2),'breed',round(2*r,2),'kader',round(maat,2))
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree
env=nt.nodes.new('ShaderNodeTexEnvironment'); env.image=bpy.data.images.load(f'{D}/hdri/lucht_2k.hdr')
bg=nt.nodes['Background']; nt.links.new(env.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=.75
zon=bpy.data.lights.new('zon','SUN'); zon.energy=4.2; zon.angle=.02; zon.color=(1,.93,.82); zo=bpy.data.objects.new('zon',zon); sc.collection.objects.link(zo)
# spel: zon op (-90,y,+70); Blender x=spel x, Blender y=-spel z
el=math.radians(42); h=Vector((-90,-70,0)).normalized(); ri=Vector((h.x*math.cos(el),h.y*math.cos(el),math.sin(el))); zo.rotation_euler=ri.to_track_quat('Z','Y').to_euler()
cd=bpy.data.cameras.new('c'); cd.type='ORTHO'; cd.ortho_scale=maat; c=bpy.data.objects.new('c',cd); sc.collection.objects.link(c); sc.camera=c; cd.clip_end=500
sc.render.engine='CYCLES'; sc.cycles.samples=48; sc.cycles.use_denoising=True
try:
    pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='METAL'; pr.get_devices()
    for d in pr.devices: d.use=True
    sc.cycles.device='GPU'
except Exception as e: print(e)
sc.cycles.max_bounces=6; sc.cycles.transparent_max_bounces=24
sc.render.film_transparent=True; sc.render.resolution_x=sc.render.resolution_y=px; sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'
sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'; sc.view_settings.exposure=-.35
for k in range(n):
    a=k/n*2*math.pi   # camera staat op hoek a: spel x=sin a, z=cos a
    ri=Vector((math.sin(a),-math.cos(a),.06)).normalized(); c.location=Vector((mid.x,mid.y,lo.z+maat/2))+ri*100
    c.rotation_euler=ri.to_track_quat('Z','Y').to_euler()
    sc.render.filepath=f'{D}/uit/{naam}{"_"+vorm if vorm else ""}_{k}.png'; bpy.ops.render.render(write_still=True)
