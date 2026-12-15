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


def lauf(datei, eingang=None, knoten=None):
    r = subprocess.run([NODE, str(WURZEL / "tests" / "n8n_lauf.js")], capture_output=True, text=True, check=True,
                       input=json.dumps({"datei": str(WURZEL / "n8n" / "src" / datei), "eingang": eingang or [],
                                         "knoten": knoten or {}}))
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
            self.assertRegex(w["name"], r"^Shop (elvesideas|elfenidee) – Video (Abgleich|Galerie)$")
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
        self.assertEqual(set(w), {"video-abgleich.json", "video-galerie.json",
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
        self.assertEqual(len(set(zeiten)), 4, "jeder Workflow zu einer anderen Zeit")

    def test_keine_zugangsdaten(self):
        for name, inhalt in bauen.bauen().items():
            w = json.loads(inhalt)
            for n in w["nodes"]:
                self.assertNotIn("credentials", n, f"{name}/{n['name']}: Zugangsdaten nur in n8n wählen")
            self.assertNotRegex(inhalt.lower(), r"authorization|password|passwort\"|token|consumer_")

    def test_nur_eigene_ziele(self):
        """Schreibende Anfragen nur an den Shop, mit Basic Auth (medien-bot)."""
        for name, inhalt in bauen.bauen().items():
            for n in json.loads(inhalt)["nodes"]:
                p = n["parameters"]
                if n["type"].endswith("httpRequest") and p.get("method") == "POST":
                    self.assertTrue(p["url"].startswith("={{ $('Einstellungen').first().json.shop }}/wp-json/"))
                    self.assertEqual(p["genericAuthType"], "httpBasicAuth")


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


if __name__ == "__main__":
    unittest.main()
