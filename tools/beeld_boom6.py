# Nederlandse bomen uit eigen code (geen modellen van buiten): eik, populier, knotwilg, berk, grove den.
# Zelfde licht, camera en kleurinstelling als beeld_boom.py: 8 kijkrichtingen, zon vast in de wereld.
# blender -b --factory-startup -P tools/beeld_boom6.py -- <soort> <px> <samples> <kijkrichtingen> <uitmap>
# Maten in meters zijn geschat naar gewone exemplaren. Beeldvel maken: tools/beeld_boom6_vel.py
import bpy,sys,os,math
import numpy as np
from mathutils import Vector,kdtree,noise
arg=sys.argv[sys.argv.index('--')+1:]; soort,px,smp,n,UIT=arg[0],int(arg[1]),int(arg[2]),int(arg[3]),arg[4]
D=os.path.expanduser('~/lokaal/rekentrein-beeld'); R=np.random.RandomState({'eik':11,'populier':5,'wilg':7,'berk':4,'den':9}[soort])
U=lambda a,b,k=None:R.uniform(a,b,k)
def eenheid(v): v=np.asarray(v,float); return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
# ---------- hout: buizen langs een lijn
HV,HF,HK=[],[],[]; hn=0
def buis(P,r,k=7,kl=(0,0,0),ribbel=0):
    global hn
    P=np.asarray(P,float); r=np.broadcast_to(np.asarray(r,float),(len(P),)); T=eenheid(np.gradient(P,axis=0)); a=np.array([1,0,0]) if abs(T[0][0])<.8 else np.array([0,1,0]); W=np.arange(k)/k*2*math.pi; V=[]
    for i in range(len(P)):
        a=eenheid(a-T[i]*np.dot(a,T[i])); b=np.cross(T[i],a); q=r[i]*(1+(ribbel*np.sin(W*3+P[i][2]*1.7+i*.2) if ribbel else 0)); V.append(P[i]+(np.cos(W)*q)[:,None]*a+(np.sin(W)*q)[:,None]*b)
    HV.append(np.concatenate(V)); i=np.arange(len(P)-1)[:,None]*k; j=np.arange(k)[None]; j2=(j+1)%k
    HF.append(np.stack([i+j,i+j2,i+k+j2,i+k+j],-1).reshape(-1,4)+hn); HK.append(np.tile(np.array(kl,float),(len(P)*k,1))); hn+=len(P)*k
def groei(p,d,L,m,ruw,trek,start=0):   # een tak die een beetje zwerft; trek(t) = duw per meter
    d=eenheid(d); P=[np.array(p,float)]; s=L/m
    for i in range(m): d=eenheid(d+R.normal(0,ruw,3)*math.sqrt(s)+np.asarray(trek((i+.5)/m))*s); P.append(P[-1]+d*s)
    return np.array(P)
def op(P,t):   # punt en richting op deel t van een lijn
    x=np.clip(np.asarray(t)*(len(P)-1),0,len(P)-1.001); i=x.astype(int); f=(x-i)[...,None]; return P[i]*(1-f)+P[i+1]*f, eenheid(P[i+1]-P[i])
def kegel(d,hoek,draai):   # richting die 'hoek' van d af wijst
    d=eenheid(d); a=np.array([0,0,1.]) if abs(d[2])<.95 else np.array([1.,0,0]); u=eenheid(np.cross(d,a)); v=np.cross(d,u); return math.cos(hoek)*d+math.sin(hoek)*(math.cos(draai)*u+math.sin(draai)*v)
# ---------- blad: gevouwen ruitjes met eigen kleur
LP,LD,LN,LL,LB,LK=[],[],[],[],[],[]
def blad(P,Dr,L,B,K,platter=0.):
    n=len(P); LP.append(P); LD.append(eenheid(Dr)); N=R.normal(size=(n,3)); N[:,2]=np.abs(N[:,2])+platter; LN.append(N); LL.append(np.broadcast_to(L,(n,)).copy()); LB.append(np.broadcast_to(B,(n,)).copy()); LK.append(K)
def kleur(n,a,b,s=.18):   # mengsel van twee kleuren met spreiding in licht
    t=U(0,1,n)[:,None]; return np.clip((np.array(a)*(1-t)+np.array(b)*t)*np.exp(R.normal(0,s,(n,1))),0,1)
def ruis(P,sch): return np.array([noise.noise(Vector(p*sch)) for p in P])

