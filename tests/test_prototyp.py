"""Tests für den Prototyp-Renderer. Aufruf: python -m unittest discover -s tests"""
import subprocess
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import numpy as np
import yaml
from PIL import Image

from renderer import prototyp, varianten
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


def clip(fmt="galerie", video=None, variante=None, bewertung=None):
    stil_ordner = WURZEL / "stil" / "elvesideas"
    stil = yaml.safe_load((stil_ordner / "stil.yml").read_text(encoding="utf-8"))
    return Prototyp(bilder(), TEXTE, fmt, stil, stil_ordner, seed=1, video=video, variante=variante,
                    bewertung=bewertung)


def alle_varianten():
    return varianten.laden(WURZEL / "stil" / "elvesideas")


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

    def test_dauer_ist_150_prozent_und_zeitplan_gleich_mit_und_ohne_video(self):
        self.assertAlmostEqual(prototyp.GESAMT, 22.5)        # Grundplan; mit text_min_sek länger (test_textzeit)
        ohne = clip("galerie")
        self.assertAlmostEqual(ohne.t_ende - ohne.t_info1, prototyp.T_VIDEO)   # Kamerafahrt füllt den Platz
        with tempfile.TemporaryDirectory() as tmp:
            mit = clip("galerie", testvideo(Path(tmp)))
            self.assertEqual((mit.t_info1, mit.t_ende), (ohne.t_info1, ohne.t_ende))
            self.assertGreaterEqual(mit.gesamt - mit.t_ende, 4.0)              # genug Zeit für den Abschluss
            self.assertTrue(mit.video_ton)
            self.assertGreaterEqual(len(mit.video_frames), int((prototyp.T_VIDEO - 0.2) * 30))

    def test_kamerafahrt_statt_video_bewegt_sich(self):
        c = clip("galerie")
        self.assertIsNone(c.video)
        a, b = c.frame(c.t_info1 + 1.0), c.frame(c.t_info1 + 2.4)
        self.assertNotEqual(a.tobytes(), b.tobytes())

    def test_zitat_karte_kommt_in_die_collage(self):
        bew = {"text": "Love this design.", "rating": 5, "verified": True}
        mit, ohne = clip("galerie", bewertung=bew), clip("galerie")
        t = mit.t_info1 - 0.5
        self.assertNotEqual(mit.frame(t).tobytes(), ohne.frame(t).tobytes())
        karte_ = prototyp.zitat_karte(bew["text"], 5, True, 400, mit.schreib_pfad, mit.herz, mit.z.pfad_halb, mit.petrol)
        self.assertEqual(karte_.mode, "RGBA")
        self.assertGreater(karte_.width, 400)

    def test_videoausschnitt_laeuft_und_kurzes_video_schleift(self):
        with tempfile.TemporaryDirectory() as tmp:
            c = clip("reel", testvideo(Path(tmp), ton=False, sekunden=1))     # kürzer als der Ausschnitt
            self.assertFalse(c.video_ton)
            a, b = c.frame(c.t_info1 + 0.9), c.frame(c.t_info1 + 1.5)
            self.assertEqual(a.size, (1080, 1920))
            self.assertNotEqual(a.tobytes(), b.tobytes())
            c.frame(c.t_ende + 0.3)                                            # Wischer nach dem Video

    def test_schleife_blendet_ins_erste_bild_ueber(self):
        c = clip()
        gesamt = int(round(c.gesamt * prototyp.FPS))
        erst = np.asarray(c.frame(0.0).convert("RGB"), dtype=float)
        mitte = np.asarray(c.schleifenbild(100).convert("RGB"), dtype=float)
        self.assertTrue(np.array_equal(mitte, np.asarray(c.frame(100 / prototyp.FPS).convert("RGB"), dtype=float)))
        def abstand(i):
            return np.abs(np.asarray(c.schleifenbild(i).convert("RGB"), dtype=float) - erst).mean()
        ende, davor = abstand(gesamt - 1), abstand(gesamt - int(prototyp.SCHLEIFE * prototyp.FPS) - 1)
        self.assertLess(ende, davor * 0.2)      # letztes Bild ist fast das erste
        self.assertLess(abstand(gesamt - 1), abstand(gesamt - 8))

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


