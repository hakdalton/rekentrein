from maak import *
from kerken_spec import UIT
BG='3DBAG (hoogte) en grondvlak uit 3DBAG'; OG='verdeling en kleur van de gevel op het oog naar foto'
def g(naam,stad,o,h,q,T,hb,vb=OG,v=None,idpt=None): voeg(naam,stad,o[0],o[1],h,q,T,hb,'grondvlak uit 3DBAG of AHN; '+vb,v or min(straal(T) or 20,45),idpt)
WP=lambda s:'Wikipedia (%s)'%s
# Amsterdam
o=(122962,484233); g('Rembrandttoren','Amsterdam',o,150,18,[B(26,22,0,112,23,2),B(10,17,0,120,23,2,a=-13,b=6),B(22,19,112,126,23,2),B(17,15,126,135,WIT,9),N(6,2.4,.8,135,150,WIT)],WP('Rembrandttoren: 150 m met een mast van 15 m'),v=22)
o=(121972.6,488554.5); k=35; T=[B(27,27,10,72,DONKER,2),B(18,18,0,10,WIT,3),B(29,29,72,74.5,WIT)]
for i in(-1,1):
    for j in(-1,1): T.append(BALK((i*13,j*13,0),(i*7,j*7,10.5),2.6,2.6,WIT))
c=[(o[0]+15.5*1.414*math.cos(math.radians(-6+45+90*i)),o[1]+15.5*1.414*math.sin(math.radians(-6+45+90*i))) for i in range(4)]
P=POL(o,c,75.5,WIT,3,1,82); 
def draai(P,q):   # veelhoek naar het gedraaide assenstelsel
    c_,s_=math.cos(math.radians(q)),math.sin(math.radians(q)); r=P[:6]
    for i in range(6,len(P),3): x,y=P[i],P[i+1]; r+=[f1(x*c_+y*s_),f1(-x*s_+y*c_),P[i+2]]
    return r
