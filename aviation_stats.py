"""Read-only historical aggregation. No network calls or new route storage."""
import csv, math, threading
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
from metadata import enrich, AIRPORTS
from aviation_geo import geographic

GAP=30*60
_cache={}
_lock=threading.Lock()

def number(v):
    try:
        n=float(v)
        return n if math.isfinite(n) else None
    except (ValueError,TypeError): return None

def load_encounters(folder, location):
    paths=[Path(folder)/(location+s) for s in ('.csv','-v2.csv')]
    paths=[p for p in paths if p.is_file()]
    signature=tuple((str(p),p.stat().st_size,p.stat().st_mtime_ns) for p in paths)
    key=(str(folder),location)
    with _lock:
        old=_cache.get(key)
        if old and old[0]==signature:return old[1]
        groups=defaultdict(list); seen=set(); ticks=set(); skipped=0
        for p in paths:
            with p.open(encoding='utf-8-sig',newline='') as f:
                for r in csv.DictReader(f):
                    try:
                        t=datetime.fromisoformat(r['utc'].replace('Z','+00:00'))
                        if t.tzinfo is None:t=t.replace(tzinfo=timezone.utc)
                        t=t.timestamp()
                        ident=(r.get('hex') or r.get('registration') or '').strip().upper()
                        call=(r.get('callsign') or '').strip().upper()
                        if not ident or (r.get('location') or '').lower()!=location:raise ValueError()
                    except (ValueError,TypeError,KeyError,AttributeError):skipped+=1;continue
                    dedup=(ident,call,t)
                    if dedup in seen:continue
                    seen.add(dedup);ticks.add(int(t)//10)
                    groups[ident,call].append((t,r))
        encounters=[]
        for (ident,call), rows in groups.items():
            rows.sort(key=lambda x:x[0]); e=None
            for t,r in rows:
                if e is None or t-e['last']>GAP:
                    e=dict(identity=ident,callsign=call,first=t,last=t,observations=0,registration='',type='',operator='',aircraft_name='',category='',rare=False,origin='',destination='',route_source='',photo_status='not_checked',altitude_ft=None,speed_kt=None,distance_nm=None)
                    encounters.append(e)
                e['last']=t;e['observations']+=1
                for k in ('registration','type','operator','aircraft_name','category'):
                    if r.get(k):e[k]=r[k]
                e['rare'] |= str(r.get('rare','')).lower() in ('true','1','yes')
                if r.get('route_status')=='not_logged' or (r.get('route_source') or '').lower()=='adsbdb':
                    if not e['origin']:e['route_source']='ADSBDB (not retained)'
                elif r.get('origin') and r.get('destination') and r.get('route_status')=='found':
                    e.update(origin=r['origin'].upper(),destination=r['destination'].upper(),route_source=r.get('route_source') or 'HexDB (legacy)')
                ps=r.get('photo_status')
                if ps and ps!='not_checked' and e['photo_status']!='found':e['photo_status']=ps
                for k,fn in [('altitude_ft',max),('speed_kt',max),('distance_nm',min)]:
                    v=number(r.get(k)); prior=e[k]
                    if v is not None:e[k]=v if prior is None else fn(v,prior)
        for e in encounters:
            m=enrich(dict(callsign=e['callsign'],type=e['type']))
            for k in ('operator','aircraft_name','category'):
                if not e[k] or (k=='operator' and e[k].strip().lower()=='unknown operator') or (k=='category' and e[k]=='Unknown' and m.get(k)!='Unknown'):
                    e[k]=m.get(k) or ('Unknown' if k=='category' else '')
            e['rare'] |= m['rare']
        result=(encounters,sorted(ticks),skipped,[p.name for p in paths]);_cache[key]=(signature,result);return result

def iso(t):return datetime.fromtimestamp(t,timezone.utc).isoformat()
def stats(folder,location,period='all',category='all',operator='',aircraft_type=''):
    rows,ticks,skipped,files=load_encounters(folder,location)
    now=datetime.now(timezone.utc); start={'today':now.replace(hour=0,minute=0,second=0,microsecond=0),'7':now-timedelta(days=7),'30':now-timedelta(days=30)}.get(period)
    cutoff=start.timestamp() if start else -math.inf
    rows=[e for e in rows if e['first']>=cutoff and (category=='all' or e['category']==category) and (not operator or operator.casefold() in e['operator'].casefold()) and (not aircraft_type or aircraft_type.casefold() in (e['type']+' '+e['aircraft_name']).casefold())]
    ticks=[t for t in ticks if t*10>=cutoff]; hours=len(ticks)/360
    type_names={e['type']:e['aircraft_name'] for e in rows if e['type'] and e['aircraft_name']}
    def rank(key, label=lambda x:x):
        c=Counter(e[key] for e in rows if e[key]);return [dict(name=label(k),code=k,count=v) for k,v in c.most_common()]
    def airport(k):return k+' · '+AIRPORTS.get(k,k) if k in AIRPORTS else k
    routes=Counter((e['origin'],e['destination']) for e in rows if e['origin'] and e['destination'])
    byhour=Counter(datetime.fromtimestamp(e['first'],timezone.utc).hour for e in rows)
    collection={}
    for e in sorted(rows,key=lambda x:x['first']):
        k=e['identity']; c=collection.setdefault(k,dict(identity=k,registration='',type='',aircraft_name='',operator='',category='',rare=False,first=e['first'],last=e['last'],count=0,photo_status='not_checked'))
        c['count']+=1;c['last']=max(c['last'],e['last']);c['rare'] |= e['rare']
        for f in ('registration','type','aircraft_name','operator','category'):
            if e[f]:c[f]=e[f]
        if e['photo_status']=='found' or c['photo_status']=='not_checked':c['photo_status']=e['photo_status']
    for c in collection.values():c.update(first=iso(c['first']),last=iso(c['last']))
    records=[]
    for field,fn,title,unit in [('altitude_ft',max,'Highest aircraft','ft'),('speed_kt',max,'Fastest ground speed','kt'),('distance_nm',min,'Closest aircraft','NM')]:
        valid=[e for e in rows if e[field] is not None and e[field]>=0]
        if valid:
            e=fn(valid,key=lambda x:x[field]);records.append(dict(title=title,value=e[field],unit=unit,aircraft=e['aircraft_name'] or e['type'],callsign=e['callsign'],registration=e['registration']))
    return dict(geography=geographic(routes),files=files,skipped=skipped,observations=sum(e['observations'] for e in rows),encounters=len(rows),aircraft=len(collection),type_count=len({e['type'] for e in rows if e['type']}),operator_count=len({e['operator'] for e in rows if e['operator']}),rare_count=sum(e['rare'] for e in rows),route_count=len(routes),hours=round(hours,2),rate=round(len(rows)/hours,1) if hours else None,types=rank('type',lambda k:type_names.get(k,k)),operators=rank('operator'),categories=rank('category'),origins=rank('origin',airport),destinations=rank('destination',airport),routes=[dict(name=airport(a)+' → '+airport(b),count=v) for (a,b),v in routes.most_common()],hourly=[dict(name=f'{h:02}:00',count=byhour[h]) for h in range(24)],records=records,collection=sorted(collection.values(),key=lambda c:(not c['rare'],-c['count'],c['identity'])),with_route=sum(bool(e['origin'] and e['destination']) for e in rows),withheld=sum(e['route_source']=='ADSBDB (not retained)' for e in rows))
