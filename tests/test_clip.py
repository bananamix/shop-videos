"""Tests für Schnittplan und SEO-Angaben. Aufruf: python -m unittest discover -s tests"""
import unittest
from unittest import mock

from PIL import Image

from renderer import clip, seo
from renderer.daten import Produkt
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
TEXTE = {"hook": ["Name"], "info": ["a", "b", "c"], "ende": ["Download now", "elvesideas.com"]}


def bilder(n):
    return [Image.new("RGB", (100, 100), (i * 40, 0, 0)) for i in range(n)]


class TestSchnittplan(unittest.TestCase):
    def test_zitatkarte_kommt_vor_den_abschluss_und_verlaengert_das_video(self):
        zitat = {"text": "Really cute and perfect to work with.", "rating": 5, "verified": True, "vorname": ""}
        plan = clip.schnittplan(bilder(4), TEXTE, seed=1, zitat=zitat)
        ohne = clip.schnittplan(bilder(4), TEXTE, seed=1)
        self.assertAlmostEqual(sum(s.dauer for s in plan), 22.5 + clip.ZITAT_DAUER)
        self.assertEqual([s.art for s in plan][-2:], ["zitat", "ende"])
        self.assertNotIn("zitat", [s.art for s in ohne])
        self.assertAlmostEqual(plan[1].dauer, ohne[1].dauer)     # Infoszenen bleiben gleich lang

    def test_zitatkarte_bei_elfenidee_auf_deutsch(self):
        zitat = {"text": "Einfach perfekt.", "rating": 5, "verified": True, "vorname": ""}
        for shop, text in (("elfenidee", "Verifizierter Kauf"), ("elvesideas", "Verified buyer")):
            stil = __import__("yaml").safe_load((WURZEL / f"stil/{shop}/stil.yml").read_text(encoding="utf-8"))
            with mock.patch("renderer.prototyp.zitat_karte") as karte:
                clip._zitat_ebene(clip.Zeichner(stil, WURZEL / f"stil/{shop}"), zitat, 640)
            self.assertEqual(karte.call_args.args[-1], text)

    def test_zitatszene_rendert_ein_bild(self):
        zitat = {"text": "Really cute and perfect to work with.", "rating": 5, "verified": True, "vorname": ""}
        stil = __import__("yaml").safe_load((WURZEL / "stil/elvesideas/stil.yml").read_text(encoding="utf-8"))
        z = clip.Zeichner(stil, WURZEL / "stil/elvesideas")
        sz = [s for s in clip.schnittplan(bilder(4), TEXTE, seed=1, zitat=zitat) if s.art == "zitat"][0]
        for fmt in ("galerie", "reel"):
            sz.cache.clear()
            bild = clip.bild_der_szene(z, sz, fmt, 0.5, 1.0)
            self.assertEqual(bild.size, clip.FORMATE[fmt])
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
        self.assertEqual(a["dateiname"], "5432-carrots-onions-garlic-and-peppers-machine-embroidery-design")
        self.assertIn("Formats: dst, pes.", a["beschreibung"])
        self.assertTrue(a["titel"].startswith("Carrots, onions"))

    def test_dateiname_ohne_sku_und_sku_der_variante(self):
        p = Produkt.aus_datei(WURZEL / "beispiele/freshly-hatched-chick/produkt.json")
        self.assertEqual(p.sku, "")
        self.assertTrue(seo.dateiname(p).startswith("freshly-hatched-chick"))
        p.roh["variations"] = [{"sku": " 7001-A "}]
        self.assertEqual(seo.dateiname(p).split("-")[:2], ["7001", "a"])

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


