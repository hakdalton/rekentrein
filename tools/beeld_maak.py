# Zet alle bronbeelden om naar rekentrein/beeld (groot) en beeld/klein (telefoon)
import os,math,random
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
D=os.path.expanduser('~/lokaal/rekentrein-beeld'); U=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','beeld'); os.makedirs(U+'/klein',exist_ok=True)
def uit(im,naam,groot=1024,klein=512,q=82):
    e=naam.split('.')[-1]; k=dict(quality=q); 
    if e=='webp': k=dict(quality=q,method=6,alpha_quality=85)
    r=im.size[1]/im.size[0]
    im.resize((groot,round(groot*r)),Image.LANCZOS).save(f'{U}/{naam}',**k); im.resize((klein,round(klein*r)),Image.LANCZOS).save(f'{U}/klein/{naam}',**k)
def tex(n,s='Diffuse'): return Image.open(f'{D}/tex/{n}_{s}.jpg').convert('RGB')
def toon(im,gem,sat=1.,con=1.):   # zelfde detail, andere gemiddelde kleur (0-255)
    a=np.asarray(im).astype(float); g=a.mean(2,keepdims=True); a=g+(a-g)*sat; m=a.mean((0,1)); return Image.fromarray(np.clip((a-m)*con*(np.array(gem)/m)+np.array(gem),0,255).astype(np.uint8))
print({n:np.asarray(Image.open(f'{D}/uit/{n}.png').convert('RGB')).mean((0,1)).round() for n in('grasvlak','ballast_kleur')})
def vlakker(im):   # vlekken eruit, zodat herhaling niet opvalt
    a=np.asarray(im).astype(float); t=Image.fromarray(np.tile(a,(3,3,1)).astype(np.uint8)).filter(ImageFilter.GaussianBlur(28)); n=a.shape[0]; b=np.asarray(t).astype(float)[n:2*n,n:2*n]
    return Image.fromarray(np.clip(a/np.maximum(b,1)*a.mean((0,1)),0,255).astype(np.uint8))
uit(toon(vlakker(Image.open(f'{D}/uit/grasvlak.png').convert('RGB')),(92,112,52),.9,.9),'gras.jpg')
uit(toon(Image.open(f'{D}/uit/ballast_kleur.png').convert('RGB'),(118,111,103),1,1.05),'ballast.jpg',q=85); uit(Image.open(f'{D}/uit/ballast_normaal.png').convert('RGB'),'ballast_n.jpg',q=85)
uit(toon(tex('concrete_floor_worn_001'),(150,147,140),.2,1.5),'beton.jpg',512,256); uit(toon(tex('asphalt_02'),(88,88,90)),'asfalt.jpg',512,256)
uit(toon(tex('large_square_pattern_01'),(140,137,130)),'tegel.jpg',512,256); uit(tex('large_square_pattern_01','nor_gl'),'tegel_n.jpg',512,256)
uit(toon(tex('brown_mud_03'),(112,90,66)),'akker.jpg',512,256); uit(toon(tex('clay_roof_tiles_02'),(138,78,55),.7),'pan_rood.jpg',1024,512); uit(toon(tex('grey_roof_tiles_02'),(84,86,90)),'pan_grijs.jpg',512,256)
uit(tex('clay_roof_tiles_02','nor_gl'),'pan_n.jpg',512,256); uit(toon(tex('red_brick_03'),(140,88,70)),'steen.jpg',1024,512); uit(tex('red_brick_03','nor_gl'),'steen_n.jpg',1024,512)
uit(toon(tex('rust_coarse_01'),(96,66,48),.8),'roest.jpg',512,256)
# waas: tegelbare ruis (macrovariatie)
rs=np.random.RandomState(5); n=256; f=np.fft.fftfreq(n)*n; k=np.sqrt(f[:,None]**2+f[None]**2); k[0,0]=1
def ruis(p,s):
    a=np.real(np.fft.ifft2(np.fft.fft2(np.random.RandomState(s).randn(n,n))*k**-p)); a=(a-a.mean())/a.std(); return np.clip(128+a*46,0,255)
