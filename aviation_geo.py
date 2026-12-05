"""Local airport coordinates and great-circle route statistics."""
import csv, math
from pathlib import Path
from collections import Counter
from functools import lru_cache
ROOT=Path(__file__).resolve().parent/'reference'
# Small fallback for demonstration; full coverage requires OurAirports.
START={'MAN':(53.3537,-2.275,'GB','Manchester'),'ARN':(59.6519,17.9186,'SE','Stockholm'),'LBA':(53.8659,-1.6606,'GB','Leeds Bradford'),'RIX':(56.9236,23.9711,'LV','Riga'),'LHR':(51.4706,-0.4619,'GB','London Heathrow'),'KRS':(58.2042,8.0854,'NO','Kristiansand'),'LPA':(27.9319,-15.3866,'ES','Gran Canaria')}
@lru_cache(maxsize=1)
def airports():
    result={k:dict(code=k,lat=a,lon=b,country=c,name=n) for k,(a,b,c,n) in START.items()}
    path=ROOT/'airports.csv'
    if path.is_file():
        with path.open(encoding='utf-8-sig',newline='') as f:
            for r in csv.DictReader(f):
                if r.get('type')=='closed':continue
                try:a,b=float(r['latitude_deg']),float(r['longitude_deg'])
                except (ValueError,TypeError,KeyError):continue
                if not (-90<=a<=90 and -180<=b<=180):continue
                code=(r.get('iata_code') or r.get('icao_code') or r.get('gps_code') or '').strip().upper()
                if not code:continue
                item=dict(code=code,lat=a,lon=b,country=r.get('iso_country',''),continent=r.get('continent',''),name=r.get('municipality') or r.get('name') or code)
                for field in ('iata_code','icao_code','gps_code','ident'):
                    k=(r.get(field) or '').strip().upper()
                    if k:result[k]=item
    return result

def airport(code):return airports().get((code or '').strip().upper())
def distance(a,b):
    p,q=map(math.radians,(a['lat'],b['lat'])); d=math.radians(b['lon']-a['lon']); h=math.sin((q-p)/2)**2+math.cos(p)*math.cos(q)*math.sin(d/2)**2
    return 3440.065*2*math.asin(math.sqrt(max(0,min(1,h))))
def geographic(routes):
    mapped=[]; endpoints={}; countries=Counter(); continents=Counter(); bands=Counter(); missing=0
    for (o,d),n in routes.most_common():
        a,b=airport(o),airport(d)
        if not a or not b:missing+=n;continue
        nm=round(distance(a,b));mapped.append(dict(origin=a,destination=b,count=n,nm=nm))
        for x in (a,b):endpoints[x['code']]=x
        for c in {x['country'] for x in (a,b) if x['country']}:countries[c]+=n
        for c in {x.get('continent') for x in (a,b) if x.get('continent')}:continents[c]+=n
        bands['Under 500 NM' if nm<500 else '500–1,499 NM' if nm<1500 else '1,500–2,999 NM' if nm<3000 else '3,000+ NM']+=n
    rank=lambda c:[dict(name=k,count=v) for k,v in c.most_common()]
    return dict(routes=mapped,airports=len(endpoints),countries=rank(countries),continents=rank(continents),bands=rank(bands),missing=missing,mapped_encounters=sum(r['count'] for r in mapped),longest=max(mapped,key=lambda r:r['nm'],default=None),shortest=min(mapped,key=lambda r:r['nm'],default=None),full_reference=(ROOT/'airports.csv').is_file())
