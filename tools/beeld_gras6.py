# Maakt beeld/gras6.jpg uit beeld/gras.jpg: kale lichte vlekken weg en pollen op twee maten erin, naadloos te herhalen.
# gebruik: python3 maak_gras6.py <map met beeld/>      (Poly Haven en Blender als bron, zie gras.jpg)
import sys, numpy as np
from PIL import Image, ImageFilter
D=sys.argv[1]; a=np.asarray(Image.open(D+'/gras.jpg').convert('RGB')).astype(np.float32)/255; n=a.shape[0]
def waas(x, r):   # vervagen met omloop
    f=np.fft.fftfreq(n); g=np.exp(-2*(np.pi*r)**2*(f[:,None]**2+f[None,:]**2)); return np.real(np.fft.ifft2(np.fft.fft2(x)*g))
lum=a@np.array([.3,.59,.11],np.float32); fijn=np.abs(lum-waas(lum,2.)); ruw=waas(fijn,9.); hel=waas(lum,9.)
kaal=np.clip((np.median(ruw)*.86-ruw)/(np.median(ruw)*.25),0,1)*1.; kaal=np.maximum(kaal,np.clip((hel-np.median(hel)-.022)/.03,0,1)); kaal=np.clip(waas(np.clip(kaal*1.6,0,1),7.)*1.5,0,1)
print('kaal deel %.3f'%kaal.mean())
for (dx,dy) in ((311,173),(517,641),(149,803),(701,397)):   # vul met gras van een andere plek in hetzelfde beeld
    b=np.roll(a,(dy,dx),(0,1)); kb=np.roll(kaal,(dy,dx),(0,1)); w=(kaal*(1-kb))[...,None]; a=a*(1-w)+b*w; kaal=kaal*kb
print('over %.4f'%kaal.mean())
r=np.random.default_rng(20)
def ruis(golf, breed=.35):   # ruis met een vaste golflengte in beeldpunten, naadloos
    f=np.sqrt(np.fft.fftfreq(n)[:,None]**2+np.fft.fftfreq(n)[None,:]**2)*golf; g=np.exp(-((np.log(np.maximum(f,1e-6)))/breed)**2); x=np.real(np.fft.ifft2(np.fft.fft2(r.standard_normal((n,n)))*g)); return x/x.std()
gr=waas(a[...,0]*.3+a[...,1]*.59+a[...,2]*.11,60.); a=a*(gr.mean()/gr)[...,None]   # gelijke helderheid over het hele beeld
p=ruis(46,.4)*.6+ruis(110,.4)*.55; p=np.tanh(p*.9); q=ruis(150,.4)*.7+ruis(60,.4)*.4; q=np.tanh(q*.8)
f=1+.15*p; kl=np.stack([1+.055*q, 1+.012*q, 1-.045*q],-1)
b=a*f[...,None]*kl; b=(b-b.mean((0,1)))*1.12+a.mean((0,1)); b=np.clip(b,0,1)
print('gemiddeld oud', (np.asarray(Image.open(D+'/gras.jpg').convert('RGB')).mean((0,1))).round(1), 'nieuw', (b.mean((0,1))*255).round(1))
im=Image.fromarray((b*255+.5).astype(np.uint8)); im.save(D+'/gras6.jpg',quality=84,optimize=True,progressive=True); im.resize((512,512),Image.LANCZOS).save(D+'/klein/gras6.jpg',quality=82,optimize=True,progressive=True)
