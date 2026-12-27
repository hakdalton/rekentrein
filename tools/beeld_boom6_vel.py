# Beeldvel van zes rijen: eik, populier, struik (uit het oude vel), knotwilg, berk, grove den. Gebruik: beeld_boom6_vel.py <map met renders>
import sys,os,ast
from PIL import Image
U=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','beeld'); M=sys.argv[1]
b=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'beeld_maak.py')).read(); i=b.index('def smeer(im):'); import numpy as np; from PIL import ImageFilter; exec(b[i:b.index("at=Image.new('RGBA',(4096,1536))")])
def dekking(im,f,g):   # ijle kronen iets dichter, anders lossen ze op afstand op (het spel laat alles onder .36 weg)
    a=np.asarray(im).astype(float); a[...,:3]=255*(1-(1-np.clip(a[...,:3]/255,0,1))**g); a[...,3]=np.clip(a[...,3]*f,0,255); return Image.fromarray(a.astype(np.uint8),'RGBA')
at=Image.new('RGBA',(4096,3072)); at.paste(Image.open(f'{U}/boom.webp').convert('RGBA').crop((0,1024,4096,1536)),(0,1024))
G=dict(eik=1.22,populier=1.14,wilg=1.10,berk=1.02,den=1.18)   # lichter in het spel, met het oog afgesteld naast struik en gras
F=dict(eik=1.1,populier=1.15,wilg=1.15,berk=1.3,den=1.1)
for j,p in ((0,'eik'),(1,'populier'),(3,'wilg'),(4,'berk'),(5,'den')):
    for i in range(8): at.paste(dekking(smeer(Image.open(f'{M}/{p}_{i}.png').convert('RGBA')),F[p],np.array([.98,1.,.98])*G[p] if p=='eik' else G[p]),(i*512,j*512))
at.save(f'{U}/boom6.webp',quality=72,method=6,alpha_quality=85); at.resize((2048,1536),Image.LANCZOS).save(f'{U}/klein/boom6.webp',quality=72,method=6,alpha_quality=85)
print([os.path.getsize(f'{U}/{x}boom6.webp') for x in ('','klein/')])
# dekking per verkleining: hoeveel van het silhouet blijft staan bij de grens van het spel
for j,p in enumerate(('eik','populier','struik','wilg','berk','den')):
    v=at.crop((0,j*512,512,j*512+512)).split()[3]; print(p,[round(float((np.asarray(v.resize((k,k),Image.BOX))>92).mean()),3) for k in (512,128,64,32,16)])
