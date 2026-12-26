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
            self.assertRegex(w["name"], r"^Shop (elvesideas|elfenidee) – (Video (Abgleich|Galerie)|Pinterest posten|Pinterest Test \(Trial\)|Facebook posten)$")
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
                                  "pinterest-posten-elvesideas.json", "video-abgleich-elfenidee.json", "video-galerie-elfenidee.json",
                                  "pinterest-test-elfenidee.json", "facebook-posten-elvesideas.json"})
        w.pop("facebook-posten-elvesideas.json")
        w.pop("pinterest-test-elfenidee.json")
        w.pop("pinterest-posten-elfenidee.json")
        w.pop("pinterest-posten-elvesideas.json")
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
            # Feldname des Upload-Formulars von Pinterest (Name des Felds, kein Wert) ist erlaubt
            text = inhalt.lower().replace("x-amz-security-token", "")
            self.assertNotRegex(text, r"authorization|password|passwort\"|consumer_")
            self.assertNotRegex(text, r"token\"\s*:\s*\"[a-z0-9]{12,}")

    def test_nur_eigene_ziele(self):
        """Schreibende Anfragen nur an den Shop, mit Basic Auth (medien-bot)."""
        for name, inhalt in bauen.bauen().items():
            if name.startswith(("pinterest", "facebook")):
                continue  # eigene Prüfung je Plattform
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
                    self.assertEqual(p["genericAuthType"], "oAuth2Api", "Token läuft nach 30 Tagen ab: n8n erneuert ihn")
                    self.assertIn("Pinterest elfenidee – OAuth", n["notes"])
        werte = {a["name"]: a["value"] for a in self.k["Einstellungen"]["parameters"]["assignments"]["assignments"]}
        self.assertEqual(werte["api"], "https://api-sandbox.pinterest.com/v5", "Trial: Sandbox, bis Standard-Zugang da ist")

    def test_schleife_und_zweige(self):
        c = self.w["connections"]
        self.assertEqual(c["Fertig?"]["main"][0][0]["node"], "Pin anlegen")
        self.assertEqual(c["Fertig?"]["main"][1][0]["node"], "Verarbeitung abwarten")
        self.assertEqual(c["Pin wählen"]["main"][0][0]["node"], "Boards laden")
        self.assertEqual(c["Board vorhanden?"]["main"][1][0]["node"], "Testboard anlegen")
        self.assertEqual(c["Medium anmelden"]["main"][0][0]["node"], "Upload prüfen")

    def test_link_nur_mit_mit_link(self):
        """Die Sandbox lehnt Pins mit Link ab (Test 17.12.2026): Standard ohne Link."""
        werte = {a["name"]: a["value"] for a in self.k["Einstellungen"]["parameters"]["assignments"]["assignments"]}
        self.assertIs(werte["mit_link"], False)
        self.assertIn("mit_link ? { link:", self.k["Pin anlegen"]["parameters"]["jsonBody"])

    def test_pin_nur_nach_freigabe_gelesen(self):
        self.assertIn("pinterest/freigabe.txt", self.k["Freigabe-Datei"]["parameters"]["fileSelector"])


class TestPinterestElvesideas(unittest.TestCase):
    """Zweites Konto (Entscheidung 16): gleicher Aufbau, eigenes Credential, eigener Ordner, eigener Zeitplan."""

    def setUp(self):
        self.b = bauen.bauen()
        self.w = json.loads(self.b["pinterest-posten-elvesideas.json"])
        self.k = {n["name"]: n for n in self.w["nodes"]}

    def test_eigenes_credential_nie_das_von_elfenidee(self):
        for n in self.w["nodes"]:
            if n["type"].endswith("httpRequest") and n["name"] != "Video hochladen":
                self.assertIn("Pinterest elvesideas – OAuth", n["notes"], n["name"])
        self.assertNotIn("elfenidee", json.dumps(self.w, ensure_ascii=False).lower())

    def test_ordner_shop_zeit_und_sandbox(self):
        werte = {a["name"]: a["value"] for a in self.k["Einstellungen"]["parameters"]["assignments"]["assignments"]}
        self.assertEqual(werte["shop"], "https://elvesideas.com")
        self.assertEqual(werte["jobs"], "/home/node/.n8n-files/shop-video")
        self.assertEqual(werte["api"], "https://api-sandbox.pinterest.com/v5")
        self.assertIs(werte["mit_link"], False)
        zeit = next(n for n in self.w["nodes"] if n["type"].endswith("scheduleTrigger"))
        self.assertIn("10 16 * * *", json.dumps(zeit))

    def test_elfenidee_bleibt_unveraendert(self):
        alt = json.loads(self.b["pinterest-posten-elfenidee.json"])
        self.assertEqual(alt["name"], "Shop elfenidee – Pinterest posten")
        self.assertIn("Pinterest elfenidee – OAuth", json.dumps(alt, ensure_ascii=False))
        self.assertNotIn("elvesideas", json.dumps(alt, ensure_ascii=False))


