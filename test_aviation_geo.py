import unittest
from collections import Counter
from aviation_geo import airport,distance,geographic
class TestGeo(unittest.TestCase):
 def test_distance(self):
  a,b=airport('LBA'),airport('RIX');self.assertTrue(800<distance(a,b)<1000);self.assertAlmostEqual(distance(a,b),distance(b,a));self.assertEqual(distance(a,a),0)
 def test_stats(self):
  g=geographic(Counter({('LBA','RIX'):3,('MAN','ARN'):1,('BAD','RIX'):2}));self.assertEqual(g['mapped_encounters'],4);self.assertEqual(g['missing'],2);self.assertEqual(g['airports'],4);self.assertEqual(g['longest']['origin']['code'],'LBA')
 def test_empty(self):
  self.assertIsNone(geographic(Counter())['longest'])
if __name__=='__main__':unittest.main()
