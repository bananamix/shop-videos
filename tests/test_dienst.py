"""Tests für den Renderer-Dienst (jobs/-Protokoll). Aufruf: python -m unittest discover -s tests"""
import json
import os
import shutil
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from renderer import dienst

WURZEL = Path(__file__).resolve().parent.parent
BEISPIEL = WURZEL / "beispiele" / "freshly-hatched-chick"


def produkt(pid, slug, bilder=(1, 2), name="Spring gnome"):
    return {"id": pid, "slug": slug, "name": name, "permalink": f"https://elvesideas.com/product/{slug}/",
            "description": "", "short_description": "", "tags": [], "categories": [], "attributes": [],
            "images": [{"id": b, "src": f"https://elvesideas.com/wp-content/uploads/{b}.jpg"} for b in bilder],
            "prices": {"price": "300"}}


class Basis(unittest.TestCase):
    def setUp(self):
        self.jobs = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.jobs, ignore_errors=True)
        ohne_fb = mock.patch.object(dienst, "facebook_einstellung", return_value={})   # Tests je nach Bedarf selbst an
        ohne_fb.start()
        self.addCleanup(ohne_fb.stop)

    def katalog(self, produkte):
        dienst.schreibe_json(self.jobs / "katalog" / "katalog.json", produkte)
        alt = time.time() - 100  # auftraege.json soll danach jünger sein
        os.utime(self.jobs / "katalog" / "katalog.json", (alt, alt))


class TestFingerabdruck(Basis):
    def test_preis_aendert_nichts(self):
        a, b = produkt(1, "a"), produkt(1, "a")
        b["prices"] = {"price": "150"}
        self.assertEqual(dienst.fingerabdruck(a, "elvesideas"), dienst.fingerabdruck(b, "elvesideas"))

    def test_zufalls_ids_im_editor_html_aendern_nichts(self):
        a, b = produkt(1, "a"), produkt(1, "a")
        a["description"] = '<div id="banner-725760437"></div><style>#banner-725760437 {padding:0}</style>'
        b["description"] = '<div id="banner-1164013635"></div><style>#banner-1164013635 {padding:0}</style>'
        self.assertEqual(dienst.fingerabdruck(a, "elvesideas"), dienst.fingerabdruck(b, "elvesideas"))
        b["description"] += "<p>neuer Text</p>"
        self.assertNotEqual(dienst.fingerabdruck(a, "elvesideas"), dienst.fingerabdruck(b, "elvesideas"))

    def test_name_und_bilder_aendern(self):
        a = dienst.fingerabdruck(produkt(1, "a"), "elvesideas")
        self.assertNotEqual(a, dienst.fingerabdruck(produkt(1, "a", name="Other"), "elvesideas"))
        self.assertNotEqual(a, dienst.fingerabdruck(produkt(1, "a", bilder=(2, 1)), "elvesideas"))

    def test_vorlagen_aendern(self):
        d = produkt(1, "a")
        self.assertNotEqual(dienst.fingerabdruck(d, "elvesideas", "x"), dienst.fingerabdruck(d, "elvesideas", "y"))


