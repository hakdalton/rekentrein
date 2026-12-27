import json,math,sys
import numpy as np
from schip import schipmaat
from maat import meet
from bag import bij
K={k['code']+' '+k['naam']:k for k in json.load(open('kerken2.json'))}
def zoek(s): 
    r=[k for n,k in K.items() if n.startswith(s)]; assert r,s; return r[0]
# kleuren (als weerkaatsing, zoals de andere gevelkleuren in het spel); op het oog gekozen naar foto's
KL=[[.36,.325,.26],[.30,.275,.225],[.33,.155,.10],[.25,.15,.095],[.095,.11,.13],[.20,.38,.32],[.60,.60,.56],[.27,.29,.30],[.76,.77,.76],[.46,.46,.44],[.085,.095,.11],[.42,.07,.045],[.28,.36,.42],[.03,.03,.035],[.46,.21,.10],[.62,.42,.08],[.58,.59,.58],[.34,.12,.065],[.48,.37,.21],[.30,.205,.135],[.10,.17,.42],[.52,.50,.45],[.38,.17,.10],[.46,.47,.47],[.56,.50,.42],[.225,.195,.155]]
ZAND,GRIJS,BAK,BRUIN,LEI,KOPER,LOODWIT,LOOD,WIT,BETON,DONKER,MERGELROOD,GLAS,ZWART,ORANJE,GOUD,PANEEL,PAN,GEEL,DOM,BLAUW=range(21)
f1=lambda v:round(float(v),1)
def B(l,w,y0,y1,kl,ty=12,n=1,l1=None,w1=None,a=0,b=0,da=0,db=0):
    r=[1,kl,ty,n,f1(y0),f1(y1),f1(l),f1(w)]; x=[l if l1 is None else l1,w if w1 is None else w1,a,b,da,db]; d=[l,w,0,0,0,0]
    while x and x[-1]==d[len(x)-1]: x.pop()
    return r+[f1(v) for v in x]
def D(l,w,y0,y1,kl,gev,a=0,b=0,ri=0,sch=0): r=[2,kl,12,gev,f1(y0),f1(y1),f1(l),f1(w),f1(a),f1(b),ri,f1(sch)]; return r if sch else r[:-1]
def N(z,w0,w1,y0,y1,kl,ty=12,n=1,a=0,b=0): r=[z,kl,ty,n,f1(y0),f1(y1),round(w0,2),round(w1,2)]; return r+([f1(a),f1(b)] if a or b else [])
def BALK(p,q,d0,d1,kl): return [0,kl,12,0,f1(p[2]),f1(q[2]),f1(p[0]),f1(p[1]),f1(q[0]),f1(q[1]),d0,d1]
def pin(y0,y1,o,w,kl,z=4): return [N(z,w,.1,y0,y1,kl,12,1,i*o,j*o) for i in(-1,1) for j in(-1,1)]
def kerkschip(d,muur,dak,muurlaag=None):
    if not d: return []
    T=[]; L=d['hi']-d['lo']; m=(d['hi']+d['lo'])/2; A=d['langs']=='a'; c=d['as_']; wn=min(d['wn'],46); g,nk=d['goot'],d['nok']
    bl=lambda l,w,y0,y1,ml,mw,n,ty=10: B(l,w,y0,y1,muur,ty,n,a=ml,b=mw) if A else B(w,l,y0,y1,muur,ty,n,a=mw,b=ml)
    dk=lambda l,w,y0,y1,ml,mw,dwars,sch: D(l,w,y0,y1,dak,muur,*((ml,mw) if A else (mw,ml)),(1 if dwars else 0) if A else (0 if dwars else 1),sch)
    if wn+4<d['wz']<62 and d['hz']>5 and d['hz']<g*.93: T.append(bl(L*.94,d['wz'],0,d['hz'],m,c,max(3,round(L/7)))); T.append(bl(L*.9,(wn+d['wz'])/2,d['hz'],min(g,d['hz']+3.2),m,c,1,12)); T[-1][1]=dak
    T.append(bl(L,wn,0,g,m,c,max(3,round(L/7)))); nb=3 if wn>24 else 2 if wn>18.5 else 1
    for i in range(nb): T.append(dk(L,wn/nb,g,nk,m,c+(i-(nb-1)/2)*wn/nb,0,0 if nb>1 else wn*.3))
    if 'dw' in d:
        l0,l1,w0,w1=d['dw']; l=l1-l0; w=w1-w0; h=g if nb==1 else g*.98
        if w<64: T.append(bl(l,w,0,h,(l0+l1)/2,(w0+w1)/2,2)); T.append(dk(w,l,h,nk,(l0+l1)/2,(w0+w1)/2,1,0))
    return T
def W(k,y,z):
    w=k['W']; hs=sorted(int(a) for a in w); y=min(max(round(y),hs[0]),hs[-1]); return w[str(y)]*(1 if z==4 else 1.0987 if z==8 else 1.0746)
def stap(k,rows,kr=None):   # rijen (y0,y1,zijden,kleur,type,vakken[,w0,w1]); breedte uit de hoogtekaart als die niet gegeven is
    T=[]
    for r in rows:
        y0,y1,z,kl,ty,n=r[:6]; dy=min(2,(y1-y0)/3); w0=r[6] if len(r)>6 else W(k,max(y0+dy,k['lijf']),z); w1=r[7] if len(r)>7 else min(w0,W(k,max(y1-dy,k['lijf']),z)) if len(r)<7 else w0
        T.append(N(z,w0,max(w1,.1),y0,y1,kl,ty,n))
        if kr is not None and y1-y0>7 and w1>4 and ty in(10,11): T.append(N(z,w1*1.09,w1*1.09,y1-.5,y1+.7,kr))
    return T
