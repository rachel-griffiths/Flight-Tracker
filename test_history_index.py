import csv, tempfile, unittest, sqlite3, os
from pathlib import Path
from aviation_stats import stats, _cache

class IncrementalHistoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.folder=Path(self.tmp.name);self.a=self.folder/'scarborough.csv';self.b=self.folder/'scarborough-v2.csv'
        self.fields='utc location hex callsign registration type altitude_ft speed_kt distance_nm origin destination route_status route_source'.split()
        self.base=dict(location='scarborough',hex='abc123',callsign='DLH1',type='B748',origin='FRA',destination='JFK',route_status='found',route_source='HexDB')
    def row(self, time, **kwargs):return dict(self.base,utc='2026-12-05T'+time+'+00:00',**kwargs)
    def write(self,p,rows,append=False):
        with p.open('a' if append else 'w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=self.fields)
            if not append:w.writeheader()
            w.writerows(rows)
    def stats(self):return stats(self.folder,'scarborough')
    def test_append_overlap_out_of_order_and_restart(self):
        a=self.row('10:00:00');b=self.row('10:40:00');c=self.row('10:20:00')
        self.write(self.a,[a,b]);self.assertEqual(self.stats()['encounters'],2)
        self.write(self.b,[a,c]);s=self.stats();self.assertEqual((s['observations'],s['encounters']),(3,1))
        self.write(self.b,[self.row('12:00:00',distance_nm='2')],True);s=self.stats();self.assertEqual((s['observations'],s['encounters']),(4,2))
        _cache.clear();self.assertEqual(self.stats(),s)
        with sqlite3.connect(self.folder/'scarborough-history-v2.sqlite') as db:
            self.assertEqual(db.execute('SELECT count(*) FROM dirty').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT count(*) FROM observations').fetchone()[0],5)
    def test_replacement_truncation_and_deletion(self):
        self.write(self.a,[self.row('10:00:00'),self.row('10:01:00')]);self.write(self.b,[self.row('12:00:00')]);self.assertEqual(self.stats()['observations'],3)
        replacement=self.folder/'replacement';self.write(replacement,[self.row('13:00:00')]);os.replace(replacement,self.a)
        self.assertEqual(self.stats()['observations'],2)
        self.b.unlink();self.assertEqual(self.stats()['observations'],1)
        self.write(self.a,[]);self.assertEqual(self.stats()['observations'],0)
    def test_partial_record(self):
        self.write(self.a,[self.row('10:00:00')]);self.assertEqual(self.stats()['observations'],1)
        import io
        buf=io.StringIO();csv.DictWriter(buf,fieldnames=self.fields).writerow(self.row('10:01:00'));line=buf.getvalue().encode()
        with self.a.open('ab') as f:f.write(line[:20])
        self.assertEqual(self.stats()['observations'],1)
        with self.a.open('ab') as f:f.write(line[20:])
        self.assertEqual(self.stats()['observations'],2)
    def test_duplicate_precedence_and_privacy(self):
        a=self.row('10:00:00');b=dict(a,origin='LHR',destination='SFO');c=dict(self.row('11:00:00'),route_source='ADSBDB')
        self.write(self.a,[a]);self.write(self.b,[b,c]);s=self.stats();self.assertEqual(s['observations'],2);self.assertEqual(s['withheld'],1);self.assertEqual(s['origins'][0]['code'],'FRA')
        with sqlite3.connect(self.folder/'scarborough-history-v2.sqlite') as db:
            import json
            payload=json.loads(db.execute("SELECT payload FROM observations WHERE payload LIKE '%ADSBDB%'").fetchone()[0]);self.assertNotIn('origin',payload);self.assertNotIn('destination',payload)