Image.fromarray(np.dstack([ruis(1.6,1),ruis(1.1,2),ruis(1.9,3)]).astype(np.uint8)).save(f'{U}/ruis.png'); Image.open(f'{U}/ruis.png').save(f'{U}/klein/ruis.png')
# gevels: baksteenfoto met kozijnen; G=ruwheid B=metaal (spiegelend glas)
def gevel(naam,ramen,deur,steen,px=1024,kozijn=(236,233,224)):
    im=Image.new('RGB',(px,px)); s=steen.resize((px//2,px//2),Image.LANCZOS)
    for x in(0,1):
        for y in(0,1): im.paste(s,(x*px//2,y*px//2))
    orm=Image.new('RGB',(px,px),(255,225,0)); d=ImageDraw.Draw(im,'RGBA'); o=ImageDraw.Draw(orm); r=random.Random(naam)
    def glas(x,y,w,h):
        g=Image.new('RGB',(w,h)); gd=ImageDraw.Draw(g)
        for i in range(h): t=i/h; gd.line([(0,i),(w,i)],fill=tuple(int(a+(b-a)*t) for a,b in zip((120,135,150),(58,66,74))))
        if r.random()<.75:   # gordijnen of vitrage
            b=int(w*r.uniform(.12,.3)); c=r.choice([(205,200,190),(170,160,150),(225,222,214)])
            for q in range(0,b,6): gd.rectangle([q,0,q+3,h],fill=c); gd.rectangle([w-q-3,0,w-q,h],fill=c)
        im.paste(g.filter(ImageFilter.GaussianBlur(1)),(x,y)); o.rectangle([x,y,x+w,y+h],fill=(255,22,190))
    for (x,y,w,h,n) in ramen:
        d.rectangle([x-14,y-30,x+w+14,y-12],fill=(120,70,55,150)); d.rectangle([x-16,y+h+12,x+w+16,y+h+24],fill=(150,148,142,255)); d.rectangle([x-12,y-12,x+w+12,y+h+12],fill=kozijn); o.rectangle([x-12,y-12,x+w+12,y+h+12],fill=(255,120,0))
        d.rectangle([x-12,y+h+24,x+w+12,y+h+34],fill=(0,0,0,70)); b=(w-(n-1)*12)//n
        for i in range(n):
            glas(x+i*(b+12),y,b,h); d.rectangle([x+i*(b+12),y,x+i*(b+12)+b,y+8],fill=(0,0,0,90))
    if deur:
        x,y,w,h,k=deur; d.rectangle([x-14,y-14,x+w+14,y+h],fill=kozijn); d.rectangle([x,y,x+w,y+h],fill=k); glas(x+24,y+34,w-48,int(h*.3)); d.rectangle([x+w-26,y+int(h*.52),x+w-12,y+int(h*.56)],fill=(190,190,190)); o.rectangle([x,y+int(h*.42),x+w,y+h],fill=(255,110,0))
    uit(im,naam+'.jpg',1024,512); uit(orm,naam+'_orm.jpg',512,256)
S=Image.open(f'{U}/steen.jpg')
gevel('gevel',[(110,120,330,270,2),(610,120,300,270,2),(100,610,390,290,3)],(650,560,190,464,(34,66,72)),S)
# kantoor: betonnen banden met strokenramen, 4 x 3,5 m
px=512; im=Image.new('RGB',(px,px)); b=toon(tex('concrete_floor_worn_001'),(196,192,184),.15,1.3).resize((px,px)); im.paste(b); d=ImageDraw.Draw(im); orm=Image.new('RGB',(px,px),(255,215,0)); o=ImageDraw.Draw(orm)
for i in range(4):
    x=i*128+6
    for y in range(120,390): t=(y-120)/270; d.line([(x,y),(x+116,y)],fill=tuple(int(a+(c-a)*t) for a,c in zip((128,146,162),(66,78,90))))
    if i in(1,2): d.rectangle([x,120,x+116,120+40+i*30],fill=(206,206,200))
    d.rectangle([x-6,116,x-1,394],fill=(70,74,80)); d.rectangle([x,250,x+116,254],fill=(70,74,80)); o.rectangle([x,120,x+116,390],fill=(255,18,200))
d.rectangle([0,390,px,400],fill=(120,118,112)); d.rectangle([0,112,px,120],fill=(84,86,90)); uit(im,'kantoor.jpg',512,256); uit(orm,'kantoor_orm.jpg',512,256)
# bomen: atlas 8 kijkrichtingen x 2 soorten; kleur uitgesmeerd onder de randen
def smeer(im):
    a=np.asarray(im).astype(float)/255; al=a[...,3:]; rgb=a[...,:3]*(al>.05); w=(al>.05)*al; res,ww=rgb*al,w.copy()
    for rr in(2,6,18,60):
        f=lambda z:np.asarray(Image.fromarray((np.clip(z,0,1)*255).astype(np.uint8)).filter(ImageFilter.BoxBlur(rr))).astype(float)/255
        q=np.dstack([f(rgb[...,i]*al[...,0]) for i in range(3)]); qw=f(al[...,0])[...,None]; m=ww<.05; res=np.where(m,q,res); ww=np.where(m,qw,ww)
    c=np.where(ww>1e-4,res/np.maximum(ww,1e-4),.2); return Image.fromarray((np.clip(np.dstack([c,al]),0,1)*255).astype(np.uint8),'RGBA')
at=Image.new('RGBA',(4096,1536))
for j,p in enumerate(['tree_small_02_boom','tree_small_02_populier','tree_small_02_struik']):
    for i in range(8): at.paste(smeer(Image.open(f'{D}/uit/{p}_{i}.png')),(i*512,j*512))
uit(at,'boom.webp',4096,2048,q=72)
g=Image.new('RGBA',(768,1408)); y=0
for n,h in(('riet',768),('hoog',384),('kort',256)): g.paste(smeer(Image.open(f'{D}/uit/gras_{n}.png')),(0,y)); y+=h
uit(g,'spriet.webp',768,512,q=78)
for n in('lucht.jpg','licht.png'):
    i=Image.open(f'{U}/{n}'); 
    if n=='lucht.jpg': i.resize((2048,i.size[1]//2),Image.LANCZOS).save(f'{U}/klein/{n}',quality=88)
    else: i.save(f'{U}/klein/{n}')
# reizigers (12 rijen x 8 kanten) en dieren (4 rijen x 8 kanten), zie beeld_figuren.py
at=Image.new('RGBA',(1280,3840))
for j in range(12):
    for i in range(8): at.paste(smeer(Image.open(f'{D}/uit/mens{j}_{i}.png')),(i*160,j*320))
uit(at,'mens.webp',1280,640,q=80)
at=Image.new('RGBA',(2048,1024))
for j in range(4):
    for i in range(8): at.paste(smeer(Image.open(f'{D}/uit/dier{j}_{i}.png').resize((256,256))),(i*256,j*256))
uit(at,'dier.webp',2048,1024,q=78)
