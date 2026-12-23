# Lucht: HDR -> gecodeerde jpg (wortel, schaal S) voor de achtergrond, en een kleine .hdr-achtige jpg voor het licht
import numpy as np,os,sys
from PIL import Image
D=os.path.expanduser('~/lokaal/rekentrein-beeld'); U=os.path.join(os.path.dirname(__file__),'..','beeld')
def lees(p):
    f=open(p,'rb'); h=b''
    while True:
        l=f.readline()
        if l.startswith(b'-Y'): _,H,_,W=l.split(); break
    H,W=int(H),int(W); d=np.frombuffer(f.read(),np.uint8); i=0; o=np.zeros((H,W,4),np.uint8)
    for y in range(H):
        i+=4
        for c in range(4):
            x=0
            while x<W:
                n=int(d[i]); i+=1
                if n>128: n-=128; o[y,x:x+n,c]=d[i]; i+=1
                else: o[y,x:x+n,c]=d[i:i+n]; i+=n
                x+=n
    e=np.ldexp(1.0,o[...,3].astype(int)-136); return o[...,:3]*e[...,None]
a=lees(f'{D}/hdri/lucht_4k.hdr').astype(np.float32); H,W,_=a.shape
L=a.mean(2); k=np.unravel_index(L.argmax(),L.shape); print('zon: hoogte',90-k[0]/H*180,'u',k[1]/W,'max',L.max(),'mediaan boven',np.median(L[:H//2]),'horizon',a[int(H*.485)].mean(0),'top',a[int(H*.1)].mean(0))
S=4.0; c=(np.clip(a/S,0,1)**(1/2.2)*255+.5).astype(np.uint8)
Image.fromarray(c[:int(H*.53)]).save(f'{U}/lucht.jpg',quality=88); 
b=a.reshape(H//8,8,W//8,8,3).mean((1,3)); M=np.clip(b.max(2),1e-6,None); rgbm=np.clip(b/60,0,1); m=np.ceil(np.clip(np.sqrt(rgbm.max(2)),1/255,1)*255)/255
im=np.dstack([np.clip(np.sqrt(rgbm)/m[...,None],0,1)*255,m*255]); Image.fromarray((im+.5).astype(np.uint8),'RGBA').save(f'{U}/licht.png')
