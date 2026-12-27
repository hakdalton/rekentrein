import json,subprocess
W='https://api.3dbag.nl/latest/wfs?service=WFS&version=2.0.0&request=GetFeature&outputFormat=application/json&srsName=EPSG:28992&typeNames=BAG3D:lod13&bbox=%s,%s,%s,%s,EPSG:28992&count=300'
def bij(E,N,r=12):
    o=subprocess.run(['curl','-s','-m','60','-A','treinspel-omgeving/1.0',W%(E-r,N-r,E+r,N+r)],capture_output=True).stdout
    try: return json.loads(o).get('features',[])
    except Exception: return None
if __name__=='__main__':
    for nm,E,N in [('Dom',136975,455890),('Peperbus',202800,503000)]:
        for f in bij(E,N):
            p=f['properties']; print(nm,{k:v for k,v in p.items() if v is not None and not k.startswith('b3_val')})
            break
