"""Tests für Schnittplan und SEO-Angaben. Aufruf: python -m unittest discover -s tests"""
import unittest

from PIL import Image

from renderer import clip, seo
from renderer.daten import Produkt
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
TEXTE = {"hook": ["Name"], "info": ["a", "b", "c"], "ende": ["Download now", "elvesideas.com"]}


def bilder(n):
    return [Image.new("RGB", (100, 100), (i * 40, 0, 0)) for i in range(n)]


class TestSchnittplan(unittest.TestCase):
    def test_dauer_22_5_s(self):
        plan = clip.schnittplan(bilder(4), TEXTE, seed=1)
        self.assertAlmostEqual(sum(s.dauer for s in plan), 22.5)

    def test_reproduzierbar(self):
        a = clip.beschreibung(clip.schnittplan(bilder(4), TEXTE, seed=760))
        b = clip.beschreibung(clip.schnittplan(bilder(4), TEXTE, seed=760))
        self.assertEqual(a, b)

    def test_keine_direkten_wiederholungen(self):
        for seed in range(200):
            plan = clip.schnittplan(bilder(3), TEXTE, seed=seed)
            bew = [s.bewegung[:3] for s in plan]
            ueb = [s.uebergang for s in plan[1:-1]]
            for x, y in zip(bew, bew[1:]):
                self.assertNotEqual(x, y, f"seed {seed}: gleiche Bewegung hintereinander")
            for x, y in zip(ueb, ueb[1:]):
                self.assertNotEqual(x, y, f"seed {seed}: gleicher Übergang hintereinander")
            self.assertLessEqual(len(set(ueb)), 4)

    def test_ein_bild_reicht(self):
        plan = clip.schnittplan(bilder(1), TEXTE, seed=3)
        self.assertEqual(len(plan), 6)

    def test_uebergaenge_liefern_bild(self):
        a, b = Image.new("RGB", (64, 64), "red"), Image.new("RGB", (64, 64), "blue")
        for art in clip.UEBERGAENGE:
            for p in (0.0, 0.5, 1.0):
                self.assertEqual(clip.uebergang(a, b, p, art).size, (64, 64))


class TestSeo(unittest.TestCase):
    def test_dateiname(self):
        p = Produkt.aus_datei(WURZEL / "beispiele/vegetable-set1/produkt.json")
        a = seo.angaben(p, {"formate": "dst · pes"})
        self.assertEqual(a["dateiname"], "carrots-onions-garlic-and-peppers-machine-embroidery-design")
        self.assertIn("Formats: dst, pes.", a["beschreibung"])
        self.assertTrue(a["titel"].startswith("Carrots, onions"))

    def test_slug_kurz_und_sauber(self):
        self.assertEqual(seo.slugify("Lilly's Café – Ü & Co!"), "lilly-s-cafe-u-co")
        self.assertLessEqual(len(seo.slugify("wort " * 40)), 70)



class TestDatenblatt(unittest.TestCase):
    def test_beispiele(self):
        from renderer.render import ist_datenblatt
        datenblaetter = {"vegetable-set1/bilder/04-2225.jpg", "bread-and-croissant/bilder/08-870.jpg"}
        for f in sorted((WURZEL / "beispiele").glob("*/bilder/*.jpg")):
            rel = str(f.relative_to(WURZEL / "beispiele"))
            self.assertEqual(ist_datenblatt(Image.open(f)), rel in datenblaetter, rel)

if __name__ == "__main__":
    unittest.main()
