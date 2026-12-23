# Brede grasstroken (kort gras, hoog gras, riet) uit twee Poly Haven-graspollen (CC0)
import bpy,os,math,random,sys
from mathutils import Vector
D=os.path.expanduser('~/lokaal/rekentrein-beeld')
def pollen(naam,filt):
    with bpy.data.libraries.load(f'{D}/modellen/{naam}/{naam}.blend') as (a,b): b.objects=[n for n in a.objects if filt(n)]
    return [o for o in b.objects if o and o.type=='MESH']
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
A=pollen('grass_medium_01',lambda n:'LOD0' in n and 'geonodes' in n); B=pollen('grass_medium_02',lambda n:n.endswith('_geo'))
print('A',[o.name for o in A],'B',[o.name for o in B])
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree
env=nt.nodes.new('ShaderNodeTexEnvironment'); env.image=bpy.data.images.load(f'{D}/hdri/lucht_2k.hdr'); nt.links.new(env.outputs[0],nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value=1.1
l=bpy.data.lights.new('z','SUN'); l.energy=3; l.angle=.05; l.color=(1,.94,.84); zo=bpy.data.objects.new('z',l); sc.collection.objects.link(zo); zo.rotation_euler=(math.radians(38),0,math.radians(-35))
cd=bpy.data.cameras.new('c'); cd.type='ORTHO'; c=bpy.data.objects.new('c',cd); sc.collection.objects.link(c); sc.camera=c
sc.render.engine='CYCLES'; sc.cycles.samples=48; sc.cycles.use_denoising=False
pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='METAL'; pr.get_devices()
for d in pr.devices: d.use=True
sc.cycles.device='GPU'; sc.render.film_transparent=True; sc.render.image_settings.color_mode='RGBA'; sc.view_settings.view_transform='Standard'
def strook(naam,mk,breed,hoog,px,py):
    los=[]; random.seed(naam)
    for o,x,y,s,sz,rz in mk():
        n=bpy.data.objects.new('i',o.data); n.location=(x,y,-.01); n.scale=(s,s,s*sz); n.rotation_euler=(0,0,rz); sc.collection.objects.link(n); los.append(n)
    cd.ortho_scale=breed; c.location=(0,-5,hoog/2); c.rotation_euler=(math.radians(90),0,0)
    sc.render.resolution_x=px; sc.render.resolution_y=py; sc.render.filepath=f'{D}/uit/gras_{naam}.png'; bpy.ops.render.render(write_still=True)
    for n in los: bpy.data.objects.remove(n)
def rnd(lijst,n,b,smin,smax,zmin=1,zmax=1):
    def f():
        for i in range(n):
            x=random.uniform(-b/2+.13,b/2-.13); yield random.choice(lijst),x,random.uniform(-.15,.15),random.uniform(smin,smax),random.uniform(zmin,zmax),random.uniform(0,6.28)
    return f
tall=[o for o in A if 'tall' in o.name]; rest=[o for o in A if 'tall' not in o.name]
strook('kort',lambda:list(rnd(rest,46,1.2,.8,1.25,1.1,1.6)())+list(rnd(tall,16,1.2,.6,1)()),1.2,.4,768,256)
strook('hoog',lambda:list(rnd(rest,30,1.2,.9,1.3,1.3,2)())+list(rnd(tall,46,1.2,1,1.5,1,1.3)())+list(rnd(B[2:],7,1.2,.7,1.05)()),1.2,.6,768,384)
strook('riet',lambda:list(rnd(tall,90,1.2,1.1,1.7,2,3.2)())+list(rnd(B[3:],10,1.2,.9,1.2,1.7,2.6)()),1.2,1.2,768,768)
