"""Deutsche Platzhalter (Shop elfenidee, stil.yml: sprache: de)."""
import unittest

from renderer.daten import Produkt, kurzname_de


def produkt(name, kategorien=(), beschreibung="", rahmen=()):
    attribute = [{"name": "Stickrahmengröße", "terms": [{"name": r} for r in rahmen]}] if rahmen else []
    return Produkt.aus_store_api({
        "id": 1, "name": name, "slug": "x", "permalink": "https://elfenidee.com/x", "description": beschreibung,
        "short_description": "", "tags": [], "categories": [{"name": k} for k in kategorien],
        "attributes": attribute, "images": [],
    })


class DatenDe(unittest.TestCase):
    STIL = {"sprache": "de", "domain": "elfenidee.com", "formate": ""}

    def test_kurzname(self):
        self.assertEqual(kurzname_de("Stickdatei Flockentanz 20 x 30 cm"), "Flockentanz")
        self.assertEqual(kurzname_de("Rabenmond – Stickdatei"), "Rabenmond")
        self.assertEqual(kurzname_de("ITH Stickdatei Stern Anhänger"), "Stern Anhänger")

    def test_name_video_kuerzt_nur_die_videotexte(self):
        """auftrag.yml name_video (ith-gotteslob-einband_blanko, 17.12.2026): sonst passt der Name nicht auf 2 Zeilen."""
        from pathlib import Path
        from renderer.vorlagen import VorlagenFehler, alle_vorlagen, texte
        wurzel = Path(__file__).resolve().parent.parent
        vorlage = next(v for v in alle_vorlagen(wurzel / "vorlagen" / "elfenidee") if v.name == "standard")
        p = produkt("ITH Stickdatei Gotteslob/ev.Gesangsbuch-Einband blanko")
        with self.assertRaises(VorlagenFehler):
            texte(vorlage, p.platzhalter(self.STIL))
        p.name_video = "ITH Gotteslob Einband"
        w = p.platzhalter(self.STIL)
        self.assertEqual(w["name_satz"], "ITH Gotteslob Einband")
        self.assertEqual(w["name"], "ITH Stickdatei Gotteslob/ev.Gesangsbuch-Einband blanko")  # Shopname bleibt
        texte(vorlage, w)  # wirft nicht mehr

    def test_einzelmotiv(self):
        p = produkt("Stickdatei Katze 10 x 10 cm", beschreibung="Motivgröße: 8,42 x 9,69 cm Farben: 6 Stiche: ca. 9865")
        w = p.platzhalter(self.STIL)
        self.assertEqual(w["masse"], "Größe: 8,4 × 9,7 cm")
        self.assertEqual(w["stiche"], "6 Farben · ca. 9.865 Stiche")
        self.assertEqual(w["formate_zeile"], "")

    def test_mehrere_motive_keine_angaben(self):
        p = produkt("Set", beschreibung="Motivgrößen: Hund: 9,30 x 9,75 cm Katze: 8,45 x 9,70 cm Farben: je 6 Stiche: Hund: ca. 10265")
        w = p.platzhalter(self.STIL)
        self.assertEqual((w["masse"], w["stiche"]), ("", ""))

    def test_gratis_und_rahmen(self):
        p = produkt("Stickdatei Stern Kostprobe", ["Kostenlose Stickdateien - Kostproben"], rahmen=["13 x 18 cm", "10 x 10 cm"])
        w = p.platzhalter(self.STIL)
        self.assertEqual(w["gratis"], "Gratis-Download")
        self.assertEqual(w["varianten"], "2 Rahmengrößen: 10×10 · 13×18 cm")
        self.assertIn("#freebie", w["tag_hashtags"])

    def test_englisch_unveraendert(self):
        self.assertEqual(produkt("Wild crocus").platzhalter({})["download"], "Instant download")


if __name__ == "__main__":
    unittest.main()
