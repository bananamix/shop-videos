"""Tests für den Prototyp-Renderer. Aufruf: python -m unittest discover -s tests"""
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np
import yaml
from PIL import Image

from renderer import prototyp
from renderer.prototyp import Prototyp, aus_zurueck, naht, tippen

WURZEL = Path(__file__).resolve().parent.parent
TEXTE = {"hook": ["Freshly Hatched Chick"], "info": ["Machine embroidery design", "2 sizes: small · medium"],
         "ende": ["Download now", "elvesideas.com"]}


def bilder(n=3):
    """Bilder mit Muster (Verlauf plus Rauschen), damit Zoom und Ausschnitt sichtbar etwas ändern."""
    rng = np.random.default_rng(3)
    ausgabe = []
    for i in range(n):
        y, x = np.mgrid[0:300, 0:300]
        a = np.stack([x * 0.8 + 30 * i, y * 0.8, (x + y) * 0.4], axis=2) + rng.normal(0, 12, (300, 300, 3))
        ausgabe.append(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB"))
    return ausgabe


def clip(fmt="galerie", video=None):
    stil_ordner = WURZEL / "stil" / "elvesideas"
    stil = yaml.safe_load((stil_ordner / "stil.yml").read_text(encoding="utf-8"))
    return Prototyp(bilder(), TEXTE, fmt, stil, stil_ordner, seed=1, video=video)


def testvideo(ordner: Path, ton: bool = True, sekunden: int = 3) -> Path:
    pfad = ordner / "test.mp4"
    befehl = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=s=640x360:r=30:d={sekunden}"]
    if ton:
        befehl += ["-f", "lavfi", "-i", f"sine=f=220:d={sekunden}"]
    subprocess.run(befehl + ["-pix_fmt", "yuv420p", str(pfad)], check=True)
    return pfad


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

    def test_nahaufnahme_zoomt_hinein_und_kehrt_zurueck(self):
        c = clip("galerie")
        t0, t1 = c.t_nah0, c.t_info0
        anfang, mitte, ende = c.frame(t0 + 0.6), c.frame((t0 + t1) / 2 + 0.3), c.frame(t1 - 0.02)
        self.assertNotEqual(anfang.tobytes(), mitte.tobytes())
        # in der Mitte füllt das Fenster fast das Bild: der Rand ist nicht mehr Leinen-Creme
        self.assertGreater(sum(1 for p in mitte.crop((100, 100, 980, 980)).getdata() if p != prototyp.CREME), 700000)
        # am Ende liegt wieder die kleine Karte im ersten Platz, die Mitte des Bildes ist wieder Leinen
        self.assertLess(sum(1 for p in ende.crop((400, 700, 700, 1000)).getdata() if abs(p[0] - 246) > 20), 20000)

    def test_zeitplan_mit_und_ohne_video(self):
        ohne = clip("galerie")
        self.assertEqual((ohne.t_info1, ohne.t_ende), (11.5, 11.5))
        with tempfile.TemporaryDirectory() as tmp:
            mit = clip("galerie", testvideo(Path(tmp)))
            self.assertAlmostEqual(mit.t_ende - mit.t_info1, prototyp.T_VIDEO)
            self.assertLess(mit.t_ende, 15 - 2.5)       # genug Zeit für den Abschluss
            self.assertTrue(mit.video_ton)
            self.assertGreaterEqual(len(mit.video_frames), int((prototyp.T_VIDEO - 0.2) * 30))

    def test_videoausschnitt_laeuft_und_kurzes_video_schleift(self):
        with tempfile.TemporaryDirectory() as tmp:
            c = clip("reel", testvideo(Path(tmp), ton=False, sekunden=1))     # kürzer als der Ausschnitt
            self.assertFalse(c.video_ton)
            a, b = c.frame(c.t_info1 + 0.9), c.frame(c.t_info1 + 1.5)
            self.assertEqual(a.size, (1080, 1920))
            self.assertNotEqual(a.tobytes(), b.tobytes())
            c.frame(c.t_ende + 0.3)                                            # Wischer nach dem Video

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