if soort=='wilg':   # knotwilg: korte knoestige stam, knot, bos rechte twijgen
    H=2.15; m,k=46,64; z=np.linspace(-.25,H+.16,m); W=np.arange(k)/k*2*math.pi; V=[]
    for i,h in enumerate(z):
        t=(h+.25)/(H+.4); r0=.40+.15*math.exp(-max(0,h)*2.6)+.30*math.exp(-((h-H*.98)/.34)**2)-.02*t; cx,cy=.10*math.sin(h*1.3)+.05*h,.06*math.sin(h*1.9+1)
        if i>m-6: r0*=[.9,.72,.5,.27,.04][i-(m-5)]
        for w in W:
            c,s=math.cos(w),math.sin(w); q=noise.noise(Vector((c*1.6,s*1.6,h*.8)))*.13+abs(noise.noise(Vector((c*4.2,s*4.2,h*1.1))))*-.12+noise.noise(Vector((c*9,s*9,h*5)))*.035
            if h>H*.72: q+=max(0,noise.noise(Vector((c*2.6+9,s*2.6,h*3.4))))*.34
            V.append((cx+c*r0*(1+q*1.7),cy+s*r0*(1+q*1.7),h+q*.2))
    HV.append(np.array(V)); i=np.arange(m-1)[:,None]*k; j=np.arange(k)[None]; HF.append(np.stack([i+j,i+(j+1)%k,i+k+(j+1)%k,i+k+j],-1).reshape(-1,4)); HK.append(np.zeros((m*k,3))); hn+=m*k
    top=np.array([.10*math.sin(H*1.3)+.05*H,.06*math.sin(H*1.9+1),H])
    for i in range(26):   # knoesten waar elk jaar gesnoeid wordt
        d=eenheid([*R.normal(0,1,2),U(-.25,.9)]); p=top+d*np.array([.47,.47,.27])+[0,0,-.03]; q=U(.07,.15); buis([p-d*q,p-d*q*.4,p+d*q*.4,p+d*q*.9,p+d*q*1.15],[q*.7,q,q*.95,q*.6,.01],8)
    for i in range(230):
        a=U(0,6.283); h=math.radians(72)*U(0,1)**.62; d=np.array([math.sin(h)*math.cos(a),math.sin(h)*math.sin(a),math.cos(h)]); p=top+d*np.array([.44,.44,.2])
        L=U(1.9,3.25)*(1-.24*(h/1.25)**2); P=groei(p,d+[0,0,.12],L,9,.07,lambda t:(0,0,.16-.42*t*h)); buis(P,np.linspace(U(.011,.02),.003,10),4,(1,0,0))
        takken=[(P,L)]
        for _ in range(R.randint(1,4)):
            t=U(.25,.7); q,dq=op(P,t); l=U(.4,.95); Q=groei(q,kegel(dq,U(.3,.6),U(0,6.28)),l,4,.08,lambda t:(0,0,.2)); buis(Q,np.linspace(.006,.002,5),3,(1,0,0)); takken.append((Q,l))
        for Q,l in takken:
            nb=int(l*U(40,60)); t=U(.10 if Q is P else .02,1,nb); q,dq=op(Q,t); w=U(0,6.283,nb); u=np.stack([np.cos(w),np.sin(w),U(-.25,.35,nb)],-1); blad(q+R.normal(0,.012,(nb,3)),dq*U(.55,1.1,nb)[:,None]+u*.62-[0,0,.12],U(.085,.15,nb),U(.017,.026,nb),kleur(nb,(.075,.115,.042),(.165,.205,.115),.22))
    hoog=5.45
