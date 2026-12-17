"""Tests für renderer.motivwahl und die Motivauswahl in renderer.sticksim (synthetische Stickdateien, keine Produkte)."""
import json
import random
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

try:
    import pyembroidery
    from PIL import Image, ImageFilter

    from renderer import motivwahl, sticksim
    FEHLT = None
except ImportError as fehler:              # pyembroidery oder numpy nicht installiert
    FEHLT = str(fehler)


def _flaeche(muster, punkte_innen, x0, y0, x1, y1, schritt=6):
    """Füllt eine Fläche mit waagrechten Stichreihen (wie ein Füllstich), nur innerhalb von punkte_innen."""
    y = y0
    while y <= y1:
        reihe = [x for x in range(x0, x1 + 1, schritt) if punkte_innen(x, y)]
        if reihe:
            muster.add_stitch_absolute(pyembroidery.JUMP, reihe[0], y)
            for x in reihe:
                muster.add_stitch_absolute(pyembroidery.STITCH, x, y)
        y += schritt


def _l_form(farbe):
    """Asymmetrisches „L“: hoher Balken links, Fuß nach rechts (Einheiten 0,1 mm)."""
    m = pyembroidery.EmbPattern()
    m.add_thread(pyembroidery.EmbThread(farbe))
    _flaeche(m, lambda x, y: x < 120 or y > 480, 0, 0, 400, 600)
    m.add_command(pyembroidery.END)
    return m


def _kreis(farbe):
    m = pyembroidery.EmbPattern()
    m.add_thread(pyembroidery.EmbThread(farbe))
    _flaeche(m, lambda x, y: (x - 250) ** 2 + (y - 250) ** 2 < 250 ** 2, 0, 0, 500, 500)
    m.add_command(pyembroidery.END)
    return m


def _zip(ordner: Path, motive: dict) -> Path:
    """ZIP wie im Shop: je Motiv mehrere Formate, dazu eine PDF und ein BMP (werden ignoriert)."""
    pfad = ordner / "5432-Test.zip"
    with zipfile.ZipFile(pfad, "w") as z:
        for name, muster in motive.items():
            for endung in ("pes", "dst"):
                datei = ordner / f"tmp.{endung}"
                pyembroidery.write(muster, str(datei))
                z.write(datei, f"5432-Test/{name}.{endung}")
        z.writestr("5432-Test/Info.pdf", b"%PDF-1.4")
        z.writestr("5432-Test/vorschau.bmp", b"BM")
    return pfad


def _foto(zip_pfad: Path, motiv: str, drehen: int, ziel: Path) -> Path:
    """Produktfoto-Ersatz: fertig gesticktes Motiv auf Leinen, verkleinert, mit Rand, Rauschen und Unschärfe."""
    leinen = Image.new("RGB", (8, 8), (236, 228, 212))
    sim = sticksim.Sticksimulation(zip_pfad, leinen, kante=300, rand=0.05, drehen=drehen, motiv=motiv)
    motivbild = sim.bild(1.0, nadel=False).resize((220, 220))
    foto = Image.new("RGB", (400, 300), (236, 228, 212))
    foto.paste(motivbild, (120, 40))
    rng = random.Random(1)
    pixel = foto.load()
    for _ in range(4000):
        x, y = rng.randrange(400), rng.randrange(300)
        r, g, b = pixel[x, y]
        d = rng.randint(-14, 14)
        pixel[x, y] = (r + d, g + d, b + d)
    foto.filter(ImageFilter.GaussianBlur(0.8)).save(ziel, quality=90)
    return ziel


