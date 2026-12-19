"""Tests für die Vorbereitung der Artikel für emborado.de (renderer.emborado). Aufruf: python -m unittest discover -s tests"""
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

try:
    import pyembroidery
    from PIL import Image
    FEHLT = ""
except ImportError as fehler:                                  # pragma: no cover
    FEHLT = str(fehler)

from renderer.emborado import (shopbilder_nachladen, beste_ecke, logo_auflegen, motivname, ordnername, saetze, stapel_bilden, taler, texte, vorbereiten, zuordnung)

BESCHREIBUNG = (
    "<p>Die Stickdatei Elfenkritzeleien Christbäumchen ist ein witziges Stickdesign für allerlei Weihnachtsgrüße. "
    "Wähle deine passende Stickrahmengröße unter drei erhältlichen Größen aus.</p>"
    "<p>Da sind die niedlichen Bäumchen doch glatt mit einem Weihnachtsgruß gewachsen.</p>"
    "<p>Du kannst dieses Motiv in 3 unterschiedlichen Größen auswählen, von ganz klein (10×10) bis groß (15×25).</p>"
    "<p>Sticke diese lustigen Christbäumchen beispielsweise auf Dekokissen oder Geschenkbeutel. Noch ein Satz.</p>"
    '<p>Alle Beispiele wurden mit Garn <a href="https://www.smart-thread.de/">von Smart-Thread</a> gestickt.</p>')


def produkt(**mehr):
    p = {"id": 1, "slug": "test-baeumchen", "type": "simple", "name": "Elfenkritzeleien Christbäumchen &#8211; Stickdatei",
         "description": BESCHREIBUNG, "short_description": "",
         "images": [{"id": 2}, {"id": 1}, {"id": 2}],
         "prices": {"price": "490", "regular_price": "490", "currency_minor_unit": 2},
         "categories": [{"name": "Alle Stickdateien"}, {"name": "10 x 10 cm Rahmen"}, {"name": "Festtage"},
                        {"name": "Weihnachten"}, {"name": "Winter"}, {"name": "Elfenkritzeleien-Reihe"}]}
    p.update(mehr)
    return p


class TestTexteUndNamen(unittest.TestCase):
    def test_motivname(self):
        self.assertEqual(motivname("Elfenkritzeleien Christbäumchen &#8211; Stickdatei"),
                         "Stickdatei Elfenkritzeleien Christbäumchen")
        self.assertEqual(motivname("Stickdatei Sternenbaum"), "Stickdatei Sternenbaum")
        self.assertEqual(motivname("Kawaii Set – FSL Stickdatei"), "Stickdatei Kawaii Set")

    def test_ordnername_ohne_windows_sonderzeichen(self):
        self.assertEqual(ordnername('Stickdatei Herz: "Liebe"/Glück?'), "Stickdatei Herz- -Liebe--Glück-")
        self.assertEqual(ordnername("Name. "), "Name")

    def test_taler_ist_cent(self):
        self.assertEqual(taler(produkt()), (490, ""))
        self.assertEqual(taler(produkt(prices={"regular_price": "690", "price": "490", "currency_minor_unit": 2}))[0], 690)
        n, hinweis = taler(produkt(type="variable", prices={"price": "490", "regular_price": "490", "currency_minor_unit": 2,
                                                            "price_range": {"min_amount": "490", "max_amount": "790"}}))
        self.assertEqual(n, 490)
        self.assertIn("prüfen", hinweis)
        self.assertEqual(taler(produkt(), 590), (590, "Preis aus der Auswahl"))
        self.assertEqual(taler(produkt(prices={"regular_price": "0", "price": "0", "currency_minor_unit": 2}))[0], 0)

    def test_texte_ohne_groessen_und_werbung(self):
        beschreibung, notizen = texte(produkt())
        self.assertIn("witziges Stickdesign", beschreibung)
        self.assertIn("Weihnachtsgruß gewachsen", beschreibung)
        for verboten in ("Stickrahmengröße", "3 unterschiedlichen", "Smart-Thread", "http"):
            self.assertNotIn(verboten, beschreibung + notizen)
        self.assertIn("Dekokissen", notizen)

    def test_texte_sind_klartext(self):
        self.assertEqual(saetze("<p>Eins. <b>Zwei</b></p><p>Drei!</p><p>&amp; drei</p>"), [["Eins.", "Zwei"], ["Drei!"], ["& drei"]])

    def test_zuordnung_aus_kategorien(self):
        z = zuordnung(produkt())
        self.assertEqual(z["sammlung"], "Weihnachten Elfenidee")
        self.assertEqual(z["schlagworte"], ["Festtage", "Weihnachten", "Winter", "Elfenkritzeleien"])
        self.assertEqual(z["labels"], ["Weihnachten"])
        self.assertEqual(zuordnung(produkt(categories=[{"name": "Tiere"}]))["sammlung"], "")

    def test_stapel(self):
        n = stapel_bilden([("a", 30), ("b", 20), ("c", 60), ("d", 5)], 0.00005)   # 50 Byte
        self.assertEqual(n, {"a": 1, "b": 1, "c": 2, "d": 3})
        self.assertEqual(stapel_bilden([], 40), {})


