"""Tests für die n8n-Workflows (n8n/bauen.py, n8n/src/*.js). Aufruf: python -m unittest discover -s tests"""
import base64
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL / "n8n"))
import bauen  # noqa: E402

NODE = shutil.which("node")
EIN = {"shop": "https://elvesideas.com", "jobs": "/j", "anzahl": 2, "start": "2026-12-07T02:40:00.000+00:00"}


def lauf(datei, eingang=None, knoten=None, json_=None, lauf_nr=0):
    r = subprocess.run([NODE, str(WURZEL / "tests" / "n8n_lauf.js")], capture_output=True, text=True, check=True,
                       input=json.dumps({"datei": str(WURZEL / "n8n" / "src" / datei), "eingang": eingang or [],
                                         "knoten": knoten or {}, "json": json_, "runIndex": lauf_nr}))
    return json.loads(r.stdout)


def it(**json_):
    return {"json": json_}


class TestBau(unittest.TestCase):
    def test_dateien_aktuell(self):
        for name, inhalt in bauen.bauen().items():
            datei = WURZEL / "n8n" / "workflows" / name
            self.assertEqual(datei.read_text(encoding="utf-8"), inhalt, f"{name} veraltet: python3 n8n/bauen.py")

    def test_aufbau(self):
        for name, inhalt in bauen.bauen().items():
            w = json.loads(inhalt)
            self.assertRegex(w["name"], r"^Shop (elvesideas|elfenidee) – (Video (Abgleich|Galerie)|Pinterest posten)$")
            namen = {n["name"] for n in w["nodes"]}
            self.assertEqual(len(namen), len(w["nodes"]), "Knotennamen doppelt")
            self.assertEqual(len({n["id"] for n in w["nodes"]}), len(w["nodes"]))
            for von, c in w["connections"].items():
                self.assertIn(von, namen)
                for ausgang in c["main"]:
                    for z in ausgang:
                        self.assertIn(z["node"], namen)
            # Jeder Verweis $('Name') zeigt auf einen vorhandenen Knoten
            for ref in re.findall(r"\$\('([^']+)'\)", inhalt):
                self.assertIn(ref, namen, f"{name}: $('{ref}') gibt es nicht")

    def test_je_shop_eigene_einstellungen(self):
        """elfenidee: eigener Shop, eigener jobs-Unterordner, eigener Endpunkt, eigene Zeiten; elvesideas unverändert."""
        w = {n: json.loads(i) for n, i in bauen.bauen().items()}
        self.assertEqual(set(w), {"video-abgleich.json", "video-galerie.json", "pinterest-posten-elfenidee.json",
                                  "video-abgleich-elfenidee.json", "video-galerie-elfenidee.json"})
        for datei, shop, jobs in (("video-galerie.json", "https://elvesideas.com", "/home/node/.n8n-files/shop-video"),
                                  ("video-galerie-elfenidee.json", "https://elfenidee.com",
                                   "/home/node/.n8n-files/shop-video/elfenidee")):
            knoten = {n["name"]: n for n in w[datei]["nodes"]}
            werte = {a["name"]: a["value"] for a in knoten["Einstellungen"]["parameters"]["assignments"]["assignments"]}
            self.assertEqual((werte["shop"], werte["jobs"]), (shop, jobs))
            name = shop.split("//")[1].split(".")[0]
            self.assertIn(f"/wp-json/{name}/v1/produktvideo/", knoten["Video zuordnen"]["parameters"]["url"])
            self.assertIn(f"Shop {name} – medien-bot", knoten["Video hochladen"]["notes"])
        zeiten = [n["parameters"]["rule"]["interval"][0]["expression"] for d in w.values() for n in d["nodes"]
                  if n["name"] == "Zeitplan"]
        self.assertEqual(len(set(zeiten)), 5, "jeder Workflow zu einer anderen Zeit")

    def test_keine_zugangsdaten(self):
        for name, inhalt in bauen.bauen().items():
            w = json.loads(inhalt)
            for n in w["nodes"]:
                self.assertNotIn("credentials", n, f"{name}/{n['name']}: Zugangsdaten nur in n8n wählen")
            self.assertNotRegex(inhalt.lower(), r"authorization|password|passwort\"|consumer_")
            self.assertNotRegex(inhalt.lower().replace("security-token", ""), r"token\"\s*:\s*\"[a-z0-9]{12,}")

    def test_nur_eigene_ziele(self):
        """Schreibende Anfragen nur an den Shop, mit Basic Auth (medien-bot)."""
        for name, inhalt in bauen.bauen().items():
            if name.startswith("pinterest"):
                continue
            for n in json.loads(inhalt)["nodes"]:
                p = n["parameters"]
                if n["type"].endswith("httpRequest") and p.get("method") == "POST":
                    self.assertTrue(p["url"].startswith("={{ $('Einstellungen').first().json.shop }}/wp-json/"))
                    self.assertEqual(p["genericAuthType"], "httpBasicAuth")


