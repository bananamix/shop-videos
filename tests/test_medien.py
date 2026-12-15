"""Tests für renderer.medien und die Medien-Anbindung des Dienstes (Sticksimulation im Dienst)."""
import datetime as dt
import json
import os
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    from PIL import Image

    from renderer import dienst, medien, render
    import test_motivwahl as tm
    import test_zusatzbilder as tz
    from test_dienst import produkt
    FEHLT = None
except ImportError as fehler:
    FEHLT = str(fehler)

WURZEL = Path(__file__).resolve().parent.parent


def produkt_attrappe():
    from types import SimpleNamespace
    return SimpleNamespace(slug="chick", id=760)
BEISPIEL = WURZEL / "beispiele" / "freshly-hatched-chick"


@unittest.skipIf(FEHLT, f"Abhängigkeit fehlt: {FEHLT}")
class Basis(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.orig = self.tmp / "orig"
        ordner = self.orig / "2024" / "760-Chick"
        ordner.mkdir(parents=True)
        self.zip = tm._zip(ordner, {"Chick": tm._kreis("#e0a020"), "Nest": tm._l_form("#7a5a3a")})
        tz.foto(6).save(ordner / "extra.jpg")
        tz.foto(7, 3200, 2400).save(ordner / "gross.jpg")
        self.liste = {"stickdatei_wahl": {"chick": "2024/760-Chick/5432-Test.zip"}}
        self.mw = {"chick": {"motiv": "5432-Test/Nest", "drehen": 90}}
        self.zb = {"chick": {"zusatz": ["2024/760-Chick/extra.jpg", "2024/760-Chick/gross.jpg"]}}
        self.ziel = self.tmp / "medien"


class MedienTest(Basis):
    def test_schreibt_stickdatei_des_gewaehlten_motivs_drehung_und_zusatzfotos(self):
        r = medien.vorbereiten("chick", self.liste, self.orig, self.ziel, self.mw, self.zb)
        self.assertEqual((r["motiv"], r["drehen"], r["zusatzfotos"]), ("5432-Test/Nest", 90, 2))
        ordner = self.ziel / "chick"
        self.assertEqual(sorted(p.name for p in ordner.iterdir()), ["stick.pes", "stick.yml", "zusatz"])
        self.assertEqual(sorted(p.name for p in (ordner / "zusatz").iterdir()), ["01.jpg", "02.jpg"])
        with Image.open(ordner / "zusatz" / "02.jpg") as b:
            self.assertEqual(max(b.size), medien.ZUSATZ_KANTE)               # 3200 px verkleinert
        # es ist wirklich das Motiv „Nest“, nicht das größte (Kreis hat mehr Stiche)
        from renderer import sticksim
        self.assertEqual(len(sticksim.stiche(ordner / "stick.pes")), len(sticksim.stiche(self.zip, "5432-Test/Nest")))

    def test_herkunftsprobe_streng_und_fremde_fotos(self):
        r = medien.vorbereiten("chick", self.liste, self.orig, self.ziel, self.mw, self.zb, namen_streng=True)
        self.assertTrue(r["zip_passt"])
        # ZIP liegt unter einem Ordner mit fremder Nummer (760 gehört nicht zum Artikel mit 5249)
        liste = {"stickdatei_wahl": {"buch-offen": "2024/760-Chick/5432-Test.zip"},
                 "artikel": {"buch-offen": {"nummern": ["5249"]}}}
        with self.assertRaises(ValueError):
            medien.vorbereiten("buch-offen", liste, self.orig, self.ziel, namen_streng=True)
        self.assertFalse((self.ziel / "buch-offen").exists())
        r = medien.vorbereiten("buch-offen", liste, self.orig, self.ziel, namen_streng=True,
                               auftrag={"stick_zip": "2024/760-Chick/5432-Test.zip"})     # fest im Auftrag: gilt
        self.assertTrue(r["zip_passt"])
        # Fotos aus einem Ordner mit fremder Nummer fallen weg
        fremd = self.orig / "2024" / "6044-Bitcoin" / "760-Set"
        fremd.mkdir(parents=True)
        tz.foto(8).save(fremd / "hase.jpg")
        liste = dict(self.liste, artikel={"chick": {"nummern": ["760"],
                                                    "bilder": ["2024/760-Chick/extra.jpg", "2024/6044-Bitcoin/760-Set/hase.jpg"]}})
        zb = {"chick": {"zusatz": ["2024/6044-Bitcoin/760-Set/hase.jpg", "2024/760-Chick/extra.jpg"]}}
        r = medien.vorbereiten("chick", liste, self.orig, self.ziel, self.mw, zb)
        self.assertEqual((r["zusatzfotos"], r["fremd"]), (1, 1))

    def test_zusatzfotos_im_uhrzeigersinn_drehen(self):
        medien.vorbereiten("chick", self.liste, self.orig, self.ziel, self.mw, self.zb)
        with Image.open(self.ziel / "chick" / "zusatz" / "02.jpg") as vorher:
            gross = vorher.size                                               # 3200x2400 -> 1600 x 1200
        medien.vorbereiten("chick", self.liste, self.orig, self.ziel, self.mw, self.zb, auftrag={"zusatz_drehen": 90})
        with Image.open(self.ziel / "chick" / "zusatz" / "02.jpg") as gedreht:
            self.assertEqual(gedreht.size, (gross[1], gross[0]))              # Quer wird hoch
        # Obere linke Ecke des Quellbilds liegt nach 90° im Uhrzeigersinn oben rechts
        quelle = Image.new("RGB", (40, 20), (255, 255, 255)); quelle.paste((255, 0, 0), (0, 0, 10, 10))
        quelle.save(self.tmp / "q.png")
        medien.zusatzfoto_kopieren(self.tmp / "q.png", self.tmp / "z.jpg", 90)
        with Image.open(self.tmp / "z.jpg") as z:
            self.assertEqual(z.size, (20, 40))
            r, g, b = z.getpixel((15, 5))
            self.assertGreater(r, 200); self.assertLess(g, 90)

    def test_drehung_aus_dem_auftrag(self):
        plus = medien.vorbereiten("chick", self.liste, self.orig, self.ziel, self.mw, self.zb,
                                  auftrag={"stick_drehen_plus": 90})
        self.assertEqual(plus["drehen"], 180)                                 # 90 aus der Motivwahl + 90
        fest = medien.vorbereiten("chick", self.liste, self.orig, self.ziel, self.mw, self.zb,
                                  auftrag={"stick_drehen": 0})
        self.assertEqual(fest["drehen"], 0)
        voll = medien.vorbereiten("chick", self.liste, self.orig, self.ziel, self.mw, self.zb,
                                  auftrag={"stick_drehen_plus": 270})
        self.assertEqual(voll["drehen"], 0)                                   # 90 + 270 = 360 -> 0

    def test_feste_zip_ignoriert_die_motivwahl_einer_anderen_zip(self):
        # die Motivwahl lief mit der falschen ZIP: ihr Motiv (und ihre Drehung) passen nicht zur festen ZIP
        mw = {"chick": {"motiv": "5432-Test/Nest", "drehen": 90, "zip": "2024/760-Chick/falsch.zip"}}
        r = medien.vorbereiten("chick", self.liste, self.orig, self.ziel, mw, self.zb,
                               auftrag={"stick_zip": "2024/760-Chick/5432-Test.zip"})
        self.assertEqual(r["drehen"], 0)
        self.assertEqual(r["motiv"], "5432-Test/Chick")                       # das größte Motiv, nicht das der Motivwahl

    def test_ohne_motivwahl_und_zusatz_das_groesste_motiv_ohne_fotos(self):
        r = medien.vorbereiten("chick", self.liste, self.orig, self.ziel)
        self.assertEqual((r["drehen"], r["zusatzfotos"]), (0, 0))
        self.assertFalse((self.ziel / "chick" / "zusatz").exists())

    def test_bewertung_kommt_als_datei_in_den_medienordner(self):
        bew = [{"product_id": 42, "rating": 5, "review": "<p>Wonderful design, stitched out perfectly!</p>",
                "reviewer": "Anna Muster", "verified": True},
               {"product_id": 7, "rating": 5, "review": "Other product, long enough", "reviewer": "X"}]
        r = medien.vorbereiten("chick", self.liste, self.orig, self.ziel, self.mw, self.zb, bew, 42)
        self.assertTrue(r["bewertung"])
        m = render.medien_lesen(self.ziel / "chick")
        self.assertEqual(m["bewertung"], {"text": "Wonderful design, stitched out perfectly!", "rating": 5,
                                          "verified": True, "vorname": "Anna"})
        r = medien.vorbereiten("chick", self.liste, self.orig, self.ziel, self.mw, self.zb, bew, 99)
        self.assertFalse(r["bewertung"])
        self.assertIsNone(render.medien_lesen(self.ziel / "chick")["bewertung"])

    def test_videoausschnitt_aus_dem_groessten_video(self):
        import subprocess
        quelle = self.orig / "2024/760-Chick"
        for name, sek in (("kurz.mp4", 2), ("lang.mp4", 6)):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc=size=1920x1080:rate=25:duration={sek}",
                            "-c:v", "libx264", "-pix_fmt", "yuv420p", str(quelle / name)], check=True)
        liste = dict(self.liste, artikel={"chick": {"videos": ["2024/760-Chick/kurz.mp4", "2024/760-Chick/lang.mp4"]}})
        r = medien.vorbereiten("chick", liste, self.orig, self.ziel, self.mw, self.zb)
        self.assertEqual(r["video"], "2024/760-Chick/lang.mp4")
        m = render.medien_lesen(self.ziel / "chick")
        from renderer.prototyp import video_info
        dauer, _ = video_info(m["video"])
        self.assertAlmostEqual(dauer, 6, delta=0.3)
        r = medien.vorbereiten("chick", liste, self.orig, self.ziel, self.mw, self.zb, mit_video=False)
        self.assertIsNone(render.medien_lesen(self.ziel / "chick")["video"])

    def test_videoausschnitt_ohne_intro_und_abspann(self):
        """Intro und Abspann (fast Standbilder mit Einblendungen) fallen weg, die bewegte Maschine bleibt."""
        import subprocess
        from renderer.videoabschnitt import aktionsabschnitt
        quelle = self.orig / "2024/760-Chick/maschine-intro-abspann.mp4"
        still = "color=c=0x884466:s=160x120:r=25:d={}"
        bewegt = "color=c=0x448866:s=160x120:r=25:d=6,noise=alls=90:allf=t"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", still.format(3), "-f", "lavfi", "-i", bewegt,
                        "-f", "lavfi", "-i", still.format(4), "-filter_complex", "[0][1][2]concat=n=3:v=1[v]", "-map", "[v]",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(quelle)], check=True)
        start, dauer = aktionsabschnitt(quelle, 30)
        self.assertAlmostEqual(start, 3.2, delta=0.6)             # bewegt von 3 bis 9 s
        self.assertAlmostEqual(start + dauer, 9.0, delta=0.9)
        liste = dict(self.liste, artikel={"chick": {"videos": ["2024/760-Chick/maschine-intro-abspann.mp4"]}})
        medien.vorbereiten("chick", liste, self.orig, self.ziel, self.mw, self.zb)
        from renderer.prototyp import video_info
        gesamt, _ = video_info(render.medien_lesen(self.ziel / "chick")["video"])
        self.assertAlmostEqual(gesamt, dauer, delta=0.5)

    def test_ganz_bewegtes_video_bleibt_ganz(self):
        import subprocess
        from renderer.videoabschnitt import aktionsabschnitt
        quelle = self.orig / "2024/760-Chick/bewegt.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x448866:s=160x120:r=25:d=8,noise=alls=90:allf=t",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(quelle)], check=True)
        self.assertEqual(aktionsabschnitt(quelle, 30)[0], 0.0)

    def test_standbild_hat_keinen_abschnitt_dann_die_mitte(self):
        import subprocess
        from renderer.videoabschnitt import aktionsabschnitt
        quelle = self.orig / "2024/760-Chick/still.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x448866:s=160x120:r=25:d=8",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(quelle)], check=True)
        self.assertIsNone(aktionsabschnitt(quelle, 30))

    def test_ohne_eigenes_video_kommt_der_naehmaschinenton_dazu(self):
        import subprocess
        aufnahme = self.tmp / "naehmaschine.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=320x240:rate=25:duration=4",
                        "-f", "lavfi", "-i", "sine=frequency=300:duration=4", "-shortest",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(aufnahme)], check=True)
        r = medien.vorbereiten("chick", self.liste, self.orig, self.ziel, self.mw, self.zb, ton=aufnahme)
        self.assertEqual((r["video"], r["ton"]), (None, "naehmaschine.mp4"))
        m = render.medien_lesen(self.ziel / "chick")
        self.assertIsNone(m["video"])
        from renderer.prototyp import video_info
        self.assertTrue(video_info(m["ton"])[1])
        # mit eigenem Video bleibt dessen Ton, keine ton.m4a
        quelle = self.orig / "2024/760-Chick" / "eigen.mp4"
        shutil.copy(aufnahme, quelle)
        liste = dict(self.liste, artikel={"chick": {"videos": ["2024/760-Chick/eigen.mp4"]}})
        r = medien.vorbereiten("chick", liste, self.orig, self.ziel, self.mw, self.zb, ton=aufnahme)
        self.assertEqual((r["ton"], render.medien_lesen(self.ziel / "chick")["ton"]), (None, None))
        # Aufnahme ohne Tonspur ist ein Fehler, kein stilles Video
        stumm = self.tmp / "stumm.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=320x240:rate=25:duration=2",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(stumm)], check=True)
        with self.assertRaises(ValueError):
            medien.vorbereiten("chick", self.liste, self.orig, self.ziel, self.mw, self.zb, ton=stumm)
        self.assertFalse((self.ziel / "chick").exists())

    def _video(self, name, ton=True, sek=3):
        import subprocess
        pfad = self.orig / "2024/760-Chick" / name
        ein = ["-f", "lavfi", "-i", f"testsrc=size=320x240:rate=25:duration={sek}"]
        if ton:
            ein += ["-f", "lavfi", "-i", f"sine=frequency=300:duration={sek}", "-shortest", "-c:a", "aac"]
        subprocess.run(["ffmpeg", "-v", "error", "-y", *ein, "-c:v", "libx264", "-pix_fmt", "yuv420p", str(pfad)], check=True)
        return pfad

    def test_videowahl_ohne_musik_mit_ton_vor_stumm(self):
        stumm_gross = self._video("WoMo-tonlos.MOV", ton=False, sek=6)
        musik = self._video("WoMo-Reggae-NEU-Werbung.MOV", sek=6)
        self._video("Teaser-GifLilly-mWZ.MOV", sek=6)
        mit_ton = self._video("IMG_3773.MOV", sek=2)
        alle = sorted((self.orig / "2024/760-Chick").glob("*.MOV"))
        self.assertEqual(medien.video_waehlen(alle), mit_ton)
        self.assertEqual(medien.video_waehlen([stumm_gross, musik]), stumm_gross)
        self.assertIsNone(medien.video_waehlen([musik]))
        self.assertEqual(medien.video_waehlen(alle, "WoMo-tonlos.MOV"), stumm_gross)
        with self.assertRaises(ValueError):
            medien.video_waehlen(alle, "gibt-es-nicht.MOV")

    def test_stummes_video_bekommt_den_naehmaschinenton(self):
        self._video("tonlos.MOV", ton=False)
        aufnahme = self._video("aufnahme.MOV", sek=4)
        liste = dict(self.liste, artikel={"chick": {"videos": ["2024/760-Chick/tonlos.MOV"]}})
        r = medien.vorbereiten("chick", liste, self.orig, self.ziel, self.mw, self.zb, ton=aufnahme)
        self.assertEqual((r["video"], r["ton"]), ("2024/760-Chick/tonlos.MOV", "aufnahme.MOV"))
        m = render.medien_lesen(self.ziel / "chick")
        self.assertIsNotNone(m["video"])
        self.assertIsNotNone(m["ton"])
        # auftraege: video_ausschnitt: false → Kamerafahrt mit Ton
        r = medien.vorbereiten("chick", liste, self.orig, self.ziel, self.mw, self.zb, ton=aufnahme,
                               auftrag={"video_ausschnitt": False})
        self.assertEqual((r["video"], r["ton"]), (None, "aufnahme.MOV"))

    def test_kamerafahrt_bekommt_den_ton_aus_dem_medienordner(self):
        captured = {}
        class Attrappe:
            def __init__(self, *a, **k):
                self.tonquelle = None
            def rendern(self, *a, **k):
                captured["ton"] = self.tonquelle
        medien.vorbereiten("chick", self.liste, self.orig, self.ziel, self.mw, self.zb)
        (self.ziel / "chick" / "ton.m4a").write_bytes(b"x")
        m = render.medien_lesen(self.ziel / "chick")
        with mock.patch("renderer.prototyp.Prototyp", Attrappe):
            meldung = render.prototyp_galerie([], {}, produkt_attrappe(), {}, WURZEL / "stil" / "elvesideas", m,
                                              self.tmp / "a.mp4", self.tmp / "a.jpg", {})
        self.assertEqual(captured["ton"], self.ziel / "chick" / "ton.m4a")
        self.assertIn("Kamerafahrt mit Nähmaschinenton", meldung)

    def test_fehler_hinterlaesst_keinen_halben_ordner(self):
        with self.assertRaises(ValueError):
            medien.vorbereiten("chick", self.liste, self.orig, self.ziel, {"chick": {"motiv": "gibt-es-nicht"}})
        self.assertFalse((self.ziel / "chick").exists())
        with self.assertRaises(ValueError):
            medien.vorbereiten("anderer", self.liste, self.orig, self.ziel)

    def test_aufruf_meldet_fehler_je_artikel(self):
        (self.tmp / "liste.json").write_text(json.dumps(self.liste))
        self.assertEqual(medien.main([str(self.tmp / "liste.json"), str(self.orig), "--ziel", str(self.ziel),
                                      "--nur", "chick,fehlt"]), 1)
        self.assertTrue((self.ziel / "chick" / "stick.pes").exists())


