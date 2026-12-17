"""Tests für Datenaufbereitung und Vorlagen. Aufruf: python -m unittest discover -s tests"""
import datetime as dt
import unittest
from pathlib import Path

import yaml

from renderer.daten import Produkt, hauptname, kurzname, satzanfang
from renderer.vorlagen import (Vorlage, VorlagenFehler, alle_vorlagen, caption, caption_pruefen, texte, waehle,
                               zeilen_umbruch)

WURZEL = Path(__file__).resolve().parent.parent
STIL = yaml.safe_load((WURZEL / "stil/elvesideas/stil.yml").read_text(encoding="utf-8"))
VORLAGEN = alle_vorlagen(WURZEL / "vorlagen/elvesideas")
# Saisonvorlagen gibt es in keinem Shop mehr (Clemens, 14.12.2026); die Auswahl nach Saison bleibt im Renderer
# und wird mit den früheren elvesideas-Vorlagen in tests/vorlagen-saison/ geprüft.
SAISON = alle_vorlagen(WURZEL / "tests/vorlagen-saison")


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
    def test_keine_saisonvorlagen_in_den_shops(self):
        for shop in ("elvesideas", "elfenidee"):
            self.assertEqual([v.name for v in alle_vorlagen(WURZEL / "vorlagen" / shop)], ["standard"])

    def test_galerie_immer_zeitlos(self):
        v = waehle(VORLAGEN, produkt("freshly-hatched-chick"), "galerie", dt.date(2026, 12, 1))
        self.assertEqual(v.name, "standard")

    def test_reel_weihnachten_nur_in_saison(self):
        p = produkt("freshly-hatched-chick")  # Tag Xmas
        self.assertEqual(waehle(SAISON, p, "reel", dt.date(2026, 11, 30)).name, "xmas")
        self.assertEqual(waehle(SAISON, p, "reel", dt.date(2026, 6, 1)).name, "standard")

    def test_reel_ohne_tag(self):
        self.assertEqual(waehle(VORLAGEN, produkt("vegetable-set1"), "reel", dt.date(2026, 12, 1)).name, "standard")

    def test_erzwungen(self):
        v = waehle(SAISON, produkt("vegetable-set1"), "reel", erzwungen="xmas")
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
        w["name_satz"] = w["name_haupt"] = "x" * 100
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
        w["name_satz"] = w["name_haupt"] = ""
        with self.assertRaises(VorlagenFehler):
            texte(v, w)

    def test_unbekannter_platzhalter(self):
        v = Vorlage("t", 0, ["reel"], [], [], {"hook": ["{gibtsnicht}"]}, "", {})
        with self.assertRaises(VorlagenFehler):
            texte(v, {})


def api_produkt(**felder) -> Produkt:
    """Minimales Store-API-Produkt; Werte wie im Shop (Stand 06.12.2026)."""
    daten = {"id": 1, "name": "Test", "slug": "test", "description": "", "short_description": "",
             "tags": [], "categories": [], "attributes": [], "images": []}
    daten.update(felder)
    return Produkt.aus_store_api(daten)