class TestPinterestBau(unittest.TestCase):
    def setUp(self):
        self.w = json.loads(bauen.bauen()["pinterest-posten-elfenidee.json"])
        self.k = {n["name"]: n for n in self.w["nodes"]}

    def test_nur_pinterest_und_oauth(self):
        """Schreibende Anfragen: nur api.pinterest.com (OAuth2) oder die von Pinterest genannte Upload-Adresse."""
        for n in self.w["nodes"]:
            p = n["parameters"]
            if n["type"].endswith("httpRequest") and p.get("method") == "POST":
                if n["name"] == "Video hochladen":
                    self.assertIn("upload_url", p["url"])
                else:
                    self.assertTrue(p["url"].startswith("={{ $('Einstellungen').first().json.api }}/"), n["name"])
                    self.assertEqual(p["genericAuthType"], "httpHeaderAuth")
                    self.assertIn("Pinterest elfenidee – Zugang", n["notes"])
        werte = {a["name"]: a["value"] for a in self.k["Einstellungen"]["parameters"]["assignments"]["assignments"]}
        self.assertEqual(werte["api"], "https://api-sandbox.pinterest.com/v5", "Trial: Sandbox, bis Standard-Zugang da ist")

    def test_schleife_und_zweige(self):
        c = self.w["connections"]
        self.assertEqual(c["Fertig?"]["main"][0][0]["node"], "Pin anlegen")
        self.assertEqual(c["Fertig?"]["main"][1][0]["node"], "Verarbeitung abwarten")
        self.assertEqual(c["Pin wählen"]["main"][0][0]["node"], "Boards laden")
        self.assertEqual(c["Board vorhanden?"]["main"][1][0]["node"], "Testboard anlegen")
        self.assertEqual(c["Medium anmelden"]["main"][0][0]["node"], "Upload prüfen")

    def test_pin_nur_nach_freigabe_gelesen(self):
        self.assertIn("pinterest/freigabe.txt", self.k["Freigabe-Datei"]["parameters"]["fileSelector"])


