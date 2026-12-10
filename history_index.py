"""Disposable, incremental on-disk index of observation CSVs.
CSV files remain authoritative; only complete CSV records are indexed.
"""
import csv
import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

FIELDS = ('registration','type','operator','aircraft_name','category','rare',
          'origin','destination','route_status','route_source','photo_status',
          'altitude_ft','speed_kt','distance_nm')

class PartialRecord(Exception):
    pass

def lines(f, limit):
    while f.tell() < limit:
        raw = f.readline(limit-f.tell())
        if not raw.endswith(b'\n'):
            raise PartialRecord()
        yield raw.decode('utf-8-sig' if f.tell()==len(raw) else 'utf-8')

def fingerprint(f, offset):
    f.seek(0)
    first = f.read(min(offset,4096))
    f.seek(max(0,offset-4096))
    return hashlib.sha256(first+f.read(min(offset,4096))).hexdigest()

def connect(folder, location):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(folder/(location+'-history-v2.sqlite'), timeout=30)
    db.execute('PRAGMA cache_size=-4096')
    db.execute('PRAGMA temp_store=FILE')
    db.executescript('''
      CREATE TABLE IF NOT EXISTS sources (source INTEGER PRIMARY KEY, device INTEGER, inode INTEGER,
        size INTEGER, mtime INTEGER, offset INTEGER, fingerprint TEXT, skipped INTEGER);
      CREATE TABLE IF NOT EXISTS observations (source INTEGER, seq INTEGER, ident TEXT, call TEXT,
        t REAL, payload TEXT, PRIMARY KEY(source,ident,call,t));
      CREATE INDEX IF NOT EXISTS observation_group ON observations(ident,call,t,source);
      CREATE TABLE IF NOT EXISTS dirty (ident TEXT, call TEXT, PRIMARY KEY(ident,call));
      CREATE TABLE IF NOT EXISTS summaries (ident TEXT, call TEXT, seq0 INTEGER, seq1 INTEGER,
        encounters TEXT, ticks TEXT, PRIMARY KEY(ident,call));
      CREATE TRIGGER IF NOT EXISTS observation_added AFTER INSERT ON observations BEGIN
        INSERT OR IGNORE INTO dirty VALUES (NEW.ident,NEW.call);
      END;
      CREATE TRIGGER IF NOT EXISTS observation_removed AFTER DELETE ON observations BEGIN
        INSERT OR IGNORE INTO dirty VALUES (OLD.ident,OLD.call);
      END;
    ''')
    return db

def sync(db, paths, location):
    """Append only new complete records; rebuild a source after replacement/truncation.
    Assumes growing logs are append-only (checks inode and boundary fingerprints).
    """
    with db:
        for source, p in enumerate(paths):
            old = db.execute('SELECT device,inode,size,mtime,offset,fingerprint,skipped FROM sources WHERE source=?',(source,)).fetchone()
            if not p.is_file():
                if old:
                    db.execute('DELETE FROM observations WHERE source=?',(source,))
                    db.execute('DELETE FROM sources WHERE source=?',(source,))
                continue
            with p.open('rb') as f:
                import os
                st=os.fstat(f.fileno()); sig=(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)
                if old and tuple(old[:4])==sig: continue
                append=bool(old and tuple(old[:2])==sig[:2] and st.st_size>old[2] and fingerprint(f,old[4])==old[5])
                if not append:
                    db.execute('DELETE FROM observations WHERE source=?',(source,))
                offset=old[4] if append else 0; skipped=old[6] if append else 0
                f.seek(0)
                batch=[]
                try:
                    header=next(csv.reader(lines(f,st.st_size),strict=True))
                    if not offset: offset=f.tell()
                    f.seek(offset)
                    reader=csv.reader(lines(f,st.st_size),strict=True)
                    for values in reader:
                        seq=offset; offset=f.tell()
                        if not values: continue
                        r=dict(zip(header,values))
                        try:
                            t=datetime.fromisoformat(r['utc'].replace('Z','+00:00'))
                            if t.tzinfo is None:t=t.replace(tzinfo=timezone.utc)
                            t=t.timestamp()
                            ident=(r.get('hex') or r.get('registration') or '').strip().upper()
                            call=(r.get('callsign') or '').strip().upper()
                            if not ident or (r.get('location') or '').lower()!=location:raise ValueError()
                        except (ValueError,TypeError,KeyError,AttributeError,OverflowError):skipped+=1;continue
                        payload={k:r[k] for k in FIELDS if r.get(k)}
                        if r.get('route_status')=='not_logged' or (r.get('route_source') or '').lower()=='adsbdb':
                            payload.pop('origin',None);payload.pop('destination',None)
                        batch.append((source,seq,ident,call,t,json.dumps(payload,separators=(',',':'),ensure_ascii=False)))
                        if len(batch)>=1000:
                            db.executemany('INSERT OR IGNORE INTO observations VALUES (?,?,?,?,?,?)',batch);batch.clear()
                except (PartialRecord,StopIteration):
                    pass
                # A partial header has no completed records.
                db.executemany('INSERT OR IGNORE INTO observations VALUES (?,?,?,?,?,?)',batch)
                db.execute('INSERT OR REPLACE INTO sources VALUES (?,?,?,?,?,?,?,?)',(source,*sig,offset,fingerprint(f,offset),skipped))

def dirty_groups(db):
    # Fetch bounded batches so writing summaries does not invalidate the cursor.
    while True:
        batch=db.execute('SELECT ident,call FROM dirty LIMIT 128').fetchall()
        if not batch:return
        for ident,call in batch:yield ident,call

def save_summary(db,ident,call,encounters,ticks):
    if encounters:
        seq0,seq1=db.execute('SELECT MIN(CASE WHEN source=0 THEN seq END), MIN(CASE WHEN source=1 THEN seq END) FROM observations WHERE ident=? AND call=?',(ident,call)).fetchone()
        db.execute('INSERT OR REPLACE INTO summaries VALUES (?,?,?,?,?,?)',(ident,call,seq0,seq1,json.dumps(encounters,separators=(',',':')),json.dumps(sorted(ticks),separators=(',',':'))))
    else:
        db.execute('DELETE FROM summaries WHERE ident=? AND call=?',(ident,call))
    db.execute('DELETE FROM dirty WHERE ident=? AND call=?',(ident,call))

def summaries(db):
    for encounters,ticks in db.execute('SELECT encounters,ticks FROM summaries ORDER BY seq0 IS NULL,seq0,seq1'):
        yield json.loads(encounters),json.loads(ticks)

def rows(db,ident,call):
    previous=None
    for t,payload in db.execute('SELECT t,payload FROM observations WHERE ident=? AND call=? ORDER BY t,source',(ident,call)):
        if t==previous:continue
        previous=t
        yield t,json.loads(payload)
