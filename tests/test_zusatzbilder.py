"""Tests für renderer.zusatzbilder und das Mischen der Zusatzbilder in den Prototyp (synthetische Fotos)."""
import json
import random
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFilter

from renderer import zusatzbilder as z
from renderer.prototyp import Prototyp, mit_zusatz

WURZEL = Path(__file__).resolve().parent.parent


def foto(seed, w=1800, h=1200):
    """Foto-Ersatz: bunte Formen auf grauem Grund, leicht weichgezeichnet."""
    r = random.Random(seed)
    bild = Image.new("RGB", (w, h), (r.randint(150, 235),) * 3)
    d = ImageDraw.Draw(bild)
    for _ in range(60):
        x, y, s = r.randrange(w), r.randrange(h), r.randint(30, 260)
        farbe = tuple(r.randint(0, 255) for _ in range(3))
        (d.ellipse if r.random() < .5 else d.rectangle)([x, y, x + s, y + r.randint(30, 260)], fill=farbe)
    return bild.filter(ImageFilter.GaussianBlur(2))


def rauschen(bild, seed=3):
    a = np.asarray(bild).astype(float) * 1.1 - 10 + np.random.default_rng(seed).normal(0, 6, (bild.height, bild.width, 3))
    return Image.fromarray(a.clip(0, 255).astype("uint8"))


def ausschnitt(bild, x, y, s, aus=500):
    """1:1-Ausschnitt wie im Shop: verkleinert, heller und mit Rauschen."""
    return rauschen(bild.crop((x, y, x + s, y + s)).resize((aus, aus), Image.LANCZOS))


class AusschnittTest(unittest.TestCase):
    def test_ausschnitte_verschiedener_groesse_werden_erkannt(self):
        a = foto(1)
        for x, y, s in ((300, 100, 700), (900, 600, 400), (300, 0, 1200)):
            with self.subTest(s=s):
                self.assertGreater(z.ausschnitt_wert(ausschnitt(a, x, y, s), a), z.BEKANNT)

    def test_fremdes_bild_ist_kein_ausschnitt(self):
        self.assertLess(z.ausschnitt_wert(ausschnitt(foto(2), 300, 100, 700), foto(1)), z.BEKANNT - 0.15)

    def test_hochformat_original_mit_exif_egal_nur_ausschnitt_zaehlt(self):
        a = foto(1, 1200, 1800)                                   # Hochformat
        self.assertGreater(z.ausschnitt_wert(ausschnitt(a, 100, 400, 800), a), z.BEKANNT)

    def test_gleiche_aufnahme_nur_bei_gleicher_szene(self):
        a = foto(1)
        links, rechts = a.crop((0, 0, 1200, 1200)), a.crop((600, 0, 1800, 1200))
        self.assertGreaterEqual(z.gleiche_aufnahme(links, rechts), z.GLEICH)
        self.assertLess(z.gleiche_aufnahme(a, foto(2)), z.GLEICH - 0.2)

    def test_anzahl_ist_ein_teil(self):
        self.assertEqual([z.anzahl_zusatz(n) for n in range(0, 9)], [0, 1, 1, 2, 2, 3, 3, 3, 3])