class TestGrundformE(unittest.TestCase):
    """Grundform E (Kamerafahrt, bisher veröffentlicht), Regeln vom 13.12.2026."""

    def test_form_kamerafahrt_erlaubt(self):
        from renderer.varianten import ERLAUBT, Variante
        self.assertIn("kamerafahrt", ERLAUBT["form"])
        self.assertEqual(Variante(name="x", form="kamerafahrt").form, "kamerafahrt")

    def test_unten_120_px_frei(self):
        import yaml
        stil = yaml.safe_load((WURZEL / "stil" / "elvesideas" / "stil.yml").read_text(encoding="utf-8"))
        z = clip.Zeichner(stil, WURZEL / "stil" / "elvesideas")
        zeilen = {"hook": ["Name der Stickerei"], "info": ["49300 stitches · 13 colours · 7 jump stitches"] * 4,
                  "ende": ["Download now", "elvesideas.com"]}
        for sz in clip.schnittplan(bilder(3), zeilen, seed=5):
            if sz.art == "ende":
                continue
            weiss = clip.bild_der_szene(z, sz, "galerie", 0.5, 2.0)   # mit Text
            leer = clip.bild_der_szene(z, clip.Szene(sz.bild, sz.dauer, [], sz.art, sz.bewegung), "galerie", 0.5, 2.0)
            untere = (0, 1080 - clip.GALERIE_UNTEN_FREI, 1080, 1080)
            self.assertEqual(weiss.crop(untere).tobytes(), leer.crop(untere).tobytes(),
                             f"{sz.art}: Text im freien Streifen unten")

    def test_ton_in_ffmpeg_befehl(self):
        import inspect
        quelle = inspect.getsource(clip.rendern)
        self.assertIn("tonquelle", quelle)
        self.assertIn("anullsrc", quelle)    # ohne Ton bleibt es bei Stille

    def test_sticksimulation_als_eigene_szene(self):
        class Sim:
            def bild(self, p):
                return Image.new("RGB", (1040, 1040), (200, 200, 200))
        plan = clip.schnittplan(bilder(4), TEXTE, seed=2, sim=Sim())
        self.assertAlmostEqual(sum(s.dauer for s in plan), 22.5)
        self.assertEqual([s.art for s in plan][:3], ["hook", "stick", "info"])
        self.assertEqual(sum(1 for s in plan if s.art == "info"), 4)
        self.assertTrue(clip.beschreibung(plan)[1].startswith("stick:simulation"))

    def test_reel_foto_nach_simulation_gleich_gross_mittig_und_2_s(self):
        """Clemens 20.12.2026: im Reel steht das Foto nach der Animation gleich groß und mittig wie die Simulation,
        mindestens 2 s voll sichtbar; die Galerie bleibt unverändert."""
        class Sim:
            kante = 600
            def bild(self, p):
                return Image.new("RGB", (600, 600), (200, 200, 200))
        rot = [Image.new("RGB", (100, 100), (220, 0, 0))] + bilder(3)
        galerie = clip.schnittplan(rot, TEXTE, seed=2, sim=Sim())
        reel = clip.schnittplan(rot, TEXTE, seed=2, sim=Sim(), foto_halten=clip.STICK_FOTO_REEL)
        st = [s for s in reel if s.art == "stick"][0]
        self.assertAlmostEqual(st.dauer, clip.STICK_DAUER + clip.STICK_FOTO_REEL)
        self.assertAlmostEqual(sum(s.dauer for s in reel) - sum(s.dauer for s in galerie), clip.STICK_FOTO_REEL)
        # voll sichtbar ab Ende der Blende (STICK_DAUER - 0,2 s) bis Szenenende
        self.assertGreaterEqual(st.dauer - (clip.STICK_DAUER - 0.2), 2.0 - 1e-9)
        stil = __import__("yaml").safe_load((WURZEL / "stil/elfenidee/stil.yml").read_text(encoding="utf-8"))
        z = clip.Zeichner(stil, WURZEL / "stil/elfenidee")
        bild = clip.bild_der_szene(z, st, "reel", 1.0, st.dauer - 0.05)
        self.assertEqual(bild.size, (1080, 1920))
        mitte = bild.getpixel((540, 960))
        self.assertGreater(mitte[0], 180)        # Foto (rot) in der Mitte
        self.assertLess(mitte[1], 60)
        oben = bild.getpixel((540, 200))         # oberhalb des Quadrats Leinen, kein bildfüllendes Foto
        self.assertGreater(oben[1], 150)

    def test_ohne_simulation_unveraendert(self):
        plan = clip.schnittplan(bilder(4), TEXTE, seed=2)
        self.assertEqual([s.art for s in plan], ["hook", "info", "info", "info", "info", "ende"])

    def test_zusatzfotos_unter_den_detailbildern(self):
        from renderer.prototyp import mit_zusatz
        shop = bilder(4)
        extra = [Image.new("RGB", (100, 100), (9, 9, 9)), Image.new("RGB", (100, 100), (8, 8, 8))]
        gemischt = mit_zusatz(shop, extra)
        self.assertEqual(len(gemischt), len(shop) + len(extra))
        self.assertIs(gemischt[0], shop[0])
        self.assertTrue(all(any(e is g for g in gemischt) for e in extra))