elif soort=='populier':   # canadese populier: rechte stam, takken steil omhoog
    H=24.; St=groei([0,0,-.3],[0,0,1],H*.985+.3,44,.028,lambda t:(0,0,.12)); St[:,:2]-=St[2,:2]; rs=lambda t:.36*(1-t)**.85+.012+.16*np.exp(-t*60); buis(St,rs(np.linspace(0,1,45)),14,ribbel=.05)
    vorm=lambda z:3.5*np.interp(z,[3.6,6,9.5,14,18.5,22,24],[.45,.80,1,.93,.60,.24,.03])
    for i in range(104):
        t=.17+.79*(i+U(0,1))/104; p,d=op(St,t); z=p[2]; a=i*2.4+U(-.5,.5); h=math.radians(U(24,40)*(1.12-.35*t)); reik=vorm(z+1.6)*U(.55,1.28)*(1+.22*math.sin(z*1.9+a)); L=min(reik/math.sin(h)*.92,(H-z)*.8+.3)
        if R.rand()<.08: L*=.5
        P=groei(p,[math.sin(h)*math.cos(a),math.sin(h)*math.sin(a),math.cos(h)],L,10,.07,lambda t:(0,0,.05)); r0=.016+.013*L; buis(P,np.linspace(r0,.008,11),6,(0,0,0))
        for j in range(int(L*3.1)+3):
            u=U(.14,1)**.8; q,dq=op(P,u); l=U(.55,1.75)*(1.15-.55*u); Q=groei(q,kegel(dq,U(.45,.95),U(0,6.28)),l,5,.13,lambda t:(0,0,.18)); buis(Q,np.linspace(.013,.003,6),4,(1,0,0))
            nb=int(l*R.choice([20,46,66])); w=U(0,1,nb); q,_=op(Q,w); o=R.normal(0,.17,(nb,3)); blad(q+o,o+[0,0,-.12],U(.085,.14,nb),U(.075,.12,nb),kleur(nb,(.060,.108,.020),(.150,.200,.048),.22))
    hoog=H
elif soort=='berk':   # ruwe berk: witte stam, ijle kroon, hangende twijgen
    H=13.5; St=groei([0,0,-.3],[.03,.02,1],H+.2,40,.05,lambda t:(0,0,.10)); St[:,:2]-=St[1,:2]; rs=lambda t:.155*(1-t)**.9+.006+.05*np.exp(-t*45); buis(St,rs(np.linspace(0,1,41)),14)
    vorm=lambda z:3.0*np.interp(z,[1.8,3.4,5.5,8.5,11,13,13.6],[.35,.78,1,.92,.62,.24,.05])
    for i in range(50):
        t=.17+.80*(i+U(0,1))/50; p,d=op(St,t); z=p[2]; a=i*2.4+U(-.7,.7); h=math.radians(U(34,56)); L=vorm(z+.8)*U(.62,1.2)/math.sin(h)*.86
        L=min(L,(H-z)*.75+.3); P=groei(p,[math.sin(h)*math.cos(a),math.sin(h)*math.sin(a),math.cos(h)],L,10,.09,lambda t:(0,0,.10-.62*t*t)); wit=1 if L>2 and t<.5 else .4; buis(P,np.linspace(.012+.012*L,.005,11),6,(.0 if wit==1 else 1,0,0))
        for j in range(int(L*5.2)+3):
            u=U(.16,1)**.75; q,dq=op(P,u); a2=U(0,6.28); l1=U(.25,.6); l=U(.5,1.9)*(.65+.5*min(1,z/7)); Q=groei(q,eenheid(dq*.9+[math.cos(a2)*.7,math.sin(a2)*.7,.25]),l1+l,8,.10,lambda t:(0,0,-2.3*min(1,t*2.2)/max(.6,l1+l)*1.3)); buis(Q,np.linspace(.0065,.0018,9),3,(1,0,0))
            nb=int((l1+l)*R.choice([34,56,78])); w=U(.06,1,nb); q,_=op(Q,w); o=R.normal(0,.075,(nb,3)); blad(q+o,o*.8+[0,0,-.06],U(.055,.085,nb),U(.042,.065,nb),kleur(nb,(.085,.135,.022),(.20,.245,.055),.2))
    hoog=H