class DienstTest(Basis):
    def katalog(self, jobs, produkte):
        dienst.schreibe_json(jobs / "katalog" / "katalog.json", produkte)
        alt = time.time() - 100
        os.utime(jobs / "katalog" / "katalog.json", (alt, alt))

    def test_fingerabdruck_nur_mit_medien_anders(self):
        p = produkt(1, "chick")
        ohne = dienst.fingerabdruck(p, "elvesideas")
        self.assertEqual(ohne, dienst.fingerabdruck(p, "elvesideas", None, None))       # alle anderen Artikel unverändert
        self.assertNotEqual(ohne, dienst.fingerabdruck(p, "elvesideas", None, "abc"))
        self.assertNotEqual(dienst.fingerabdruck(p, "elvesideas", None, "abc"), dienst.fingerabdruck(p, "elvesideas", None, "abd"))

    def test_medien_hash_folgt_dem_inhalt(self):
        self.assertIsNone(dienst.medien_hash(self.ziel, "chick"))
        self.assertIsNone(dienst.medien_hash(None, "chick"))
        medien.vorbereiten("chick", self.liste, self.orig, self.ziel, self.mw, self.zb)
        h = dienst.medien_hash(self.ziel, "chick")
        self.assertEqual(h, dienst.medien_hash(self.ziel, "chick"))
        medien.vorbereiten("chick", self.liste, self.orig, self.ziel, {"chick": {"motiv": "5432-Test/Nest", "drehen": 180}}, self.zb)
        self.assertNotEqual(h, dienst.medien_hash(self.ziel, "chick"))

    def test_nur_medien_beauftragt_nur_artikel_mit_medienordner(self):
        jobs = self.tmp / "jobs"
        self.katalog(jobs, [produkt(1, "chick"), produkt(2, "anderer")])
        medien.vorbereiten("chick", self.liste, self.orig, self.ziel, self.mw, self.zb)
        a = dienst.abgleich(jobs, "elvesideas", 30, self.ziel, True)
        self.assertEqual([x["slug"] for x in a["auftraege"]], ["chick"])
        self.assertEqual([x["slug"] for x in a["uebersprungen"]], ["anderer"])
        # ohne die Sperre kommen beide dran, ohne Medienordner wie bisher
        (jobs / "auftraege.json").unlink()
        shutil.rmtree(jobs / "eingang")
        b = dienst.abgleich(jobs, "elvesideas", 30, self.ziel, False)
        self.assertEqual(sorted(x["slug"] for x in b["auftraege"]), ["anderer", "chick"])

    def test_bereits_gerenderter_stand_mit_gleichen_medien_wird_nicht_wiederholt(self):
        jobs = self.tmp / "jobs"
        p = produkt(1, "chick")
        self.katalog(jobs, [p])
        medien.vorbereiten("chick", self.liste, self.orig, self.ziel, self.mw, self.zb)
        fp = dienst.fingerabdruck(p, "elvesideas", None, dienst.medien_hash(self.ziel, "chick"))
        dienst.schreibe_json(jobs / "stand.json", {"1": {"fingerabdruck": fp}})
        self.assertEqual(dienst.abgleich(jobs, "elvesideas", 30, self.ziel, True)["auftraege"], [])


