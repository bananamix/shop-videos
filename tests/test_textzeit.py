"""Mindestzeit für Text (stil.yml text_min_sek, elfenidee 3 s, Clemens 14.12.2026). Aufruf: python -m unittest discover -s tests"""
import unittest
from pathlib import Path

import yaml

from renderer import clip as clipmod
from renderer import prototyp
from renderer.grundform_rahmen import Stickrahmen
from renderer.prototyp import Prototyp
from renderer.varianten import Variante

from test_prototyp import bilder

WURZEL = Path(__file__).resolve().parent.parent
TEXTE = {"hook": ["Apfelblüte"], "info": ["Stickdatei für die Stickmaschine", "Größe: 8,4 × 9,7 cm",
                                          "Formate: dst, exp, hus, jef, pes", "ca. 11.800 Stiche · 10 Farben"],
         "ende": ["Zum Shop", "elfenidee.com"]}
BEWERTUNG = {"text": "Wunderschön gestickt", "rating": 5, "verified": True}


def stil(shop):
    ordner = WURZEL / "stil" / shop
    return yaml.safe_load((ordner / "stil.yml").read_text(encoding="utf-8")), ordner


class TestTextzeit(unittest.TestCase):
    def test_elfenidee_hat_mindestzeit_und_spruch(self):
        s, _ = stil("elfenidee")
        self.assertEqual(s["text_min_sek"], 3)
        self.assertEqual(s["slogan"], "Maschinensticken mit Genuss")

    def test_karten_jeder_text_drei_sekunden(self):
        s, ordner = stil("elfenidee")
        for bew in (None, BEWERTUNG):
            c = Prototyp(bilder(), TEXTE, "galerie", s, ordner, seed=1, bewertung=bew)
            self.assertGreaterEqual(c.t_nah0 - prototyp.TITEL_FERTIG, 3 - 1e-9)        # Titel
            self.assertGreaterEqual(c.je - prototyp.BAND_EIN_AUS, 3 - 1e-9)            # jedes Textband
            self.assertGreaterEqual(c.zitat_dauer - prototyp.ZITAT_EIN, 3 - 1e-9)      # Bewertung
            self.assertEqual(len(c.ende_ebenen), 4)                                    # Logo, Spruch, Knopf, Domain
            self.assertGreaterEqual(c.gesamt - c.t_ende - c._ende_fertig() - prototyp.SCHLEIFE, 3 - 1e-9)
            self.assertGreater(c.gesamt, 22.5)
            self.assertAlmostEqual(c.t_ende - c.t_info1, prototyp.T_VIDEO)

    def test_rahmen_jede_zeile_drei_sekunden(self):
        s, ordner = stil("elfenidee")
        v = Variante(name="test", form="rahmen")
        for bew in (None, BEWERTUNG):
            c = Stickrahmen(bilder(), TEXTE, "galerie", s, ordner, seed=1, variante=v, bewertung=bew)
            self.assertGreaterEqual(c.t_nah0 - prototyp.TITEL_FERTIG, 3 - 1e-9)
            for d in c.dauern:
                self.assertGreaterEqual(d - 0.6, 3 - 1e-9)
            if bew:
                self.assertGreaterEqual(c.t_info1 - c.ende_info - 0.6, 3 - 1e-9)
            self.assertAlmostEqual(sum(c.dauern), c.ende_info - c.t_info0)

    def test_kamerafahrt_jede_textszene_drei_sekunden(self):
        plan = clipmod.schnittplan(bilder(4), TEXTE, seed=2, text_min=3)
        for sz in plan:
            if sz.zeilen and sz.art != "ende":
                self.assertGreaterEqual(sz.dauer - clipmod.TEXT_VOLL_AB, 3 - 1e-9)
        self.assertGreater(sum(sz.dauer for sz in plan), 22.5)

    def test_elvesideas_auch_drei_sekunden(self):
        s, ordner = stil("elvesideas")
        self.assertEqual(s["text_min_sek"], 3)                  # Clemens, 14.12.2026
        self.assertEqual(s["slogan"], "the pure pleasure")
        c = Prototyp(bilder(), TEXTE, "galerie", s, ordner, seed=1)
        self.assertGreaterEqual(c.je - prototyp.BAND_EIN_AUS, 3 - 1e-9)
        self.assertGreater(c.gesamt, 22.5)

    def test_ohne_angabe_bleibt_der_feste_zeitplan(self):
        s, ordner = stil("elvesideas")
        s = {k: v for k, v in s.items() if k != "text_min_sek"}
        c = Prototyp(bilder(), TEXTE, "galerie", s, ordner, seed=1)
        self.assertAlmostEqual(c.gesamt, 22.5)
        self.assertAlmostEqual(sum(sz.dauer for sz in clipmod.schnittplan(bilder(4), TEXTE, seed=2)), 22.5)

if __name__ == "__main__":
    unittest.main()