class TestFacebookBau(unittest.TestCase):
    def setUp(self):
        self.w = json.loads(bauen.bauen()["facebook-posten-elvesideas.json"])
        self.k = {n["name"]: n for n in self.w["nodes"]}

    def test_ziele_und_credential(self):
        """Anfragen mit Token nur an Facebook; das Token steht nur im Credential."""
        for n in self.w["nodes"]:
            if not n["type"].endswith("httpRequest"):
                continue
            url = n["parameters"]["url"]
            if n["name"] == "Video hochladen":
                self.assertEqual(url, "={{ $('Upload prüfen').first().json.upload_url }}")
            else:
                self.assertTrue(url.startswith("=https://graph.facebook.com/v"), n["name"])
            self.assertEqual(n["parameters"]["genericAuthType"], "httpHeaderAuth")
            self.assertNotIn("access_token", json.dumps(n["parameters"]))

    def test_standard_ist_entwurf(self):
        werte = {a["name"]: a["value"] for a in self.k["Einstellungen"]["parameters"]["assignments"]["assignments"]}
        self.assertEqual((werte["video_state"], werte["page_id"]), ("DRAFT", ""))
        self.assertIn("facebook/freigabe.txt", self.k["Freigabe-Datei"]["parameters"]["fileSelector"])

    def test_nachweis_vor_der_statuspruefung(self):
        c = self.w["connections"]
        self.assertEqual(c["gepostet schreiben"]["main"][0][0]["node"], "Verarbeitung abwarten")
        self.assertEqual(c["Fertig?"]["main"], [[], [{"node": "Verarbeitung abwarten", "type": "main", "index": 0}]])


@unittest.skipUnless(NODE, "node fehlt")
class TestFacebookCode(unittest.TestCase):
    ENTW = [it(data={"slug": s, "video": f"{s}-reel.mp4", "text": "T", "link": "L"}) for s in ("a", "b")]

    def waehle(self, gepostet=(), **ein):
        e = {"page_id": "123", "jobs": "/j", "heute": "2026-12-28", **ein}
        return lauf("facebook_waehlen.js", self.ENTW, {
            "Einstellungen": [it(**e)], "Freigabe lesen": [it(data="# x\nb\na\n")],
            "Gepostet lesen": [it(data=d) for d in gepostet] or [it(data={})]})

    def test_reihenfolge_und_einmal_je_tag(self):
        self.assertEqual(self.waehle()["ok"][0]["json"]["ordner"], "/j/facebook/entwurf/b")
        self.assertEqual(self.waehle([{"slug": "b", "zeit": "2026-12-27T17:10:00Z"}])["ok"][0]["json"]["slug"], "a")
        self.assertEqual(self.waehle([{"slug": "b", "zeit": "2026-12-28T17:10:00Z"}])["ok"], [])

    def test_ohne_page_id_abbruch(self):
        self.assertIn("page_id", self.waehle(page_id="")["fehler"])

    def test_entwurf_ohne_nachweis(self):
        knoten = {"Einstellungen": [it(video_state="DRAFT", jobs="/j")]}
        self.assertEqual(lauf("facebook_gepostet.js", knoten=knoten, json_={"success": True})["ok"], [])