elif soort=='den':   # grove den: hoge kale stam, bovenin oranje, platte wolken naalden
    H=18.; St=groei([0,0,-.3],[-.03,.02,1],H-.3,40,.055,lambda t:(0,0,.13)); St[:,:2]-=St[1,:2]; rs=lambda t:.235*(1-t)**.62+.012+.07*np.exp(-t*45); buis(St,rs(np.linspace(0,1,41)),14)
    KP=[]
    def kwast(q,dq,l):   # een twijg vol naalden
        KP.append((q,eenheid(dq),l))
    def wolk(c,rx,rz,nk):
        w9=c[:2]/max(.5,np.hypot(*c[:2])); s8=U(-.05,.45); c9,s9=-w9*s8
        a=U(0,6.283,nk); r=np.sqrt(U(0,1,nk)); f=1+.28*np.sin(a*3+c[0]*3)+.16*np.sin(a*5+c[1]*5); x,y=np.cos(a)*r*rx*f,np.sin(a)*r*rx*f; z=(1-r**2)*rz*U(-.1,1,nk)-U(0,.16,nk)+x*c9+y*s9
        for i in range(nk): kwast(c+[x[i],y[i],z[i]],[x[i]*.75/rx,y[i]*.75/rx,.75],U(.16,.30))
        for i in range(int(nk*.12)):   # dunne twijgen in de wolk
            j=R.randint(nk); buis([c+[0,0,-.12],c+[x[j]*.5,y[j]*.5,z[j]*.25-.06],c+[x[j],y[j],z[j]]],[.022,.013,.005],4,(.55,0,0))
    for i in range(27):
        t=.55+.435*((i+U(0,1))/27)**.80+U(-.02,.02)*(i<20); p,d=op(St,t); z=p[2]; a=i*2.4+U(-.8,.8); h=math.radians(U(62,92)-34*max(0,t-.8)/.2); L=np.interp(z,[8.5,10.5,13,16,17.6],[1.6,3.3,3.9,3.1,1.5])*U(.42,1.2)
        if R.rand()<.10 and t<.7: P=groei(p,[math.cos(a),math.sin(a),.05],U(.4,1.3),5,.2,lambda t:(0,0,-.1)); buis(P,np.linspace(.03,.008,6),5,(.5,0,0)); continue   # dode stomp
        P=groei(p,[math.sin(h)*math.cos(a),math.sin(h)*math.sin(a),math.cos(h)],L,10,.17,lambda t:(0,0,-.10+.46*t)); buis(P,np.linspace(.024+.017*L,.012,11),7,(.25,0,0))
        q9=U(.55,1.25); wolk(P[-1],q9,U(.45,.85)*q9**.5,int(95*q9**1.7*U(.8,1.2)))
        for j in range(R.randint(2,5)):
            u=U(.38,.95); q,dq=op(P,u); s=R.choice([-1,1]); l=U(.5,1.25); Q=groei(q,eenheid(dq*.8+np.cross(dq,[0,0,1])*s*U(.5,1.1)+[0,0,.25]),l,5,.15,lambda t:(0,0,.35)); buis(Q,np.linspace(.02,.008,6),5,(.4,0,0)); q9=U(.4,.95); wolk(Q[-1],q9,U(.35,.75)*q9**.5,int(88*q9**1.6))
    wolk(St[-1]+[0,0,-.12],1.0,.8,130); wolk(St[-3]+[.7,.35,0],.95,.6,100); wolk(St[-4]+[-.7,.2,.1],.9,.6,90)
    for i in range(5): t=U(.24,.5); p,d=op(St,t); a=U(0,6.28); P=groei(p,[math.cos(a),math.sin(a),-.05],U(.2,.8),4,.2,lambda t:(0,0,-.2)); buis(P,np.linspace(.022,.007,5),5,(.5,0,0))
    for q,dq,l in KP:
        nb=46; t=U(-.1,1,nb)[:,None]; w=R.normal(size=(nb,3)); w=eenheid(w-dq*(w@dq)[:,None]); hel=np.exp(R.normal(0,.16)); blad(q+dq*t*l,w+dq*U(.35,1.1,nb)[:,None],U(.075,.125,nb),U(.011,.016,nb),kleur(nb,(.032,.066,.029),(.086,.128,.062),.16)*hel)
    hoog=H