class AuswertenTest(unittest.TestCase):
    def setUp(self):
        # Die synthetischen Fotos (bunte Formen auf Grau) ähneln einander mit 0,45 bis 0,70 weit mehr als echte
        # verschiedene Fotos (0,33 bis 0,54); die Ähnlichkeitsgrenze gilt nur im eigenen Test unten.
        self._aehnlich, z.AEHNLICH = z.AEHNLICH, 1.01
        self.addCleanup(setattr, z, "AEHNLICH", self._aehnlich)
        self.a, self.b = foto(1), foto(2)
        self.shop = [("s1.jpg", ausschnitt(self.a, 300, 100, 700)), ("s2.jpg", ausschnitt(self.a, 900, 600, 400))]

    def test_einteilung(self):
        originale = [("A.jpg", self.a), ("B.jpg", self.b), ("klein.jpg", foto(5, 500, 400)),
                     ("blatt.jpg", Image.new("RGB", (1500, 1000), (255, 255, 255))), ("C.jpg", foto(6))]
        e = z.auswerten(self.shop, originale)
        self.assertEqual(list(e["bekannt"]), ["A.jpg"])
        self.assertEqual(e["bekannt"]["A.jpg"]["shop"], "s1.jpg")
        self.assertIn("zu klein", e["verworfen"]["klein.jpg"])
        self.assertEqual(e["verworfen"]["blatt.jpg"], "Datenblatt")
        self.assertCountEqual(e["kandidaten"], ["B.jpg", "C.jpg"])
        self.assertEqual(len(e["zusatz"]), 1)                    # ein Teil von zwei Kandidaten

    def test_gleiche_aufnahme_wird_einmal_genommen(self):
        e = z.auswerten(self.shop, [("B.jpg", self.b), ("B2.jpg", self.b.resize((1500, 1000)))])
        self.assertEqual(len(e["kandidaten"]), 1)
        self.assertEqual(len(e["verworfen"]), 1)

    def test_werbegrafiken_zaehlen_nicht(self):
        originale = [("a/5645-Etsy.jpg", foto(7)), ("a/HappyDrachenInsta02-001.jpg", foto(8)),
                     ("a/5645-facebook.png", foto(9)), ("a/C.jpg", foto(6))]
        e = z.auswerten(self.shop, originale)
        self.assertEqual(e["kandidaten"], ["a/C.jpg"])
        self.assertEqual(e["verworfen"]["a/5645-Etsy.jpg"], "Werbegrafik")
        self.assertEqual(e["verworfen"]["a/HappyDrachenInsta02-001.jpg"], "Werbegrafik")

    def test_gleicher_name_anderes_format_einmal(self):
        e = z.auswerten(self.shop, [("a/5432-02.jpg", foto(6)), ("a/5432-02.png", foto(7)), ("b/5432-02.jpg", foto(8))])
        self.assertEqual(len(e["kandidaten"]), 2)               # a/…jpg und b/…jpg; die png in a/ fällt weg
        self.assertIn("anderem Format", " ".join(e["verworfen"].values()))

    def test_ordnername_in_ohne_zusatz_schliesst_den_ordner_aus(self):
        e = z.auswerten(self.shop, [("2024/5732-Hase/C.jpg", foto(6)), ("2024/5728-Kueken/D.jpg", foto(8))],
                        frozenset({"5732-Hase"}))
        self.assertEqual(e["kandidaten"], ["2024/5728-Kueken/D.jpg"])

    def test_zusatz_ist_das_neueste_nicht_das_aehnlichste(self):
        a = self.a
        nahe = ausschnitt(a, 200, 200, 900)                      # zeigt dieselbe Szene wie ein Shopbild
        e = z.auswerten(self.shop, [("nahe.jpg", nahe.resize((1200, 1200))), ("neu.jpg", foto(9))])
        self.assertEqual(e["zusatz"], ["neu.jpg"])

    def test_vorschau_der_stickprogramm_software_wird_verworfen(self):
        from renderer.render import ist_vorschau
        vorschau = Image.new("RGB", (1200, 1200), (0, 0, 0))
        ImageDraw.Draw(vorschau).ellipse([300, 300, 900, 900], fill=(40, 160, 190))     # Motiv auf glattem Schwarz
        self.assertTrue(ist_vorschau(vorschau))
        stoff = rauschen(Image.new("RGB", (1200, 1200), (20, 20, 20)))                  # echtes Foto auf dunklem Stoff: Rauschen
        self.assertFalse(ist_vorschau(stoff))
        self.assertFalse(ist_vorschau(foto(5)))
        # Vorschau, die als JPEG gespeichert wurde: reines Schwarz mit etwas Rauschen am Motiv
        jpeg = np.zeros((1200, 1200, 3), dtype="uint8")
        jpeg[::97, ::89] = 6
        self.assertTrue(ist_vorschau(Image.fromarray(jpeg)))
        e = z.auswerten(self.shop, [("v.jpg", vorschau), ("C.jpg", foto(6))])
        self.assertIn("Vorschau", e["verworfen"]["v.jpg"])
        self.assertEqual(e["kandidaten"], ["C.jpg"])

    def test_aehnliche_zusatzbilder_nur_eines(self):
        basis = foto(11)
        # zwei Aufnahmen derselben Szene mit leicht anderem Ausschnitt: nur eines darf ins Video
        a, b = basis.crop((0, 0, 1500, 1000)), basis.crop((120, 80, 1620, 1080))
        z.AEHNLICH = self._aehnlich
        e = z.auswerten(self.shop, [("a.jpg", a), ("b.jpg", b), ("c.jpg", foto(12))])
        gewaehlt = set(e["zusatz"])
        self.assertFalse({"a.jpg", "b.jpg"} <= gewaehlt)

    def test_nur_shopbilder_ergibt_keine_zusatzbilder(self):
        e = z.auswerten(self.shop, [("A.jpg", self.a)])
        self.assertEqual((e["zusatz"], e["kandidaten"]), ([], []))

    def test_ausgeschlossene_datei_wird_nicht_genommen(self):
        e = z.auswerten(self.shop, [("2024/x/C.jpg", foto(6))], frozenset({"C.jpg"}))
        self.assertEqual(e["zusatz"], [])
        self.assertIn("ausgeschlossen", e["verworfen"]["2024/x/C.jpg"])

    def test_aufruf_schreibt_bericht_und_bogen(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "orig" / "2024").mkdir(parents=True)
            self.a.save(tmp / "orig" / "2024" / "A.jpg")
            foto(6).save(tmp / "orig" / "2024" / "C.jpg")
            foto(7).save(tmp / "orig" / "2024" / "D.jpg")
            (tmp / "art" / "huhn" / "bilder").mkdir(parents=True)
            for n, b in self.shop:
                b.save(tmp / "art" / "huhn" / "bilder" / n)
            (tmp / "art" / "huhn" / "produkt.json").write_text("{}")
            (tmp / "liste.json").write_text(json.dumps(
                {"artikel": {"huhn": {"bilder": ["2024/A.jpg", "2024/C.jpg", "2024/D.jpg"]}}}))
            (tmp / "auftraege").mkdir()
            (tmp / "auftraege" / "huhn.yml").write_text(yaml.safe_dump({"ohne_zusatz": ["D.jpg"]}))
            self.assertEqual(z.main([str(tmp / "liste.json"), str(tmp / "orig"), str(tmp / "art"),
                                     "--ausgabe", str(tmp / "aus"), "--auftraege", str(tmp / "auftraege")]), 0)
            erg = json.loads((tmp / "aus" / "zusatzbilder.json").read_text())["huhn"]
            self.assertEqual(erg["zusatz"], ["2024/C.jpg"])
            self.assertEqual(list(erg["bekannt"]), ["2024/A.jpg"])
            self.assertIn("| huhn | 3 | 1 | 1 | 1 | 1 |", (tmp / "aus" / "zusatzbilder.md").read_text())
            with Image.open(tmp / "aus" / "bogen" / "huhn.jpg") as b:
                self.assertGreater(b.width, 300)