class TestAbgleich(Basis):
    def test_neue_produkte_werden_beauftragt(self):
        self.katalog([produkt(2, "b", bilder=(5, 5, 6)), produkt(1, "a"), produkt(3, "c", bilder=())])
        a = dienst.abgleich(self.jobs, "elvesideas", 30)
        self.assertEqual([x["slug"] for x in a["auftraege"]], ["a", "b"])
        self.assertEqual(a["auftraege"][1]["bilder"],  # doppelte Bild-IDs nur einmal
                         [{"id": 5, "url": "https://elvesideas.com/wp-content/uploads/5.jpg", "datei": "01-5"},
                          {"id": 6, "url": "https://elvesideas.com/wp-content/uploads/6.jpg", "datei": "02-6"}])
        self.assertEqual(a["uebersprungen"], [{"id": 3, "slug": "c", "grund": "keine Bilder"}])
        self.assertTrue((self.jobs / "auftraege.json").exists())
        self.assertTrue((self.jobs / "eingang" / "a" / "bilder").is_dir(), "n8n kann keine Ordner anlegen")
        self.assertFalse((self.jobs / "eingang" / "c").exists())
        self.assertIsNone(dienst.abgleich(self.jobs, "elvesideas", 30), "derselbe Katalog nur einmal")

    def test_stapel_begrenzt(self):
        self.katalog([produkt(i, f"p{i}") for i in range(1, 11)])
        a = dienst.abgleich(self.jobs, "elvesideas", 3)
        self.assertEqual(len(a["auftraege"]), 3)
        self.assertEqual(a["offen_gesamt"], 10)

    def test_aktuelle_und_laufende_auslassen(self):
        a, b, c = produkt(1, "a"), produkt(2, "b"), produkt(3, "c")
        dienst.schreibe_json(self.jobs / "stand.json", {"1": {"fingerabdruck": dienst.fingerabdruck(a, "elvesideas")}})
        (self.jobs / "eingang" / "b").mkdir(parents=True)
        (self.jobs / "eingang" / "b" / "bereit").touch()
        dienst.schreibe_json(self.jobs / "fehler" / "c" / "ergebnis.json",
                             {"fingerabdruck": dienst.fingerabdruck(c, "elvesideas")})
        self.katalog([a, b, c])
        erg = dienst.abgleich(self.jobs, "elvesideas", 30)
        self.assertEqual(erg["auftraege"], [])
        self.assertEqual(erg["uebersprungen"][0]["grund"], "Fehler beim letzten Rendern")

    def test_geaendertes_produkt_wieder_beauftragt(self):
        a = produkt(1, "a")
        dienst.schreibe_json(self.jobs / "stand.json", {"1": {"fingerabdruck": "alt"}})
        self.katalog([a])
        self.assertEqual(len(dienst.abgleich(self.jobs, "elvesideas", 30)["auftraege"]), 1)

    def test_video_false_aus_repo(self):
        self.katalog([produkt(1, "a")])
        with mock.patch.object(dienst, "auftrag_im_repo", return_value={"video": False}):
            erg = dienst.abgleich(self.jobs, "elvesideas", 30)
        self.assertEqual(erg["auftraege"], [])
        self.assertEqual(erg["uebersprungen"][0]["grund"], "video: false")


