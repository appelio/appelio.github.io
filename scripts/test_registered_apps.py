import json
import tempfile
import unittest
from pathlib import Path
from registered_apps import load_registered, external_url, CHECKS, load_blocked, is_blocked
from discover import classify

class RegistryTests(unittest.TestCase):
    def test_registered(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"registered.json"
            app = {"id":"demo", "status":"pending","name":"Demo", "url":"https://example.org/app/", "homepage":"https://example.org/", "manual":"https://example.org/manual/", "description":"A browser-based CAD app", "topics":["cad"]}
            def save(apps,blocked=[]): path.write_text(json.dumps({"schema":2,"apps":apps,"blocked":blocked}))
            save([app]);self.assertEqual(load_registered(path),{})
            app["status"]="rejected";save([app]);self.assertEqual(load_registered(path),{})
            app["status"]="approved";save([app])
            with self.assertRaises(ValueError):load_registered(path)
            app["review"]={**dict.fromkeys(CHECKS,"pass"),"date":"2026-12-27","evidence":"Tests and manual review recorded"}
            save([app]);row=load_registered(path)["external/demo"]
            self.assertTrue(row["reviewed"]);self.assertEqual(row["homepage"],app["homepage"])
            self.assertEqual(row["manual"],app["manual"])
            save([app],[{"repo":"external/demo","reason":"blocked in test"}]);self.assertEqual(load_registered(path),{})
            self.assertTrue(is_blocked(row,load_blocked(path)))
            app["review"]["reputation_check"]="pending";save([app])
            with self.assertRaises(ValueError):load_registered(path)
    def test_editorial_scope(self):
        self.assertTrue(is_blocked({"name":"Prayer tool","description":"Prayer times and Qibla","topics":["prayer-times"]},(set(),set())))
        for app in [
            {"name":"History of architecture","description":"Historical prayer times and mosque architecture","topics":["prayer-times"]},
            {"name":"History reader","description":"Religious history and Quran manuscripts","topics":["history"]},
            {"name":"General calendar","description":"Personal events and prayer times","topics":["calendar"]},
            {"name":"Chess","description":"Game by a religious community","topics":["game"]},
        ]: self.assertFalse(is_blocked(app,(set(),set())))
    def test_url(self):
        for v in ["http://example.org","https://127.0.0.1","https://localhost","https://my.local","https://user@example.org","https://example.org:8080","javascript:alert(1)"]:
            self.assertFalse(external_url(v),v)
        self.assertTrue(external_url("https://example.org/app/"))
    def test_auto_screening(self):
        r={"name":"CAD app","description":"browser tool","topics":["web-app"]}
        html='<html><script src="app.js"></script><main id="app"><canvas></canvas></main></html>'
        self.assertIsNotNone(classify(html,r))
        self.assertIsNone(classify(html.replace("<main",'<meta http-equiv="refresh" content="0; url=https://example.org/"><main'),r))
        self.assertIsNone(classify(html.replace("<main",'<script src="https://pagead2.googlesyndication.com/ad.js"></script>'+'<ins class="adsbygoogle"></ins>'*4+'<main'),r))

if __name__ == "__main__": unittest.main()

