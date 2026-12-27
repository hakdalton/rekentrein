import json,math,numpy as np
from maat import *
def med(v,p=50): return float(np.percentile(v,p)) if len(v) else 0
def schipmaat(E,N,q,wt,r=115,laag=9):
    """kerk rond de toren: geeft lijst van delen in het torenstelsel: middenschip, zijbeuken, dwarsschip"""
    a,E0,N1=vlak(E,N,r); a=a.copy(); mv=np.nanpercentile(a,4); z=np.nan_to_num(a-mv,nan=0)
    ny,nx=z.shape; ys,xs=np.mgrid[0:ny,0:nx]; X=E0+xs*.5+.25-E; Y=N1-ys*.5-.25-N; c,s=math.cos(math.radians(q)),math.sin(math.radians(q)); A=X*c+Y*s; B=-X*s+Y*c
    iy,ix=int((N1-N)/.5),int((E-E0)/.5); s0=z[iy-6:iy+7,ix-6:ix+7]; j=np.unravel_index(np.argmax(s0),s0.shape); iy,ix=iy-6+j[0],ix-6+j[1]
    # hoogte van het dak: grootste drempel waarbij het geheel nog lang is
    best=None
    for h in range(40,7,-1):
        k=kom(z>=h,iy,ix); aa,bb=A[k],B[k]
        if len(aa)<20: continue
        la,lb=np.percentile(aa,99)-np.percentile(aa,1),np.percentile(bb,99)-np.percentile(bb,1)
        if max(la,lb)>max(wt*2.1,30): best=(h,la,lb,k); break
    if not best: return None
    h,la,lb,k=best; langs='a' if la>=lb else 'b'; L,W=(A,B) if langs=='a' else (B,A)
    h2=max(laag,h*.62); k=kom(z>=h2,iy,ix); tor=(np.abs(A)<wt/2+1.5)&(np.abs(B)<wt/2+1.5); m=k&~tor; l=L[m]; w=W[m]; zz=z[m]
    lo,hi=np.percentile(l,.7),np.percentile(l,99.3); mid=0
    # nok en as: per plak van 2 m het hoogste punt
    R=[];C=[]
    for u in np.arange(lo,hi,2):
        q_=(l>=u)&(l<u+2)
        if q_.sum()<10: continue
        r90=np.percentile(zz[q_],97); R.append((u,r90)); C.append(med(w[q_&(zz>r90-2.5)]))
    nok=med([r for u,r in R if r<h+14],60); as_=med(C)
    B1=[]
    for u in np.arange(lo,hi,2):
        q_=(l>=u)&(l<u+2)&(zz>nok*.66)
        B1.append((u,np.ptp(w[q_]) if q_.sum()>8 else 0, np.percentile(w[q_],2) if q_.sum()>8 else 0, np.percentile(w[q_],98) if q_.sum()>8 else 0))
    wn=med([b for u,b,_,_ in B1 if b>4],35); tr=[(u,b,x,y) for u,b,x,y in B1 if b>wn*1.45+3]
    goot=med(zz[(np.abs(w-as_)>wn/2-1.6)&(np.abs(w-as_)<wn/2-.2)],55); goot=min(goot,nok*.9)
    kk=kom(z>=max(6,.24*nok),iy,ix)&~tor; B2=[]
    for u in np.arange(lo,hi,2):
        q_=kk&(L>=u)&(L<u+2)&(np.abs(W)<60); 
        if q_.sum()>8: B2.append(np.ptp(W[q_]))
    wz=med(B2,45); hz=med(z[kk&(np.abs(W-as_)>wn/2+1.5)&(np.abs(W-as_)<max(wn/2+3,wz/2-1))&(L>lo)&(L<hi)],50)
    d=dict(langs=langs,lo=round(float(lo),1),hi=round(float(hi),1),as_=round(as_,1),nok=round(nok,1),goot=round(goot,1),wn=round(wn,1),wz=round(wz,1),hz=round(hz,1))
    if tr:
        us=[t[0] for t in tr]; # grootste aaneengesloten groep
        g=[[us[0]]]
        for u in us[1:]: (g[-1].append(u) if u-g[-1][-1]<=4 else g.append([u]))
        g=max(g,key=len); 
        if 5<=g[-1]-g[0]+2<=30:
            t=[x for x in tr if g[0]<=x[0]<=g[-1]]; d['dw']=[round(float(g[0]),1),round(float(g[-1]+2),1),round(med([x[2] for x in t]),1),round(med([x[3] for x in t]),1)]
    return d
if __name__=='__main__':
    K=json.load(open('kerken2.json')); uit={}
    for k in K:
        wt=k['W'].get(str(k['lijf']),12); d=schipmaat(k['X'],k['Y'],k['q'],min(wt,16)); uit[k['code']+' '+k['naam']]=d; print(k['code'],k['naam'][:24],'q%d'%k['q'],d)
    json.dump(uit,open('schepen.json','w'))