class TestRendern(Basis):
    def eingang(self, slug="freshly-hatched-chick", bereit=True):
        ziel = self.jobs / "eingang" / slug
        shutil.copytree(BEISPIEL, ziel)
        if bereit:
            (ziel / "bereit").touch()
        return ziel

    def test_ohne_bereit_wird_gewartet(self):
        ordner = self.eingang(bereit=False)
        self.assertEqual(dienst.rendern(self.jobs, "elvesideas"), [])
        self.assertTrue(ordner.exists())

    def test_falscher_ordner_landet_in_fehler(self):
        self.eingang(slug="anderer-name")
        m = dienst.rendern(self.jobs, "elvesideas")
        self.assertIn("FEHLER", m[0])
        e = json.loads((self.jobs / "fehler" / "anderer-name" / "ergebnis.json").read_text())
        self.assertEqual(e["status"], "fehler")
        self.assertIn("passt nicht", e["fehler"])
        self.assertFalse((self.jobs / "eingang" / "anderer-name").exists())

    def test_ohne_bilder_landet_in_fehler(self):
        ordner = self.eingang()
        shutil.rmtree(ordner / "bilder")
        dienst.rendern(self.jobs, "elvesideas")
        e = json.loads((self.jobs / "fehler" / "freshly-hatched-chick" / "ergebnis.json").read_text())
        self.assertIn("keine verwendbaren Bilder", e["fehler"])
        self.assertTrue(e["fingerabdruck"])

    def test_rendern_und_hochladen(self):
        """Ganzer Durchlauf mit echtem Video (dauert einige Sekunden)."""
        self.eingang()
        m = dienst.rendern(self.jobs, "elvesideas")
        self.assertTrue(m[0].startswith("OK"), m)
        fertig = self.jobs / "fertig" / "freshly-hatched-chick"
        e = json.loads((fertig / "ergebnis.json").read_text())
        self.assertEqual(e["status"], "ok")
        self.assertTrue((fertig / e["video"]).stat().st_size > 100_000)
        self.assertTrue((fertig / e["poster"]).exists())
        self.assertTrue(e["titel"] and e["beschreibung"] and e["alt_poster"])
        self.assertFalse((self.jobs / "eingang" / "freshly-hatched-chick").exists())
        self.assertFalse(list(fertig.glob("*reel*")), "Reels erst ab Phase 5")

        # n8n meldet den Upload, der Dienst merkt sich den Stand und räumt auf
        dienst.schreibe_json(fertig / "hochgeladen.json", {"video_id": 19055, "poster_id": 19056})
        dienst.aufraeumen(self.jobs)
        self.assertFalse(fertig.exists())
        stand = json.loads((self.jobs / "stand.json").read_text())
        self.assertEqual(stand[str(e["produkt_id"])]["fingerabdruck"], e["fingerabdruck"])
        self.assertEqual(stand[str(e["produkt_id"])]["video_id"], 19055)

        # Danach wird derselbe Artikel nicht noch einmal beauftragt
        self.katalog([json.loads((BEISPIEL / "produkt.json").read_text())])
        self.assertEqual(dienst.abgleich(self.jobs, "elvesideas", 30)["auftraege"], [])


    def test_nur_reel_geht_in_entwurf_nicht_in_fertig(self):
        """Galerie unverändert im Shop: nur das Reel rendern, als Pinterest-Entwurf, kein Upload (Clemens 21.12.2026)."""
        einst = {"aktiv": True, "standard_board": "Stickdateien"}
        daten = json.loads((BEISPIEL / "produkt.json").read_text())
        with mock.patch.object(dienst, "pinterest_einstellung", return_value=einst), \
                mock.patch.object(dienst, "pin_texte", return_value={}):
            fp = dienst.fingerabdruck(daten, "elvesideas")
            dienst.schreibe_json(self.jobs / "stand.json", {str(daten["id"]): {"slug": daten["slug"], "fingerabdruck": fp,
                                                                               "video_id": 5}})
            self.eingang()
            m = dienst.rendern(self.jobs, "elvesideas")
            self.assertTrue(m[0].startswith("REEL"), m)
            self.assertFalse((self.jobs / "fertig" / daten["slug"]).exists(), "kein Upload in den Shop")
            entwurf = self.jobs / "pinterest" / "entwurf" / daten["slug"]
            pin = json.loads((entwurf / "pin.json").read_text())
            self.assertTrue((entwurf / pin["video"]).stat().st_size > 100_000)
            self.assertIn("-reel", pin["video"])
            stand = json.loads((self.jobs / "stand.json").read_text())[str(daten["id"])]
            self.assertEqual((stand["fingerabdruck"], stand["video_id"]), (fp, 5))   # Galerie-Stand unverändert
            self.assertEqual(stand["pin_fingerabdruck"], dienst.pin_fingerabdruck(daten, "elvesideas", fp))
            # danach nichts mehr offen
            self.katalog([daten])
            self.assertEqual(dienst.abgleich(self.jobs, "elvesideas", 30)["auftraege"], [])


class TestFacebookEinstellung(unittest.TestCase):
    def test_nur_elvesideas_ist_an(self):
        self.assertTrue(dienst.facebook_aktiv("elvesideas"), "eingeschaltet 26.12.2026")
        self.assertFalse(dienst.facebook_aktiv("elfenidee"))


class TestFacebook(Basis):
    def test_fingerabdruck_nur_wenn_aktiv(self):
        d = produkt(7, "hase")
        with mock.patch.object(dienst, "pinterest_einstellung", return_value={}):
            self.assertIsNone(dienst.pin_fingerabdruck(d, "elvesideas", "fp"))
            with mock.patch.object(dienst, "facebook_einstellung", return_value={"aktiv": True}):
                self.assertTrue(dienst.pin_fingerabdruck(d, "elvesideas", "fp"))
            with mock.patch.object(dienst, "facebook_einstellung", return_value={"aktiv": True, "ohne": ["hase"]}):
                self.assertIsNone(dienst.pin_fingerabdruck(d, "elvesideas", "fp"))

    def test_entwurf_und_aufraeumen(self):
        ordner = self.jobs / "fertig" / "hase"
        dienst.schreibe_json(ordner / "post.json", {"slug": "hase", "video": "h.mp4", "poster": "h.jpg"})
        dienst.schreibe_json(ordner / "hochgeladen.json", {})
        for name in ("h.mp4", "h.jpg"):
            (ordner / name).write_bytes(b"x")
        self.assertIn("ENTWURF hase (Facebook)", dienst.aufraeumen(self.jobs))
        entwurf = self.jobs / "facebook" / "entwurf" / "hase"
        self.assertTrue((entwurf / "h.mp4").exists() and (entwurf / "post.json").exists())
        self.assertFalse((self.jobs / "pinterest").exists())
        dienst.schreibe_json(self.jobs / "facebook" / "gepostet" / "hase.json", {"slug": "hase"})
        dienst.aufraeumen(self.jobs)
        self.assertFalse(entwurf.exists())

    def test_nur_reel_schreibt_facebook_entwurf(self):
        ziel = self.jobs / "eingang" / "freshly-hatched-chick"
        shutil.copytree(BEISPIEL, ziel)
        (ziel / "bereit").touch()
        daten = json.loads((ziel / "produkt.json").read_text())
        fp = dienst.fingerabdruck(daten, "elvesideas")
        dienst.schreibe_json(self.jobs / "stand.json", {str(daten["id"]): {"fingerabdruck": fp}})
        with mock.patch.object(dienst, "facebook_einstellung", return_value={"aktiv": True}):
            m = dienst.rendern(self.jobs, "elvesideas")
        self.assertIn("nur Facebook-Entwurf", m[0])
        entwurf = self.jobs / "facebook" / "entwurf" / "freshly-hatched-chick"
        post = json.loads((entwurf / "post.json").read_text())
        self.assertIn(post["link"], post["text"])
        self.assertTrue((entwurf / post["video"]).stat().st_size > 100_000)


