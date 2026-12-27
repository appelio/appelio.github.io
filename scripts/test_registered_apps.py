import json
import tempfile
import unittest
from pathlib import Path
from registered_apps import load_registered, external_url

class RegistryTests(unittest.TestCase):
    def test_registered(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"registered.json"
            app = {"id":"demo", "name":"Demo", "url":"https://example.org/app/", "description":"A browser-based CAD app", "topics":["cad"]}
            path.write_text(json.dumps({"schema":1,"apps":[app]}))
            row = load_registered(path)["external/demo"]
            self.assertTrue(row["registered"])
            self.assertEqual(row["url"],app["url"])
            path.write_text(json.dumps({"schema":1,"apps":[app,app]}))
            with self.assertRaises(ValueError): load_registered(path)
    def test_url(self):
        for v in ["http://example.org","https://127.0.0.1","https://localhost","https://my.local","https://user@example.org","https://example.org:8080", "javascript:alert(1)"]:
            self.assertFalse(external_url(v),v)
        self.assertTrue(external_url("https://example.org/app/"))

if __name__ == "__main__":
    unittest.main()