class NaehvideoTest(unittest.TestCase):
    def test_naehvideo_nach_der_simulation_verlaengert_um_vier_sekunden(self):
        from renderer import clip
        bilder = [Image.new("RGB", (400, 400), (i * 40, 90, 90)) for i in range(5)]
        texte = {"hook": ["Titel"], "info": ["a", "b", "c", "d"], "ende": ["Zum Shop"]}
        ohne = clip.schnittplan(bilder, texte, 7, sim=object())
        mit = clip.schnittplan(bilder, texte, 7, sim=object(), naehvideo=[b"x"])
        self.assertEqual([s.art for s in mit[:3]], ["hook", "stick", "naehvideo"])
        self.assertAlmostEqual(sum(s.dauer for s in mit) - sum(s.dauer for s in ohne), clip.NAEHVIDEO_DAUER)

    def test_naehvideo_bilder_aus_der_mitte(self):
        import shutil
        import subprocess
        import tempfile
        from pathlib import Path
        from renderer import clip
        if not shutil.which("ffmpeg"):
            self.skipTest("ffmpeg fehlt")
        with tempfile.TemporaryDirectory() as d:
            v = Path(d) / "v.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=320x240:rate=25:duration=6",
                            "-c:v", "libx264", "-pix_fmt", "yuv420p", str(v)], check=True)
            frames = clip.naehvideo_bilder(v, kante=200)
        self.assertGreaterEqual(len(frames), int(clip.NAEHVIDEO_DAUER * clip.FPS))
        self.assertEqual(Image.open(__import__("io").BytesIO(frames[0])).size, (200, 200))


class TestReelHochformat(unittest.TestCase):
    """Pinterest-Reel 9:16 bildfüllend (Clemens, 20.12.2026)."""

    def setUp(self):
        self.basis = Image.new("RGB", (1400, 1400), (200, 30, 30))
        for x in range(0, 1400, 2):                       # links rot, rechts blau: zeigt, wohin die Kamera fährt
            if x >= 700:
                self.basis.paste((30, 30, 200), (x, 0, x + 2, 1400))

    def test_groesse_und_schwenk(self):
        bewegung = (1.0, 1.0, (0.0, 0.5), (1.0, 0.5))
        anfang = clip.kamera_hoch(self.basis, 0.0, (1080, 1920), bewegung)
        ende = clip.kamera_hoch(self.basis, 1.0, (1080, 1920), bewegung)
        self.assertEqual(anfang.size, (1080, 1920))
        self.assertGreater(anfang.getpixel((60, 960))[0], 150)       # beginnt links (rot)
        self.assertGreater(ende.getpixel((1020, 960))[2], 150)       # endet rechts (blau)

    def test_bildfuellend_ohne_unscharfen_rand(self):
        import yaml
        stil = yaml.safe_load((WURZEL / "stil" / "elfenidee" / "stil.yml").read_text(encoding="utf-8"))
        z = clip.Zeichner(stil, WURZEL / "stil" / "elfenidee")
        sz = clip.Szene(self.basis, 3.0, [], "info", (1.0, 1.05, (0.5, 0.5), (0.5, 0.5)))
        bild = clip.bild_der_szene(z, sz, "reel", 0.5, 1.5)
        self.assertEqual(bild.size, (1080, 1920))
        self.assertGreater(bild.getpixel((540, 40))[0] + bild.getpixel((540, 40))[2], 150)   # oben Foto, kein Rand
