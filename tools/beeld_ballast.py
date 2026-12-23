# Naadloos ballastbed (losse gebroken stenen) van bovenaf: kleur + normaal
import bpy,os,math,random
D=os.path.expanduser('~/lokaal/rekentrein-beeld'); random.seed(4)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
import bmesh
K=[(.30,.275,.25),(.36,.33,.30),(.24,.215,.20),(.43,.40,.37),(.30,.235,.19),(.20,.185,.18),(.36,.28,.225)]
mats=[]
for i,k in enumerate(K):
    m=bpy.data.materials.new(f'm{i}'); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=.92
    n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=60; n.inputs['Detail'].default_value=8
    r=nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.3; r.color_ramp.elements[1].position=.72
    r.color_ramp.elements[0].color=(*[c*.62 for c in k],1); r.color_ramp.elements[1].color=(*[min(1,c*1.28) for c in k],1)
    co=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(co.outputs['Object'],n.inputs[0]); nt.links.new(n.outputs[0],r.inputs[0]); nt.links.new(r.outputs[0],b.inputs['Base Color']); mats.append(m)
steen=[]
for i in range(24):
    me=bpy.data.meshes.new('s'); bm=bmesh.new()
    for j in range(13):
        v=[random.gauss(0,1) for _ in range(3)]; L=math.sqrt(sum(a*a for a in v)); bm.verts.new([a/L*random.uniform(.75,1.05) for a in v])
    bmesh.ops.convex_hull(bm,input=bm.verts); bmesh.ops.bevel(bm,geom=bm.edges[:],offset=.05,segments=1,affect='EDGES'); bm.to_mesh(me); bm.free(); me.materials.append(mats[i%len(mats)]); steen.append(me)
T=1.2
for laag,(n,z) in enumerate([(1500,0),(1500,.018),(900,.034)]):
    for i in range(n):
        x,y=random.uniform(0,T),random.uniform(0,T); s=random.choice([.016,.02,.024,.028,.021]); rot=[random.uniform(0,6.28) for _ in range(3)]; zz=z+random.uniform(-.008,.008); me=random.choice(steen); sc_=(s*random.uniform(.8,1.3),s*random.uniform(.8,1.2),s*random.uniform(.6,1))
        for dx in(-T,0,T):
            for dy in(-T,0,T):
                X,Y=x+dx,y+dy
                if -.06<X<T+.06 and -.06<Y<T+.06:
                    o=bpy.data.objects.new('o',me); o.location=(X,Y,zz); o.rotation_euler=rot; o.scale=sc_; sc.collection.objects.link(o)
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=1.25
bpy.ops.mesh.primitive_plane_add(size=6,location=(.6,.6,-.03)); bpy.context.object.data.materials.append(mats[5])
cd=bpy.data.cameras.new('c'); cd.type='ORTHO'; cd.ortho_scale=T; c=bpy.data.objects.new('c',cd); c.location=(T/2,T/2,2); sc.collection.objects.link(c); sc.camera=c
sc.render.engine='CYCLES'; sc.cycles.samples=96; sc.cycles.use_denoising=True
pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='METAL'; pr.get_devices()
for d in pr.devices: d.use=True
sc.cycles.device='GPU'; sc.render.resolution_x=sc.render.resolution_y=1024; sc.view_settings.view_transform='Standard'
sc.render.filepath=f'{D}/uit/ballast_kleur.png'; bpy.ops.render.render(write_still=True)
nm=bpy.data.materials.new('n'); nm.use_nodes=True; nt=nm.node_tree; nt.nodes.clear(); g=nt.nodes.new('ShaderNodeNewGeometry'); mu=nt.nodes.new('ShaderNodeVectorMath'); mu.operation='MULTIPLY_ADD'; mu.inputs[1].default_value=(.5,.5,.5); mu.inputs[2].default_value=(.5,.5,.5); e=nt.nodes.new('ShaderNodeEmission'); u=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(g.outputs['Normal'],mu.inputs[0]); nt.links.new(mu.outputs[0],e.inputs[0]); nt.links.new(e.outputs[0],u.inputs[0])
sc.view_layers[0].material_override=nm; sc.view_settings.view_transform='Raw'; sc.cycles.samples=16; sc.cycles.use_denoising=False; sc.render.filepath=f'{D}/uit/ballast_normaal.png'; bpy.ops.render.render(write_still=True)