@unittest.skipIf(FEHLT, f"Abhängigkeit fehlt: {FEHLT}")
class TestVorbereiten(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        self.orig, self.art, self.ziel = t / "originale", t / "artikel", t / "ziel"
        (self.orig / "2022" / "5667").mkdir(parents=True)
        self.zip = self.orig / "2022" / "5667" / "5667-Happy-Christbaeume-10x10-1.zip"
        muster = pyembroidery.EmbPattern()
        muster.add_thread({"color": 0xFF0000})
        for x in range(0, 200, 10):
            muster.add_stitch_absolute(pyembroidery.STITCH, x, 0)
        muster.add_stitch_absolute(pyembroidery.COLOR_CHANGE, 200, 0)
        muster.add_thread({"color": 0x00FF00})
        for y in range(0, 100, 10):
            muster.add_stitch_absolute(pyembroidery.STITCH, 200, y)
        muster.end()
        with zipfile.ZipFile(self.zip, "w") as z:
            for fmt in ("pes", "dst", "jef"):
                datei = t / f"m.{fmt}"
                pyembroidery.write(muster, str(datei))
                z.write(datei, f"{fmt.upper()}/Happy-Christbaeume-10x10.{fmt}")
            z.writestr("Datei-Info.pdf", b"%PDF-1.4")
            z.writestr("Happy-Christbaeume-10x10.inf", b"x")
        (self.art / "test-baeumchen" / "bilder").mkdir(parents=True)
        (self.art / "test-baeumchen" / "produkt.json").write_text(json.dumps(produkt()), encoding="utf-8")
        for i in (1, 2):
            Image.new("RGB", (40, 30), (i * 50, 10, 10)).save(self.art / "test-baeumchen" / "bilder" / f"0{i}-{i}.img",
                                                              format="JPEG")

    def tearDown(self):
        self.tmp.cleanup()

    def test_ordner_csv_und_bericht(self):
        erg = vorbereiten([{"slug": "test-baeumchen", "zips": ["5667-Happy-Christbaeume-10x10.zip"]}],
                          self.orig, self.art, self.ziel, ohne_logo=True)
        m = erg["motive"][0]
        mappe = self.ziel / "stapel-01" / "Stickdatei Elfenkritzeleien Christbäumchen"
        self.assertEqual(m["motiv"], "Stickdatei Elfenkritzeleien Christbäumchen")
        # flach entpackt: keine ZIP, kein Unterordner, Formatordner (PES/, DST/ …) entfallen
        self.assertFalse(list(mappe.glob("*.zip")))
        self.assertEqual([p for p in mappe.iterdir() if p.is_dir()], [])
        for datei in ("Happy-Christbaeume-10x10.pes", "Happy-Christbaeume-10x10.dst", "Happy-Christbaeume-10x10.jef",
                      "Datei-Info.pdf", "Happy-Christbaeume-10x10.inf"):
            self.assertTrue((mappe / datei).is_file(), datei)
        self.assertTrue((mappe / f"{m['motiv']}_Foto.jpg").is_file())          # Hauptbild: „Foto“ im Dateinamen
        self.assertTrue((mappe / f"{m['motiv']}-02.jpg").is_file())
        self.assertEqual(m["hauptbild"], f"{m['motiv']}_Foto.jpg")
        # Reihenfolge wie im Shop: Bild 2 zuerst (rotanteil 100), dann Bild 1 (50)
        erstes = Image.open(mappe / f"{m['motiv']}_Foto.jpg").getpixel((0, 0))[0]
        self.assertGreater(erstes, 80)
        self.assertEqual((m["preis"], m["fotos"], m["stapel"]), (490, 2, "stapel-01"))
        self.assertEqual((m["breite_mm"], m["hoehe_mm"], m["bloecke"]), (20, 9, 2))
        self.assertGreater(m["stiche"], 20)
        csv_text = (self.ziel / "motive.csv").read_text(encoding="utf-8-sig").splitlines()
        self.assertTrue(csv_text[0].startswith("motiv;preis;hauptbild;sammlung"))
        self.assertIn("Stickdatei Elfenkritzeleien Christbäumchen;490;", csv_text[1])
        archiv = self.ziel / "stapel-01.zip"                       # alle Motivordner des Stapels in einer ZIP
        with zipfile.ZipFile(archiv) as z:
            namen = z.namelist()
        self.assertIn("Stickdatei Elfenkritzeleien Christbäumchen/Happy-Christbaeume-10x10.pes", namen)
        self.assertIn(f"{m['motiv']}/{m['hauptbild']}", namen)
        self.assertFalse([n for n in namen if n.endswith("Preise.csv")])        # Preisliste nur im Ordner, nicht in der ZIP
        preise = (self.ziel / "stapel-01" / "Preise.csv").read_text(encoding="utf-8-sig").splitlines()
        self.assertEqual(preise, ["Motiv;Preis", "Stickdatei Elfenkritzeleien Christbäumchen;490"])
        bericht = (self.ziel / "bericht.md").read_text(encoding="utf-8")
        self.assertIn("Formate fehlen in der ZIP", bericht)       # nur PES, DST, JEF vorhanden
        self.assertIn("VP3, EXP, HUS, SEW, XXX, VIP", bericht)
        self.assertNotIn("Kein PDF", bericht)

    def test_entpacken_flach_doppelte_und_verschachtelte(self):
        import io
        from renderer.emborado import entpacken_flach
        innen = io.BytesIO()
        with zipfile.ZipFile(innen, "w") as z:
            z.writestr("tief/Innen.pes", b"innen")
        z = Path(self.tmp.name) / "wirr.zip"
        with zipfile.ZipFile(z, "w") as arch:
            arch.writestr("A/Motiv.pes", b"eins")
            arch.writestr("B/Motiv.pes", b"zwei")            # gleicher Name, anderer Inhalt
            arch.writestr("C/Motiv.pes", b"eins")            # gleicher Name, gleicher Inhalt: nur einmal
            arch.writestr("__MACOSX/A/._Motiv.pes", b"x")
            arch.writestr(".DS_Store", b"x")
            arch.writestr("Unterordner/", b"")
            arch.writestr("eingebettet.zip", innen.getvalue())
        mappe = Path(self.tmp.name) / "flach"
        mappe.mkdir()
        hinweise = []
        n = entpacken_flach(z, mappe, {}, hinweise)
        self.assertEqual(sorted(p.name for p in mappe.iterdir()), ["Innen.pes", "Motiv (2).pes", "Motiv.pes"])
        self.assertEqual(n, 3)
        self.assertEqual(len(hinweise), 1)
        self.assertIn("Motiv (2).pes", hinweise[0])

    def test_shopbilder_nachladen(self):
        import io
        from unittest import mock
        jpeg = io.BytesIO()
        Image.new("RGB", (40, 30), (200, 10, 10)).save(jpeg, format="JPEG")
        aufgerufen = []

        class Antwort:
            def read(self, n=-1):
                return jpeg.getvalue()[:n] if n > 0 else jpeg.getvalue()

        def oeffnen(anfrage, timeout=0):
            aufgerufen.append(anfrage.full_url)
            return Antwort()

        p = produkt(images=[{"id": 7, "src": "https://elfenidee.com/wp-content/uploads/a.jpg"},
                            {"id": 8, "src": "https://fremd.example/b.jpg"},        # nicht vom Shop
                            {"id": 9, "src": "http://elfenidee.com/c.jpg"},          # kein https
                            {"id": 5, "src": "https://elfenidee.com/d.jpg"}])        # liegt schon im Speicher
        cache = Path(self.tmp.name) / "cache" / "slug"
        cache.mkdir(parents=True)
        (cache / "5.img").write_bytes(b"alt")
        meldungen = []
        with mock.patch("renderer.emborado.urllib.request.urlopen", oeffnen):
            n = shopbilder_nachladen(p, cache, meldungen)
        self.assertEqual(n, 1)
        self.assertEqual(aufgerufen, ["https://elfenidee.com/wp-content/uploads/a.jpg"])
        self.assertTrue((cache / "7.img").is_file())
        self.assertEqual((cache / "5.img").read_bytes(), b"alt")                     # vorhandenes bleibt
        self.assertEqual(len(meldungen), 2)
        self.assertIn("nicht vom Shop", meldungen[0])

    def test_vorbereiten_laedt_fehlende_bilder_nach(self):
        import io
        from unittest import mock
        jpeg = io.BytesIO()
        Image.new("RGB", (40, 30), (50, 90, 10)).save(jpeg, format="JPEG")

        class Antwort:
            def read(self, n=-1):
                return jpeg.getvalue()

        cache = Path(self.tmp.name) / "cache"
        p = produkt(images=[{"id": 11, "src": "https://elfenidee.com/x.jpg"}])
        (self.art / "test-baeumchen" / "produkt.json").write_text(json.dumps(p), encoding="utf-8")
        with mock.patch("renderer.emborado.urllib.request.urlopen", lambda a, timeout=0: Antwort()):
            erg = vorbereiten([{"slug": "test-baeumchen", "zips": ["5667-Happy-Christbaeume-10x10.zip"]}],
                              self.orig, self.art, self.ziel, bilder_ordner=cache, ohne_logo=True, nachladen=True)
        m = erg["motive"][0]
        self.assertEqual(m["fotos"], 1)
        self.assertEqual(m["hauptbild"], f"{m['motiv']}_Foto.jpg")
        self.assertTrue(erg["bericht"]["nachgeladen"])
        self.assertNotIn("test-baeumchen", erg["bericht"]["ohne_bilder"])

    def test_zip_aus_wahl_und_ausgelassene_artikel(self):
        gratis = produkt(slug="gratis", prices={"regular_price": "0", "price": "0", "currency_minor_unit": 2})
        (self.art / "gratis").mkdir()
        (self.art / "gratis" / "produkt.json").write_text(json.dumps(gratis), encoding="utf-8")
        erg = vorbereiten(["test-baeumchen", "gratis", "fehlt", "ohne-zip"], self.orig, self.art, self.ziel,
                          wahl={"test-baeumchen": self.zip.relative_to(self.orig).as_posix()}, ohne_logo=True)
        self.assertEqual([m["slug"] for m in erg["motive"]], ["test-baeumchen"])
        b = erg["bericht"]
        self.assertEqual(len(b["gratis"]), 1)
        self.assertEqual(b["ohne_produkt"], ["fehlt", "ohne-zip"])

    def test_bilder_aus_cache_ordner_nach_id(self):
        cache = Path(self.tmp.name) / "cache" / "test-baeumchen"
        cache.mkdir(parents=True)
        Image.new("RGB", (8, 8), (250, 0, 0)).save(cache / "1.img", format="PNG")
        erg = vorbereiten(["test-baeumchen"], self.orig, self.art, self.ziel,
                          wahl={"test-baeumchen": self.zip.relative_to(self.orig).as_posix()},
                          bilder_ordner=cache.parent, ohne_logo=True)
        m = erg["motive"][0]
        self.assertEqual(m["fotos"], 1)                           # nur Bild 1 gefunden, Bild 2 fehlt im Cache
        self.assertTrue(m["hauptbild"].endswith(".png"))

    def test_ohne_logo_bricht_ab(self):
        with self.assertRaises(SystemExit) as e:
            vorbereiten(["test-baeumchen"], self.orig, self.art, self.ziel)
        self.assertIn("Logo", str(e.exception))
        with self.assertRaises(SystemExit):
            vorbereiten(["test-baeumchen"], self.orig, self.art, self.ziel, logo=Path(self.tmp.name) / "fehlt.png")

    def test_logo_in_ecke_und_im_ergebnis(self):
        logo = Path(self.tmp.name) / "logo.png"
        Image.new("RGBA", (40, 20), (255, 255, 255, 255)).save(logo)
        foto = Path(self.tmp.name) / "foto.jpg"
        Image.new("RGB", (100, 80), (200, 0, 0)).save(foto)
        out = Path(self.tmp.name) / "aus.jpg"
        logo_auflegen(foto, logo, out)                              # 16 % von 100 = 16 Pixel breit, Rand 3
        b = Image.open(out)
        self.assertEqual(b.size, (100, 80))
        self.assertGreater(b.getpixel((10, 8))[1], 200)             # im Logo: weiß
        self.assertLess(b.getpixel((90, 70))[1], 60)                # sonst unverändert rot
        logo_auflegen(foto, logo, out, ecke="unten-rechts")
        self.assertGreater(Image.open(out).getpixel((90, 70))[1], 200)
        with self.assertRaises(ValueError):
            logo_auflegen(foto, logo, out, ecke="mitte")
        erg = vorbereiten(["test-baeumchen"], self.orig, self.art, self.ziel,
                          wahl={"test-baeumchen": self.zip.relative_to(self.orig).as_posix()}, logo=logo)
        m = erg["motive"][0]
        mit_logo = Image.open(self.ziel / m["stapel"] / m["motiv"] / m["hauptbild"])
        self.assertGreater(mit_logo.getpixel((3, 3))[1], 150)       # Logo oben links im Hauptbild

    def test_logo_auto_meidet_das_motiv(self):
        import random
        zufall = random.Random(1)
        foto = Image.new("RGB", (200, 200), (235, 235, 235))
        for x in range(200):                                        # kantenreiches „Motiv“ überall außer oben rechts
            for y in range(200):
                if not (x >= 120 and y < 60):
                    foto.putpixel((x, y), tuple(zufall.randrange(0, 255) for _ in range(3)))
        logo = (100, 50)
        self.assertEqual(beste_ecke(foto, logo), "oben-rechts")
        self.assertEqual(beste_ecke(foto.transpose(Image.FLIP_TOP_BOTTOM), logo), "unten-rechts")
        self.assertEqual(beste_ecke(foto.transpose(Image.FLIP_LEFT_RIGHT), logo), "oben-links")
        glatt = Image.new("RGB", (100, 100), (250, 250, 250))
        self.assertEqual(beste_ecke(glatt, logo), "oben-links")      # Gleichstand: erste Ecke

    def test_zip_nicht_gefunden(self):
        erg = vorbereiten([{"slug": "test-baeumchen", "zips": ["gibt-es-nicht.zip"]}], self.orig, self.art, self.ziel, ohne_logo=True)
        self.assertEqual(erg["motive"], [])
        self.assertIn("gibt-es-nicht.zip", erg["bericht"]["ohne_zip"][0])

    def test_ziel_im_repo_wird_verweigert(self):
        from renderer.emborado import REPO
        with self.assertRaises(SystemExit):
            vorbereiten(["test-baeumchen"], self.orig, self.art, REPO / "emborado-test", ohne_logo=True)
        self.assertFalse((REPO / "emborado-test").exists())

    def test_doppelter_motivname(self):
        (self.art / "zwei").mkdir()
        (self.art / "zwei" / "produkt.json").write_text(json.dumps(produkt(slug="zwei")), encoding="utf-8")
        wahl = {s: self.zip.relative_to(self.orig).as_posix() for s in ("test-baeumchen", "zwei")}
        erg = vorbereiten(["test-baeumchen", "zwei"], self.orig, self.art, self.ziel, wahl=wahl, ohne_logo=True)
        self.assertEqual(len(erg["motive"]), 1)
        self.assertEqual(len(erg["bericht"]["doppelt"]), 1)



class TabellenErkennung(unittest.TestCase):
    def test_tabelle_wird_erkannt_foto_nicht(self):
        import tempfile
        from PIL import Image, ImageDraw
        from renderer.emborado import ist_tabelle
        with tempfile.TemporaryDirectory() as t:
            tabelle = Image.new("RGB", (400, 400), "white")
            d = ImageDraw.Draw(tabelle)
            for i in range(5):
                d.rectangle([20 + i * 70, 20, 50 + i * 70, 50], fill=(200, 150, 90))
                d.line([20, 80 + i * 20, 380, 80 + i * 20], fill=(120, 120, 120))
            tabelle.save(Path(t) / "tab.jpg")
            foto = Image.new("RGB", (400, 400), "white")
            ImageDraw.Draw(foto).ellipse([60, 60, 340, 340], fill=(200, 30, 30))
            foto.save(Path(t) / "foto.jpg")
            self.assertTrue(ist_tabelle(Path(t) / "tab.jpg"))
            self.assertFalse(ist_tabelle(Path(t) / "foto.jpg"))

class DoppelteBilder(unittest.TestCase):
    def test_gleiche_anordnung_ist_doppelt_anderer_ausschnitt_nicht(self):
        from PIL import Image, ImageDraw
        from renderer.emborado import ist_doppelt, kantenmerkmal
        with tempfile.TemporaryDirectory() as t:
            def bild(name, grund, versatz=0, kreise=((60, 60, 200, 200), (150, 150, 330, 300))):
                b = Image.new("RGB", (400, 400), grund)
                d = ImageDraw.Draw(b)
                for k in kreise:
                    d.ellipse([k[0] + versatz, k[1], k[2] + versatz, k[3]], outline=(20, 20, 20), width=6,
                              fill=(200, 40, 40))
                d.line([100, 380, 220, 120], fill=(30, 120, 30), width=8)
                b.save(Path(t) / name)
                return Path(t) / name
            a = kantenmerkmal(bild("a.jpg", (250, 250, 250)))
            gleich = kantenmerkmal(bild("b.jpg", (255, 255, 255)))
            anders = kantenmerkmal(bild("c.jpg", (250, 250, 250), versatz=90, kreise=((30, 200, 120, 300),)))
            self.assertTrue(ist_doppelt(gleich, [a]))
            self.assertFalse(ist_doppelt(anders, [a]))

class Hauptdatei(unittest.TestCase):
    def test_zwei_dateien_mit_zusatz_und_echte_sets(self):
        from renderer.emborado import hauptdatei
        self.assertEqual(hauptdatei(["Mohnblume-10x10", "Mohnblume-10x10-Name"]), "Mohnblume-10x10")
        self.assertEqual(hauptdatei(["Mohn", "Mohn mit Latein"]), "Mohn")
        self.assertIsNone(hauptdatei(["Blatt1", "Blatt2"]))
        self.assertIsNone(hauptdatei(["a", "b", "c"]))

class HauptdateiNachStichen(unittest.TestCase):
    def test_zwei_dateien_ohne_namensregel_nach_stichzahl(self):
        from unittest import mock
        from renderer import emborado
        class M:
            def __init__(self, n): self.stitches = [(0, 0, 0)] * n
            def bounds(self): return (0, 0, 950, 970)
        mustern = {"5525-Mohnblume-10x10": M(17000), "Papaver-rhoeas-1010": M(800)}
        with mock.patch("renderer.sticksim.motive", return_value=sorted(mustern)), \
             mock.patch("renderer.sticksim._lesen", side_effect=lambda p, n: mustern[n]), \
             mock.patch.object(emborado, "_stiche_und_bloecke", side_effect=lambda m: (len(m.stitches), 6)):
            werte, grund = emborado.technik(Path("x.zip"))
        self.assertEqual((werte["stiche"], werte["breite_mm"], werte["hoehe_mm"]), (17000, 95, 97))
        self.assertIn("5525-Mohnblume-10x10", werte["_haupt"])
        mustern["Papaver-rhoeas-1010"] = M(15000)                # ähnlich groß: echtes Set, nichts eintragen
        with mock.patch("renderer.sticksim.motive", return_value=sorted(mustern)), \
             mock.patch("renderer.sticksim._lesen", side_effect=lambda p, n: mustern[n]), \
             mock.patch.object(emborado, "_stiche_und_bloecke", side_effect=lambda m: (len(m.stitches), 6)):
            werte, grund = emborado.technik(Path("x.zip"))
        self.assertIsNone(werte)


if __name__ == "__main__":
    unittest.main()