class TestAufraeumen(Basis):
    def test_alte_fehler_weg(self):
        alt = self.jobs / "fehler" / "alt"
        neu = self.jobs / "fehler" / "neu"
        for o in (alt, neu):
            o.mkdir(parents=True)
        t = time.time() - 15 * 86400
        os.utime(alt, (t, t))
        dienst.aufraeumen(self.jobs)
        self.assertFalse(alt.exists())
        self.assertTrue(neu.exists())

    def test_eingang_ohne_bereit_nach_12_stunden_weg(self):
        alt, neu, fertig = (self.jobs / "eingang" / n for n in ("alt", "neu", "fertig"))
        for o in (alt, neu, fertig):
            (o / "bilder").mkdir(parents=True)
        (fertig / "bereit").touch()
        t = time.time() - 13 * 3600
        for o in (alt, fertig):
            os.utime(o, (t, t))
        m = dienst.aufraeumen(self.jobs)
        self.assertEqual(m, ["VERWORFEN alt (nie bereit)"])
        self.assertTrue(neu.exists() and fertig.exists())

    def test_fertig_ohne_hochgeladen_bleibt(self):
        (self.jobs / "fertig" / "a").mkdir(parents=True)
        dienst.aufraeumen(self.jobs)
        self.assertTrue((self.jobs / "fertig" / "a").exists())


