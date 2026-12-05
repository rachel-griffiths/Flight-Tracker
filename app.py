import argparse, threading, time, csv, re, math
from datetime import datetime, timezone
from pathlib import Path
from flask import Flask, jsonify, render_template, request, send_file
from tracker import LOCATIONS, get_json, distance, FIELDS
from cache import Cache
from location_presets import Presets
from performance_monitor import Monitor
from metadata import enrich
from aviation_geo import airport
from aviation_stats import stats as historical_stats
from photos import lookup as lookup_photo, diagnostics as photo_diagnostics, photo_status

ROOT=Path(__file__).resolve().parent
app=Flask(__name__)
lock=threading.Lock()
presets=Presets(ROOT/'data'/'locations.json', LOCATIONS)
def default_location(): return 'scarborough' if 'scarborough' in presets.active() else next(iter(presets.active()))
settings={'location':default_location(),'radius':30}
state={'aircraft':[], 'history':[], 'updated':None,'error':None,'diagnostics':{},'location':settings['location'],'radius':30,'demo':False}
stop=threading.Event()
monitor=Monitor(ROOT/"data"/"live")

def route_metrics(rows):
    rows=list(rows); eligible=[r for r in rows if r.get('category')=='Passenger']
    found=[r for r in eligible if r.get('route_status')=='found']
    return dict(passenger_flights=len(eligible), passenger_routes_found=len(found), passenger_hexdb=sum(r.get('route_source')=='HexDB' for r in found), passenger_adsbdb=sum(r.get('route_source')=='ADSBDB' for r in found), passenger_route_coverage=round(100*len(found)/len(eligible),1) if eligible else '—', **{'category_'+c.lower().replace(' ','_'):sum(r.get('category')==c for r in rows) for c in ['Passenger','Cargo','Military','Business','Helicopter','General aviation','Unknown']})

def worker(demo=False):
    folder=ROOT/'data'/('demo' if demo else 'live'); folder.mkdir(parents=True,exist_ok=True)
    cache=Cache(folder/'routes.sqlite'); history={}; previous=None; rows=[]; updated=None; error=None; next_poll=0
    try:
        while not stop.is_set():
            with lock:
                cfg=settings.copy(); loc,rad=cfg['location'],cfg['radius']; entry=presets.rows[loc]; lat,lon=entry['lat'],entry['lon']
            if cfg!=previous:
                rows=[]; history={}; updated=None; next_poll=0; previous=cfg
            if time.monotonic()>=next_poll:
                next_poll=time.monotonic()+10
                try:
                    payload={'ac':[{'hex':'demo01','flight':'SAS123','lat':lat+.1,'lon':lon,'alt_baro':35000,'gs':450,'t':'A320','track':65}]} if demo else get_json(f'https://opendata.adsb.fi/api/v3/lat/{lat}/lon/{lon}/dist/{rad}')
                    fresh=[]
                    for a in payload['ac'] or []:
                        if not isinstance(a.get('lat'),(int,float)) or not isinstance(a.get('lon'),(int,float)) or a.get('alt_baro')=='ground' or (a.get('seen_pos') or 0)>60: continue
                        dist=distance(lat,lon,a['lat'],a['lon'])
                        if dist>rad: continue
                        call=(a.get('flight') or '').strip().upper()
                        fresh.append(dict(utc=datetime.now(timezone.utc).isoformat(),location=loc,hex=a.get('hex',''),callsign=call,registration=a.get('r',''),type=a.get('t',''),altitude_ft=a.get('alt_baro'),speed_kt=a.get('gs'),distance_nm=round(dist,1),origin='',destination='',route_status='pending',airline_like=bool(re.fullmatch(r'[A-Z]{3}[0-9][A-Z0-9]*',call)),lat=a['lat'],lon=a['lon'],track=a.get('track')))
                    rows=sorted(map(enrich,fresh),key=lambda r:r['distance_nm']); updated=datetime.now(timezone.utc).isoformat(); error=None
                    print(f"[ADS-B] {loc}: {len(payload['ac'] or [])} received, {len(rows)} displayed", flush=True)
                    log_due=True
                except (OSError,ValueError,KeyError,TypeError) as e:
                    error=str(e); print(f"[ADS-B] {error}", flush=True); next_poll=time.monotonic()+60; log_due=False
            else: log_due=False
            # Publish positions before any potentially slow route requests.
            with lock:
                state.update(aircraft=[r.copy() for r in rows], updated=updated,error=error,location=loc,radius=rad,demo=demo)
            for r in rows:
                if demo: result=('MAN','ARN','found')
                elif r['category'] in ('Military','Business','General aviation','Helicopter'): result=('','','not_expected'); cache.source=''
                else: result=cache.lookup(r['callsign'])
                r['origin'],r['destination'],r['route_status']=result
                r['route_source']='Demo' if demo else cache.source
                enrich(r)
                history[(r['hex'],r['callsign'])]=r.copy()
                with lock:
                    state['aircraft']=[item.copy() for item in rows]
            if len(history)>500: history=dict(list(history.items())[-500:])
            if log_due:
                path=folder/(loc+'-v2.csv'); header=not path.exists() or path.stat().st_size==0
                with path.open('a',newline='',encoding='utf-8') as f:
                    w=csv.DictWriter(f,fieldnames=list(FIELDS)+['category','operator','aircraft_name','rare','route_source','photo_status'],extrasaction='ignore')
                    if header:w.writeheader()
                    for r in rows:
                        record=dict(r,photo_status=photo_status(r.get('hex')))
                        if r.get('route_source')=='ADSBDB':
                            record.update(origin='',destination='',route_status='not_logged')
                        w.writerow(record)
            with lock:
                state.update(aircraft=[r.copy() for r in rows],history=list(history.values())[::-1],updated=updated,error=error,diagnostics={**cache.diagnostics(), **route_metrics(history.values())},location=loc,radius=rad,demo=demo)
            stop.wait(1)
    except Exception as e:
        import traceback
        traceback.print_exc()
        with lock: state['error']=f'Worker stopped: {type(e).__name__}: {e}'
    finally: cache.db.close()