T+=[B(20,20,74.5,75.5,DONKER),draai(P,k),B(12,14,82,86,WIT),N(4,3,1.6,86,100,WIT)]
g("Toren aan het IJ (voormalig kantoor, gedraaide kop)",'Amsterdam',o,100,k,T,WP("A'DAM Toren: 100 m"),v=20)
o=(121890,488608); px=lambda a,b:(121820+(a-1260)*.381,488683-b*.381)
T=[POL(o,[(*px(1310,70),14),(*px(1390,68),15),(*px(1450,138),19),(*px(1600,215),25),(*px(1598,268),25),(*px(1400,245),13),(*px(1350,243),6)],4.5,WIT),POL(o,[(*px(1325,90),4.6),(*px(1385,85),4.6),(*px(1440,150),4.6),(*px(1520,205),4.6),(*px(1500,240),4.6),(*px(1360,230),4.6)],0,GLAS,3)]
g('Filmmuseum aan het IJ','Amsterdam',o,25,0,T,AH,v=42,idpt=[(121919,488600),(121878,488619)])
o=(121906.9,487722.2); q=-61; t1,t2=ab(o,q,(121884.8,487745.2)),ab(o,q,(121900.2,487751.2)); m=((t1[0]+t2[0])/2,(t1[1]+t2[1])/2)
T=[B(44,15,0,21,BRUIN,10,6,a=m[0]*.5,b=m[1]*.6),D(44,15,21,31,LEI,BRUIN,m[0]*.5,m[1]*.6),B(15,34,0,21,BRUIN,10,3),D(34,15,21,31,LEI,BRUIN,0,0,1),N(8,15,15,20,33,BRUIN,10,1),N(8,13.6,13.4,33,41,ZAND,11,1),N(8,14.4,11,41,46,LEI),N(8,11,4,46,50.5,LEI),N(8,3.6,3.4,50.5,54.5,ZAND,11,1),N(8,4,.2,54.5,59.1,LEI)]
for t in(t1,t2): T+=[N(4,6.6,6.4,0,33,BRUIN,10,1,*t),N(8,5.6,5.2,33,40,ZAND,11,1,*t),N(8,6,1.6,40,44.5,LEI,12,1,*t),N(8,1.6,.1,44.5,49.4,LEI,12,1,*t)]
g('Sint-Nicolaasbasiliek','Amsterdam',o,59.1,q,T,AH,v=26,idpt=[(121906.9,487722.2)])
# Den Haag
o=(81977,455236); g('Hoftoren','Den Haag',o,142,0,[POL(o,[(81952.6,455255.7,126),(81960,455238.5,118),(81970.6,455221.3,107),(81987.8,455214.2,98),(81997.8,455221.3,96),(81994.9,455234.2,102),(81970.6,455254.2,122)],0,GLAS,3),POL(o,[(81995,455304),(82003.5,455307),(82016.5,455278.5),(82009,455263),(81995,455290)],0,24,2,1,64),POL(o,[(82009,455263),(82016.5,455278.5),(82035,455247),(82000,455227),(81995,455234)],0,24,2,1,64),BALK((-22,19,120),(-20,17,141.9),1.6,.5,WIT),BALK((-14,17,118),(-20,17,141.9),.6,.5,WIT),BALK((-18,4,115),(-20,17,141.9),.6,.5,WIT)],'3DBAG (hoogste punt 141,9 m)',v=24,idpt=[(81977,455236)])
o=(81985,455100); g('Ministerietoren noord','Den Haag',o,146.8,0,[POL(o,[(81987.2,455125.7),(82017.2,455085.7),(81995.8,455080),(81954.3,455101.4)],0,24,2,1,146.8),POL(o,[(82012,455078.5),(82029,455085.6),(82043,455070),(82010.6,455045.6),(82002,455060)],0,GLAS,3,1,45)],'3DBAG (hoogste punt 146,8 m)',v=26,idpt=[(81984.6,455095)])
o=(81973,455052); g('Ministerietoren zuid','Den Haag',o,146.5,0,[POL(o,[(81975.8,455074.8),(81998.6,455045.6),(81977.2,455028.5),(81940.6,455062.8)],0,24,2,1,146.5)],'3DBAG (hoogste punt 146,5 m)',v=26)
o=(81890.7,455231); g('Toren met groene kroon','Den Haag',o,88,38,[N(8,27.6,27.6,0,70,BAK,2),N(8,28.4,24.5,70,78,KOPER,10,1),N(8,24.5,16,78,84,KOPER,10,1),N(8,16,5,84,88,KOPER)],WP('Zurichtoren: 88 m'),v=17)
o=(81895.4,455178.9); T=[]
for a in(-13.2,13.2): T+=[B(24.5,23,0,76,BAK,0,a=a),D(23,24.5,76,104,DONKER,WIT,a,0,1)]
g('Twee torens met puntdak','Den Haag',o,104,32,T,'AHN 101 m; 104 m volgens de opgave van het gebouw (geschat)',v=28)
o=(82126,454231); g('Het Strijkijzer','Den Haag',o,132.9,0,[POL(o,[(82116,454259),(82110,454255),(82103.5,454222),(82109,454215.5),(82138,454211),(82143,454217)],0,GEEL,0,1,124),POL(o,[(82116,454259),(82110,454255),(82103.5,454222),(82109,454215.5),(82138,454211),(82143,454217)],124,DONKER,3,1,129),POL(o,[(82117,454263),(82107,454259),(82099.5,454221),(82107,454211.5),(82141,454207),(82147,454217)],129,WIT,12,1,131),B(5,5,131,132.9,WIT)],'3DBAG (hoogste punt 132,9 m); Wikipedia: 132 m',v=26,idpt=[(82126.3,454236.1)])
# Rotterdam
o=(91650,435614.5); g('Euromast','Rotterdam',o,184.6,20,[N(12,9,8.8,0,100,BETON),B(20.4,9,28,33,WIT),N(12,17,22.5,86,92.5,GLAS,3),N(12,26,26,92.5,95.5,WIT),N(12,24,19,95.5,100,GLAS,3),N(10,9.5,9,100,113,ZWART),N(8,2.8,2.6,113,165,WIT),N(8,6,6,165,170,ZWART),N(8,1.8,.6,170,184.6,WIT)],'OpenStreetMap: 184,6 m; Wikipedia: 185 m','geledingen uit OpenStreetMap',v=14)
o=(93074,435987); q=145.5; top=ab(o,q,(93098,435964)); T=[]
for j in(-1,1): T+=[BALK((2,j*13,0),(top[0]*.72,j*4.5,92),5.6,5,WIT),BALK((top[0]*.72,j*4.5,91),(top[0],j*.8,139),5,2.6,WIT),BALK((top[0],j*.8,134),(-73,j*14,14),1.5,1.5,WIT)]
T+=[BALK((top[0]*.72,-5,93),(top[0]*.72,5,93),4,4,WIT),B(505,33,11.5,14,BETON,a=95),B(8,30,0,11.5,BETON,a=282)]
for i in range(9): T.append(BALK((top[0]*(.99-.026*i),0,136-5*i),(272-27*i,0,14),.55,.55,WIT))
g('Erasmusbrug','Rotterdam',o,139,q,T,WP('Erasmusbrug: geknikte pyloon van 139 m, brug 284 m')+'; plaats van voet en top uit OpenStreetMap en AHN','hoogte van de knik en het aantal getekende kabels zijn geschat',v=20)
o=(92632.2,436135.4); g('Woontoren van 215 m','Rotterdam',o,215,28.6,[B(33,31,0,178,PANEEL,0),B(26,25,178,190,PANEEL,0),B(20,19,190,203,WIT,10,4),N(6,2,.5,203,215,WIT)],WP('De Zalmhaven: 215 m, dak 203 m'),v=26)
o=(93134,435735); T=[B(106,38,0,30,GLAS,3)]
for i,(a,b,c,d) in enumerate([(-36.5,4,-39,-4),(0,-4,3,4),(37,4,40.5,-3)]): T+=[B(31.5,31,30,90,GLAS,2,a=a,b=b),B(31.5,31,90,151 if i!=1 else 149,PANEEL,2,a=c,b=d)]
g('Drie verschoven torens','Rotterdam',o,151,39.3,T,WP('De Rotterdam: ongeveer 151 m')+'; bouwdelen (0, 30, 90 en 151 m) uit OpenStreetMap',v=45)
o=(93491,435960); q=-41; a1,a2=ab(o,q,(93488,435949.8)),ab(o,q,(93494.1,435971.2)); g('Maastoren','Rotterdam',o,164.75,q,[B(45.7,20,0,108,DONKER,2,a=a1[0],b=a1[1]),B(46,20,0,150,23,2,a=a2[0],b=a2[1]),B(46,20,150,161,WIT,2,a=a2[0],b=a2[1]),N(6,1.5,.4,161,170,WIT,12,1,*a2)],WP('Maastoren: 164,75 m'),v=30)
o=(92985,435478); g('Montevideo','Rotterdam',o,152.3,37,[B(25,19,0,128,ORANJE,0,b=5),B(16,14,0,90,DONKER,3,a=-4,b=-11),B(14,17,128,139.5,ORANJE,0,a=5,b=5),B(3,8,139.5,152.3,WIT,a=8,b=5)],'OpenStreetMap: 152,3 m',v=24)
# Eindhoven
o=(159147.4,383826); T=[N(16,24,24,0,6,DONKER),N(16,30,77,5.5,16.8,BETON),N(16,77.4,77.4,16.8,18,DONKER),N(16,77,58,18,23.5,BETON),N(16,58,34,23.5,27.3,BETON),N(16,34,8,27.3,30.4,BETON),N(8,8,7,30.4,31.2,GLAS)]
p=(159205.5-o[0],383795.5-o[1]); T+=[N(8,2.8,1.8,0,61.5,BETON,12,1,*p),N(8,9,9,46,47,BETON,12,1,*p),N(8,7,7,52,53,BETON,12,1,*p)]
g('Evoluon','Eindhoven',o,31.2,0,T,'3DBAG (hoogste punt 31,2 m); mast 61,5 m gemeten in AHN',v=39,idpt=[(159147.4,383826)])
o=(161114.5,383515); q=10; w1,w2=ab(o,q,(161066,383507)),ab(o,q,(161031,383468)); g('Lichttoren','Eindhoven',o,51,q,[N(8,17,17,0,40,WIT,2),N(8,13,13,40,45.5,WIT,3),N(8,9,9,45.5,51,WIT,2),B(92,16,0,32.5,WIT,2,a=w1[0],b=w1[1]),B(17,66,0,28.7,WIT,2,a=w2[0],b=w2[1])],AH,v=20,idpt=[(161118,383509)])
o=(161139,383385); g('De Admirant','Eindhoven',o,104.6,0,[POL(o,[(161128.5,383405.1,104.6),(161156.7,383382.2,101),(161142.4,383366.4,100),(161120.9,383383.2,104)],0,WIT,0)],'3DBAG (hoogste punt 104,6 m); Wikipedia: 105 m',v=24)
k=zoek('EHV Sint'); d=schipmaat(k['X'],k['Y'],k['q'],10); T=kerkschip(d,BRUIN,LEI); o=(k['X'],k['Y'])
for p in((161419.4,383117),(161427.9,383103)): t=ab(o,k['q'],p); T+=[N(4,7,6,0,37,BRUIN,10,1,*t),N(8,5,4,37,52,GRIJS,11,1,*t),N(8,4,.1,52,73,LEI,12,1,*t)]
g('Sint-Catharinakerk','Eindhoven',o,73,k['q'],T,LK,v=34,idpt=[(161401,383087),(161419,383115)])
# Overig
o=(182054.2,579121); g('Achmeatoren','Leeuwarden',o,114.6,-5,[B(20.4,19.6,0,106,DONKER,2),B(20.4,19.6,106,114.6,DONKER,3),B(19.4,19.7,0,67,DONKER,2,a=-10,b=8.5)],WP('Achmeatoren: 114,6 m'),v=20)
o=(132690.6,396852.1); g('Westpoint','Tilburg',o,142.4,-5,[B(32.7,27.3,0,136,DONKER,0),B(32.7,27.3,136,142.4,GEEL,2),B(33.4,8,8,136,GLAS,3)],WP('Westpoint: 142 m')+'; 3DBAG 142,7 m',v=22)
o=(134752,396726); g('Kantoortorens Spoorlaan','Tilburg',o,92.6,-7,[B(9,26,0,92.6,DONKER,2,a=-9),B(12,22,0,87,BAK,2,a=2),B(1.5,20,87,92.6,DONKER,12,a=5)],'3DBAG (hoogste punt 92,6 m)',v=20)
o=(232795,580015); g('Hoofdkantoor bij het Stadspark','Groningen',o,89,0,[POL(o,[(232798.3,580068.7),(232812,580068.7),(232807.7,580029.3),(232790.6,580022.9)],0,GEEL,2,1,70),POL(o,[(232805.6,580029.3,87),(232818.4,580017.3,85),(232801.3,580001.4,82),(232788.4,580007.9,84),(232790.6,580022.9,89)],0,GLAS,3),POL(o,[(232788.4,580007.9,78),(232800,580000.1,78),(232768.3,579967.1,72),(232757.1,579977,72)],0,ORANJE,2)],WP('Gasuniegebouw: 89 m'),v=45,idpt=[(232803,580050),(232804,580012),(232775,579985)])
