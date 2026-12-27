# breedte per hoogte, stand van de toren en het schip uit de AHN (0,5 m)
import numpy as np, math, json
from ahn import vlak
def kom(m,iy,ix):
    k=np.zeros_like(m); k[iy,ix]=m[iy,ix]
    while True:
        g=k.copy(); g[1:]|=k[:-1]; g[:-1]|=k[1:]; g[:,1:]|=k[:,:-1]; g[:,:-1]|=k[:,1:]; g&=m
        if g.sum()==k.sum(): return k
        k=g
def meet(px,py,r=70,basis=.45):
    a,E0,N1=vlak(px,py,r); 
    a=a.copy(); mv=np.nanpercentile(a,4); z=np.nan_to_num(a-mv,nan=0)
    iy,ix=int((N1-py)/.5),int((px-E0)/.5)
    s=z[max(0,iy-8):iy+9,max(0,ix-8):ix+9]; jy,jx=np.unravel_index(np.argmax(s),s.shape); iy,ix=max(0,iy-8)+jy,max(0,ix-8)+jx; top=float(z[iy,ix])
    W={}; C={}
    for h in range(4,int(top)+1):
        ys,xs=np.nonzero(kom(z>=h,iy,ix)); W[h]=round(math.sqrt(len(ys)*.25),1); C[h]=(E0+xs.mean()*.5+.25,N1-ys.mean()*.5-.25,ys,xs)
    return dict(top=top,mv=float(mv),W=W,C=C,z=z,E0=E0,N1=N1,iy=iy,ix=ix)
def stand(ys,xs):   # hoek (graden vanaf oost, tegen de klok) van de kleinste omhullende rechthoek
    X,Y=xs*.5,-ys*.5; best=None
    for g in np.arange(0,90,1.0):
        c,s=math.cos(math.radians(g)),math.sin(math.radians(g)); a,b=X*c+Y*s,-X*s+Y*c; w,d=np.percentile(a,99)-np.percentile(a,1),np.percentile(b,99)-np.percentile(b,1)
        if best is None or w*d<best[0]: best=(w*d,g,w,d)
    return best[1:]
def schip(m,h,q,E,N):   # deel boven h m dat aan de toren vastzit, in het assenstelsel van de toren
    ys,xs=np.nonzero(kom(m['z']>=h,m['iy'],m['ix'])); X=m['E0']+xs*.5+.25-E; Y=m['N1']-ys*.5-.25-N; c,s=math.cos(math.radians(q)),math.sin(math.radians(q))
    return X*c+Y*s,-X*s+Y*c,m['z'][ys,xs]