class TestVarianten(unittest.TestCase):
    def test_25_verschiedene_gueltige_varianten(self):
        vs = alle_varianten()
        self.assertEqual(len(vs), 25)
        self.assertEqual(len({tuple(vars(v).items())[1:] for v in vs}), 25)
        self.assertEqual(len({v.name for v in vs}), 25)
        zugeordnet = yaml.safe_load((WURZEL / "stil" / "elvesideas" / "artikel_varianten.yml").read_text(encoding="utf-8"))
        # Seit 12.12.2026 alle 107 Artikel fest zugeordnet: jedes Template gleich oft (höchstens aufgerundet n/25)
        haeufig = Counter(zugeordnet.values())
        self.assertEqual(len(haeufig), 25, "jedes Template kommt vor")
        self.assertLessEqual(max(haeufig.values()), -(-len(zugeordnet) // 25), "Templates ungleich verteilt")
        self.assertGreaterEqual(min(haeufig.values()), len(zugeordnet) // 25, "Templates ungleich verteilt")
        # Artikel einer Serie (Kommentarzeile "# <Serie>" darüber) haben verschiedene Templates
        serie, serien = None, {}
        for zeile in (WURZEL / "stil" / "elvesideas" / "artikel_varianten.yml").read_text(encoding="utf-8").splitlines():
            if zeile.startswith("# ") and ":" not in zeile and "," not in zeile:
                serie = zeile[2:]
            elif zeile and not zeile.startswith("#") and serie and serie != "Übrige":
                serien.setdefault(serie, []).append(zeile.split(":")[1].strip())
        for name, templates in serien.items():
            self.assertEqual(len(set(templates)), len(templates), f"Serie {name}: Template doppelt")
        for slug in zugeordnet:
            self.assertIsNotNone(varianten.fuer_artikel(WURZEL / "stil" / "elvesideas", vs, slug))
        self.assertGreaterEqual(len({v.schrift for v in vs}), 4)
        self.assertTrue(any(v.hook == "vollbild" for v in vs) and any(v.nah == "vollbild" for v in vs))

    def test_ungueltiger_wert_und_unbekanntes_feld_werden_abgelehnt(self):
        with self.assertRaises(ValueError):
            varianten.Variante(name="x", wischer="blitz")
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "varianten.yml").write_text("varianten:\n  - {name: x, farbe: rot}\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                varianten.laden(Path(tmp))

    def test_wahl_reproduzierbar_und_erzwingbar(self):
        vs = alle_varianten()
        self.assertEqual(varianten.waehlen(vs, 18552).name, varianten.waehlen(vs, 18552).name)
        self.assertEqual(varianten.waehlen(vs, 18552, nummer=3).name, vs[2].name)
        self.assertGreaterEqual(len({varianten.waehlen(vs, i).name for i in range(200)}), 9)

    def test_alle_layouts_bleiben_im_sicheren_bereich(self):
        for name, formate in varianten.LAYOUTS.items():
            for fmt, slots in formate.items():
                for cx, cy, _, breite in slots:
                    halb_h = breite * 1.12 / 2
                    unten = 880 if fmt == "galerie" else 1920 - 400 - 140
                    self.assertGreater(cx - breite / 2, -20, (name, fmt))
                    self.assertLessEqual(cx + breite / 2, (1080 + 20) if fmt == "galerie" else 1080 - 160 + 20, (name, fmt))
                    self.assertGreater(cy - halb_h, 0, (name, fmt))
                    self.assertLess(cy + halb_h, unten, (name, fmt))

    def test_vorname_und_nur_fuenf_sterne(self):
        self.assertEqual(varianten.vorname("Julia G."), "Julia")
        self.assertEqual(varianten.vorname("kittie schorel"), "Kittie")
        self.assertEqual(varianten.vorname("Anonymous"), "")
        self.assertEqual(varianten.vorname("<b>x</b>"), "")
        liste = [{"product_id": 1, "rating": 4, "review": "<p>Very nice design indeed</p>", "verified": True, "reviewer": "Ann"},
                 {"product_id": 1, "rating": 5, "review": "<p>Lovely stitch out</p>", "verified": True, "reviewer": "Mary Kay"}]
        b = varianten.bewertung_waehlen(liste, 1)
        self.assertEqual((b["rating"], b["vorname"]), (5, "Mary"))
        self.assertIsNone(varianten.bewertung_waehlen(liste[:1], 1))

    def test_zitat_karte_mit_vorname_ist_hoeher_belegt(self):
        c = clip("galerie")
        mit = prototyp.zitat_karte("Love it", 5, True, 400, c.schreib_pfad, c.herz, c.z.pfad_halb, c.petrol, "Julia")
        ohne = prototyp.zitat_karte("Love it", 5, True, 400, c.schreib_pfad, c.herz, c.z.pfad_halb, c.petrol)
        self.assertEqual(mit.size, ohne.size)
        self.assertNotEqual(mit.tobytes(), ohne.tobytes())

    def test_bewertung_waehlen(self):
        liste = [{"product_id": 301, "rating": 5, "review": "<p>Love this design. The birds are cute.</p>", "verified": True},
                 {"product_id": 301, "rating": 5, "review": "<p>" + "lang " * 40 + "</p>", "verified": True},
                 {"product_id": 301, "rating": 2, "review": "<p>Not so great at all</p>", "verified": True},
                 {"product_id": 5, "rating": 5, "review": "<p>Other product here</p>", "verified": True}]
        b = varianten.bewertung_waehlen(liste, 301)
        self.assertEqual(b["text"], "Love this design. The birds are cute.")
        self.assertNotIn("<", b["text"])
        self.assertIsNone(varianten.bewertung_waehlen(liste, 999))

    def test_jede_variante_rendert_in_beiden_formaten(self):
        bew = {"text": "Great stitch out!", "rating": 5, "verified": True}
        for v in alle_varianten():
            for fmt, groesse in (("galerie", (1080, 1080)), ("reel", (1080, 1920))):
                c = clip(fmt, variante=v, bewertung=bew)
                zeiten = [c.t_nah0 - 0.5, (c.t_nah0 + c.t_info0) / 2, c.t_info1 - 0.3, c.t_info1 + 1.5,
                          c.t_ende + 0.3, prototyp.GESAMT - 0.1]
                for t in zeiten:
                    self.assertEqual(c.frame(t).size, groesse, (v.name, fmt, t))

    def test_deckend_hat_keine_negativen_randwerte(self):
        for quelle, ziel in (((1080, 1080), (1000, 1000)), ((1920, 1080), (700, 700)), ((640, 480), (333, 333))):
            self.assertEqual(prototyp.deckend(Image.new("RGB", quelle), ziel).size, ziel)

    def test_wischer_laufen_von_alt_nach_neu(self):
        alt, neu = Image.new("RGB", (200, 200), (0, 0, 0)), Image.new("RGB", (200, 200), (255, 255, 255))
        for wischer in (lambda p: prototyp.kreis_wischer(alt, neu, p, (200, 0, 0), (100, 90)),
                        lambda p: prototyp.schieben_wischer(alt, neu, p, (200, 0, 0)),
                        lambda p: prototyp.reissverschluss(alt, neu, p, (200, 0, 0))):
            mittel = wischer(0.5).getdata()
            hell = sum(1 for px in mittel if px == (255, 255, 255))
            self.assertGreater(hell, 2000)
            self.assertLess(hell, 38000)
            self.assertEqual(wischer(1.0).getpixel((100, 100)), (255, 255, 255))


if __name__ == "__main__":
    unittest.main()
