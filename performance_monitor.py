"""Bounded in-memory performance history and persistent CSV samples."""
import csv, os, time, threading
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
try:
    import psutil
except ImportError:
    psutil = None

class Monitor:
    def __init__(self, folder):
        self.folder=Path(folder); self.path=self.folder/'performance.csv'
        self.lock=threading.Lock(); self.started=time.monotonic(); self.rows=deque(maxlen=120)
        self.proc=None
        self.peak=0; self.total=0; self.count=0; self.stats_ms=None; self.error=None
        try:
            if psutil:
                self.proc=psutil.Process(); self.proc.cpu_percent(None)
        except Exception as e:
            self.proc=None; self.error=str(e)
    def sample(self):
        if not self.proc: return
        with self.lock:
            rss=round(self.proc.memory_info().rss/1048576,2)
            self.peak=max(self.peak,rss); self.total+=rss; self.count+=1
            row=dict(utc=datetime.now(timezone.utc).isoformat(),pid=os.getpid(),uptime_s=round(time.monotonic()-self.started),python_rss_mib=rss,python_cpu_pct=round(self.proc.cpu_percent(None),2),system_available_mib=round(psutil.virtual_memory().available/1048576,2),last_statistics_ms=self.stats_ms)
            self.rows.append(row)
            try:
                self.folder.mkdir(parents=True,exist_ok=True)
                header=not self.path.exists() or not self.path.stat().st_size
                with self.path.open('a',newline='',encoding='utf-8') as f:
                    w=csv.DictWriter(f,fieldnames=list(row));
                    if header:w.writeheader()
                    w.writerow(row)
                self.error=None
            except OSError as e:self.error=str(e)
    def run(self, stop):
        while not stop.is_set():
            try:self.sample()
            except Exception as e:
                with self.lock:self.error=str(e)
            stop.wait(30)
    def statistics(self, elapsed):
        with self.lock:self.stats_ms=round(elapsed*1000,1)
    def snapshot(self):
        with self.lock:
            sizes={'database_mib':0,'observation_mib':0}
            for p in self.folder.glob('*'):
                try:
                    if p.suffix=='.csv' and p!=self.path:sizes['observation_mib']+=p.stat().st_size/1048576
                    elif p.suffix in ('.sqlite','.db','.sqlite3') or p.name.endswith(('-wal','-shm')):sizes['database_mib']+=p.stat().st_size/1048576
                except OSError:pass
            return dict(enabled=self.proc is not None,error=self.error,latest=self.rows[-1] if self.rows else {},history=list(self.rows),peak_mib=self.peak if self.count else None,average_mib=round(self.total/self.count,2) if self.count else None,statistics_ms=self.stats_ms,**{k:round(v,2) for k,v in sizes.items()})
