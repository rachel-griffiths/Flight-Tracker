import sqlite3, time, re
from urllib.error import HTTPError
from tracker import get_json, airport

class Cache:
    def __init__(self,path,fetch=get_json):
        self.db=sqlite3.connect(path)
        self.fetch=fetch
        self.db.execute('CREATE TABLE IF NOT EXISTS routes (callsign TEXT PRIMARY KEY, origin TEXT, destination TEXT, status TEXT, expires REAL)')
        self.db.execute('CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value REAL)')
        self.stats=dict(hits=0, misses=0, requests=0, errors=0)
        self.next_request=0
        self.secondary={}
        self.secondary_next=0
        self.source=""
        self.stats.update(adsbdb_requests=0, adsbdb_found=0, adsbdb_errors=0, adsbdb_hits=0)
    def primary(self,call):
        if not re.fullmatch(r'[A-Z0-9]{2,8}',call): return '', '', 'no_callsign'
        now=time.time()
        row=self.db.execute('SELECT origin,destination,status,expires FROM routes WHERE callsign=?',(call,)).fetchone()
        if row and row[3]>now:
            self.stats['hits']+=1; return row[:3]
        self.stats['misses']+=1
        blocked=self.db.execute("SELECT value FROM metadata WHERE key='blocked_until'").fetchone()
        fallback=(row[0],row[1],'stale') if row and row[2]=='found' else ('','','pending')
        if now<self.next_request or (blocked and now<blocked[0]): return fallback
        self.next_request=now+1
        self.stats['requests']+=1
        try:
            data=self.fetch('https://hexdb.io/api/v2/routes/'+call)
            o,d=airport(data.get('origin')),airport(data.get('destination'))
            status='found' if o and d else 'not_found'
        except HTTPError as e:
            if e.code==404: o,d,status='','','not_found'
            else:
                self.stats['errors']+=1
                delay=86400 if e.code in (403,429) else 60
                self.next_request=now+delay
                self.db.execute("INSERT OR REPLACE INTO metadata VALUES ('blocked_until',?)",(self.next_request,)); self.db.commit()
                return fallback
        except (OSError,ValueError,AttributeError):
            self.stats['errors']+=1; self.next_request=now+60; return fallback
        self.db.execute('INSERT OR REPLACE INTO routes VALUES (?,?,?,?,?)',(call,o,d,status,now+86400)); self.db.commit()
        return o,d,status
    def lookup(self, call):
        self.source = ''
        result = self.primary(call)
        if result[2] in ('found', 'stale'):
            self.source = 'HexDB'
            return result
        if result[2] != 'not_found':
            return result
        now = time.time()
        self.secondary = {k:v for k,v in self.secondary.items() if v[0]>now}
        if call in self.secondary:
            self.stats['adsbdb_hits'] += 1
            result = self.secondary[call][1]
            self.source = 'ADSBDB' if result[2]=='found' else ''
            return result
        if now < self.secondary_next:
            return '', '', 'pending'
        self.secondary_next = now + 2
        self.stats['adsbdb_requests'] += 1
        try:
            data = self.fetch('https://api.adsbdb.com/v0/callsign/'+call)
            route = data['response']['flightroute']
            def code(a):
                return a.get('iata_code') or a.get('icao_code') or ''
            o,d = code(route['origin']),code(route['destination'])
            result = (o,d,'found') if o and d else ('','','not_found')
        except HTTPError as e:
            if e.code == 404:
                result = ('','','not_found')
            else:
                self.stats['adsbdb_errors'] += 1
                self.secondary_next = now + (86400 if e.code in (403,429) else 60)
                return '', '', 'pending'
        except (OSError,ValueError,KeyError,TypeError,AttributeError):
            self.stats['adsbdb_errors'] += 1
            self.secondary_next = now + 60
            return '', '', 'pending'
        self.secondary[call] = (now+3600,result)
        if result[2]=='found':
            self.source = 'ADSBDB'
            self.stats['adsbdb_found'] += 1
            print(f'[ADSBDB] {call}: {result[0]} -> {result[1]}', flush=True)
        return result
    def diagnostics(self):
        return dict(self.stats, cached_routes=self.db.execute('SELECT count(*) FROM routes').fetchone()[0])