@unittest.skipUnless(NODE, "node fehlt")
class TestCode(unittest.TestCase):
    def auftraege(self, katalog_zeit="2026-12-07T02:40:30+00:00", anzahl=2):
        b = [{"id": 5, "url": "https://x/5.jpg", "datei": "01-5"}]
        return lauf("auftraege_pruefen.js",
                    [it(data={"katalog_zeit": katalog_zeit, "auftraege": [
                        {"id": 1, "slug": "a", "bilder": b}, {"id": 2, "slug": "b", "bilder": b},
                        {"id": 3, "slug": "c", "bilder": b}, {"id": 9, "slug": "weg", "bilder": b}]})],
                    {"Einstellungen": [it(**dict(EIN, anzahl=anzahl))],
                     "Katalog laden": [it(id=i, slug=s, name=s) for i, s in ((1, "a"), (2, "b"), (3, "c"))]})

    def test_auftraege_begrenzt(self):
        r = self.auftraege()["ok"]
        self.assertEqual([x["json"]["slug"] for x in r], ["a", "b"])
        self.assertEqual(r[0]["json"]["ordner"], "/j/eingang/a")
        self.assertEqual(r[0]["json"]["produkt"], {"id": 1, "slug": "a", "name": "a"})

    def test_alte_auftraege_sind_fehler(self):
        self.assertIn("läuft der Renderer", self.auftraege("2026-12-06T02:40:30+00:00")["fehler"])
        self.assertIn("ok", self.auftraege("2026-12-07T02:39:59+00:00"), "Sekunden-Toleranz")

    def test_bilder_und_dateien(self):
        auftr = self.auftraege()["ok"]
        r = lauf("bilder_auflisten.js", auftr)["ok"]
        self.assertEqual(r[0]["json"], {"slug": "a", "url": "https://x/5.jpg", "pfad": "/j/eingang/a/bilder/01-5.bild"})
        p = lauf("produkt_dateien.js", knoten={"Aufträge prüfen": auftr})["ok"]
        self.assertEqual(p[1]["json"]["pfad"], "/j/eingang/b/produkt.json")
        self.assertEqual(json.loads(base64.b64decode(p[1]["binary"]["data"]["data"]))["slug"], "b")
        f = lauf("bereit_dateien.js", knoten={"Aufträge prüfen": auftr})["ok"]
        self.assertEqual([x["json"]["pfad"] for x in f], ["/j/eingang/a/bereit", "/j/eingang/b/bereit"])

    def test_ergebnisse(self):
        ok = {"status": "ok", "slug": "a", "produkt_id": 1, "video": "v.mp4", "poster": "p.jpg", "titel": "T"}
        r = lauf("ergebnisse_pruefen.js", [it(data=ok), it(data={"status": "fehler", "slug": "b"}),
                                           it(data=dict(ok, slug="c", video=None))],
                 {"Einstellungen": [it(**EIN)]})["ok"]
        self.assertEqual([x["json"]["slug"] for x in r], ["a"])
        self.assertEqual(r[0]["json"]["ordner"], "/j/fertig/a")

    def test_hochgeladen(self):
        r = lauf("hochgeladen_datei.js", knoten={
            "Je Artikel": [it(slug="a", ordner="/j/fertig/a")],
            "Video hochladen": [it(id=11)], "Poster hochladen": [it(id=10)]})["ok"]
        self.assertEqual(r["json"]["pfad"], "/j/fertig/a/hochgeladen.json")
        d = json.loads(base64.b64decode(r["binary"]["data"]["data"]))
        self.assertEqual((d["video_id"], d["poster_id"]), (11, 10))

    def test_fehler_nur_neue(self):
        import datetime as dt
        jetzt = dt.datetime.now(dt.timezone.utc)
        r = lauf("fehler_pruefen.js", [it(data={"status": "fehler", "slug": "a", "fehler": "X", "zeit": jetzt.isoformat()}),
                                       it(data={"status": "fehler", "slug": "b", "fehler": "Y",
                                                "zeit": (jetzt - dt.timedelta(days=2)).isoformat()})])["ok"]
        self.assertEqual(r[0]["json"]["anzahl"], 1)
        self.assertIn("a: X", r[0]["json"]["meldung"])
        self.assertEqual(lauf("fehler_pruefen.js", [])["ok"], [])