elif soort=='eik':   # zomereik: stevige stam, zware takken, brede bultige kroon (ruimtegroei)
    H=16.; L0=[]; c0=np.array([0,0,8.9]);
    for i in range(34):
        for _ in range(60):
            d=eenheid(R.normal(size=3)); d[2]=d[2]*.95; p=c0+d*np.array([5.7,5.7,5.6])*U(.58,1.04); q=U(1.0,2.15)
            if p[2]-q>1.9+.12*np.hypot(p[0],p[1]) and p[2]+q<H+.15 and all(np.linalg.norm(p-a)>1.95 for a,_ in L0): L0.append((p,q)); break
    A=np.concatenate([p+eenheid(R.normal(size=(260,3)))*q*(U(0,1,(260,1))**.4)*[1,1,.82] for p,q in L0]); A=A[A[:,2]>2.1]
    P=[np.array([0,0,-.3+i*.3]) for i in range(9)];
    for i in range(3,9): P[i]=P[i]+[.0028*i*i,.03*math.sin(i*.6),0]
    ou=[-1]+list(range(8)); stap,di,dk=.30,3.4,.55; leef=np.ones(len(A),bool); kt=[]
    for ronde in range(120):
        kd=kdtree.KDTree(len(P)); [kd.insert(p,i) for i,p in enumerate(P)]; kd.balance(); trek={}
        for j in np.flatnonzero(leef):
            _,i,a=kd.find(A[j]);
            if a<dk: leef[j]=False
            elif a<di or ronde<25: trek.setdefault(i,[]).append(eenheid(A[j]-P[i]))
        if not trek: break
        nw=0
        for i,v in trek.items():
            d=eenheid(np.sum(v,0)+eenheid(P[i]-P[ou[i]] if ou[i]>=0 else [0,0,1])*.6+R.normal(0,.35,3)+[0,0,.05]); q=P[i]+d*stap
            if kd.find(q)[2]<.12: continue
            P.append(q); ou.append(i); nw+=1
        if not nw: break
    P=np.array(P); N=len(P); r=np.zeros(N); kind=[[] for _ in range(N)]
    for i in range(1,N): kind[ou[i]].append(i)
    e=2.35
    for i in range(N-1,-1,-1): r[i]=(.0055**e if not kind[i] else sum(r[j]**e for j in kind[i])+.0009**e)**(1/e)
    r=np.where(np.arange(N)<4,r[3],r); r=.006+(.40-.006)*((r-r.min())/(r[3]-r.min()))**1.12; r[0]*=1.75; r[1]*=1.5; r[2]*=1.2; r[3]*=1.08; print('KNOPEN',N,'eind',sum(not k for k in kind),'leef',leef.sum())
    st=[(0,None)]   # ketens van dikste kind naar dikste kind
    while st:
        i,van=st.pop(); K=[van] if van is not None else [];
        while True:
            K.append(i); c=sorted(kind[i],key=lambda j:-r[j])
            if not c: break
            st+=[(j,i) for j in c[1:]]; i=c[0]
        if len(K)>1: q=np.maximum(r[K],.004); q[0]=min(q[0],q[1]*1.25); Q=P[K].copy(); buis(Q,q,14 if q[1]>.12 else 7 if q[1]>.03 else 4,(0 if q[1]>.03 else .6,0,0),.05 if q[1]>.12 else 0)
    tw=np.flatnonzero(r<r.min()*1.75); print('TWIJG',len(tw)); dicht=ruis(P[tw],.55)
    for i,g in zip(tw,dicht):
        d=eenheid(P[i]-P[ou[i]]); nb=int(max(10,150+240*g)*(1.3 if not kind[i] else .75)); o=R.normal(0,.27,(nb,3))*[1,1,.7]; blad(P[i]+o,o+d*.12+[0,0,-.03],U(.08,.135,nb),U(.052,.082,nb),kleur(nb,(.054,.092,.018),(.135,.170,.040),.22)*math.exp(.4*g),.5)
    hoog=max(P[:,2].max()+.2,H)
# ---------- naar Blender
def net(naam,V,F,K,mat):
    m=bpy.data.meshes.new(naam); m.vertices.add(len(V)); m.vertices.foreach_set('co',V.astype(np.float32).ravel()); m.loops.add(F.size); m.loops.foreach_set('vertex_index',F.astype(np.int32).ravel()); m.polygons.add(len(F)); m.polygons.foreach_set('loop_start',np.arange(0,F.size,4,dtype=np.int32)); m.update(calc_edges=True)
    a=m.attributes.new('kl','FLOAT_COLOR','POINT'); a.data.foreach_set('color',np.concatenate([K,np.ones((len(K),1))],1).astype(np.float32).ravel()); o=bpy.data.objects.new(naam,m); sc.collection.objects.link(o); m.materials.append(mat); return o
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
def mat(naam):
    m=bpy.data.materials.new(naam); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); N=lambda k,**w:(lambda x:([setattr(x,a,b) for a,b in w.items()],x)[1])(t.nodes.new(k)); return m,t,N