class TestPinterest(Basis):
    EINST = {"aktiv": True, "standard_board": "Stickdateien", "boards": {"Free Embroidery": "Gratis"}}

    def test_board_nach_kategorie(self):
        self.assertEqual(dienst.board_waehlen(["Tiere", "free embroidery"], self.EINST), "Gratis")
        self.assertEqual(dienst.board_waehlen(["Tiere"], self.EINST), "Stickdateien")
        self.assertEqual(dienst.board_waehlen([], {}), "")

    def test_board_vorrang_nach_einstellung(self):
        einst = {"standard_board": "Stickdateien", "boards": {"Weihnachten": "Weihnachten", "Tiere": "Tiere"}}
        self.assertEqual(dienst.board_waehlen(["Tiere", "Weihnachten"], einst), "Weihnachten")
        self.assertEqual(dienst.board_waehlen(["Vögel", "Tiere"], einst), "Tiere")

    def test_board_aus_tags_nur_auf_wunsch(self):
        """elvesideas: Themen stehen in den Tags. Ohne `boards_aus_tags` bleibt es bei Kategorien (elfenidee unverändert)."""
        einst = {"standard_board": "Sammel", "boards": {"Xmas": "Christmas", "birds": "Birds"}}
        self.assertEqual(dienst.board_waehlen(["our embroidery designs"], einst, "a", ["birds", "Xmas"]), "Sammel")
        mit = dict(einst, boards_aus_tags=True)
        self.assertEqual(dienst.board_waehlen(["our embroidery designs"], mit, "a", ["birds", "Xmas"]), "Christmas")
        self.assertEqual(dienst.board_waehlen([], mit, "a", ["Birds"]), "Birds")
        self.assertEqual(dienst.board_waehlen([], mit, "a", ["cartoons"]), "Sammel")

    def test_elvesideas_einstellung_ist_aus_und_stimmig(self):
        einst = dienst.pinterest_einstellung("elvesideas")
        self.assertIs(einst.get("aktiv"), False, "vorbereitet, nicht eingeschaltet")
        self.assertFalse(dienst.pinterest_aktiv("elvesideas"))
        boards = set(einst["boards"].values()) | {einst["standard_board"]}
        for name in einst["saisons"]:
            self.assertIn(name, boards, f"saisons: {name} ist kein Board")
        for slug, name in einst["artikel"].items():
            self.assertIn(name, boards, f"artikel: {slug} -> {name} ist kein Board")
        self.assertNotIn("boards_aus_tags", dienst.pinterest_einstellung("elfenidee"))

    def test_board_einzeln_nach_slug(self):
        einst = {"standard_board": "Stickdateien", "boards": {"Tiere": "Tiere"}, "artikel": {"fuchs": "Herbst"}}
        self.assertEqual(dienst.board_waehlen(["Tiere"], einst, "fuchs"), "Herbst")
        self.assertEqual(dienst.board_waehlen(["Tiere"], einst, "hase"), "Tiere")
        self.assertEqual(dienst.board_waehlen(["Tiere"], einst), "Tiere")

    def test_ohne_pin(self):
        from renderer.daten import Produkt
        einst = dict(self.EINST, ohne=["hase"])
        p = Produkt.aus_store_api(dict(produkt(7, "hase"), categories=[{"name": "Tiere"}]))
        seo = {"dateien": {"reel": {"video": "v.mp4", "poster": "p.jpg"}},
               "pinterest": {"titel": "T", "beschreibung": "B", "link": "https://x/hase/"}}
        self.assertIsNone(dienst.pin_bauen(seo, p, einst))
        self.assertEqual(dienst.pinterest_fuer_artikel(produkt(7, "hase"), einst), {"reel": False})
        self.assertIsNone(dienst.pinterest_fuer_artikel(produkt(7, "hase"), {"aktiv": False}))

    def test_pin_fingerabdruck_nur_eigener_pinterest_teil(self):
        a = produkt(1, "a")
        fp = dienst.fingerabdruck(a, "elfenidee", "v")
        with mock.patch.object(dienst, "pinterest_einstellung", return_value=self.EINST):
            vorher = dienst.pin_fingerabdruck(a, "elfenidee", fp)
        self.assertTrue(vorher)
        with mock.patch.object(dienst, "pinterest_einstellung", return_value=dict(self.EINST, ohne=["b"], artikel={"c": "X"})):
            self.assertEqual(dienst.pin_fingerabdruck(a, "elfenidee", fp), vorher)
        with mock.patch.object(dienst, "pinterest_einstellung", return_value=dict(self.EINST, artikel={"a": "X"})):
            self.assertNotEqual(dienst.pin_fingerabdruck(a, "elfenidee", fp), vorher)     # anderes Board
        with mock.patch.object(dienst, "pinterest_einstellung", return_value=dict(self.EINST, ohne=["a"])):
            self.assertIsNone(dienst.pin_fingerabdruck(a, "elfenidee", fp))                # kein Reel
        with mock.patch.object(dienst, "pinterest_einstellung", return_value=self.EINST):
            self.assertNotEqual(dienst.pin_fingerabdruck(a, "elfenidee", "anders"), vorher)  # Galerie geändert

    def test_board_gedankenstrich(self):
        einst = {"boards": {"Kostenlose Stickdateien \u2013 Kostproben": "Gratis"}}
        self.assertEqual(dienst.board_waehlen(["Kostenlose Stickdateien - Kostproben"], einst), "Gratis")

    def test_pin_bauen(self):
        from renderer.daten import Produkt
        p = Produkt.aus_store_api(dict(produkt(7, "hase"), categories=[{"name": "Free embroidery"}]))
        seo = {"dateien": {"reel": {"video": "h-reel.mp4", "poster": "h-reel-poster.jpg"}},
               "pinterest": {"titel": "T", "beschreibung": "B", "alt_text": "A", "link": "https://x/hase/"}}
        pin = dienst.pin_bauen(seo, p, self.EINST)
        self.assertEqual((pin["slug"], pin["produkt_id"], pin["board"], pin["video"]), ("hase", 7, "Gratis", "h-reel.mp4"))
        self.assertIsNone(pin["saison"])
        self.assertIsNone(dienst.pin_bauen({"dateien": {}, "pinterest": seo["pinterest"]}, p, self.EINST))

    def test_pin_bauen_eigene_texte(self):
        from renderer.daten import Produkt
        p = Produkt.aus_store_api(produkt(7, "hase"))
        seo = {"dateien": {"reel": {"video": "h-reel.mp4", "poster": "h-reel-poster.jpg"}},
               "pinterest": {"titel": "T", "beschreibung": "B", "alt_text": "A", "link": "https://x/hase/"}}
        pin = dienst.pin_bauen(seo, p, self.EINST, {"hase": {"titel": "Hasen Stickdatei"}, "igel": {"titel": "X"}})
        self.assertEqual((pin["titel"], pin["beschreibung"], pin["link"]), ("Hasen Stickdatei", "B", "https://x/hase/"))

    def test_pin_texte_datei(self):
        texte = dienst.pin_texte("elfenidee")
        self.assertTrue(texte)
        from renderer import seo
        for slug, t in texte.items():
            self.assertLessEqual(len(t.get("titel", "")), seo.PIN_TITEL_MAX, slug)
            self.assertLessEqual(len(t.get("beschreibung", "")), seo.PIN_BESCHREIBUNG_MAX, slug)
            self.assertLessEqual(t.get("beschreibung", "").count("#"), seo.PIN_HASHTAGS_MAX, slug)
            self.assertNotIn("€", t.get("beschreibung", ""), slug)
            self.assertNotIn(slug, dienst.pinterest_einstellung("elfenidee").get("ohne") or [], "Text für ausgeschlossenen Artikel")
        self.assertEqual(dienst.pin_texte("gibtsnicht"), {})

    def test_entwuerfe_auffrischen(self):
        import tempfile
        einst = {"saisons": {"Weihnachten": {"von": "10-01", "bis": "12-20"}}}
        with tempfile.TemporaryDirectory() as d:
            jobs = Path(d)
            ordner = jobs / "pinterest" / "entwurf" / "hase"
            ordner.mkdir(parents=True)
            dienst.schreibe_json(ordner / "pin.json", {"slug": "hase", "titel": "alt", "beschreibung": "B", "board": "weihnachten"})
            m = dienst.entwuerfe_auffrischen(jobs, {"hase": {"titel": "neu"}}, einst)
            self.assertEqual(len(m), 1)
            pin = dienst.lies_json(ordner / "pin.json", {})
            self.assertEqual((pin["titel"], pin["beschreibung"], pin["board"]), ("neu", "B", "weihnachten"))
            self.assertEqual(pin["saison"], {"name": "weihnachten", "von": "10-01", "bis": "12-20"})
            self.assertEqual(dienst.entwuerfe_auffrischen(jobs, {"hase": {"titel": "neu"}}, einst), [])   # nichts geändert
            dienst.entwuerfe_auffrischen(jobs, {}, {})                       # Kalender entfernt: ganzjährig
            self.assertIsNone(dienst.lies_json(ordner / "pin.json", {})["saison"])
            self.assertEqual(dienst.entwuerfe_auffrischen(jobs / "leer", {"hase": {"titel": "x"}}, einst), [])

    def test_saison_fuer_board(self):
        einst = {"saisons": {"Ostern": {"von": "ostern-56", "bis": "ostern-3"}, "Kaputt": {"von": "1.10.", "bis": "12-20"}}}
        self.assertEqual(dienst.saison_fuer_board("Ostern", einst)["von"], "ostern-56")
        self.assertIsNone(dienst.saison_fuer_board("Tiere", einst))
        self.assertIsNone(dienst.saison_fuer_board("", einst))
        with self.assertRaises(ValueError):
            dienst.saison_fuer_board("Kaputt", einst)

    def test_saison_je_artikel(self):
        einst = {"saisons": {"Tiere": {"von": "03-01", "bis": "05-01"}},
                 "saison_artikel": {"schwein": {"name": "Silvester", "von": "11-25", "bis": "12-31"}}}
        self.assertEqual(dienst.saison_fuer("schwein", "Tiere", einst), {"name": "Silvester", "von": "11-25", "bis": "12-31"})
        self.assertEqual(dienst.saison_fuer("hase", "Tiere", einst)["name"], "Tiere")
        self.assertIsNone(dienst.saison_fuer("hase", "Kinder", einst))

    def test_saisons_in_der_einstellung(self):
        einst = dienst.pinterest_einstellung("elfenidee")
        boards = set(einst["boards"].values()) | {einst.get("standard_board")}
        for name in einst.get("saisons") or {}:
            self.assertIn(name, boards, f"saisons: Board {name} gibt es in boards nicht")
            self.assertIsNotNone(dienst.saison_fuer_board(name, einst))
        for slug in einst.get("saison_artikel") or {}:
            self.assertNotIn(slug, einst.get("ohne") or [], f"saison_artikel: {slug} hat keinen Pin")
            self.assertIsNotNone(dienst.saison_fuer(slug, "", einst))

    def test_galerie_fingerabdruck_unabhaengig_von_pinterest(self):
        """Clemens 21.12.2026: Pinterest einschalten rendert die Galerie-Videos im Shop nicht neu."""
        a = produkt(1, "a")
        aus = dienst.fingerabdruck(a, "elfenidee", "v")
        for einst in ({"aktiv": False}, self.EINST, dict(self.EINST, ohne=["a"])):
            with mock.patch.object(dienst, "pinterest_einstellung", return_value=einst):
                self.assertEqual(dienst.fingerabdruck(a, "elfenidee", "v"), aus)
        with mock.patch.object(dienst, "pinterest_einstellung", return_value={"aktiv": False}):
            self.assertIsNone(dienst.pin_fingerabdruck(a, "elfenidee", aus))

    def test_abgleich_beauftragt_nur_reel_wenn_galerie_im_shop(self):
        a, b, c = produkt(1, "a"), produkt(2, "b"), produkt(3, "c")
        self.katalog([a, b, c])
        with mock.patch.object(dienst, "pinterest_einstellung", return_value=dict(self.EINST, ohne=["c"])):
            fp = {d["id"]: dienst.fingerabdruck(d, "elvesideas") for d in (a, b, c)}
            dienst.schreibe_json(self.jobs / "stand.json", {
                "1": {"slug": "a", "fingerabdruck": fp[1]},                       # Galerie im Shop, Reel fehlt
                "2": {"slug": "b", "fingerabdruck": fp[2],
                      "pin_fingerabdruck": dienst.pin_fingerabdruck(b, "elvesideas", fp[2])},   # beides aktuell
                "3": {"slug": "c", "fingerabdruck": fp[3]}})                      # ohne Pin: nichts zu tun
            erg = dienst.abgleich(self.jobs, "elvesideas", 30)
        self.assertEqual([(x["slug"], x.get("nur_reel")) for x in erg["auftraege"]], [("a", True)])

    def test_repo_einstellung(self):
        self.assertTrue(dienst.pinterest_aktiv("elfenidee"), "eingeschaltet 21.12.2026 (Clemens)")
        self.assertFalse(dienst.pinterest_aktiv("elvesideas"), "elvesideas erst später (zweites Konto)")

    def test_entwurf_bleibt_bis_gepostet(self):
        fertig = self.jobs / "fertig" / "a"
        fertig.mkdir(parents=True)
        for n in ("a-reel.mp4", "a-reel-poster.jpg"):
            (fertig / n).write_text("x")
        dienst.schreibe_json(fertig / "ergebnis.json", {"produkt_id": 1, "fingerabdruck": "f"})
        dienst.schreibe_json(fertig / "pin.json", {"video": "a-reel.mp4", "poster": "a-reel-poster.jpg"})
        dienst.schreibe_json(fertig / "hochgeladen.json", {})
        m = dienst.aufraeumen(self.jobs)
        self.assertIn("ENTWURF a (Pinterest)", m)
        entwurf = self.jobs / "pinterest" / "entwurf" / "a"
        self.assertEqual(sorted(p.name for p in entwurf.iterdir()), ["a-reel-poster.jpg", "a-reel.mp4", "pin.json"])
        self.assertFalse(fertig.exists())
        dienst.aufraeumen(self.jobs)
        self.assertTrue(entwurf.exists(), "ohne gepostet-Datei bleibt der Entwurf")
        dienst.schreibe_json(self.jobs / "pinterest" / "gepostet" / "a.json", {"slug": "a"})
        self.assertIn("GEPOSTET a (Entwurf entfernt)", dienst.aufraeumen(self.jobs))
        self.assertFalse(entwurf.exists())


if __name__ == "__main__":
    unittest.main()
