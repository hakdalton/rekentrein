# alle panden > 38 m binnen 3 km van een station, met de vorm van het grondvlak (3DBAG)
import json,subprocess,time,math
from concurrent.futures import ThreadPoolExecutor
st=json.load(open('stations.json')); tegels=set()
for c,n,x,y,t in st:
    for dx in (-2800,0,2800):
        for dy in (-2800,0,2800): tegels.add((int((x+dx)//4000),int((y+dy)//4000)))
P={}
def haal(t):
    a,b=t; q=['service=WFS','version=2.0.0','request=GetFeature','outputFormat=application/json','srsName=EPSG:28992','typeNames=BAG3D:lod13','count=5000','propertyName=identificatie,b3_z_dak_70p,b3_z_max,b3_z_maaiveld,b3_h_gebouw,oorspronkelijkbouwjaar,b3_opp_grond,geom',f'CQL_FILTER=BBOX(geom,{a*4000},{b*4000},{a*4000+4000},{b*4000+4000}) AND b3_h_gebouw>38']
    for i in range(4):
        o=subprocess.run(['curl','-s','-m','120','-A','treinspel-omgeving/1.0','-G','https://api.3dbag.nl/latest/wfs']+sum([['--data-urlencode',x] for x in q],[]),capture_output=True).stdout
        try: return json.loads(o)['features']
        except Exception: time.sleep(3)
    return None
mis=0
def rect(pts):
    best=None
    for i in range(len(pts)-1):
        dx,dy=pts[i+1][0]-pts[i][0],pts[i+1][1]-pts[i][1]; l=math.hypot(dx,dy)
        if l<2: continue
        ux,uy=dx/l,dy/l; a=[p[0]*ux+p[1]*uy for p in pts]; b=[-p[0]*uy+p[1]*ux for p in pts]; w,h=max(a)-min(a),max(b)-min(b)
        if best is None or w*h<best[0]:
            ca,cb=(max(a)+min(a))/2,(max(b)+min(b))/2; best=(w*h,ca*ux-cb*uy,ca*uy+cb*ux,w,h,math.degrees(math.atan2(uy,ux)))
    return best
def opp(p): return abs(sum(p[i][0]*p[i+1][1]-p[i+1][0]*p[i][1] for i in range(len(p)-1)))/2
T9=sorted(tegels); n9=0
with ThreadPoolExecutor(4) as ex:
    for fs in ex.map(haal,T9):
        n9+=1
        if n9%100==0: print(n9,len(P),mis,flush=True)
        if fs is None: mis+=1; continue
        for f in fs:
            p=f['properties']; g=f.get('geometry'); 
            if not g: continue
            polys=[g['coordinates']] if g['type']=='Polygon' else g['coordinates']
            mv=p.get('b3_z_maaiveld') or 0; h7=(p.get('b3_z_dak_70p') or 0)-mv; hm=(p.get('b3_z_max') or 0)-mv
            for po in polys:
                r=[q[:2] for q in po[0]]; R=rect(r)
                if not R: continue
                P.setdefault(p['identificatie'],{'jr':p['oorspronkelijkbouwjaar'],'max':round(hm,1),'d':[]})['d'].append([round(h7,1)]+[round(v,1) for v in R[1:]]+[round(opp(r))])
json.dump(P,open('flats.json','w')); print(len(P),'panden, gemist',mis)
