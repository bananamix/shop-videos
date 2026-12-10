"""Tests für den Prototyp-Renderer. Aufruf: python -m unittest discover -s tests"""
import unittest
from pathlib import Path

import yaml
from PIL import Image

from renderer import prototyp
from renderer.prototyp import Prototyp, aus_zurueck, naht, tippen

WURZEL = Path(__file__).resolve().parent.parent
TEXTE = {"hook": ["Freshly Hatched Chick"], "info": ["Machine embroidery design", "2 sizes: small · medium"],
         "ende": ["Download now", "elvesideas.com"]}


def bilder(n=3):
    return [Image.new("RGB", (300, 300), (40 * i + 30, 90, 60)) for i in range(n)]


def clip(fmt="galerie"):
    stil_ordner = WURZEL / "stil" / "elvesideas"
    stil = yaml.safe_load((stil_ordner / "stil.yml").read_text(encoding="utf-8"))
    return Prototyp(bilder(), TEXTE, fmt, stil, stil_ordner, seed=1)


class TestHilfen(unittest.TestCase):
    def test_aus_zurueck_schwingt_ueber_und_landet(self):
        werte = [aus_zurueck(i / 100) for i in range(101)]
        self.assertGreater(max(werte), 1.0)
        self.assertAlmostEqual(werte[-1], 1.0)
        self.assertAlmostEqual(aus_zurueck(0), 0)

    def test_naht_nichts_bei_null_und_waechst(self):
        leer = Image.new("RGB", (200, 50), "white")
        naht(leer, [(10, 25), (190, 25)], 0.0, (0, 0, 0))
        self.assertEqual(leer.getextrema(), ((255, 255), (255, 255), (255, 255)))
        halb, voll = Image.new("RGB", (200, 50), "white"), Image.new("RGB", (200, 50), "white")
        naht(halb, [(10, 25), (190, 25)], 0.5, (0, 0, 0))
        naht(voll, [(10, 25), (190, 25)], 1.0, (0, 0, 0))
        dunkel = lambda b: sum(1 for p in b.getdata() if p[0] < 128)
        self.assertGreater(dunkel(halb), 0)
        self.assertGreater(dunkel(voll), dunkel(halb))

    def test_tippen_zeigt_anteil_der_buchstaben(self):
        font = prototyp.ImageFont.truetype(str(WURZEL / "stil/elvesideas/schrift/KaushanScript-Regular.ttf"), 60)
        a, b = Image.new("RGB", (600, 100), "white"), Image.new("RGB", (600, 100), "white")
        tippen(a, ["Hello world"], font, 300, 10, 0.3, (0, 0, 0))
        tippen(b, ["Hello world"], font, 300, 10, 1.0, (0, 0, 0))
        dunkel = lambda im: sum(1 for p in im.getdata() if p[0] < 128)
        self.assertLess(dunkel(a), dunkel(b))
        leer = Image.new("RGB", (600, 100), "white")
        tippen(leer, ["Hello"], font, 300, 10, 0.0, (0, 0, 0))
        self.assertEqual(dunkel(leer), 0)


class TestClip(unittest.TestCase):
    def test_bilder_haben_formatgroesse_und_aendern_sich(self):
        for fmt, groesse in (("galerie", (1080, 1080)), ("reel", (1080, 1920))):
            c = clip(fmt)
            rahmen = [c.frame(t) for t in (0.0, 1.0, 3.0, 8.0, 11.2, 14.9)]
            for r in rahmen:
                self.assertEqual(r.size, groesse)
            self.assertGreater(len({r.tobytes() for r in rahmen}), 4)

    def test_titel_in_einer_zeile_wenn_er_passt(self):
        c = clip("galerie")
        self.assertEqual(c.titel_zeilen, ["Freshly Hatched Chick"])
        self.assertTrue(c.schreib_pfad.endswith("KaushanScript-Regular.ttf"))

    def test_keine_karte_im_unteren_reel_bereich(self):
        # Instagram verdeckt unten ~400 px: Karten und Band dürfen dort nicht stehen
        c = clip("reel")
        for cx, cy, _, breite in c.slots:
            self.assertLess(cy + breite * 1.1 / 2, 1920 - 400)
        self.assertLess(c.band_y + 110, 1920 - 400)


if __name__ == "__main__":
    unittest.main()
