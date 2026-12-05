"""Persistent HexDB photo metadata cache; images remain browser-loaded."""
import re, time, threading, json, sqlite3
from pathlib import Path
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from urllib.parse import urlparse

FOUND_TTL = 30*86400
MISSING_TTL = 86400
ERROR_TTL = 300
REQUEST_INTERVAL = 10
COOLDOWN = 1800


def safe_url(url):
    try:
        return isinstance(url, str) and urlparse(url).scheme == 'https' and bool(urlparse(url).hostname)
    except ValueError:
        return False


class PhotoCache:
    def __init__(self, path):
        self.path = Path(path)
        self.lock = threading.Lock()
        self.db = None
        self.busy = False
        self.storage = 'SQLite'

    def _open(self):
        if self.db is not None:
            return
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.db = sqlite3.connect(str(self.path), check_same_thread=False)
            self._schema()
        except (OSError, sqlite3.Error) as e:
            if self.db is not None:
                self.db.close()
            self.storage = 'RAM fallback: '+str(e)
            self.db = sqlite3.connect(':memory:', check_same_thread=False)
            self._schema()

    def _schema(self):
        self.db.executescript('''CREATE TABLE IF NOT EXISTS photos (hex TEXT PRIMARY KEY, expires REAL NOT NULL, status TEXT NOT NULL, payload TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS counters (name TEXT PRIMARY KEY, value INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS daily (day TEXT PRIMARY KEY, requests INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS settings (name TEXT PRIMARY KEY, value REAL NOT NULL);''')

    def _increment(self, name):
        self.db.execute('INSERT INTO counters VALUES (?,1) ON CONFLICT(name) DO UPDATE SET value=value+1', (name,))

    def _deadline(self):
        row = self.db.execute("SELECT value FROM settings WHERE name='next_request'").fetchone()
        return row[0] if row else 0

    def _set_deadline(self, value):
        self.db.execute("INSERT INTO settings VALUES ('next_request',?) ON CONFLICT(name) DO UPDATE SET value=excluded.value", (value,))

    @staticmethod
    def _day():
        return datetime.now(timezone.utc).date().isoformat()

    def lookup(self, hexcode):
        hexcode = hexcode.lower()
        if not re.fullmatch('[0-9a-f]{6}', hexcode):
            return {'status':'missing'}
        with self.lock:
            self._open()
            now = time.time()
            row = self.db.execute('SELECT payload FROM photos WHERE hex=? AND expires>?', (hexcode, now)).fetchone()
            if row:
                with self.db: self._increment('hits')
                return json.loads(row[0])
            wait = self._deadline()-now
            if self.busy or wait>0:
                return {'status':'pending','detail':'HexDB photo cooldown' if wait>REQUEST_INTERVAL else 'Waiting for HexDB photo request limit', 'retry_after':max(2, int(wait+1))}
            with self.db:
                self._set_deadline(now+REQUEST_INTERVAL)
                self._increment('requests')
                self.db.execute('INSERT INTO daily VALUES (?,1) ON CONFLICT(day) DO UPDATE SET requests=requests+1', (self._day(),))
            self.busy = True
        ttl = ERROR_TTL
        cooldown = 0
        base = 'https://hexdb.io/api/v2/aircraft/'+hexcode.upper()
        result = {'status':'unavailable','detail':'HexDB photo lookup failed'}
        try:
            with urlopen(Request(base, headers={'User-Agent':'PersonalFlightObservatory/3.6.2','Accept':'application/json'}), timeout=7) as r:
                data = json.load(r)
            images = data.get('images') or {}
            url = images.get('thumbnail') or images.get('full')
            if safe_url(url):
                link, photographer = images.get('link'), images.get('photographer')
                result = {'status':'found','url':url,'link':link if safe_url(link) else (images.get('full') if safe_url(images.get('full')) else base+'/image/thumbnail'),'photographer':photographer if isinstance(photographer,str) else '', 'provider':'HexDB'}
                ttl = FOUND_TTL
            else:
                result = {'status':'missing','detail':'HexDB returned no photo'}
                ttl = MISSING_TTL
        except HTTPError as e:
            result = {'status':'missing' if e.code==404 else 'unavailable','detail':f'HexDB HTTP {e.code}'}
            if e.code==404: ttl = MISSING_TTL
            if e.code in (403,429):
                cooldown = COOLDOWN
                retry = e.headers.get('Retry-After') if e.headers else None
                if retry:
                    try: cooldown = max(cooldown, float(retry))
                    except ValueError:
                        try: cooldown = max(cooldown, parsedate_to_datetime(retry).timestamp()-time.time())
                        except (ValueError, TypeError, OverflowError): pass
        except (OSError, ValueError, TypeError, AttributeError) as e:
            result = {'status':'unavailable','detail':str(e)}
        finally:
            with self.lock:
                try:
                    with self.db:
                        if cooldown: self._set_deadline(max(self._deadline(),time.time()+cooldown))
                        self.db.execute('INSERT OR REPLACE INTO photos VALUES (?,?,?,?)',(hexcode,time.time()+ttl,result['status'],json.dumps(result)))
                finally:
                    self.busy = False
        print(f"[PHOTO] HexDB {hexcode}: {result['status']} {result.get('detail','')}",flush=True)
        return result

    def diagnostics(self):
        with self.lock:
            self._open()
            counts = dict(self.db.execute('SELECT status, COUNT(*) FROM photos WHERE expires>? GROUP BY status',(time.time(),)))
            counters = dict(self.db.execute('SELECT name,value FROM counters'))
            today = self.db.execute('SELECT requests FROM daily WHERE day=?',(self._day(),)).fetchone()
            n = sum(counts.values()); found = counts.get('found',0)
            hits, requests = counters.get('hits',0), counters.get('requests',0)
            wait = max(0, int(self._deadline()-time.time()+.999))
            return dict(photo_aircraft_checked=n, photo_found=found, photo_missing=counts.get('missing',0), photo_unavailable=counts.get('unavailable',0), photo_coverage=round(100*found/n,1) if n else '—', photo_cache_storage=self.storage, photo_cache_hits=hits, photo_api_requests_avoided=hits, photo_api_requests_total=requests, photo_api_requests_today_utc=today[0] if today else 0, photo_cache_hit_rate=f'{100*hits/(hits+requests):.1f}%' if hits+requests else '—', photo_rate_limiter=f'Cooldown / wait {wait}s' if wait else 'Request in progress' if self.busy else 'Ready')

    def photo_status(self, hexcode):
        with self.lock:
            self._open()
            row = self.db.execute('SELECT status FROM photos WHERE hex=? AND expires>?',((hexcode or '').lower(),time.time())).fetchone()
            return row[0] if row else 'not_checked'

    def close(self):
        with self.lock:
            if self.db is not None:
                self.db.close(); self.db=None


_store = PhotoCache(Path(__file__).resolve().parent/'data'/'live'/'photos.sqlite')
lookup = _store.lookup
diagnostics = _store.diagnostics
photo_status = _store.photo_status
