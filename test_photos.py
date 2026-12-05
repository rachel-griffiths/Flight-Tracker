import io, json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from photos import PhotoCache, FOUND_TTL, MISSING_TTL, ERROR_TTL

class PhotoTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=Path(self.tmp.name)/'photos.sqlite'; self.cache=PhotoCache(self.path)
        self.clock=patch('photos.time.time',return_value=1000000); self.now=self.clock.start()
        self.network=patch('photos.urlopen'); self.http=self.network.start()
    def tearDown(self):
        self.cache.close(); self.network.stop(); self.clock.stop(); self.tmp.cleanup()
    def restart(self):
        self.cache.close(); self.cache=PhotoCache(self.path)
    def response(self, data):
        self.http.return_value=io.BytesIO(json.dumps(data).encode())
    def test_found_restart_expiry(self):
        self.response({'images':{'thumbnail':'https://example.org/photo','photographer':'Test'}})
        self.assertEqual(self.cache.lookup('ABC123')['status'],'found'); self.restart()
        self.assertEqual(self.cache.lookup('abc123')['photographer'],'Test'); self.assertEqual(self.http.call_count,1)
        self.assertEqual(self.cache.diagnostics()['photo_cache_hits'],1)
        self.assertEqual(self.cache.photo_status('abc123'),'found')
        self.now.return_value+=FOUND_TTL+1; self.response({'images':{}})
        self.assertEqual(self.cache.lookup('abc123')['status'],'missing'); self.assertEqual(self.http.call_count,2)
    def test_missing_restart_expiry(self):
        self.response({}); self.assertEqual(self.cache.lookup('abc123')['status'],'missing'); self.restart()
        self.assertEqual(self.cache.lookup('abc123')['status'],'missing'); self.assertEqual(self.http.call_count,1)
        self.now.return_value+=MISSING_TTL+1; self.response({}); self.cache.lookup('abc123'); self.assertEqual(self.http.call_count,2)
    def test_cooldown_restart(self):
        self.http.side_effect=HTTPError('https://example.org',429,'rate limit',{'Retry-After':'3600'},None)
        self.assertEqual(self.cache.lookup('abc123')['status'],'unavailable'); self.restart()
        self.assertEqual(self.cache.lookup('abc124')['status'],'pending'); self.assertEqual(self.http.call_count,1)
        self.now.return_value+=1801; self.assertEqual(self.cache.lookup('abc124')['status'],'pending')
        self.now.return_value+=1800; self.http.side_effect=None; self.response({}); self.assertEqual(self.cache.lookup('abc124')['status'],'missing')
    def test_error_and_spacing(self):
        self.http.side_effect=OSError('offline'); self.cache.lookup('abc123'); self.restart()
        self.assertEqual(self.cache.lookup('abc124')['status'],'pending'); self.assertEqual(self.cache.lookup('abc123')['status'],'unavailable')
        self.now.return_value+=ERROR_TTL+1; self.http.side_effect=None; self.response({}); self.assertEqual(self.cache.lookup('abc123')['status'],'missing')
    def test_invalid(self):
        self.assertEqual(self.cache.lookup('invalid')['status'],'missing'); self.http.assert_not_called()

if __name__=='__main__': unittest.main()