@unittest.skipIf(FEHLT, f"Abhängigkeit fehlt: {FEHLT}")
class MotivwahlTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ordner = Path(self.tmp.name)
        self.zip = _zip(self.ordner, {"Wolly-L": _l_form("#c0392b"), "Kreis-gross": _kreis("#2e64c8")})

    def tearDown(self):
        self.tmp.cleanup()

    def test_motive_listet_jedes_motiv_einmal(self):
        self.assertEqual(sticksim.motive(self.zip), ["5432-Test/Kreis-gross", "5432-Test/Wolly-L"])

    def test_ordner_je_format_ergibt_ein_motiv_in_farbe(self):
        pfad = Path(self.tmp.name) / "je-format.zip"
        with zipfile.ZipFile(pfad, "w") as z:
            for endung, ordner in (("dst", "DST"), ("pes", "PES-Format"), ("vp3", "vp3")):
                datei = Path(self.tmp.name) / f"t.{endung}"
                pyembroidery.write(_l_form("#c03030"), str(datei))
                z.write(datei, f"Birds/{ordner}/birds-in-love.{endung}")
        self.assertEqual(sticksim.motive(pfad), ["Birds/birds-in-love"])
        farben = {f for _, _, f in sticksim.stiche(pfad, "Birds/birds-in-love")}
        self.assertNotIn((40, 40, 40), farben)
        self.assertEqual(len(sticksim.stiche(pfad, "Birds/DST/birds-in-love")), len(sticksim.stiche(pfad, "Birds/birds-in-love")))

    def test_dst_ohne_garnfarben_bekommt_palette(self):
        datei = Path(self.tmp.name) / "nur.dst"
        pyembroidery.write(_l_form("#c03030"), str(datei))
        farben = {f for _, _, f in sticksim.stiche(datei)}
        self.assertTrue(farben <= set(sticksim.PALETTE))

    def test_motiv_nach_namen_lesen(self):
        l_stiche = sticksim.stiche(self.zip, "5432-Test/Wolly-L")
        kreis = sticksim.stiche(self.zip, "5432-test/kreis-gross")       # Groß-/Kleinschreibung egal
        self.assertNotEqual(len(l_stiche), len(kreis))
        with self.assertRaises(ValueError):
            sticksim.stiche(self.zip, "gibt-es-nicht")

    def test_ohne_motiv_bleibt_das_groesste(self):
        groesstes = sticksim.stiche(self.zip)
        self.assertEqual(len(groesstes), len(sticksim.stiche(self.zip, "5432-Test/Kreis-gross")))

    def test_drehen_tauscht_breite_und_hoehe(self):
        st0 = sticksim.stiche(self.zip, "5432-Test/Wolly-L")
        st90 = sticksim.stiche(self.zip, "5432-Test/Wolly-L", drehen=90)
        breite = lambda st: max(p[0] for s in st for p in s[:2]) - min(p[0] for s in st for p in s[:2])
        hoehe = lambda st: max(p[1] for s in st for p in s[:2]) - min(p[1] for s in st for p in s[:2])
        self.assertAlmostEqual(breite(st90), hoehe(st0), delta=12)
        self.assertAlmostEqual(hoehe(st90), breite(st0), delta=12)

    def test_drehen_beliebiger_winkel(self):
        st0 = sticksim.stiche(self.zip, "5432-Test/Wolly-L")
        st45 = sticksim.stiche(self.zip, "5432-Test/Wolly-L", drehen=45)
        st135 = sticksim.stiche(self.zip, "5432-Test/Wolly-L", drehen=135)
        self.assertEqual(len(st45), len(st0))
        # 45° ist 90° minus 45° zurück: 45 + 90 entspricht einer weiteren Vierteldrehung von 45
        st90 = sticksim.stiche(self.zip, "5432-Test/Wolly-L", drehen=90)
        a, b = st135[0][0], st90[0][0]
        w = 0.7071067811865476   # Drehung von b um 45° gegen den Uhrzeigersinn
        self.assertAlmostEqual(a[0], (b[0] + b[1]) * w, delta=1e-6)
        self.assertAlmostEqual(a[1], (-b[0] + b[1]) * w, delta=1e-6)
        self.assertNotEqual(st45[-1][1], st0[-1][1])

    def test_findet_motiv_und_drehung(self):
        for drehen in (0, 90, 180, 270):
            with self.subTest(drehen=drehen):
                foto = _foto(self.zip, "5432-Test/Wolly-L", drehen, self.ordner / f"foto{drehen}.jpg")
                v = motivwahl.vorschlagen(self.zip, [foto])
                self.assertEqual(v.motiv, "5432-Test/Wolly-L")
                self.assertEqual(v.drehen, drehen)
                self.assertTrue(v.sicher, v.grund)

    def test_kreis_gilt_trotz_gleichstand_der_drehungen_als_sicher(self):
        foto = _foto(self.zip, "5432-Test/Kreis-gross", 0, self.ordner / "kreis.jpg")
        v = motivwahl.vorschlagen(self.zip, [foto])
        self.assertEqual(v.motiv, "5432-Test/Kreis-gross")
        self.assertTrue(v.sicher, v.grund)

    def test_bestes_foto_zaehlt(self):
        leer = self.ordner / "leer.jpg"
        Image.new("RGB", (300, 300), (240, 240, 240)).save(leer)
        foto = _foto(self.zip, "5432-Test/Wolly-L", 90, self.ordner / "foto.jpg")
        v = motivwahl.vorschlagen(self.zip, [leer, self.ordner / "kaputt.heic", foto])
        self.assertEqual((v.motiv, v.drehen), ("5432-Test/Wolly-L", 90))
        self.assertEqual(v.kandidaten[0].foto, "foto.jpg")

    def test_ohne_brauchbares_foto_unsicher(self):
        v = motivwahl.vorschlagen(self.zip, [])
        self.assertFalse(v.sicher)
        self.assertEqual(v.grund, "kein brauchbares Foto")

    def test_fester_eintrag_gilt(self):
        foto = _foto(self.zip, "5432-Test/Wolly-L", 0, self.ordner / "foto.jpg")
        v = motivwahl.vorschlagen(self.zip, [foto], {"stick_motiv": "5432-Test/Kreis-gross", "stick_drehen": 270})
        self.assertEqual((v.motiv, v.drehen, v.fest), ("5432-Test/Kreis-gross", 270, True))

    def test_aufruf_schreibt_bericht_und_bogen(self):
        originale = self.ordner / "originale"
        (originale / "2024" / "5432-Test").mkdir(parents=True)
        self.zip.rename(originale / "2024" / "5432-Test" / "5432-Test.zip")
        zip_neu = originale / "2024" / "5432-Test" / "5432-Test.zip"
        _foto(zip_neu, "5432-Test/Wolly-L", 90, originale / "2024" / "5432-Test" / "5432-01.jpg")
        liste = {"artikel": {"wolly": {"bilder": ["2024/5432-Test/5432-01.jpg"], "videos": []}},
                 "stickdatei_wahl": {"wolly": "2024/5432-Test/5432-Test.zip"}}
        (self.ordner / "liste.json").write_text(json.dumps(liste))
        auftraege = self.ordner / "auftraege"
        auftraege.mkdir()
        ausgabe = self.ordner / "aus"
        self.assertEqual(motivwahl.main([str(self.ordner / "liste.json"), str(originale), "--ausgabe", str(ausgabe),
                                         "--auftraege", str(auftraege)]), 0)
        erg = json.loads((ausgabe / "motivwahl.json").read_text())
        self.assertEqual((erg["wolly"]["motiv"], erg["wolly"]["drehen"], erg["wolly"]["motive"]),
                         ("5432-Test/Wolly-L", 90, 2))
        self.assertIn("| wolly | Wolly-L | 90 |", (ausgabe / "motivwahl.md").read_text())
        with Image.open(ausgabe / "bogen" / "wolly.jpg") as b:
            self.assertGreater(b.width, b.height)