def rdp(P,e):
    if len(P)<3: return P
    (x0,y0),(x1,y1)=P[0],P[-1]; b=max(range(1,len(P)-1),key=lambda i:abs(P[i][1]-(y0+(y1-y0)*(P[i][0]-x0)/(x1-x0)))); d=abs(P[b][1]-(y0+(y1-y0)*(P[b][0]-x0)/(x1-x0)))
    return P if False else ([P[0],P[-1]] if d<e else rdp(P[:b+1],e)[:-1]+rdp(P[b:],e))
def auto(k,h,kt,ks,kr=ZAND,n=2,open_=False):
    w={int(a):b for a,b in k['W'].items()}; lijf=k['lijf']; top=max(w); w0=np.median([w[y] for y in range(lijf,min(lijf+4,top))]); hs=next((y for y in range(lijf,top) if w[y]<.8*w0),top)
    T=[]; m=hs*.52; wm=min(w0,max(w[int(max(m,lijf))],.9*w0)); T+=stap(k,[(0,m,4,kt,10,n,w0,wm),(m,hs,4,kt,10,n,wm*.97,min(wm*.97,w[hs-1]))],kr)
    P=rdp([(y,w[y]*1.0987) for y in range(hs,top+1)],.55); P[-1]=(h,.12)
    if P[0][0]>=h-3: return T
    for (a,wa),(b,wb) in zip(P,P[1:]):
        if b-a<1.5 and wb>wa*.6 and b<h: wb=wb
        T.append(N(8,wa,wb,a,b,ks if wa-wb>.3*(b-a) or wa<4 or not open_ else kt if not open_ else open_,11 if open_ and b-a>5 and wa>4.5 and wa-wb<.35*(b-a) else 12,1))
    return T
UIT=[]
def straal(T):
    r=0
    for p in T:
        m=p[6:]+[0]*8
        if p[0]==1: r=max(r,math.hypot(max(abs(m[4]+m[0]/2),abs(m[4]-m[0]/2)),max(abs(m[5]+m[1]/2),abs(m[5]-m[1]/2)))) if len(p)>10 else max(r,math.hypot(m[0],m[1])/2)
        elif p[0]>2: r=max(r,math.hypot(m[2],m[3])+m[0]/2)
    return r
def ids(pt):
    s=set()
    for x,y in pt:
        for f in bij(x,y,3) or []: s.add(f['properties']['identificatie'])
    return sorted(s)
def voeg(naam,stad,x,y,h,q,T,hb,vb,v=None,idpt=None):
    UIT.append(dict(n=naam,s=stad,x=f1(x),y=f1(y),h=h,q=f1(q),v=round(v or min(straal(T),40)),i=ids(idpt or [(x,y)]),t=T,hb=hb,vb=vb))
LK='Wikipedia, Lijst van hoogste kerktorens in Nederland'; AH='gemeten in de hoogtekaart AHN (PDOK)'
def kerk(sl,stad,h,rows=None,muur=BRUIN,dak=LEI,kt=BRUIN,ks=LEI,kr=ZAND,n=2,open_=False,extra=(),schip=True,naam=None,hb=None):
    k=zoek(sl); hh=h or round(max(int(a) for a in k['W'])+.4); T=stap(k,rows,kr) if rows else auto(k,hh,kt,ks,kr,n,open_); T+=list(extra); pts=[(k['X'],k['Y'])]
    if schip:
        d=schipmaat(k['X'],k['Y'],k['q'],min(k['W'].get(str(k['lijf']),12),16)) if schip is True else schip
        if d:
            T+=kerkschip(d,muur,dak); m=(d['lo']+d['hi'])/2; a,b=(m,d['as_']) if d['langs']=='a' else (d['as_'],m); c,s=math.cos(math.radians(k['q'])),math.sin(math.radians(k['q'])); pts.append((k['X']+a*c-b*s,k['Y']+a*s+b*c))
    voeg(naam or k['naam'],stad,k['X'],k['Y'],hh,k['q'],T,hb or (LK if h else AH),'breedte per hoogte, stand en kerkschip gemeten in de hoogtekaart AHN; vensters en kleur op het oog naar foto',idpt=pts)
    return UIT[-1]
def POL(o,pts,y0,kl,ty=12,n=1,y1=None):   # veelhoek met een eigen dakhoogte per hoek; pts in RD, tegen de klok in gezet
    q=[(p[0]-o[0],p[1]-o[1],p[2] if len(p)>2 else y1) for p in pts]; opp=sum(q[i-1][0]*q[i][1]-q[i][0]*q[i-1][1] for i in range(len(q)))
    if opp<0: q=q[::-1]
    return [-1,kl,ty,n,f1(y0),0]+[f1(v) for p in q for v in p]
def ab(o,q,p): c,s=math.cos(math.radians(q)),math.sin(math.radians(q)); x,y=p[0]-o[0],p[1]-o[1]; return x*c+y*s,-x*s+y*c