@app.get('/')
def index():
    with lock: rows=presets.rows.copy()
    return render_template('index.html',locations=rows)

@app.post('/api/locations')
def manage_locations():
    data=request.get_json(silent=True)
    if not isinstance(data,dict): return jsonify(error='Invalid request'),400
    try:
        with lock:
            action=data.get('action'); key=data.get('id')
            if action=='add': presets.add(data.get('name'),data.get('lat'),data.get('lon'))
            elif action=='remove' and isinstance(key,str): presets.archive(key,settings['location'])
            elif action=='restore' and isinstance(key,str): presets.restore(key)
            else: raise ValueError('Invalid location action')
            return jsonify(locations=presets.rows,current=settings['location'])
    except ValueError as e: return jsonify(error=str(e)),400
    except OSError: return jsonify(error='Could not save locations to disk'),500
@app.get('/api/statistics')
def api_statistics():
    with lock: demo=state['demo']; current=settings['location']
    loc=request.args.get('location',current); period=request.args.get('period','all')
    if loc not in presets.rows or period not in ('all','today','7','30'):return jsonify(error='Invalid statistics filter'),400
    started=time.perf_counter()
    try: return jsonify(historical_stats(ROOT/'data'/('demo' if demo else 'live'),loc,period,request.args.get('category','all'),request.args.get('operator',''),request.args.get('type','')))
    finally: monitor.statistics(time.perf_counter()-started)

@app.get('/api/performance')
def api_performance(): return jsonify(monitor.snapshot())

@app.get('/api/performance/download')
def performance_download():
    if not monitor.path.exists(): return jsonify(error='No samples yet'),404
    return send_file(monitor.path,as_attachment=True,download_name='performance.csv')

@app.get('/api/state')
def api_state():
    with lock:
        snapshot={**state, "locations":presets.rows, "configured_location":settings["location"], "diagnostics":{**state["diagnostics"], **photo_diagnostics()}, "aircraft":[{**r,"origin_geo":airport(r.get("origin")),"destination_geo":airport(r.get("destination"))} for r in state["aircraft"]]}
    return jsonify(snapshot)
@app.get('/api/photo/<hexcode>')
def api_photo(hexcode):
    with lock:
        allowed = not state['demo'] and any(a.get('hex','').lower()==hexcode.lower() for a in state['aircraft'])
    return jsonify(lookup_photo(hexcode.lower()) if allowed else {'status':'missing'})

@app.post('/api/settings')
def configure():
    data=request.get_json(silent=True) or {}
    loc=data.get('location'); rad=data.get('radius')
    with lock:
        if not isinstance(loc,str) or loc not in presets.active() or type(rad) is not int or not 1<=rad<=250: return jsonify(error='Invalid location or radius'),400
        settings.update(location=loc,radius=rad)
    return jsonify(ok=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--demo',action='store_true'); p.add_argument('--location',choices=list(presets.active()),default=default_location()); p.add_argument('--radius',type=int,default=30); p.add_argument('--host',default='127.0.0.1'); p.add_argument('--port',type=int,default=5000); args=p.parse_args()
    if not 1<=args.radius<=250:p.error('radius must be 1–250')
    settings.update(location=args.location,radius=args.radius)
    state.update(location=args.location,radius=args.radius,demo=args.demo)
    t=threading.Thread(target=worker,args=(args.demo,),daemon=True); t.start()
    monitor=Monitor(ROOT/"data"/("demo" if args.demo else "live"))
    threading.Thread(target=monitor.run,args=(stop,),daemon=True).start()
    try: app.run(host=args.host,port=args.port,debug=False,use_reloader=False)
    finally: stop.set(); t.join(timeout=12)