class MischenTest(unittest.TestCase):
    @staticmethod
    def marken(n, name):
        return [Image.new("RGB", (4, 4), (i + 1, 0, 0)) for i in range(n)] if name == "shop" else \
               [Image.new("RGB", (4, 4), (0, i + 1, 0)) for i in range(n)]

    def folge(self, liste):
        return ["s%d" % p[0] if p[0] else "z%d" % p[1] for p in (b.getpixel((0, 0)) for b in liste)]

    def test_ohne_zusatz_unveraendert(self):
        s = self.marken(5, "shop")
        self.assertEqual(self.folge(mit_zusatz(s, [])), ["s1", "s2", "s3", "s4", "s5"])

    def test_zusatz_steht_auf_den_sichtbaren_karten_und_shopbilder_bleiben_in_reihenfolge(self):
        s, e = self.marken(6, "shop"), self.marken(2, "zusatz")
        self.assertEqual(self.folge(mit_zusatz(s, e, 4)), ["s1", "s2", "z1", "s3", "z2", "s4", "s5", "s6"])
        self.assertEqual(self.folge(mit_zusatz(s, e, 3)), ["s1", "s2", "z1", "z2", "s3", "s4", "s5", "s6"])

    def test_wenige_shopbilder(self):
        self.assertEqual(self.folge(mit_zusatz(self.marken(1, "shop"), self.marken(2, "zusatz"))), ["s1", "z1", "z2"])
        self.assertEqual(self.folge(mit_zusatz(self.marken(2, "shop"), self.marken(1, "zusatz"))), ["s1", "s2", "z1"])

    def test_hoechstens_drei_und_nichts_geht_verloren(self):
        s, e = self.marken(2, "shop"), self.marken(5, "zusatz")
        f = self.folge(mit_zusatz(s, e))
        self.assertEqual(len(f), 1 + 1 + 3)
        self.assertEqual(f[:2], ["s1", "s2"][:1] + f[1:2])

    def test_prototyp_zeigt_zusatzbild_auf_einer_karte(self):
        stil_ordner = WURZEL / "stil" / "elvesideas"
        stil = yaml.safe_load((stil_ordner / "stil.yml").read_text(encoding="utf-8"))
        rot = [Image.new("RGB", (300, 300), (200, 30, 30)) for _ in range(3)]
        blau = [Image.new("RGB", (300, 300), (30, 30, 200))]
        texte = {"hook": ["Titel"], "info": ["Eins", "Zwei", "Drei", "Vier"], "ende": ["Ende", "x.com"]}
        c = Prototyp(rot, texte, "galerie", stil, stil_ordner, seed=1, zusatz=blau)
        self.assertEqual(len(c.bilder), 4)
        self.assertEqual(c.bilder[2].getpixel((0, 0)), (30, 30, 200))
        mitte = lambda k: k["ebene"].getpixel((k["ebene"].width // 2, k["ebene"].height // 2))[:3]
        blau_karten = [i for i, k in enumerate(c.karten) if mitte(k)[2] > mitte(k)[0]]
        self.assertEqual(blau_karten, [1])       # zweite Karte zeigt das Zusatzbild, die anderen den Shop


if __name__ == "__main__":
    unittest.main()
