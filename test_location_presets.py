import unittest, tempfile
from pathlib import Path
from location_presets import Presets
class LocationTests(unittest.TestCase):
    def test_lifecycle(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'locations.json'; defaults={'scarborough':(54,-.4),'stockholm':(59,18)}
            r=Presets(p,defaults); self.assertEqual(r.rows['scarborough']['name'],'Scarborough')
            key=r.add('york',53.96,-1.08); self.assertEqual(key,'york')
            self.assertEqual(Presets(p,defaults).rows[key]['name'],'York')
            with self.assertRaises(ValueError): r.archive(key,key)
            r.archive(key,'scarborough'); self.assertNotIn(key,r.active()); self.assertIn(key,r.rows)
            r=Presets(p,defaults); self.assertNotIn(key,r.active()); r.restore(key); self.assertIn(key,r.active())
            with self.assertRaises(ValueError): r.add('York',0,0)
            for lat,lon in [(91,0),(0,181),(float('nan'),0),(None,0)]:
                with self.assertRaises(ValueError): r.add('Test',lat,lon)
            self.assertNotIn('/',r.add('../Test',0,0))
if __name__=='__main__': unittest.main()