class VerarbeitenTest(Basis):
    def setUp(self):
        super().setUp()
        self.art = self.tmp / "art"
        shutil.copytree(BEISPIEL, self.art)

    def lauf(self, medien_ordner):
        ausgabe = self.tmp / "aus"
        def schreibe(name):                       # wie die echten Funktionen: die MP4-Datei entsteht
            def f(*args, **kw):
                (ausgabe / "freshly-hatched-chick").mkdir(parents=True, exist_ok=True)
                (ausgabe / "freshly-hatched-chick" / "freshly-hatched-chick-machine-embroidery-design.mp4").write_bytes(b"x")
                return [name]
            return f
        with mock.patch.object(render, "prototyp_galerie", side_effect=schreibe("neu")) as neu, \
                mock.patch.object(render.clip, "rendern", side_effect=schreibe("alt")) as alt:
            render.verarbeiten(self.art, "elvesideas", dt.date(2026, 12, 12), ausgabe, ("galerie",), medien_ordner)
        return neu, alt

    def test_mit_stickdatei_grundform_e_sonst_bisheriger_schnitt(self):
        """stil.yml galerie_grundform: kamerafahrt (15.12.2026): mit Stickdatei immer Grundform E (clip mit Sticksimulation),
        ohne Medienordner der bisherige Clip ohne Simulation; galerie_ton: false → kein Ton."""
        medien.vorbereiten("chick", self.liste, self.orig, self.ziel, self.mw, self.zb)
        (self.ziel / "chick" / "ton.m4a").write_bytes(b"x")
        neu, alt = self.lauf(self.ziel / "chick")
        self.assertEqual((neu.call_count, alt.call_count), (0, 1))
        kw = alt.call_args.kwargs
        self.assertEqual((kw["stickdatei"].name, kw["drehen"]), ("stick.pes", 90))
        self.assertIsNone(kw["tonquelle"])
        self.assertIsNone(kw["naehvideo"])
        neu, alt = self.lauf(None)
        self.assertEqual((neu.call_count, alt.call_count), (0, 1))
        self.assertNotIn("stickdatei", alt.call_args.kwargs)
        neu, alt = self.lauf(self.tmp / "gibt-es-nicht")
        self.assertEqual((neu.call_count, alt.call_count), (0, 1))

    def test_grundform_e_mit_naehvideo(self):
        medien.vorbereiten("chick", self.liste, self.orig, self.ziel, self.mw, self.zb)
        (self.ziel / "chick" / "video.mp4").write_bytes(b"x")
        neu, alt = self.lauf(self.ziel / "chick")
        self.assertEqual(alt.call_args.kwargs["naehvideo"], self.ziel / "chick" / "video.mp4")

    def test_medienordner_ohne_stickdatei_zaehlt_nicht(self):
        (self.ziel / "chick" / "zusatz").mkdir(parents=True)
        Image.new("RGB", (800, 800)).save(self.ziel / "chick" / "zusatz" / "01.jpg")
        neu, alt = self.lauf(self.ziel / "chick")
        self.assertEqual((neu.call_count, alt.call_count), (0, 1))


if __name__ == "__main__":
    unittest.main()