mb,t,N=mat('blad'); ut=N('ShaderNodeOutputMaterial'); mx=N('ShaderNodeMixShader'); pr=N('ShaderNodeBsdfPrincipled'); tr=N('ShaderNodeBsdfTranslucent'); at=N('ShaderNodeAttribute',attribute_name='kl'); hl=N('ShaderNodeMixRGB',blend_type='MULTIPLY'); hl.inputs[0].default_value=1; hl.inputs[2].default_value=(1.9,1.75,.75,1)
if soort=='wilg':   # onderkant van wilgenblad is zilvergrijs
    ge=N('ShaderNodeNewGeometry'); zi=N('ShaderNodeMixRGB'); zi.inputs[2].default_value=(.25,.29,.21,1); mu=N('ShaderNodeMath',operation='MULTIPLY'); mu.inputs[1].default_value=.55; t.links.new(ge.outputs['Backfacing'],mu.inputs[0]); t.links.new(mu.outputs[0],zi.inputs[0]); t.links.new(at.outputs['Color'],zi.inputs[1]); bk=zi.outputs[0]
else: bk=at.outputs['Color']
pr.inputs['Roughness'].default_value=.5; pr.inputs['Specular IOR Level'].default_value=.35; t.links.new(bk,pr.inputs['Base Color']); t.links.new(at.outputs['Color'],hl.inputs[1]); t.links.new(hl.outputs[0],tr.inputs[0]); mx.inputs[0].default_value=.15 if soort=='den' else .36; t.links.new(pr.outputs[0],mx.inputs[1]); t.links.new(tr.outputs[0],mx.inputs[2]); t.links.new(mx.outputs[0],ut.inputs[0])
mh,t,N=mat('hout'); ut=N('ShaderNodeOutputMaterial'); pr=N('ShaderNodeBsdfPrincipled'); pr.inputs['Roughness'].default_value=.9; pr.inputs['Specular IOR Level'].default_value=.15; t.links.new(pr.outputs[0],ut.inputs[0]); tc=N('ShaderNodeTexCoord'); at=N('ShaderNodeAttribute',attribute_name='kl'); sp=N('ShaderNodeSeparateColor'); t.links.new(at.outputs['Color'],sp.inputs[0])
def ruisk(sch,maat,kl,det=5):   # ruis door een kleurverloop
    mp=N('ShaderNodeMapping'); mp.inputs['Scale'].default_value=maat; nz=N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=sch; nz.inputs['Detail'].default_value=det; rp=N('ShaderNodeValToRGB'); t.links.new(tc.outputs['Object'],mp.inputs[0]); t.links.new(mp.outputs[0],nz.inputs['Vector']); t.links.new(nz.outputs[0],rp.inputs[0]); e=rp.color_ramp.elements
    while len(e)<len(kl): e.new(.5)
    for x,(p,c) in zip(e,kl): x.position=p; x.color=(*c,1)
    return rp.outputs[0],nz.outputs[0]
def meng(f,a,b):
    m=N('ShaderNodeMixRGB');
    for i,x in enumerate((f,a,b)):
        if isinstance(x,(int,float)): m.inputs[i].default_value=x
        elif isinstance(x,tuple): m.inputs[i].default_value=(*x,1)
        else: t.links.new(x,m.inputs[i])
    return m.outputs[0]
def hoogte(a,b):
    s=N('ShaderNodeSeparateXYZ'); t.links.new(tc.outputs['Object'],s.inputs[0]); r=N('ShaderNodeMapRange'); r.inputs[1].default_value=a; r.inputs[2].default_value=b; t.links.new(s.outputs[2],r.inputs[0]); return r.outputs[0]
twijg=dict(wilg=(.17,.15,.055),populier=(.13,.115,.085),berk=(.085,.05,.035),den=(.20,.11,.065),eik=(.085,.07,.052))[soort]
if soort=='berk':
    c,h=ruisk(2.3,(1.1,1.1,6.5),[(0,(.035,.032,.03)),(.395,(.05,.046,.042)),(.44,(.60,.58,.53)),(1,(.80,.78,.73))],4); v,_=ruisk(5,(1,1,1.3),[(.35,(.03,.028,.026)),(.62,(.50,.48,.44))]); c=meng(hoogte(1.5,.2),c,v)
elif soort=='den':
    a,h=ruisk(6,(1.6,1.6,.55),[(.3,(.06,.045,.036)),(.7,(.20,.155,.125))]); b,_=ruisk(5,(1,1,.7),[(.3,(.26,.10,.038)),(.75,(.50,.235,.095))]); c=meng(hoogte(5.5,9.5),a,b)
