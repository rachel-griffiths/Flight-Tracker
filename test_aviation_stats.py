import csv, unittest, tempfile
from pathlib import Path
from aviation_stats import stats
class HistoryTests(unittest.TestCase):
    def test_encounters_and_privacy(self):
        fields='utc location hex callsign registration type altitude_ft speed_kt distance_nm origin destination route_status category route_source photo_status'.split()
        with tempfile.TemporaryDirectory() as d:
            def write(name,rows):
                with (Path(d)/name).open('w',newline='') as f:
                    w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
            base=dict(location='scarborough',hex='abc123',callsign='DLH1',registration='D-TEST',type='B748',altitude_ft='35000',speed_kt='450',distance_nm='5',origin='FRA',destination='JFK',route_status='found',category='Passenger',route_source='HexDB')
            a=dict(base,utc='2026-12-05T10:00:00+00:00');b=dict(base,utc='2026-12-05T10:00:10+00:00',distance_nm='3');c=dict(base,utc='2026-12-05T11:00:00+00:00',route_source='ADSBDB',photo_status='found')
            write('scarborough.csv',[a,b]);write('scarborough-v2.csv',[b,c])
            s=stats(d,'scarborough');self.assertEqual(s['observations'],3);self.assertEqual(s['encounters'],2);self.assertEqual(s['aircraft'],1);self.assertEqual(s['with_route'],1);self.assertEqual(s['withheld'],1);self.assertEqual(s['collection'][0]['photo_status'],'found');self.assertEqual(s['collection'][0]['count'],2);self.assertEqual(s['records'][-1]['value'],3);self.assertEqual(stats(d,'scarborough',category='Military')['encounters'],0);self.assertEqual(stats(d,'stockholm')['aircraft'],0)
if __name__=='__main__':unittest.main()
