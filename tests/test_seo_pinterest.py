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


def produkt_de(name, kategorien=(), beschreibung="", kurz="", rahmen=()):
    attribute = [{"name": "Stickrahmengröße", "terms": [{"name": r} for r in rahmen]}] if rahmen else []
    return Produkt.aus_store_api({
        "id": 1, "name": name, "slug": "x", "permalink": "https://elfenidee.com/produkt/x/", "description": beschreibung,
        "short_description": kurz, "tags": [], "categories": [{"name": k} for k in kategorien],
        "attributes": attribute, "images": [],
    })


class PinterestDe(unittest.TestCase):
    def setUp(self):
        self.stil = yaml.safe_load((WURZEL / "stil/elfenidee/stil.yml").read_text(encoding="utf-8"))

    def test_deutsch_mit_angaben(self):
        p = produkt_de("Stickdatei Katze im Korb 10 x 10 cm", ["Tiere", "10x10 Rahmen"],
                       beschreibung="Eine verschlafene Katze im Weidenkorb. Motivgröße: 8,42 x 9,69 cm Farben: 6 Stiche: ca. 9865",
                       rahmen=["10 x 10 cm", "13 x 18 cm"])
        pin = seo.pinterest(p, self.stil)
        self.assertEqual(pin["titel"], "Katze im Korb – Stickdatei für die Stickmaschine")
        b = pin["beschreibung"]
        self.assertTrue(b.startswith("Eine verschlafene Katze im Weidenkorb."))
        for teil in ("2 Rahmengrößen: 10×10 · 13×18 cm.", "6 Farben · ca. 9.865 Stiche.",
                     "Sofort-Download von Elfenidee – elfenidee.com", "#stickdatei #maschinensticken #tiere"):
            self.assertIn(teil, b)
        self.assertNotIn("Formate:", b)          # Clemens 20.12.2026: keine Formatliste, nichts doppelt
        self.assertEqual(b.count("Stickdatei für die Stickmaschine"), 0)
        self.assertNotIn("Machine embroidery", b)
        self.assertNotIn("Größe:", b)   # bei mehreren Rahmengrößen keine Einzelgröße (wie im Video)
        self.assertEqual(pin["alt_text"], "Katze im Korb – Stickdatei von Elfenidee")
        self.assertEqual(pin["link"], "https://elfenidee.com/produkt/x/")

    def test_technik_nicht_als_einleitung(self):
        p = produkt_de("Stickdatei Stern", beschreibung="Motivgröße: 8,42 x 9,69 cm Farben: 6 Stiche: ca. 9865")
        b = seo.pinterest(p, self.stil)["beschreibung"]
        self.assertTrue(b.startswith("Größe: 8,4 × 9,7 cm."))
        self.assertIn("Größe: 8,4 × 9,7 cm.", b)

    def test_gratis_hinweis(self):
        p = produkt_de("Stickdatei Stern Kostprobe", ["Kostenlose Stickdateien - Kostproben"])
        self.assertIn("Gratis-Download, ohne Kundenkonto.", seo.pinterest(p, self.stil)["beschreibung"])  # stil.yml elfenidee
        ohne = {k: v for k, v in self.stil.items() if k != "pin_gratis_hinweis"}
        self.assertIn("Gratis-Download.", seo.pinterest(p, ohne)["beschreibung"])
        stil = {**self.stil, "pin_gratis_hinweis": "Kostenlos nach Anmeldung im Shop."}
        b = seo.pinterest(p, stil)["beschreibung"]
        self.assertIn("Kostenlos nach Anmeldung im Shop.", b)
        self.assertNotIn("Sofort-Download", b)

    def test_titel_ohne_doppelte_art(self):
        for name, titel in (("Lace Herbstlaub Mega Set – FSL Stickdatei", "Lace Herbstlaub Mega Set – FSL Stickdatei für die Stickmaschine"),
                            ("FSL Stickdatei Christbaum Schmuck", "Christbaum Schmuck – FSL Stickdatei für die Stickmaschine"),
                            ("Christbaumhänger Riesen Set – 17 FSL Stickdateien", "Christbaumhänger Riesen Set – FSL Stickdatei für die Stickmaschine")):
            self.assertEqual(seo.pinterest(produkt_de(name, ["Free Standing Lace"]), self.stil)["titel"], titel)

    def test_grenzen(self):
        p = produkt_de("Stickdatei " + "Sehr langer Name " * 10, ["Tiere"], beschreibung="Wort " * 300 + ".")
        pin = seo.pinterest(p, self.stil)
        self.assertLessEqual(len(pin["titel"]), seo.PIN_TITEL_MAX)
        self.assertLessEqual(len(pin["beschreibung"]), seo.PIN_BESCHREIBUNG_MAX)
        self.assertLessEqual(pin["beschreibung"].count("#"), seo.PIN_HASHTAGS_MAX)

    def test_englisch_bleibt(self):
        stil = yaml.safe_load((WURZEL / "stil/elvesideas/stil.yml").read_text(encoding="utf-8"))
        p = Produkt.aus_datei(sorted((WURZEL / "beispiele").glob("*/produkt.json"))[0])
        self.assertIn("for your embroidery machine", seo.pinterest(p, stil)["beschreibung"])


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
            self.assertEqual(stil["formate"], "dst · exp · hus · jef · pes · sew · vip · vp3 · xxx")


class EigeneTexteElvesideas(unittest.TestCase):
    """pinterest/texte/elvesideas.yml: Grenzen und Pflichtfelder (englisch, Clemens prüft den Inhalt)."""

    def test_grenzen_und_felder(self):
        texte = yaml.safe_load((WURZEL / "pinterest/texte/elvesideas.yml").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(texte), 107)
        for slug, t in texte.items():
            self.assertEqual(set(t), {"titel", "beschreibung", "alt_text"}, slug)
            self.assertLessEqual(len(t["titel"]), seo.PIN_TITEL_MAX, slug)
            self.assertLessEqual(len(t["beschreibung"]), seo.PIN_BESCHREIBUNG_MAX, slug)
            self.assertLessEqual(t["beschreibung"].count("#"), seo.PIN_HASHTAGS_MAX, slug)
            self.assertTrue(t["alt_text"].strip(), slug)
            self.assertNotRegex(t["beschreibung"] + t["titel"], r"[€$]\s?\d|\d\s?(€|EUR|USD)", f"{slug}: kein Preis")