class TestPinterest(unittest.TestCase):
    def setUp(self):
        self.w = json.loads(bauen.bauen()["pinterest-test-elfenidee.json"])
        self.knoten = {n["name"]: n for n in self.w["nodes"]}

    def test_nur_von_hand_und_sandbox(self):
        """Trial: kein Zeitplan, Standard-Adresse ist die Sandbox, Posten nur mit Eintrag eines Artikelordners."""
        self.assertEqual([n["type"] for n in self.w["nodes"] if "Trigger" in n["type"]],
                         ["n8n-nodes-base.manualTrigger"])
        werte = {a["name"]: a["value"] for a in
                 self.knoten["Einstellungen"]["parameters"]["assignments"]["assignments"]}
        self.assertEqual(werte["api"], "https://api-sandbox.pinterest.com/v5")
        self.assertEqual(werte["slug"], "")
        self.assertIs(werte["mit_link"], False)
        body = self.knoten["Pin anlegen"]["parameters"]["jsonBody"]
        self.assertIn("mit_link ? { link:", body)

    def test_pinterest_ziele(self):
        """Anfragen nur an die eingestellte API (mit Zugangsdaten aus n8n) oder an die Upload-Adresse von Pinterest."""
        for n in self.w["nodes"]:
            p = n["parameters"]
            if not n["type"].endswith("httpRequest"):
                continue
            if n["name"] == "Video hochladen":
                self.assertEqual(p["url"], "={{ $('Medien anmelden').first().json.upload_url }}")
                self.assertNotIn("genericAuthType", p, "S3-Upload ohne eigene Anmeldung")
            else:
                self.assertTrue(p["url"].startswith("={{ $('Einstellungen').first().json.api }}/"), n["name"])
                self.assertEqual(p["genericAuthType"], "httpHeaderAuth")
                self.assertIn("Pinterest elfenidee – Zugang", n["notes"])

    def test_nichts_im_shop(self):
        self.assertFalse([n for n in self.w["nodes"] if "wp-json" in json.dumps(n["parameters"])])

    def test_schleife_wartet_und_ende_schreibt_nachweis(self):
        c = self.w["connections"]
        self.assertEqual(c["Video fertig?"]["main"][0][0]["node"], "Pin anlegen")
        self.assertEqual(c["Video fertig?"]["main"][1][0]["node"], "Warten")
        self.assertEqual(c["Board vorhanden?"]["main"][1][0]["node"], "Testboard anlegen")
        self.assertEqual(c["Pin anlegen"]["main"][0][0]["node"], "gepostet.json bauen")

    def test_upload_felder_vollstaendig(self):
        felder = [f.get("name") for f in self.knoten["Video hochladen"]["parameters"]["bodyParameters"]["parameters"]]
        self.assertEqual(felder[-1], "file", "Datei als letztes Feld")
        self.assertEqual(set(felder[:-1]), set(bauen.PIN_UPLOAD_FELDER))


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

    def waehlen(self, frei="a\nb\n", gepostet=(), entwuerfe=None, heute=None):
        entw = entwuerfe if entwuerfe is not None else [dict(self.PIN), dict(self.PIN, slug="b")]
        ein = dict(EIN, jobs="/j", **({"heute": heute} if heute else {}))
        return lauf("pinterest_waehlen.js", [it(data=d) for d in entw], {
            "Einstellungen": [it(**ein)], "Freigabe lesen": [it(data=frei)],
            "Gepostet lesen": [it(data=g) for g in [{}, *gepostet]]})["ok"]

    def test_nur_freigegebene_und_einer(self):
        r = self.waehlen(frei="# Kommentar\nb\n")
        self.assertEqual([x["json"]["slug"] for x in r], ["b"])
        self.assertEqual(r[0]["json"]["ordner"], "/j/pinterest/entwurf/b")
        self.assertEqual([x["json"]["slug"] for x in self.waehlen()], ["a"])

    def test_reihenfolge_der_freigabe(self):
        self.assertEqual([x["json"]["slug"] for x in self.waehlen(frei="b\na\n")], ["b"])

    def saison_pins(self):
        weih = {"name": "Weihnachten", "von": "10-01", "bis": "12-20"}
        herbst = {"name": "Herbst", "von": "08-15", "bis": "10-31"}
        ostern = {"name": "Ostern", "von": "ostern-56", "bis": "ostern-3"}
        winter = {"name": "Winter", "von": "11-15", "bis": "02-28"}
        return [dict(self.PIN, slug="tier"), dict(self.PIN, slug="weih", saison=weih), dict(self.PIN, slug="herbst", saison=herbst),
                dict(self.PIN, slug="ostern", saison=ostern), dict(self.PIN, slug="winter", saison=winter)]

    def test_saison_kalender(self):
        frei = "tier\nweih\nherbst\nostern\nwinter\n"
        def wahl(heute, ohne=()):
            pins = [p for p in self.saison_pins() if p["slug"] not in ohne]
            r = self.waehlen(frei=frei, entwuerfe=pins, heute=heute)
            return r[0]["json"]["slug"] if r else None
        self.assertEqual(wahl("2027-06-10"), "tier")                    # keine Saison: ganzjährige
        self.assertEqual(wahl("2027-06-10", ohne=["tier"]), None)       # Saisonartikel warten
        self.assertEqual(wahl("2027-10-10"), "herbst")                  # Herbst endet vor Weihnachten
        self.assertEqual(wahl("2027-11-02"), "weih")
        self.assertEqual(wahl("2027-12-21", ohne=["tier"]), "winter")   # Fenster über den Jahreswechsel
        self.assertEqual(wahl("2028-01-20", ohne=["tier"]), "winter")
        self.assertEqual(wahl("2027-02-15"), "winter")                  # endet 28.02., vor dem Osterfenster
        self.assertEqual(wahl("2027-02-15", ohne=["winter"]), "ostern") # Ostern 2027: 28.03.
        self.assertEqual(wahl("2027-03-26", ohne=["winter"]), "tier")   # 2 Tage vor Ostern vorbei
        self.assertEqual(wahl("2028-03-20", ohne=["winter"]), "ostern") # Ostern 2028: 16.04.

    def test_saison_gleichmaessig_verteilt(self):
        weih = {"name": "Weihnachten", "von": "10-01", "bis": "12-20"}
        pins = [dict(self.PIN, slug=f"w{i}", saison=weih) for i in range(3)] + [dict(self.PIN, slug="tier")]
        frei = "w0\nw1\nw2\ntier\n"
        erster = {"slug": "wx", "zeit": "2027-10-01T17:10:00Z", "saison": "Weihnachten"}
        def wahl(heute, gepostet=(), ohne=()):
            r = self.waehlen(frei=frei, entwuerfe=[p for p in pins if p["slug"] not in ohne], gepostet=gepostet, heute=heute)
            return r[0]["json"]["slug"] if r else None
        self.assertEqual(wahl("2027-10-01"), "w0")                         # Fensterbeginn: im Plan
        self.assertEqual(wahl("2027-10-02", [erster]), "tier")             # vor dem Plan: ganzjährig
        self.assertEqual(wahl("2027-10-02", [erster], ohne=["tier"]), "w0")  # kein ganzjähriger mehr: kein leerer Tag
        self.assertEqual(wahl("2027-11-20", [erster]), "w0")               # wieder hinter dem Plan
        alt = {"slug": "wy", "zeit": "2026-12-01T17:10:00Z", "saison": "Weihnachten"}
        self.assertEqual(wahl("2027-10-02", [alt, erster]), "tier")        # Vorjahr zählt nicht mit

    def test_gepostet_merkt_saison(self):
        r = lauf("pinterest_gepostet.js", json_={"id": "9"}, knoten={"Pin wählen": [it(**dict(self.PIN, saison={"name": "Ostern"}))],
                                                                     "Einstellungen": [it(**EIN)]})["ok"]["json"]
        self.assertEqual((r["saison"], r["pin_id"]), ("Ostern", "9"))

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


