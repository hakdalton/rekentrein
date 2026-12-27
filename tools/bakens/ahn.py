import subprocess,io,os,hashlib
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
os.makedirs('ahn',exist_ok=True)
def vlak(E,N,r,laag='dsm_05m',stap=None):
    E0,E1,N0,N1=round(E-r),round(E+r),round(N-r),round(N+r)
    f=f'ahn/{laag}_{E0}_{N0}_{r}.npy'
    if os.path.exists(f): return np.load(f),E0,N1
    u=f'https://service.pdok.nl/rws/ahn/wcs/v1_0?SERVICE=WCS&VERSION=2.0.1&REQUEST=GetCoverage&COVERAGEID={laag}&FORMAT=image/tiff&SUBSET=x({E0},{E1})&SUBSET=y({N0},{N1})'
    for i in range(3):
        o=subprocess.run(['curl','-s','-m','90','-A','treinspel-omgeving/1.0',u],capture_output=True).stdout
        try:
            a=np.array(Image.open(io.BytesIO(o))).astype('float32'); a[(a>1e5)|(a<-1e3)]=np.nan; np.save(f,a); return a,E0,N1
        except Exception as e: err=(e,o[:200])
    print('mis',err); return None,E0,N1
if __name__=='__main__':
    a,E0,N1=vlak(136975,455890,60)
    print(a.shape,np.nanmax(a),np.nanmin(a),np.isnan(a).mean()); i=np.nanargmax(a); y,x=divmod(i,a.shape[1]); print(E0+x*.5,N1-y*.5)