class TestShopdaten(unittest.TestCase):
    """Fälle aus der Stichprobe über alle 107 Artikel von elvesideas (06.12.2026)."""

    def test_kurzname(self):
        self.assertEqual(kurzname("Machine embroidery Angel with candle in the realm of dreams"),
                         "Angel with candle in the realm of dreams")
        self.assertEqual(kurzname("Embroidery Design Cover for jam jars with pictures of fruits"),
                         "Cover for jam jars with pictures of fruits")
        self.assertEqual(kurzname("hippy sewing machine &#8211; machine embroidery".replace("&#8211;", "–")),
                         "hippy sewing machine")
        self.assertEqual(kurzname("Round Coaster – freebie"), "Round Coaster")  # kein "gratis" im Video
        self.assertEqual(kurzname("Freshly Hatched Chick"), "Freshly Hatched Chick")

    def test_hauptname(self):
        self.assertEqual(hauptname("wild crocus – spring greetings from garden"), "wild crocus")
        self.assertEqual(hauptname("Vegetables: potatoes, tomatoes, cucumber, broccoli"), "Vegetables")

    def test_langer_name_nimmt_hauptnamen(self):
        standard = next(v for v in VORLAGEN if v.name == "standard")
        p = api_produkt(name="Embroidery design wild crocus &#8211; spring greetings from garden")
        self.assertEqual(texte(standard, p.platzhalter(STIL))["hook"], ["Wild crocus – spring greetings from garden"])
        p = api_produkt(name="Rose boots &#8211; a beautiful needle painting full of roses")
        self.assertEqual(texte(standard, p.platzhalter(STIL))["hook"], ["Rose boots"])

    def test_art(self):
        self.assertEqual(api_produkt(categories=[{"name": "FSL"}]).art_text(), "Free standing lace (FSL)")
        self.assertEqual(api_produkt(name="Christmas Greeting Card Motifs ITH").art_text(), "In-the-hoop design")
        self.assertEqual(api_produkt(tags=[{"name": "in the hoop"}]).art_text(), "In-the-hoop design")
        self.assertEqual(api_produkt().art_text(), "Machine embroidery design")

    def test_masse_eindeutig(self):
        p = api_produkt(short_description="<p>Size in cm: 9,70 x 16,63<br>Size in inch: 3,8 x 6,5<br>"
                                          "Colours: 11<br>Stitches: 22500</p>")
        self.assertEqual(p.masse_text(), "Size: 9.7 × 16.6 cm (3.8 × 6.5 in)")
        self.assertEqual(p.stiche_text(), "11 colours · approx. 22500 stitches")

    def test_zoll_aus_cm_berechnet(self):
        # im Shop steht hier "Size in inch: 8,92 x 5,00" – passt nicht zu den cm
        p = api_produkt(short_description="Size in cm: 19,99 x 25,12 Size in inch: 8,92 x 5,00 Colors: 18 Stitches: 33.120")
        self.assertEqual(p.masse_text(), "Size: 20 × 25.1 cm (7.9 × 9.9 in)")
        self.assertEqual(p.stiche_text(), "18 colours · approx. 33120 stitches")

    def test_spannen_und_sets_ohne_masse(self):
        for kurz in ("Size in cm: 8,43 x 6,30 – 8,54 x 6,52 Size in inch: 3,3 x 2,5 – 3,4 x 2,6 Colors: 2 – 6 "
                     "Stitches: 5715 – 8630",
                     "Size in cm: 6,54 x 6,36 and 5,04 x 4,90 Colors: 4 Stitches: 7940 and 10460",
                     "Size in cm: 10,00 x 14,99 Size in inch: 3,9 x 5,9 Colours: 12/14 Stitches: 2490 to 7435"):
            p = api_produkt(short_description=kurz)
            self.assertEqual(p.stiche_text().count("stitches"), 0, kurz)
        self.assertEqual(api_produkt(short_description="Size in cm: 8,43 x 6,30 – 8,54 x 6,52").masse_text(), "")

    def test_keine_masse_bei_groessenauswahl(self):
        p = api_produkt(short_description="Size in cm: 9,70 x 16,63",
                        attributes=[{"name": "Select size:", "terms": [{"name": "small"}, {"name": "large"}]}])
        self.assertEqual(p.masse_text(), "")

    def test_motive_zur_auswahl(self):
        p = api_produkt(attributes=[{"name": "Select type:", "terms": [{"name": "Apfel"}, {"name": "Quitte"}]}])
        self.assertEqual(p.varianten_text(), "2 motifs to choose from")

    def test_hashtags_ohne_doppelte(self):
        p = api_produkt(tags=[{"name": "Xmas"}, {"name": "in the hoop"}], name="ITH card")
        self.assertEqual(p.hashtags(), "#xmas #inthehoop #ith")

    def test_hoechstens_vier_infozeilen(self):
        p = api_produkt(short_description="Size in cm: 9,70 x 16,63 Colours: 11 Stitches: 22500",
                        attributes=[{"name": "Select type:", "terms": [{"name": "a"}, {"name": "b"}]}])
        t = texte(next(v for v in VORLAGEN if v.name == "standard"), p.platzhalter(STIL))
        self.assertEqual(len(t["info"]), 4)
        self.assertNotIn("stitches", " ".join(t["info"]))  # letzte Zeile hat den geringsten Vorrang

    def test_umbruch_laesst_den_punkt_am_zeilenrand_weg(self):
        for text, soll in [("23900 stitches · 10 colours · no jump stitches",
                            ["23900 stitches · 10 colours", "no jump stitches"]),
                           ("36200 stitches · 12 colours · 24 jump stitches",
                            ["36200 stitches · 12 colours", "24 jump stitches"])]:
            self.assertEqual(zeilen_umbruch(text, 28), soll)

    def test_zeilen_umbruch(self):
        self.assertEqual(zeilen_umbruch("Formats: dst · exp · hus · jef · pes · vp3", 28),
                         ["Formats: dst · exp · hus", "jef · pes · vp3"])
        self.assertIsNone(zeilen_umbruch("Angel with candle in the realm of dreams and more", 20))

    def test_caption_grenzen(self):
        caption_pruefen("ok #a #b")
        with self.assertRaises(VorlagenFehler):
            caption_pruefen(" ".join(f"#t{i}" for i in range(31)))
        with self.assertRaises(VorlagenFehler):
            caption_pruefen("x" * 2201)

    def test_keine_fremde_saison_in_caption(self):
        w = produkt("freshly-hatched-chick").platzhalter(STIL)  # Tags birds, Easter time, Xmas
        text = caption(next(v for v in SAISON if v.name == "ostern"), w)
        self.assertIn("#eastertime", text)
        self.assertNotIn("#xmas", text)
        self.assertIn("#xmas", caption(next(v for v in VORLAGEN if v.name == "standard"), w))

    def test_gratis(self):
        p = api_produkt(name="Round Coaster &#8211; freebie", categories=[{"name": "free embroidery"}])
        w = p.platzhalter(STIL)
        standard = next(v for v in VORLAGEN if v.name == "standard")
        t = texte(standard, w)
        self.assertEqual(t["hook"], ["Round Coaster"])
        self.assertEqual(t["info"][0], "Free download")
        self.assertIn("Free download: ", caption(standard, w))
        self.assertIn("#freeembroidery", w["tag_hashtags"])
        w = api_produkt().platzhalter(STIL)
        self.assertNotIn("Free", " ".join(texte(standard, w)["info"]))
        self.assertIn("Instant download: ", caption(standard, w))

    def test_feste_hashtags_elfenidee_ohne_doppelte(self):
        v = alle_vorlagen(WURZEL / "vorlagen/elfenidee")[0]
        w = {k: "x" for k in ("name_satz", "beschreibung_kurz", "download", "link")}
        w["tag_hashtags"] = "#Stickdatei #ostern"
        text = caption(v, w)
        self.assertIn("#stickdatei #stickmaschine #ostern", text)
        self.assertEqual(text.lower().count("#stickdatei"), 1)

    def test_saison_reels(self):
        p = api_produkt(tags=[{"name": "Easter time"}])
        self.assertEqual(waehle(SAISON, p, "reel", dt.date(2027, 3, 15)).name, "ostern")
        self.assertEqual(waehle(SAISON, p, "reel", dt.date(2027, 6, 15)).name, "standard")
        self.assertEqual(waehle(VORLAGEN, p, "galerie", dt.date(2027, 3, 15)).name, "standard")
        p = api_produkt(tags=[{"name": "autumn"}])
        self.assertEqual(waehle(SAISON, p, "reel", dt.date(2027, 9, 15)).name, "herbst")


if __name__ == "__main__":
    unittest.main()
