# Naadloos grasveld van bovenaf (2,5 x 2,5 m) uit de graspollen
import bpy,os,math,random
D=os.path.expanduser('~/lokaal/rekentrein-beeld'); random.seed(11)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
def pollen(naam,f):
    with bpy.data.libraries.load(f'{D}/modellen/{naam}/{naam}.blend') as (a,b): b.objects=[n for n in a.objects if f(n)]
    return [o for o in b.objects if o and o.type=='MESH']
A=pollen('grass_medium_01',lambda n:'LOD0' in n and 'geonodes' in n and 'tall' not in n)
T=2.5
for i in range(5200):
    x,y=random.uniform(0,T),random.uniform(0,T); o0=random.choice(A); s=random.uniform(.55,1.0); r=random.uniform(0,6.28); tx,ty=random.uniform(-.35,.35),random.uniform(-.35,.35)
    for dx in(-T,0,T):
        for dy in(-T,0,T):
            X,Y=x+dx,y+dy
            if -.2<X<T+.2 and -.2<Y<T+.2:
                o=bpy.data.objects.new('g',o0.data); o.location=(X,Y,0); o.scale=(s,s,s*.8); o.rotation_euler=(tx,ty,r); sc.collection.objects.link(o)
bpy.ops.mesh.primitive_plane_add(size=9,location=(1.2,1.2,-.01)); m=bpy.data.materials.new('a'); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.05,.06,.02,1); bpy.context.object.data.materials.append(m)
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=2.2; w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1)
cd=bpy.data.cameras.new('c'); cd.type='ORTHO'; cd.ortho_scale=T; c=bpy.data.objects.new('c',cd); c.location=(T/2,T/2,3); sc.collection.objects.link(c); sc.camera=c
sc.render.engine='CYCLES'; sc.cycles.samples=64; sc.cycles.use_denoising=True
pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='METAL'; pr.get_devices()
for d in pr.devices: d.use=True
sc.cycles.device='GPU'; sc.render.resolution_x=sc.render.resolution_y=1024; sc.view_settings.view_transform='Standard'
sc.render.filepath=f'{D}/uit/grasvlak.png'; bpy.ops.render.render(write_still=True)
