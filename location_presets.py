"""Local location presets; archived entries retain their stable log IDs."""
import json, math, re, unicodedata, os
from pathlib import Path

class Presets:
    def __init__(self, path, defaults):
        self.path=Path(path)
        self.rows={k:dict(name=k.title(),lat=v[0],lon=v[1],archived=False) for k,v in defaults.items()}
        if self.path.exists():
            self.rows=json.loads(self.path.read_text(encoding='utf-8'))
    def active(self):
        return {k:v for k,v in self.rows.items() if not v['archived']}
    def save(self, rows):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        tmp=self.path.with_suffix('.tmp')
        with tmp.open('w',encoding='utf-8') as f:
            json.dump(rows,f,ensure_ascii=False,indent=2); f.flush(); os.fsync(f.fileno())
        os.replace(tmp,self.path); self.rows=rows
    def add(self,name,lat,lon):
        if not isinstance(name,str) or not (1<=len(name.strip())<=70) or any(ord(c)<32 for c in name): raise ValueError('Enter a city name (1–70 characters).')
        name=name.strip()
        if name.islower(): name=name.title()
        if type(lat) not in (float,int) or type(lon) not in (float,int) or not math.isfinite(lat) or not math.isfinite(lon) or not -90<=lat<=90 or not -180<=lon<=180: raise ValueError('Enter latitude −90 to 90 and longitude −180 to 180.')
        slug=re.sub(r'[^a-z0-9]+','-',unicodedata.normalize('NFKD',name).encode('ascii','ignore').decode().lower()).strip('-') or 'location'
        slug=slug[:70].rstrip('-')
        if slug.endswith('-v2') or re.fullmatch(r'con|prn|aux|nul|com[1-9]|lpt[1-9]',slug): slug+='-city'
        key=slug; i=2
        for k,v in self.rows.items():
            if v['name'].casefold()==name.casefold():
                if v['archived'] and abs(v['lat']-lat)<1e-6 and abs(v['lon']-lon)<1e-6: return self.restore(k)
                raise ValueError('That name already exists. Restore the archived preset or choose a distinct name.')
        while key in self.rows: key=f'{slug}-{i}'; i+=1
        self.save({**self.rows,key:dict(name=name,lat=lat,lon=lon,archived=False)}); return key
    def archive(self,key,current):
        if key not in self.active(): raise ValueError('Unknown active location.')
        if key==current: raise ValueError('Switch to another location before removing this one.')
        if len(self.active())<=1: raise ValueError('Keep at least one active location.')
        self.save({**self.rows,key:{**self.rows[key],'archived':True}})
    def restore(self,key):
        if key not in self.rows or not self.rows[key]['archived']: raise ValueError('Unknown archived location.')
        self.save({**self.rows,key:{**self.rows[key],'archived':False}}); return key