elif soort=='wilg': c,h=ruisk(7,(1.5,1.5,.42),[(.28,(.028,.024,.019)),(.52,(.125,.105,.08)),(.75,(.235,.215,.165))],7)
else: c,h=ruisk(6,(1.6,1.6,.35),[(.3,(.04,.034,.027)),(.7,(.20,.175,.14) if soort=='eik' else (.27,.25,.205))],6)
t.links.new(meng(sp.outputs[0],c,twijg),pr.inputs['Base Color']); bu=N('ShaderNodeBump'); bu.inputs['Strength'].default_value=.25 if soort=='berk' else .9; bu.inputs['Distance'].default_value=.05; t.links.new(h,bu.inputs['Height']); t.links.new(bu.outputs[0],pr.inputs['Normal'])
ho=net('hout',np.concatenate(HV),np.concatenate(HF),np.concatenate(HK),mh); ho.data.polygons.foreach_set('use_smooth',np.ones(len(ho.data.polygons),bool))
P,Dr,Nn,L,B,K=(np.concatenate(x) for x in (LP,LD,LN,LL,LB,LK)); Y=eenheid(np.cross(Dr,Nn)); Z=np.cross(Y,Dr); Vq=np.stack([P,P+Dr*(L*.45)[:,None]+Y*(B/2)[:,None]+Z*(B*.16)[:,None],P+Dr*L[:,None]-Z*(L*.08)[:,None],P+Dr*(L*.45)[:,None]-Y*(B/2)[:,None]+Z*(B*.16)[:,None]],1).reshape(-1,3)
Vq[:,2]=np.maximum(Vq[:,2],.05); net('blad',Vq,np.arange(len(Vq)).reshape(-1,4),np.repeat(K,4,0),mb)
# een snipper steekt eruit: het kader volgt de kroon zonder de verste halve promille
rr=np.hypot(Vq[:,0],Vq[:,1]); breed=2*np.quantile(rr,.9995); hoog=max(np.quantile(Vq[:,2],.9999),0); maat=max(hoog*1.03,breed/.80); print('MAAT',soort,'hoog',round(hoog,2),'breed',round(breed,2),'kader',round(maat,2),'bladeren',len(P),'houtvlakken',len(ho.data.polygons))
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree; env=nt.nodes.new('ShaderNodeTexEnvironment'); env.image=bpy.data.images.load(f'{D}/hdri/lucht_2k.hdr'); bg=nt.nodes['Background']; nt.links.new(env.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=.75
zon=bpy.data.lights.new('zon','SUN'); zon.energy=4.2; zon.angle=.02; zon.color=(1,.93,.82); zo=bpy.data.objects.new('zon',zon); sc.collection.objects.link(zo)
el=math.radians(42); h=Vector((-90,-70,0)).normalized(); ri=Vector((h.x*math.cos(el),h.y*math.cos(el),math.sin(el))); zo.rotation_euler=ri.to_track_quat('Z','Y').to_euler()
cd=bpy.data.cameras.new('c'); cd.type='ORTHO'; cd.ortho_scale=maat; c=bpy.data.objects.new('c',cd); sc.collection.objects.link(c); sc.camera=c; cd.clip_end=500
sc.render.engine='CYCLES'; sc.cycles.samples=smp; sc.cycles.use_denoising=True
try:
    bpy.ops.preferences.addon_enable(module='cycles'); pf=bpy.context.preferences.addons['cycles'].preferences; pf.compute_device_type='METAL'; pf.get_devices()
    for d in pf.devices: d.use=True
    sc.cycles.device='GPU'
except Exception as e: print(e)
sc.cycles.max_bounces=6; sc.cycles.transparent_max_bounces=24
sc.render.film_transparent=True; sc.render.resolution_x=sc.render.resolution_y=px; sc.render.resolution_percentage=100; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'
sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'; sc.view_settings.exposure=-.35; sc.render.use_persistent_data=True
for k in range(n):
    a=k/8*2*math.pi if n==8 else k/n*2*math.pi; ri=Vector((math.sin(a),-math.cos(a),.06)).normalized(); c.location=Vector((0,0,maat/2))+ri*100; c.rotation_euler=ri.to_track_quat('Z','Y').to_euler(); sc.render.filepath=f'{UIT}/{soort}_{k}.png'; bpy.ops.render.render(write_still=True)
