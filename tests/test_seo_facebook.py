"""Facebook-Captions (renderer.seo.facebook)."""
import unittest
from pathlib import Path

import yaml

from renderer import seo
from renderer.daten import Produkt

WURZEL = Path(__file__).resolve().parent.parent


def stil(shop):
    return yaml.safe_load((WURZEL / "stil" / shop / "stil.yml").read_text(encoding="utf-8"))


def produkt(name, kategorien=(), permalink="https://elfenidee.com/produkt/x/"):
    return Produkt.aus_store_api({
        "id": 1, "name": name, "slug": "x", "permalink": permalink, "description": "Eine verschlafene Katze im Korb.",
        "short_description": "", "tags": [], "categories": [{"name": k} for k in kategorien], "attributes": [], "images": [],
    })


class FacebookCaption(unittest.TestCase):
    def test_englisch(self):
        for datei in sorted((WURZEL / "beispiele").glob("*/produkt.json")):
            p = Produkt.aus_datei(datei)
            fb = seo.facebook(p, stil("elvesideas"))
            self.assertEqual(fb["link"], p.permalink)
            self.assertTrue(fb["text"].endswith(p.permalink))
            self.assertNotIn("#", fb["text"])
            self.assertNotIn("€", fb["text"])

    def test_deutsch(self):
        fb = seo.facebook(produkt("Stickdatei Katze im Korb", ["Tiere"]), stil("elfenidee"))
        self.assertTrue(fb["text"].startswith("Katze im Korb – Stickdatei für die Stickmaschine\n\n"))
        self.assertIn("Sofort-Download bei Elfenidee: https://elfenidee.com/produkt/x/", fb["text"])
        self.assertNotIn("#", fb["text"])

    def test_gratis(self):
        p = produkt("Stickdatei Stern Kostprobe", ["Kostenlose Stickdateien - Kostproben"])
        text = seo.facebook(p, stil("elfenidee"))["text"]
        self.assertIn("Gratis-Download, ohne Kundenkonto.", text)
        self.assertNotIn("Sofort-Download", text)

    def test_ohne_link(self):
        text = seo.facebook(produkt("Stickdatei Stern", permalink=""), stil("elfenidee"))["text"]
        self.assertNotIn("Download bei", text)

    def test_in_seo_json(self):
        a = seo.angaben(produkt("Stickdatei Stern"), stil("elfenidee"))
        self.assertIn("facebook", a)


if __name__ == "__main__":
    unittest.main()