@unittest.skipUnless(NODE, "node fehlt")
class TestPinterestCode(unittest.TestCase):
    PIN = {"slug": "a", "video": "a-reel.mp4", "poster": "a-reel-poster.jpg", "titel": "T", "link": "https://elfenidee.com/a/",
           "board": "Stickdateien", "beschreibung": "B", "alt_text": "A"}

    def waehlen(self, frei="a\nb\n", gepostet=(), entwuerfe=None):
        entw = entwuerfe if entwuerfe is not None else [dict(self.PIN), dict(self.PIN, slug="b")]
        return lauf("pinterest_waehlen.js", [it(data=d) for d in entw], {
            "Einstellungen": [it(**dict(EIN, jobs="/j"))], "Freigabe lesen": [it(data=frei)],
            "Gepostet lesen": [it(data=g) for g in [{}, *gepostet]]})["ok"]

    def test_nur_freigegebene_und_einer(self):
        r = self.waehlen(frei="# Kommentar\nb\n")
        self.assertEqual([x["json"]["slug"] for x in r], ["b"])
        self.assertEqual(r[0]["json"]["ordner"], "/j/pinterest/entwurf/b")
        self.assertEqual([x["json"]["slug"] for x in self.waehlen()], ["a"])

    def test_ohne_freigabe_nichts(self):
        self.assertEqual(self.waehlen(frei="# leer\n"), [])

    def test_schon_gepostet_wird_uebersprungen(self):
        alt = {"slug": "a", "zeit": "2020-01-01T10:00:00Z"}
        self.assertEqual([x["json"]["slug"] for x in self.waehlen(gepostet=[alt])], ["b"])

    def test_hoechstens_einer_pro_tag(self):
        import datetime as dt
        heute = {"slug": "z", "zeit": dt.datetime.now(dt.timezone.utc).isoformat()}
        self.assertEqual(self.waehlen(gepostet=[heute]), [])

    def test_unvollstaendiger_entwurf_wird_ignoriert(self):
        self.assertEqual(self.waehlen(entwuerfe=[dict(self.PIN, video=None)]), [])

    def board(self, name, api="https://api.pinterest.com/v5"):
        pin = it(**dict(self.PIN, board=name))
        return lauf("pinterest_board.js", [it(items=[{"id": "1", "name": "Tiere"}, {"id": "2", "name": "Stickdateien"}])],
                    {"Pin wählen": [pin], "Einstellungen": [it(**dict(EIN, api=api))]})

    def test_board_nach_name_ohne_gross_klein(self):
        r = self.board("stickdateien")["ok"][0]["json"]
        self.assertEqual((r["hat_board"], r["board_id"]), (True, "2"))

    def test_unbekanntes_board_ist_im_live_konto_fehler(self):
        self.assertIn("gibt es im Konto nicht", self.board("Ostern")["fehler"])

    def test_unbekanntes_board_in_der_sandbox_wird_testboard(self):
        r = self.board("Ostern", "https://api-sandbox.pinterest.com/v5")["ok"][0]["json"]
        self.assertEqual((r["hat_board"], r["board_name"]), (False, "Ostern"))

    def test_upload_antwort(self):
        felder = {k: "x" for k in ["x-amz-date", "x-amz-signature", "x-amz-security-token", "x-amz-algorithm", "key",
                                   "policy", "x-amz-credential", "Content-Type"]}
        ok = lauf("pinterest_upload.js", [it(media_id=5, upload_url="https://s3/x", upload_parameters=felder)])["ok"]
        self.assertEqual(ok[0]["json"], {"media_id": "5"})
        schlecht = lauf("pinterest_upload.js", [it(media_id=5, upload_url="u", upload_parameters=dict(felder, neu="1"))])
        self.assertIn("neu: neu", schlecht["fehler"])

    def status(self, s, nr=0):
        return lauf("pinterest_status.js", [it(status=s)], lauf_nr=nr, knoten={"Pin wählen": [it(slug="a")]})

    def test_status(self):
        self.assertTrue(self.status("succeeded")["ok"][0]["json"]["fertig"])
        self.assertFalse(self.status("processing", 39)["ok"][0]["json"]["fertig"])
        self.assertIn("nicht angenommen", self.status("failed")["fehler"])
        self.assertIn("zu lange", self.status("processing", 40)["fehler"])

    def test_gepostet(self):
        r = lauf("pinterest_gepostet.js", json_={"id": "p9"}, knoten={
            "Pin wählen": [it(slug="a", board_id="2", link="https://x/")], "Einstellungen": [it(**EIN)]})["ok"]
        self.assertEqual(r["json"]["pfad"], "/j/pinterest/gepostet/a.json")
        d = json.loads(base64.b64decode(r["binary"]["data"]["data"]))
        self.assertEqual((d["slug"], d["pin_id"]), ("a", "p9"))


if __name__ == "__main__":
    unittest.main()
