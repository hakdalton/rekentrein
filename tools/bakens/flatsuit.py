import json,math
from collections import defaultdict,Counter
import hoog_spec, maak
P=json.load(open('flats.json')); st=json.load(open('stations.json')); net=json.load(open('netwerkT.json'))
weg={i for u in maak.UIT for i in u['i']}; bak=[(u['x'],u['y'],u['v']) for u in maak.UIT]
SG=defaultdict(list)
for r in net['lijnen']:
    x=y=0; pts=[]
    for i in range(3,len(r),2): x+=r[i]; y+=r[i+1]; pts.append((x,y))
    for a,b in zip(pts,pts[1:]):
        l=math.hypot(b[0]-a[0],b[1]-a[1]); n=max(1,int(l//50))
        for k in range(n+1): p=(a[0]+(b[0]-a[0])*k/n,a[1]+(b[1]-a[1])*k/n); SG[(int(p[0]//500),int(p[1]//500))].append(p)
def spoor(x,y,m=1500):
    d=m
    for i in range(-3,4):
        for j in range(-3,4):
            for p in SG[(int(x//500)+i,int(y//500)+j)]: d=min(d,math.hypot(p[0]-x,p[1]-y))
    return d
U=[];C=Counter()
for id,v in P.items():
    if id in weg: C['eigen vorm']+=1; continue
    top=max(d[0] for d in v['d']); keus=[]; 
    if v['max']>top*1.6+8 and top<45: continue
    for d in sorted(v['d'],key=lambda d:-d[0]*d[6]):
        h,x,y,l,w,q,o=d
        if h<46 or o<110 or h<top*.6 or min(l,w)<7: continue
        if o<l*w*.72: 
            if l>w: w=max(9,o/l)
            else: l=max(9,o/w)
        if any(math.hypot(k[1]-x,k[2]-y)<max(6,(min(k[3],k[4])+min(l,w))*.4) for k in keus): continue
        keus.append((h,x,y,l,w,q,o)); 
        if len(keus)==2: break
    for h,x,y,l,w,q,o in keus:
        if any(abs(x-a)<r and abs(y-b)<r for a,b,r in bak): C['bij baken']+=1; continue
        ds=spoor(x,y); s=min(max(abs(q[2]-x),abs(q[3]-y)) for q in st); s2=min(math.hypot(q[2]-x,q[3]-y) for q in st)
        if ds>=1500: C['ver van spoor']+=1; continue
        bij=1 if ds<340+math.hypot(l,w)/2 or s<640 else 0
        if bij and h<62: C['al in het spel']+=1; continue
        if ds>h*22: C['niet te zien']+=1; continue
        jr=v['jr'] or 1970; sl=max(l,w)/min(l,w)
        # soort en kleur: alleen het bouwjaar en het grondvlak zijn bekend, de gevel is een keuze
        z=int(id[-3:]); wn=(l<30 and w<30)
        if jr<1985: ty,kl=((1 if sl>2.2 else 0),[21,22,16,18][z%4])
        elif jr<2000: ty,kl=((2,[23,22,10,24][z%4]) if o>620 else (0,[21,22,24,16][z%4]))
        else: ty,kl=((3 if z%3==0 else 2,[23,10,24,16][z%4]) if o>760 else (0,[22,24,16,3,21,10][z%6]))
        U.append((h,[round(x),round(y),round(l),round(w),round(q)%180,round(h),ty,kl,bij])); C['bij' if bij else 'nieuw']+=1
F=[v for h,r in sorted(U,key=lambda u:-u[0]) for v in r]; json.dump(F,open('flats_uit.json','w')); print(C,len(F)//9,len(json.dumps(F,separators=(',',':'))))
print(Counter(r[6] for h,r in U),Counter(r[7] for h,r in U))
