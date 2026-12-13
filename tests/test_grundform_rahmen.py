"""Tests für die Grundform „Stickrahmen-Bühne“ (renderer.grundform_rahmen)."""
import dataclasses
import tempfile
import unittest
from pathlib import Path

import numpy as np
import yaml

from renderer import render
from renderer.grundform_rahmen import WELTEN, Stickrahmen, klasse_fuer, stickrahmen
from renderer.prototyp import Prototyp
from renderer.varianten import ERLAUBT, Variante

from test_prototyp import TEXTE, WURZEL, bilder

STIL_ORDNER = WURZEL / "stil" / "elvesideas"
STIL = yaml.safe_load((STIL_ORDNER / "stil.yml").read_text(encoding="utf-8"))
BEWERTUNG = {"text": "Stitched out beautifully!", "rating": 5, "verified": True, "vorname": "Anna"}


def rahmen(welt="anthrazit", bewertung=None, info=None):
    texte = dict(TEXTE, info=info if info is not None else TEXTE["info"])
    v = Variante(name="probe", form="rahmen", welt=welt)
    return Stickrahmen(bilder(), texte, "galerie", STIL, STIL_ORDNER, seed=1, variante=v, bewertung=bewertung)


class StickrahmenTest(unittest.TestCase):
    def test_alle_welten_erlaubt_und_definiert(self):
        self.assertEqual(ERLAUBT["welt"], set(WELTEN) | {"hell"})
        self.assertIn("rahmen", ERLAUBT["form"])
        self.assertEqual(Variante(name="x").form, "karten")

    def test_bilder_ueber_die_ganze_laenge(self):
        for welt in sorted(ERLAUBT["welt"]):
            with self.subTest(welt=welt):
                p = rahmen(welt, bewertung=BEWERTUNG)
                for t in (0.0, 1.0, 3.5, 6.0, 7.2, 9.0, 12.5, 14.5, 18.2, 22.4):
                    bild = p.frame(t)
                    self.assertEqual(bild.size, (1080, 1080))
                    self.assertEqual(bild.mode, "RGB")

    def test_stichzeile_steht_50_prozent_laenger(self):
        info = ["Colours: red", "12,300 stitches · 10 colours · no jump stitches", "Sizes: 5 x 7"]
        p = rahmen(info=info)
        d = p.dauern
        self.assertAlmostEqual(d[1] / d[0], 1.5)
        self.assertAlmostEqual(d[0], d[2])
        self.assertAlmostEqual(sum(d), p.ende_info - p.t_info0)
        # die Zeile mit den Stichen ist wirklich länger zu sehen: Text steht in der Mitte ihres Fensters
        mitte = p.grenzen[1] + d[1] / 2
        self.assertEqual(p._inhalt(mitte)[1], info[1])
        self.assertEqual(p._inhalt(p.grenzen[1] - 0.01)[1], info[0])
        self.assertEqual(p._inhalt(p.grenzen[2] + d[2] / 2)[1], info[2])

    def test_foto_steht_nach_der_simulation(self):
        p = rahmen()
        t = p.t_info0 - 0.3
        bild, text, _ = p._inhalt(t)
        self.assertIsNone(text)
        self.assertIs(bild, p.fotos[0])

    def test_ohne_infozeilen_und_ohne_zitat(self):
        p = rahmen(info=[])
        for t in (6.0, 8.0, 15.0):
            self.assertEqual(p.frame(t).size, (1080, 1080))

    def test_dunkle_welt_ist_dunkel_helle_hell(self):
        ecke = lambda p: np.asarray(p.frame(10.0).crop((0, 0, 120, 120))).mean()
        self.assertLess(ecke(rahmen("anthrazit")), 90)
        self.assertGreater(ecke(rahmen("hell")), 180)

    def test_anders_als_die_karten_form(self):
        a = np.asarray(rahmen("hell").frame(10.0), np.float32)
        b = np.asarray(Prototyp(bilder(), TEXTE, "galerie", STIL, STIL_ORDNER, seed=1).frame(10.0), np.float32)
        self.assertGreater(np.abs(a - b).mean(), 20)

    def test_uhrzeiger_wechsel(self):
        p = rahmen()
        alt, neu = p.fotos[0], p.fotos[1]
        self.assertIs(p._uhrzeiger(alt, neu, 0), alt)
        self.assertIs(p._uhrzeiger(alt, neu, 1), neu)
        halb = np.asarray(p._uhrzeiger(alt, neu, 0.5))
        rechts, links = halb[200:460, 400:600], halb[200:460, 60:260]   # rechts schon neu, links noch alt
        self.assertTrue(np.array_equal(rechts, np.asarray(neu)[200:460, 400:600]))
        self.assertTrue(np.array_equal(links, np.asarray(alt)[200:460, 60:260]))

    def test_holzring_ist_ein_ring(self):
        ring, schatten = stickrahmen(100)
        a = np.asarray(ring)[..., 3]
        m = ring.width // 2
        self.assertEqual(a[m, m], 0)                    # innen leer
        self.assertEqual(a[m, m + 115], 255)            # Holz
        self.assertEqual(ring.size, schatten.size)

    def test_nur_galerie(self):
        v = Variante(name="probe", form="rahmen")
        with self.assertRaises(ValueError):
            Stickrahmen(bilder(), TEXTE, "reel", STIL, STIL_ORDNER, variante=v)
        self.assertIs(klasse_fuer(v, "reel"), Prototyp)
        self.assertIs(klasse_fuer(v, "galerie"), Stickrahmen)
        self.assertIs(klasse_fuer(dataclasses.replace(v, form="karten"), "galerie"), Prototyp)


