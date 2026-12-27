# zet alles in data/bakens.json (aangeroepen door tools/maak_bakens.py; argument: het doelbestand)
import json,os,sys
import hoog_spec, maak
WEG={'NL.IMBAG.Pand.0363100012171925'}
b=[]
for u in maak.UIT: u['i']=[x for x in u['i'] if x not in WEG]; b.append(u)
F=json.load(open('flats_uit.json')) if os.path.exists('flats_uit.json') else []
j=lambda x:json.dumps(x,ensure_ascii=False,separators=(',',':'))
uit='{"uitleg":"Herkenbare hoge gebouwen voor de Rekentrein. b = gebouwen met een eigen vorm (x, y in Rijksdriehoek, h = hoogte in m, hb = bron van de hoogte, vb = herkomst van de vorm, i = panden in de BAG die ze vervangen, t = delen). f = hoogbouw als blok, per negen getallen: x, y, lengte, breedte, hoek, hoogte, geveltype, kleur, 1 = staat ook al in de omgeving van een station of vlak langs het spoor (dan alleen van ver getekend). Hoogte en grondvlak van f uit 3DBAG. Gegevens: 3DBAG, AHN en PDOK (open data), OpenStreetMap (ODbL), Wikipedia. Gemaakt met tools/maak_bakens.py.",\n"kl":'+j(maak.KL)+',\n"b":[\n'+',\n'.join(j(u) for u in b)+'],\n"f":'+j(F)+'}\n'
json.loads(uit); open(sys.argv[1],'w').write(uit); print(len(b),len(F)//9,len(uit.encode()))
