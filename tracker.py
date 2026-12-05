import argparse
import csv
import json
import math
import re
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parent
LOCATIONS = {'scarborough': (54.283, -0.399), 'stockholm': (59.3293, 18.0686), 'gothenburg': (57.7089, 11.9746)}
FIELDS = ['utc','location','hex','callsign','registration','type','altitude_ft','speed_kt','distance_nm','origin','destination','route_status','airline_like']

def get_json(url):
    with urlopen(Request(url, headers={'User-Agent':'PersonalFlightPrototype/1.0','Accept':'application/json'}), timeout=8) as response:
        return json.load(response)

def distance(lat, lon, a, b):
    x,y = math.radians(a-lat), math.radians(b-lon)
    h = math.sin(x/2)**2 + math.cos(math.radians(lat))*math.cos(math.radians(a))*math.sin(y/2)**2
    return 3440.065*2*math.asin(math.sqrt(min(1,max(0,h))))

def airport(value):
    return (value.get('iata') or value.get('icao') or '') if isinstance(value,dict) else ''

class Routes:
    def __init__(self, db, demo=False):
        self.db, self.demo = db, demo
        self.next_request = 0
        self.db.execute('CREATE TABLE IF NOT EXISTS routes (callsign TEXT PRIMARY KEY, origin TEXT, destination TEXT, status TEXT, expires REAL)')
    def lookup(self, call):
        if not re.fullmatch(r'[A-Z0-9]{2,8}',call): return '', '', 'no_callsign'
        if self.demo: return ('MAN','ARN','found') if call=='SAS123' else ('','','not_found')
        row = self.db.execute('SELECT origin,destination,status FROM routes WHERE callsign=? AND expires>?',(call,time.time())).fetchone()
        if row: return row
        if time.monotonic()<self.next_request: return '', '', 'pending'
        self.next_request = time.monotonic()+2
        try:
            data = get_json('https://hexdb.io/api/v2/routes/'+call)
            o,d = airport(data.get('origin')),airport(data.get('destination'))
            status = 'found' if o and d else 'not_found'
        except HTTPError as e:
            if e.code==404: o,d,status='','','not_found'
            else:
                self.next_request=time.monotonic()+(60 if e.code==429 else 15)
                return '', '', f'http_{e.code}'
        except (OSError,ValueError) as e:
            print('Route service:',e)
            return '', '', 'error'
        self.db.execute('INSERT OR REPLACE INTO routes VALUES (?,?,?,?,?)',(call,o,d,status,time.time()+(86400 if status=='found' else 3600)))
        self.db.commit()
        return o,d,status

def main():
    p=argparse.ArgumentParser(description='Personal flight data proof of concept')
    p.add_argument('--location',choices=LOCATIONS,default='scarborough')
    p.add_argument('--radius',type=int,default=30,help='nautical miles')
    p.add_argument('--interval',type=float,default=10)
    p.add_argument('--once',action='store_true')
    p.add_argument('--demo',action='store_true')
    args=p.parse_args()
    if not 1<=args.radius<=250 or args.interval<10: p.error('radius 1–250 NM; interval at least 10 seconds')
    lat,lon=LOCATIONS[args.location]
    folder=ROOT/'data'/('demo' if args.demo else args.location); folder.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(folder/'routes.sqlite'); routes=Routes(db,args.demo)
    seen={}; polls=errors=0
    print('Sources: https://adsb.fi/ and https://hexdb.io/ | Personal use only')
    try:
        while True:
            start=time.monotonic(); polls+=1
            try:
                payload=({'ac':[{'hex':'demo01','flight':'SAS123','lat':lat+.1,'lon':lon,'alt_baro':35000,'gs':450,'t':'A320'},{'hex':'demo02','flight':'ABC456','lat':lat+.2,'lon':lon,'alt_baro':22000}]} if args.demo else get_json(f'https://opendata.adsb.fi/api/v3/lat/{lat}/lon/{lon}/dist/{args.radius}'))
                aircraft=payload['ac']; assert isinstance(aircraft,list)
            except (OSError,ValueError,KeyError,AssertionError) as e:
                errors+=1; print(f'Position API error ({errors}/{polls}): {e}')
                if args.once: return 1
                time.sleep(max(60 if isinstance(e,HTTPError) and e.code==429 else 15,args.interval)); continue
            rows=[]
            for a in aircraft:
                if not isinstance(a.get('lat'),(int,float)) or not isinstance(a.get('lon'),(int,float)) or a.get('alt_baro')=='ground' or (a.get('seen_pos') or 0)>60: continue
                dist=distance(lat,lon,a['lat'],a['lon'])
                if dist>args.radius: continue
                call=(a.get('flight') or '').strip().upper()
                rows.append(dict(zip(FIELDS,[datetime.now(timezone.utc).isoformat(),args.location,a.get('hex',''),call,a.get('r',''),a.get('t',''),a.get('alt_baro',''),a.get('gs',''),round(dist,1),'','','pending',bool(re.fullmatch(r'[A-Z]{3}[0-9][A-Z0-9]*',call))])))
            rows.sort(key=lambda r:r['distance_nm'])
            for r in rows:
                r['origin'],r['destination'],r['route_status']=routes.lookup(r['callsign'])
                if r['airline_like']:
                    key=(r['hex'],r['callsign']); old=seen.get(key)
                    if old not in ('found','not_found') or r['route_status']=='found': seen[key]=r['route_status']
            path=folder/'observations.csv'; header=not path.exists() or path.stat().st_size==0
            with path.open('a',newline='',encoding='utf-8') as f:
                w=csv.DictWriter(f,fieldnames=FIELDS)
                if header:w.writeheader()
                w.writerows(rows)
            print(f'\n{datetime.now().isoformat(timespec="seconds")} | {args.location} | {len(rows)} aircraft | {"DEMO" if args.demo else "LIVE"}')
            print(f'{"CALLSIGN":10} {"TYPE":7} {"FROM":5} {"TO":5} {"FT":>7} {"KT":>6} {"NM":>6} STATUS')
            for r in rows:
                print(f'{r["callsign"]:10} {r["type"]:7} {r["origin"]:5} {r["destination"]:5} {str(r["altitude_ft"]):>7} {str(r["speed_kt"]):>6} {r["distance_nm"]:6.1f} {r["route_status"]}')
            found=sum(v=='found' for v in seen.values()); missing=sum(v=='not_found' for v in seen.values()); pending=len(seen)-found-missing
            print(f'Session airline-like aircraft/callsigns: {len(seen)} | found {found} | missing {missing} | pending/error {pending} | coverage {100*found/len(seen):.1f}%' if seen else 'No airline-like callsigns yet')
            print(f'Position polls: {polls-errors}/{polls} successful | CSV: {path}')
            if args.once: break
            time.sleep(max(0,args.interval-(time.monotonic()-start)))
    except KeyboardInterrupt: print('\nStopped. Logs saved.')
    finally: db.close()
    return 0

if __name__=='__main__': raise SystemExit(main())
