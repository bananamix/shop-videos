"""Tests für Datenaufbereitung und Vorlagen. Aufruf: python -m unittest discover -s tests"""
import datetime as dt
import unittest
from pathlib import Path

import yaml

from renderer.daten import Produkt, satzanfang
from renderer.vorlagen import Vorlage, VorlagenFehler, alle_vorlagen, texte, waehle

WURZEL = Path(__file__).resolve().parent.parent
STIL = yaml.safe_load((WURZEL / "stil/elvesideas/stil.yml").read_text(encoding="utf-8"))
VORLAGEN = alle_vorlagen(WURZEL / "vorlagen/elvesideas")


def produkt(slug: str) -> Produkt:
    return Produkt.aus_datei(WURZEL / "beispiele" / slug / "produkt.json")


class TestDaten(unittest.TestCase):
    def test_satzanfang(self):
        self.assertEqual(satzanfang("carrots, onions"), "Carrots, onions")
        self.assertEqual(satzanfang(""), "")

    def test_groessen_sortiert(self):
        self.assertEqual(produkt("freshly-hatched-chick").varianten_text(), "2 sizes: small · medium")

    def test_typen(self):
        self.assertEqual(produkt("vegetable-set1").varianten_text(), "One design or separate files")

    def test_doppelte_bilder_entfernt(self):
        p = produkt("bread-and-croissant")
        self.assertEqual(len(p.bild_ids), len(set(p.bild_ids)))
        self.assertEqual(len(p.bild_ids), 7)  # 8 Einträge, Hauptbild doppelt

    def test_kein_html_in_texten(self):
        for slug in ("freshly-hatched-chick", "vegetable-set1", "bread-and-croissant"):
            w = produkt(slug).platzhalter(STIL)
            for wert in w.values():
                self.assertNotIn("<", wert)
                self.assertNotIn("&#", wert)


class TestAuswahl(unittest.TestCase):
    def test_galerie_immer_zeitlos(self):
        v = waehle(VORLAGEN, produkt("freshly-hatched-chick"), "galerie", dt.date(2026, 12, 1))
        self.assertEqual(v.name, "standard")

    def test_reel_weihnachten_nur_in_saison(self):
        p = produkt("freshly-hatched-chick")  # Tag Xmas
        self.assertEqual(waehle(VORLAGEN, p, "reel", dt.date(2026, 11, 30)).name, "xmas")
        self.assertEqual(waehle(VORLAGEN, p, "reel", dt.date(2026, 6, 1)).name, "standard")

    def test_reel_ohne_tag(self):
        self.assertEqual(waehle(VORLAGEN, produkt("vegetable-set1"), "reel", dt.date(2026, 12, 1)).name, "standard")

    def test_erzwungen(self):
        v = waehle(VORLAGEN, produkt("vegetable-set1"), "reel", erzwungen="xmas")
        self.assertEqual(v.name, "xmas")
        with self.assertRaises(VorlagenFehler):
            waehle(VORLAGEN, produkt("vegetable-set1"), "reel", erzwungen="gibtsnicht")


class TestTexte(unittest.TestCase):
    def test_alle_beispiele_passen(self):
        for slug in ("freshly-hatched-chick", "vegetable-set1", "bread-and-croissant"):
            w = produkt(slug).platzhalter(STIL)
            for v in VORLAGEN:
                t = texte(v, w)
                self.assertTrue(t["hook"])
                self.assertEqual(t["ende"][0], "Download now")

    def test_zu_lang(self):
        v = next(x for x in VORLAGEN if x.name == "standard")
        w = produkt("vegetable-set1").platzhalter(STIL)
        w["name_satz"] = "x" * 100
        with self.assertRaises(VorlagenFehler):
            texte(v, w)

    def test_leere_optionale_zeile_faellt_weg(self):
        v = next(x for x in VORLAGEN if x.name == "standard")
        w = produkt("vegetable-set1").platzhalter(STIL)
        w["varianten"] = ""
        self.assertNotIn("", texte(v, w)["info"])

    def test_leere_pflichtzeile(self):
        v = next(x for x in VORLAGEN if x.name == "standard")
        w = produkt("vegetable-set1").platzhalter(STIL)
        w["name_satz"] = ""
        with self.assertRaises(VorlagenFehler):
            texte(v, w)

    def test_unbekannter_platzhalter(self):
        v = Vorlage("t", 0, ["reel"], [], [], {"hook": ["{gibtsnicht}"]}, "", {})
        with self.assertRaises(VorlagenFehler):
            texte(v, {})


if __name__ == "__main__":
    unittest.main()