@unittest.skipUnless(NODE, "node fehlt")
class TestPinterestTestCode(unittest.TestCase):
    EIN = {"api": "https://api-sandbox.pinterest.com/v5", "jobs": "/j", "slug": "a", "board": "", "mit_link": True}
    SEO = {"pinterest": {"titel": "Vogel – Stickdatei", "beschreibung": "Text", "alt_text": "Alt",
                         "link": "https://elfenidee.com/vogel/"},
           "dateien": {"galerie": {"video": "v.mp4"}}}

    def vorbereiten(self, seo=None, ein=None):
        return lauf("pin_vorbereiten.js", [it(data=seo or self.SEO)], {"Einstellungen": [it(**(ein or self.EIN))]})

    def test_pin_vorbereiten(self):
        r = self.vorbereiten()["ok"][0]["json"]
        self.assertEqual((r["ordner"], r["video"], r["titel"]), ("/j/pinterest/a", "v.mp4", "Vogel – Stickdatei"))

    def test_pin_vorbereiten_fehler(self):
        self.assertIn("slug", self.vorbereiten(ein=dict(self.EIN, slug=""))["fehler"])
        ohne = dict(self.SEO, pinterest=dict(self.SEO["pinterest"], link=""))
        self.assertIn("Link", self.vorbereiten(ohne)["fehler"])
        self.assertIn("ok", self.vorbereiten(ohne, dict(self.EIN, mit_link=False)), "Sandbox: ohne Link erlaubt")
        schlecht = dict(self.SEO, pinterest=dict(self.SEO["pinterest"], titel="x" * 101, link="http://x"))
        f = self.vorbereiten(schlecht)["fehler"]
        self.assertIn("Titel", f)
        self.assertIn("Link", f)
        self.assertIn("kein Video", self.vorbereiten(dict(self.SEO, dateien={}))["fehler"])

    def board(self, boards, **ein):
        return lauf("board_waehlen.js", [it(items=boards)], {"Einstellungen": [it(**dict(self.EIN, **ein))]})

    def test_board_wahl(self):
        bs = [{"id": "1", "name": "Tiere"}, {"id": "2", "name": "Ostern"}]
        self.assertEqual(self.board(bs)["ok"][0]["json"]["board_id"], "1")
        self.assertEqual(self.board(bs, board="ostern")["ok"][0]["json"]["board_id"], "2")
        s = self.board([])["ok"][0]["json"]
        self.assertEqual((s["hat_board"], s["board_name"]), (False, "Test Shop-Videos"))
        echt = "https://api.pinterest.com/v5"
        self.assertIn("nicht gefunden", self.board(bs, board="Weihnachten", api=echt)["fehler"])

    def test_board_festlegen(self):
        r = lauf("board_festlegen.js", knoten={"Board wählen": [it(board_id="7")]})
        self.assertEqual(r["ok"][0]["json"]["board_id"], "7")
        r = lauf("board_festlegen.js", knoten={"Board wählen": [it(board_id=None)], "Testboard anlegen": [it(id=99)]})
        self.assertEqual(r["ok"][0]["json"]["board_id"], "99")
        self.assertIn("Kein Board", lauf("board_festlegen.js", knoten={"Board wählen": [it(board_id=None)]})["fehler"])

    def test_upload_pruefen(self):
        felder = {k: "x" for k in bauen.PIN_UPLOAD_FELDER}
        r = lauf("upload_pruefen.js", [it(media_id=5, upload_url="https://s3", upload_parameters=felder)])
        self.assertEqual(r["ok"][0]["json"]["media_id"], "5")
        neu = dict(felder, extra="1")
        self.assertIn("neu: extra", lauf("upload_pruefen.js", [it(media_id=5, upload_url="u", upload_parameters=neu)])["fehler"])

    def test_doppelt(self):
        ein = {"Einstellungen": [it(**self.EIN)]}
        self.assertIn("schon gepostet", lauf("doppelt_verhindern.js", [{"json": {}, "binary": {"data": {}}}], ein)["fehler"])
        self.assertIn("ok", lauf("doppelt_verhindern.js", [it()], ein))

    def test_ergebnis(self):
        r = lauf("pin_ergebnis.js", [it(id="123")], {
            "Pin vorbereiten": [it(slug="a", ordner="/j/pinterest/a")], "Board festlegen": [it(board_id="7")],
            "Einstellungen": [it(**self.EIN)]})["ok"][0]
        self.assertEqual(r["json"]["pfad"], "/j/pinterest/a/gepostet.json")
        self.assertEqual(json.loads(base64.b64decode(r["binary"]["data"]["data"]))["pin_id"], "123")


if __name__ == "__main__":
    unittest.main()
