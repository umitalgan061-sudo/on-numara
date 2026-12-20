import unittest
import app

class LocalApiSecurityTests(unittest.TestCase):
    def test_host_and_origin_checks(self):
        self.assertTrue(app.allowed_request('127.0.0.1:8788', None, 8788))
        self.assertTrue(app.allowed_request('localhost:8788', 'http://localhost:8788', 8788))
        self.assertFalse(app.allowed_request('evil.example:8788', None, 8788))
        self.assertFalse(app.allowed_request('127.0.0.1:8788', 'https://evil.example', 8788))
        self.assertFalse(app.allowed_request(None, None, 8788))
        self.assertFalse(app.allowed_request('127.0.0.1:9999', None, 8788))

    def test_heavy_endpoints_rate_limited(self):
        app.LAST.clear()
        self.assertFalse(app.rate_limited('/api/experiment', 100.0))
        self.assertTrue(app.rate_limited('/api/experiment', 100.5))
        self.assertFalse(app.rate_limited('/api/experiment', 103.0))
        self.assertFalse(app.rate_limited('/api/sync', 100.0))

if __name__ == '__main__': unittest.main()
