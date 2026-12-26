import unittest
from translate_catalog import update


class Engine:
    def __init__(self, fail=False):
        self.calls = []
        self.fail = fail

    def route(self, src, target):
        return [(src, target)] if src in ("ja", "en", "es") else None

    def prepare(self, routes):
        pass

    def translate(self, text, route):
        self.calls.append((text, route))
        if self.fail:
            raise RuntimeError("temporary download error")
        return f"{route[-1][1]}: {text}"


def detect(raw, hint=""):
    return "ja" if raw.startswith("日本") else "es" if raw.startswith("Español") else "und" if raw.startswith("??") else "en"


def catalog(*apps):
    return {"schema": 1, "apps": list(apps)}


def app(repo="example/a", desc="Español: CAD"):
    return {"repo": repo, "description": desc, "excerpt": "English README"}


class TranslationTest(unittest.TestCase):
    def test_incremental(self):
        e = Engine()
        c = catalog(app())
        first = update(c, {}, e, detect)
        self.assertEqual(len(e.calls), 3)
        self.assertEqual(first["apps"]["example/a"]["description"]["ja"], "ja: Español: CAD")
        e.calls.clear()
        self.assertEqual(update(c, first, e, detect), first)
        self.assertEqual(e.calls, [])
        second = update(catalog(app(desc="日本語の説明")), first, e, detect)
        self.assertEqual(len(e.calls), 1)
        self.assertNotIn("ja", second["apps"]["example/a"]["description"])
        self.assertEqual(second["apps"]["example/a"]["description"]["en"], "en: 日本語の説明")
        self.assertEqual(update(catalog(), second, e, detect)["apps"], {})

    def test_retry_and_fairness(self):
        c = catalog(app(), app("example/b"))
        e = Engine(fail=True)
        first = update(c, {}, e, detect, limit=1)
        self.assertNotIn("ja", first["apps"]["example/a"]["description"])
        e = Engine()
        second = update(c, first, e, detect, limit=1)
        self.assertIn("ja", second["apps"]["example/b"]["description"])
        self.assertNotIn("ja", second["apps"]["example/a"]["description"])
        third = update(c, second, e, detect)
        self.assertIn("ja", third["apps"]["example/a"]["description"])

    def test_unsupported(self):
        e = Engine()
        c = catalog(app(desc="?? unsupported"))
        first = update(c, {}, e, detect)
        self.assertEqual(first["apps"]["example/a"]["description"]["done"], ["en", "ja"])
        self.assertNotIn("ja", first["apps"]["example/a"]["description"])
        e.calls.clear()
        self.assertEqual(update(c, first, e, detect), first)
        self.assertEqual(e.calls, [])


if __name__ == "__main__":
    unittest.main()