@unittest.skipIf(FEHLT, f"Abhängigkeit fehlt: {FEHLT}")
class MaskenTest(unittest.TestCase):
    def test_fotos_aus_dem_obersten_ordner_gleichmaessig(self):
        from renderer.motivwahl import fotos_waehlen
        bilder = ["A/5/sub/x.jpg", "A/5/5-facebook.png"] + [f"A/5/5-{i:02d}.jpg" for i in range(20)]
        wahl = fotos_waehlen(bilder)
        self.assertEqual(len(wahl), 6)
        self.assertTrue(all(w.count("/") == 2 and "facebook" not in w for w in wahl))
        self.assertGreater(len({w[-6:] for w in wahl}), 5)
        self.assertGreater(int(wahl[-1][-6:-4]), 10)            # nicht nur der Anfang der Liste

    def test_fotos_wenige_oben_dann_unterordner_dazu(self):
        from renderer.motivwahl import fotos_waehlen
        bilder = ["A/5/a.jpg", "A/5/sub/b.jpg", "A/5/sub/c.jpg"]
        self.assertEqual(fotos_waehlen(bilder), bilder)
        self.assertEqual(fotos_waehlen(["A/5/etsy.jpg"]), ["A/5/etsy.jpg"])

    def test_normiert_haelt_seitenverhaeltnis(self):
        import numpy as np
        m = np.zeros((100, 300), bool)
        m[40:60, 50:250] = True                 # Balken 10:1
        n = motivwahl._normiert(m)
        zeilen, spalten = np.where(n)
        self.assertEqual(spalten.max() - spalten.min() + 1, motivwahl.N)
        self.assertLess(zeilen.max() - zeilen.min() + 1, motivwahl.N // 5)

    def test_iou(self):
        import numpy as np
        a = np.zeros((64, 64), bool)
        a[10:50, 10:50] = True
        self.assertAlmostEqual(motivwahl._iou(a, a), 1.0)
        self.assertEqual(motivwahl._iou(a, np.zeros_like(a)), 0.0)


if __name__ == "__main__":
    unittest.main()


@unittest.skipIf(FEHLT, f"Abhängigkeit fehlt: {FEHLT}")
class KennzahlenTest(unittest.TestCase):
    def _datei(self, tmp: Path, endung: str) -> Path:
        m = pyembroidery.EmbPattern()
        m.add_thread(pyembroidery.EmbThread("#d02020"))
        m.add_thread(pyembroidery.EmbThread("#2050d0"))
        for i in range(30):
            m.add_stitch_absolute(pyembroidery.STITCH, i * 10, 0)
        m.add_command(pyembroidery.TRIM)
        m.add_stitch_absolute(pyembroidery.JUMP, 0, 200)
        for i in range(20):
            m.add_stitch_absolute(pyembroidery.STITCH, i * 10, 200)
        m.add_command(pyembroidery.COLOR_CHANGE)
        m.add_command(pyembroidery.TRIM)
        m.add_stitch_absolute(pyembroidery.JUMP, 0, 400)
        for i in range(25):
            m.add_stitch_absolute(pyembroidery.STITCH, i * 10, 400)
        m.add_command(pyembroidery.END)
        pfad = tmp / f"muster.{endung}"
        pyembroidery.write(m, str(pfad))
        return pfad

    def test_farben_und_stiche_aus_der_datei(self):
        with tempfile.TemporaryDirectory() as tmp:
            for endung in ("vp3", "pes", "dst"):
                k = sticksim.kennzahlen(self._datei(Path(tmp), endung))
                self.assertEqual(k["farben"], 2, endung)
                self.assertGreaterEqual(k["stiche"], 70, endung)    # Formate fügen Verbindungsstiche hinzu
                self.assertLessEqual(k["stiche"], 80, endung)
                self.assertEqual((k["spruenge"], k["schnitte"]), (0, 1), endung)   # ein Weg mit Schnitt in Farbe 1

    def test_gleiche_farbe_zweimal_und_leere_bloecke_zaehlen_nicht(self):
        m = pyembroidery.EmbPattern()
        for farbe in ("#d02020", "#2050d0", "#d02020", "#20a040"):
            m.add_thread(pyembroidery.EmbThread(farbe))
        for blk in range(3):                       # rot, blau, rot; der vierte Block (grün) bleibt leer
            for i in range(20):
                m.add_stitch_absolute(pyembroidery.STITCH, i * 10, blk * 100)
            m.add_command(pyembroidery.TRIM)
            m.add_command(pyembroidery.COLOR_CHANGE)
        m.add_command(pyembroidery.END)
        with tempfile.TemporaryDirectory() as tmp:
            for endung in ("vp3", "pes"):
                pfad = Path(tmp) / f"m.{endung}"
                pyembroidery.write(m, str(pfad))
                self.assertEqual(sticksim.kennzahlen(pfad)["farben"], 2, endung)

    def test_sprungstiche_in_allen_formaten_gleich(self):
        m = pyembroidery.EmbPattern()
        for c in range(3):                  # je Farbe zwei Teile, dazwischen ein Sprung: 3 Sprungstiche
            m.add_thread(pyembroidery.EmbThread(["#d02020", "#2050d0", "#20a040"][c]))
            for teil in range(2):
                for i in range(40):
                    m.add_stitch_absolute(pyembroidery.STITCH, teil * 500 + (i % 2) * 20, c * 300 + i * 5)
                if teil == 0:
                    m.add_command(pyembroidery.TRIM)
                    m.add_stitch_absolute(pyembroidery.JUMP, 500, c * 300)
            if c < 2:
                m.add_command(pyembroidery.COLOR_CHANGE)
        m.add_command(pyembroidery.END)
        with tempfile.TemporaryDirectory() as tmp:
            for endung in ("vp3", "pes", "jef", "dst", "xxx"):
                pfad = Path(tmp) / f"s.{endung}"
                pyembroidery.write(m, str(pfad))
                k = sticksim.kennzahlen(pfad)
                self.assertEqual((k["spruenge"], k["schnitte"]), (0, 3), endung)

    def test_sprung_ohne_schnitt(self):
        m = pyembroidery.EmbPattern()
        m.add_thread(pyembroidery.EmbThread("#d02020"))
        for teil in range(2):
            for i in range(40):
                m.add_stitch_absolute(pyembroidery.STITCH, teil * 500 + (i % 2) * 20, i * 5)
            if teil == 0:
                m.add_stitch_absolute(pyembroidery.JUMP, 250, 0)
                m.add_stitch_absolute(pyembroidery.JUMP, 500, 0)
        m.add_command(pyembroidery.END)
        # direkt am Muster: beim Schreiben setzt pyembroidery in PES, JEF und DST selbst einen Schnitt
        self.assertEqual(sticksim.spruenge(m), (1, 0))

    def test_kurze_wege_unter_3_mm_zaehlen_nicht(self):
        def muster(abstand):
            m = pyembroidery.EmbPattern()
            m.add_thread(pyembroidery.EmbThread("#d02020"))
            for teil in range(2):
                for i in range(40):
                    m.add_stitch_absolute(pyembroidery.STITCH, teil * abstand + (i % 2) * 20, teil * 200 + i * 5)
                if teil == 0:
                    m.add_stitch_absolute(pyembroidery.JUMP, 20 + abstand, 200)
            m.add_command(pyembroidery.END)
            return m
        self.assertEqual(sticksim.spruenge(muster(29)), (0, 0))    # 2,9 mm: zählt nicht
        self.assertEqual(sticksim.spruenge(muster(150)), (1, 0))   # 15 mm: Sprungstich

    def test_zeile_fuer_die_collage(self):
        self.assertEqual(sticksim.kennzahlen_text({"farben": 10, "stiche": 11784}), "approx. 11800 stitches · 10 colours")
        self.assertEqual(sticksim.kennzahlen_text({"farben": 13, "stiche": 49303}), "approx. 49300 stitches · 13 colours")
        self.assertEqual(sticksim.kennzahlen_text({"farben": 10, "stiche": 11784, "spruenge": 0}),
                         "approx. 11800 stitches · 10 colours · no jump stitches")
        self.assertEqual(sticksim.kennzahlen_text({"farben": 13, "stiche": 49303, "spruenge": 0, "schnitte": 7}),
                         "approx. 49300 stitches · 13 colours · 7 jump stitches")  # Wege mit Fadenschnitt zählen als Sprungstich, „trims“ steht nicht da
        self.assertEqual(sticksim.kennzahlen_text({"farben": 3, "stiche": 900, "spruenge": 2, "schnitte": 1}),
                         "approx. 900 stitches · 3 colours · 3 jump stitches")
        self.assertEqual(sticksim.kennzahlen_text({"farben": 2, "stiche": 500, "spruenge": 1}),
                         "approx. 500 stitches · 2 colours · 1 jump stitch")
        self.assertEqual(sticksim.kennzahlen_text({"farben": 1, "stiche": 900}), "approx. 900 stitches · 1 colour")

    def test_zeile_deutsch(self):   # elfenidee (stil.yml: sprache: de)
        self.assertEqual(sticksim.kennzahlen_text({"farben": 10, "stiche": 11784, "spruenge": 0}, "de"),
                         "ca. 11.800 Stiche · 10 Farben · keine Sprungstiche")
        self.assertEqual(sticksim.kennzahlen_text({"farben": 1, "stiche": 900, "spruenge": 1}, "de"),
                         "ca. 900 Stiche · 1 Farbe · 1 Sprungstich")
        self.assertEqual(sticksim.kennzahlen_text({"farben": 3, "stiche": 49303, "spruenge": 2, "schnitte": 1}, "de"),
                         "ca. 49.300 Stiche · 3 Farben · 3 Sprungstiche")

    def test_zeile_kommt_immer_in_die_collage(self):
        from renderer.render import mit_stickzeile
        z = "approx. 11830 stitches · 9 colours"
        voll = {"hook": ["X"], "info": ["Machine embroidery design", "Size: 9.7 × 9.4 cm", "Formats: dst · pes"]}
        self.assertEqual(mit_stickzeile(voll, z, 4)["info"][-1], z)
        voll["info"].append("4 sizes")
        self.assertEqual(mit_stickzeile(voll, z, 4)["info"], ["Machine embroidery design", "Size: 9.7 × 9.4 cm",
                                                             "Formats: dst · pes", z])
        schon = {"info": ["A", z, "B"]}
        self.assertEqual(mit_stickzeile(schon, z, 4)["info"], ["A", z, "B"])


@unittest.skipIf(FEHLT, f"Abhängigkeit fehlt: {FEHLT}")
class DrehbogenTest(unittest.TestCase):
    def test_seiten_und_drehung_wie_im_video(self):
        from renderer import drehbogen
        self.assertEqual(drehbogen.video_drehung({"motiv": "m", "drehen": 90}, {"stick_drehen_plus": 270}), ("m", 0))
        self.assertEqual(drehbogen.video_drehung({"motiv": "m", "drehen": 90}, {"stick_drehen": 180, "stick_motiv": "x"}),
                         ("x", 180))
        with tempfile.TemporaryDirectory() as tmp:
            o = Path(tmp) / "orig"
            (o / "a").mkdir(parents=True)
            z = _zip(o / "a", {"Wolly-L": _l_form("#c0392b")})
            _foto(z, "5432-Test/Wolly-L", 0, o / "a" / "foto.jpg")
            wahl = {s: {"zip": "a/5432-Test.zip", "motiv": "5432-Test/Wolly-L", "drehen": 0, "sicher": True,
                        "kandidaten": [{"foto": "foto.jpg"}]} for s in ("eins", "zwei")}
            wahl["kaputt"] = {"zip": "a/5432-Test.zip", "fehler": "Fehler: x"}
            (Path(tmp) / "mw.json").write_text(json.dumps(wahl))
            (Path(tmp) / "liste.json").write_text(json.dumps({"artikel": {"eins": {"bilder": ["a/foto.jpg"]}}}))
            auf = Path(tmp) / "auf"
            auf.mkdir()
            (auf / "zwei.yml").write_text("stick_drehen_plus: 90\n")
            aus = Path(tmp) / "aus"
            drehbogen.main([str(Path(tmp) / "mw.json"), str(Path(tmp) / "liste.json"), str(o), "--ausgabe", str(aus),
                            "--auftraege", str(auf)])
            self.assertTrue((aus / "seite-01.jpg").is_file())
            md = (aus / "uebersicht.md").read_text()
            self.assertIn("| 001 | eins | Wolly-L | 0° |", md)
            self.assertIn("| 002 | zwei | Wolly-L | 90° |", md)
            self.assertIn("kaputt", md)
            drehbogen.main([str(Path(tmp) / "mw.json"), str(Path(tmp) / "liste.json"), str(o), "--ausgabe",
                            str(Path(tmp) / "nur"), "--nur", "2"])
            self.assertIn("| 002 | zwei |", (Path(tmp) / "nur" / "uebersicht.md").read_text())
            self.assertNotIn("| 001 |", (Path(tmp) / "nur" / "uebersicht.md").read_text())
            v = Path(tmp) / "var"
            drehbogen.main([str(Path(tmp) / "mw.json"), str(Path(tmp) / "liste.json"), str(o), "--ausgabe", str(v),
                            "--varianten", "1", "--motive", "2"])
            self.assertTrue((v / "varianten-01.jpg").is_file())
            self.assertTrue((v / "motive-002.jpg").is_file())
            self.assertIn("- M1: `5432-Test/Wolly-L`", (v / "motive.md").read_text())
            self.assertFalse((v / "seite-01.jpg").exists())      # nur Varianten/Motive, keine Übersichtsseite