class MedienordnerTest(unittest.TestCase):
    def test_grundform_aus_stick_yml(self):
        with tempfile.TemporaryDirectory() as tmp:
            ordner = Path(tmp)
            (ordner / "stick.pes").write_bytes(b"")
            (ordner / "stick.yml").write_text("drehen: 0\ngrundform: rahmen\nwelt: walnuss\n", encoding="utf-8")
            m = render.medien_lesen(ordner)
            self.assertEqual((m["grundform"], m["welt"]), ("rahmen", "walnuss"))
            (ordner / "stick.yml").write_text("drehen: 90\n", encoding="utf-8")
            m = render.medien_lesen(ordner)
            self.assertEqual((m["grundform"], m["welt"], m["drehen"]), (None, None, 90))


if __name__ == "__main__":
    unittest.main()


class TextbereichTest(unittest.TestCase):
    def test_text_endet_ueber_der_playerleiste(self):
        """Unten 120 px frei: dort liegt die Leiste eines Videoplayers (Rückmeldung Clemens, 12.12.2026)."""
        lang = "Perfect for pillows, tote bags and cozy blankets everywhere you go"
        p = rahmen("nacht", info=[lang, lang])
        for t in (2.9, p.t_info0 + 0.8, p.t_info0 + p.je + 0.8):
            unten = np.asarray(p.frame(t).crop((0, 960, 1080, 1080)).convert("L"))
            self.assertLess(unten.max(), 120, t)      # kein heller Text auf dem dunklen Grund


class FormatfuellendTest(unittest.TestCase):
    def test_originale_fuellen_den_kreis(self):
        """Alle Fotos im Rahmen füllen den Kreis ganz, auch Originale (Clemens, 13.12.2026): kein Bild im Bild,
        keine unscharfe Kopie ringsum, die Ränder liegen hinter dem Holzring."""
        from PIL import Image, ImageDraw
        orig = Image.new("RGB", (1600, 1200), (240, 240, 240))
        ImageDraw.Draw(orig).rectangle([0, 1100, 1599, 1199], fill=(200, 20, 20))     # Streifen am unteren Rand
        v = Variante(name="probe", form="rahmen", welt="walnuss")
        p = Stickrahmen(bilder(), TEXTE, "galerie", STIL, STIL_ORDNER, seed=1, variante=v, zusatz=[orig])
        self.assertFalse(hasattr(p, "ganz"))
        for foto in p.fotos:
            a = np.asarray(foto)
            self.assertEqual(a.shape[:2], (p.d, p.d))
        # ein einfarbiges Original füllt auch die Kreismitte-Ränder: keine dunklere Umrandung wie bei der unscharfen Kopie
        from renderer.grundform_rahmen import kreis_foto
        grau = np.asarray(kreis_foto(Image.new("RGB", (1600, 1200), (240, 240, 240)), 600))
        self.assertTrue((grau == 240).all())

    def test_standardwelt_walnuss(self):
        self.assertEqual(Variante(name="x").welt, "walnuss")
