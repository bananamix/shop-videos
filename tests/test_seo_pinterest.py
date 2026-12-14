"""Pin-Texte für Pinterest (renderer.seo.pinterest)."""
import json
import unittest
from pathlib import Path

import yaml

from renderer import seo
from renderer.daten import Produkt

WURZEL = Path(__file__).resolve().parent.parent


class PinterestSeo(unittest.TestCase):
    def setUp(self):
        self.stil = yaml.safe_load((WURZEL / "stil/elvesideas/stil.yml").read_text(encoding="utf-8"))
        self.produkte = [Produkt.aus_datei(p) for p in sorted((WURZEL / "beispiele").glob("*/produkt.json"))]

    def test_grenzen_und_felder(self):
        self.assertTrue(self.produkte)
        for p in self.produkte:
            pin = seo.pinterest(p, self.stil)
            self.assertLessEqual(len(pin["titel"]), seo.PIN_TITEL_MAX)
            self.assertLessEqual(len(pin["beschreibung"]), seo.PIN_BESCHREIBUNG_MAX)
            self.assertLessEqual(pin["beschreibung"].count("#"), seo.PIN_HASHTAGS_MAX)
            self.assertEqual(pin["link"], p.permalink)
            self.assertIn("embroidery", pin["titel"].lower())
            self.assertNotIn("€", pin["beschreibung"])

    def test_in_seo_json(self):
        a = seo.angaben(self.produkte[0], self.stil)
        self.assertIn("pinterest", a)
        json.dumps(a, ensure_ascii=False)

    def test_kuerzen(self):
        self.assertLessEqual(len(seo._kuerzen("wort " * 200, 50)), 50)


if __name__ == "__main__":
    unittest.main()


class TestMarke(unittest.TestCase):
    def test_von_elfenidee_und_by_elvesideas(self):
        import yaml
        from pathlib import Path as P
        wurzel = P(__file__).resolve().parent.parent
        for shop, erwartet in (("elfenidee", "von Elfenidee"), ("elvesideas", "by Elvesideas")):
            stil = yaml.safe_load((wurzel / "stil" / shop / "stil.yml").read_text(encoding="utf-8"))
            self.assertEqual(seo.von_marke(stil), erwartet)
            self.assertEqual(stil["formate"], "dst · exp · hus · jef · pes · vp3")
