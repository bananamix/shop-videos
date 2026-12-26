"""Baut die n8n-Workflows aus dieser Datei und dem Code in n8n/src/. Aufruf: python3 n8n/bauen.py

Ergebnis: n8n/workflows/*.json (zum Import in n8n). Nie von Hand ändern, sondern hier oder in src/.
Keine Zugangsdaten: Die Knoten mit Anmeldung bekommen ihre Zugangsdaten erst in n8n (siehe n8n/README.md).
"""
from __future__ import annotations

import json
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path

HIER = Path(__file__).resolve().parent
NS = uuid.UUID("6f1c0d2e-58a4-4c1b-9a53-2b7e0c1d4f10")
JOBS_AUSDRUCK = "{{ $('Einstellungen').first().json.jobs }}"
SHOP_AUSDRUCK = "{{ $('Einstellungen').first().json.shop }}"


@dataclass(frozen=True)
class Shop:
    """Was sich je Shop unterscheidet. Zugangsdaten (Basic Auth: medien-bot + Anwendungspasswort) nur in n8n."""
    name: str
    url: str
    jobs: str             # jobs/ des Renderers, wie n8n ihn sieht
    abgleich_cron: str
    galerie_cron: str
    dateien: tuple[str, str]

    @property
    def anmeldung(self) -> str:
        return f"Shop {self.name} – medien-bot"


SHOPS = (
    Shop("elvesideas", "https://elvesideas.com", "/home/node/.n8n-files/shop-video", "40 3 * * *", "40 4 * * *",
         ("video-abgleich.json", "video-galerie.json")),
    # elfenidee (15.12.2026): jobs/ als Unterordner im selben Mount (/opt/stack/shop-video/jobs/elfenidee), damit n8n
    # nicht neu gestartet werden muss. Zeiten vor dem Backup (02:30) und ohne Überschneidung mit elvesideas.
    Shop("elfenidee", "https://elfenidee.com", "/home/node/.n8n-files/shop-video/elfenidee", "40 0 * * *", "40 1 * * *",
         ("video-abgleich-elfenidee.json", "video-galerie-elfenidee.json")),
)


# Pinterest (Phase 6): nur elfenidee, ein Pin pro Tag nach Freigabe. Zugangsdaten (OAuth2) nur in n8n.
PIN_API = "https://api-sandbox.pinterest.com/v5"   # Trial-Zugang: Sandbox. Nach dem Upgrade auf Standard: https://api.pinterest.com/v5
PIN_ANMELDUNG = "Pinterest elfenidee – Zugang"     # Credential „Header Auth“, wie im Test-Workflow (Authorization: Bearer …)
API_AUSDRUCK = "{{ $('Einstellungen').first().json.api }}"


def pin_anmeldung(shop: Shop) -> str:
    """Credential „OAuth2 API“ je Pinterest-Konto des Workflows „Pinterest posten“ (nie im Repo). n8n holt mit dem Refresh-Token
    selbst neue Zugriffstoken; ein von Hand eingetragenes Token liefe nach 30 Tagen ab. Der Test-Workflow bleibt bei
    „Header Auth“ (`PIN_ANMELDUNG`, Sandbox-Token)."""
    return f"Pinterest {shop.name} – OAuth"


# Zeiten in der Zeitzone des Workflows (MEZ). elvesideas (englisch, Zielgruppe eher USA/UK): 16:10 MEZ = 10:10 Uhr an der
# Ostküste, Vorschlag, Bestätigung durch Clemens offen. Der Workflow ist vorbereitet, aber noch nicht importiert.
PIN_SHOPS = ((SHOPS[1], "10 19 * * *", "pinterest-posten-elfenidee.json"),   # 19:10 MEZ
             (SHOPS[0], "10 16 * * *", "pinterest-posten-elvesideas.json"))


def code(datei: str, je_item: bool = False) -> dict:
    p = {"jsCode": (HIER / "src" / datei).read_text(encoding="utf-8")}
    if je_item:
        p["mode"] = "runOnceForEachItem"
    return p


class Workflow:
    def __init__(self, name: str):
        self.name = name
        self.anmeldung = PIN_ANMELDUNG     # Credential der Pinterest-Anfragen (je Shop ein Konto, ein Token)
        self.nodes: list[dict] = []
        self.connections: dict = {}

    def knoten(self, name: str, typ: str, version: float, pos: tuple[int, int], parameter: dict | None = None,
               **extra) -> str:
        n = {"parameters": parameter or {}, "id": str(uuid.uuid5(NS, f"{self.name}/{name}")), "name": name,
             "type": typ, "typeVersion": version, "position": list(pos)}
        n.update(extra)
        self.nodes.append(n)
        return name

    def verbinde(self, von: str, nach: str, ausgang: int = 0) -> None:
        main = self.connections.setdefault(von, {"main": []})["main"]
        while len(main) <= ausgang:
            main.append([])
        main[ausgang].append({"node": nach, "type": "main", "index": 0})

    def kette(self, *namen: str) -> None:
        for a, b in zip(namen, namen[1:]):
            self.verbinde(a, b)

    def json(self) -> dict:
        return {"name": self.name, "nodes": self.nodes, "connections": self.connections, "pinData": {},
                "settings": {"executionOrder": "v1", "timezone": "Europe/Berlin", "saveManualExecutions": True},
                "tags": []}


# --- Bausteine ---------------------------------------------------------------
def ausloeser(w: Workflow, cron: str) -> tuple[str, str]:
    z = w.knoten("Zeitplan", "n8n-nodes-base.scheduleTrigger", 1.2, (0, 0),
                 {"rule": {"interval": [{"field": "cronExpression", "expression": cron}]}})
    h = w.knoten("Von Hand starten", "n8n-nodes-base.manualTrigger", 1, (0, 200))
    return z, h


def einstellungen(w: Workflow, shop: Shop, anzahl: int, pos=(220, 100), extra: tuple = ()) -> str:
    felder = [("shop", shop.url, "string"), ("jobs", shop.jobs, "string"), ("anzahl", anzahl, "number"),
              ("start", "={{ $now.toISO() }}", "string"), *extra]
    return w.knoten("Einstellungen", "n8n-nodes-base.set", 3.4, pos, {
        "mode": "manual",
        "assignments": {"assignments": [
            {"id": str(uuid.uuid5(NS, f"{w.name}/feld/{n}")), "name": n, "value": v, "type": t} for n, v, t in felder]},
        "options": {},
    }, notes="anzahl: höchstens so viele Artikel je Lauf (erst 10, später 30)")


def datei_lesen(w: Workflow, name: str, pfad: str, pos) -> str:
    return w.knoten(name, "n8n-nodes-base.readWriteFile", 1, pos,
                    {"fileSelector": pfad, "options": {"dataPropertyName": "data"}})


def datei_schreiben(w: Workflow, name: str, pfad: str, pos) -> str:
    return w.knoten(name, "n8n-nodes-base.readWriteFile", 1, pos,
                    {"operation": "write", "fileName": pfad, "dataPropertyName": "data", "options": {}})


def json_auspacken(w: Workflow, name: str, pos) -> str:
    return w.knoten(name, "n8n-nodes-base.extractFromFile", 1, pos,
                    {"operation": "fromJson", "binaryPropertyName": "data", "options": {}})


def hochladen(w: Workflow, shop: Shop, name: str, mime: str, datei: str, query: list[tuple[str, str]], pos) -> str:
    return w.knoten(name, "n8n-nodes-base.httpRequest", 4.2, pos, {
        "method": "POST",
        "url": f"={SHOP_AUSDRUCK}/wp-json/wp/v2/media",
        "authentication": "genericCredentialType",
        "genericAuthType": "httpBasicAuth",
        "sendQuery": True,
        "queryParameters": {"parameters": [{"name": n, "value": v} for n, v in query]},
        "sendHeaders": True,
        "headerParameters": {"parameters": [
            {"name": "Content-Disposition", "value": f'=attachment; filename="{datei}"'},
            {"name": "Content-Type", "value": mime}]},
        "sendBody": True,
        "contentType": "binaryData",
        "inputDataFieldName": "data",
        "options": {"timeout": 120000},
    }, notes=f"Zugangsdaten: {shop.anmeldung}")


# --- Workflow 1: Abgleich ---------------------------------------------------------
def abgleich(shop: Shop) -> dict:
    w = Workflow(f"Shop {shop.name} – Video Abgleich")
    z, h = ausloeser(w, shop.abgleich_cron)
    e = einstellungen(w, shop, 10)
    w.verbinde(z, e)
    w.verbinde(h, e)
    k = w.knoten("Katalog laden", "n8n-nodes-base.httpRequest", 4.2, (440, 100), {
        "url": f"={SHOP_AUSDRUCK}/wp-json/wc/store/v1/products",
        "sendQuery": True,
        "queryParameters": {"parameters": [{"name": "per_page", "value": "100"}]},
        "options": {"pagination": {"pagination": {
            "parameters": {"parameters": [{"name": "page", "value": "={{ $pageCount + 1 }}"}]},
            "paginationCompleteWhen": "responseIsEmpty",
            "limitPagesFetched": True, "maxRequests": 20, "requestInterval": 500}}},
    }, notes="öffentliche Store API, ohne Anmeldung")
    d = w.knoten("Katalog als Datei", "n8n-nodes-base.convertToFile", 1.1, (660, 100),
                 {"operation": "toJson", "binaryPropertyName": "data", "options": {"fileName": "katalog.json"}})
    s = datei_schreiben(w, "Katalog schreiben", f"={JOBS_AUSDRUCK}/katalog/katalog.json", (880, 100))
    wa = w.knoten("Renderer abgleichen lassen", "n8n-nodes-base.wait", 1.1, (1100, 100),
                  {"amount": 60}, webhookId=str(uuid.uuid5(NS, f"{w.name}/wait")),
                  notes="Der Renderer schaut alle 30 s nach und schreibt auftraege.json")
    l = datei_lesen(w, "Aufträge lesen", f"={JOBS_AUSDRUCK}/auftraege.json", (1320, 100))
    x = json_auspacken(w, "Aufträge auspacken", (1540, 100))
    p = w.knoten("Aufträge prüfen", "n8n-nodes-base.code", 2, (1760, 100), code("auftraege_pruefen.js"))
    b = w.knoten("Bilder auflisten", "n8n-nodes-base.code", 2, (1980, 100), code("bilder_auflisten.js"))
    bl = w.knoten("Bild laden", "n8n-nodes-base.httpRequest", 4.2, (2200, 100), {
        "url": "={{ $json.url }}",
        "sendHeaders": True,
        # Manche JPG gibt es nur als WebP (Konzept, Befund 11): mit WebP-Accept fragen
        "headerParameters": {"parameters": [{"name": "Accept", "value": "image/webp,image/*;q=0.8"}]},
        "options": {"batching": {"batch": {"batchSize": 4, "batchInterval": 500}},
                    "response": {"response": {"responseFormat": "file", "outputPropertyName": "data"}}},
    }, onError="continueErrorOutput", notes="Fehlt ein Bild, rendert der Renderer mit den übrigen")
    bs = datei_schreiben(w, "Bild schreiben", "={{ $('Bilder auflisten').item.json.pfad }}", (2420, 0))
    pd = w.knoten("produkt.json bauen", "n8n-nodes-base.code", 2, (2640, 0), code("produkt_dateien.js"))
    ps = datei_schreiben(w, "produkt.json schreiben", "={{ $json.pfad }}", (2860, 0))
    bd = w.knoten("bereit bauen", "n8n-nodes-base.code", 2, (3080, 0), code("bereit_dateien.js"))
    bw = datei_schreiben(w, "bereit schreiben", "={{ $json.pfad }}", (3300, 0))
    w.kette(e, k, d, s, wa, l, x, p, b, bl)
    w.verbinde(bl, bs, 0)
    w.kette(bs, pd, ps, bd, bw)
    return w.json()


# --- Workflow 2: Galerie ---------------------------------------------------------
def galerie(shop: Shop) -> dict:
    w = Workflow(f"Shop {shop.name} – Video Galerie")
    z, h = ausloeser(w, shop.galerie_cron)
    e = einstellungen(w, shop, 30)
    w.verbinde(z, e)
    w.verbinde(h, e)
    l = datei_lesen(w, "Ergebnisse lesen", f"={JOBS_AUSDRUCK}/fertig/*/ergebnis.json", (440, 0))
    x = json_auspacken(w, "Ergebnisse auspacken", (660, 0))
    p = w.knoten("Ergebnisse prüfen", "n8n-nodes-base.code", 2, (880, 0), code("ergebnisse_pruefen.js"))
    je = w.knoten("Je Artikel", "n8n-nodes-base.splitInBatches", 3, (1100, 0), {"batchSize": 1, "options": {}})
    pl = datei_lesen(w, "Poster lesen", "={{ $json.ordner }}/{{ $json.poster }}", (1320, 100))
    ph = hochladen(w, shop, "Poster hochladen", "image/jpeg", "{{ $('Je Artikel').item.json.poster }}",
                   [("title", "={{ $('Je Artikel').item.json.titel }}"),
                    ("alt_text", "={{ $('Je Artikel').item.json.alt_poster }}")], (1540, 100))
    vl = datei_lesen(w, "Video lesen",
                     "={{ $('Je Artikel').item.json.ordner }}/{{ $('Je Artikel').item.json.video }}", (1760, 100))
    vh = hochladen(w, shop, "Video hochladen", "video/mp4", "{{ $('Je Artikel').item.json.video }}",
                   [("title", "={{ $('Je Artikel').item.json.titel }}"),
                    ("description", "={{ $('Je Artikel').item.json.beschreibung }}")], (1980, 100))
    vz = w.knoten("Video zuordnen", "n8n-nodes-base.httpRequest", 4.2, (2200, 100), {
        "method": "POST",
        "url": f"={SHOP_AUSDRUCK}/wp-json/{shop.name}/v1/produktvideo/{{{{ $('Je Artikel').item.json.produkt_id }}}}",
        "authentication": "genericCredentialType",
        "genericAuthType": "httpBasicAuth",
        "sendBody": True,
        "specifyBody": "json",
        "jsonBody": "={{ JSON.stringify({ video_id: $('Video hochladen').item.json.id, "
                    "poster_id: $('Poster hochladen').item.json.id }) }}",
        "options": {},
    }, notes=f"Endpunkt aus wordpress/mu-plugins. Zugangsdaten: {shop.anmeldung}")
    hd = w.knoten("hochgeladen.json bauen", "n8n-nodes-base.code", 2, (2420, 100),
                  code("hochgeladen_datei.js", je_item=True))
    hs = datei_schreiben(w, "hochgeladen.json schreiben", "={{ $json.pfad }}", (2640, 100))
    w.kette(e, l, x, p, je)
    w.verbinde(je, pl, 1)  # Ausgang "loop"
    w.kette(pl, ph, vl, vh, vz, hd, hs)
    w.verbinde(hs, je)
    # zweiter Zweig (läuft nach dem ersten, weil er weiter unten liegt): Renderfehler melden
    fl = datei_lesen(w, "Fehler lesen", f"={JOBS_AUSDRUCK}/fehler/*/ergebnis.json", (440, 400))
    fx = json_auspacken(w, "Fehler auspacken", (660, 400))
    fp = w.knoten("Neue Fehler?", "n8n-nodes-base.code", 2, (880, 400), code("fehler_pruefen.js"))
    fm = w.knoten("Fehler melden", "n8n-nodes-base.stopAndError", 1, (1100, 400),
                  {"errorMessage": "={{ $json.meldung }}"}, notes="geht an den Fehler-Workflow „VPS – Fehlermeldung“")
    w.verbinde(e, fl)
    w.kette(fl, fx, fp, fm)
    return w.json()


# --- Workflow 3: Pinterest posten --------------------------------------------------
def pin_post(w: Workflow, name: str, methode: str, pfad: str, pos, json_body: str | None = None,
                query: list[tuple[str, str]] | None = None, notes: str = "") -> str:
    p = {"method": methode, "url": f"={API_AUSDRUCK}{pfad}", "authentication": "genericCredentialType",
         "genericAuthType": "oAuth2Api", "options": {"timeout": 60000}}
    if query:
        p.update({"sendQuery": True, "queryParameters": {"parameters": [{"name": n, "value": v} for n, v in query]}})
    if json_body:
        p.update({"sendBody": True, "specifyBody": "json", "jsonBody": json_body})
    return w.knoten(name, "n8n-nodes-base.httpRequest", 4.2, pos, p,
                    notes=(notes + " " if notes else "") + f"Zugangsdaten: {w.anmeldung} (OAuth2, n8n erneuert das Token selbst). Aufbau nach dem Test-Workflow (Trial, Sandbox).")


def pinterest(shop: Shop, cron: str) -> dict:
    w = Workflow(f"Shop {shop.name} – Pinterest posten")
    w.anmeldung = pin_anmeldung(shop)
    z, h = ausloeser(w, cron)
    e = einstellungen(w, shop, 1, extra=(("api", PIN_API, "string"), ("mit_link", False, "boolean")))
    w.verbinde(z, e)
    w.verbinde(h, e)
    fd = datei_lesen(w, "Freigabe-Datei", f"={JOBS_AUSDRUCK}/pinterest/freigabe.txt", (440, 100))
    fl = w.knoten("Freigabe lesen", "n8n-nodes-base.extractFromFile", 1, (660, 100),
                  {"operation": "text", "binaryPropertyName": "data", "options": {}})
    gd = datei_lesen(w, "Gepostet-Dateien", f"={JOBS_AUSDRUCK}/pinterest/gepostet/*.json", (880, 100))
    gl = json_auspacken(w, "Gepostet lesen", (1100, 100))
    gb = w.knoten("Gepostet bündeln", "n8n-nodes-base.code", 2, (1320, 100),
                  {"jsCode": "return [{ json: { anzahl: $input.all().length } }];"})
    ed = datei_lesen(w, "Entwurf-Dateien", f"={JOBS_AUSDRUCK}/pinterest/entwurf/*/pin.json", (1540, 100))
    el = json_auspacken(w, "Entwürfe lesen", (1760, 100))
    pw = w.knoten("Pin wählen", "n8n-nodes-base.code", 2, (1980, 100), code("pinterest_waehlen.js"),
                  notes="Nur Artikel aus freigabe.txt, höchstens einer je Tag; sonst endet der Lauf ohne Fehler")
    bl = pin_post(w, "Boards laden", "GET", "/boards", (2200, 100), query=[("page_size", "250")])
    bs = w.knoten("Board suchen", "n8n-nodes-base.code", 2, (2420, 100), code("pinterest_board.js"),
                  notes="Ohne passendes Board: im Live-Konto Fehler, nur in der Sandbox wird ein Testboard angelegt")
    bv = w.knoten("Board vorhanden?", "n8n-nodes-base.if", 2.2, (2640, 100), {
        "conditions": {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose", "version": 1},
                       "conditions": [{"id": str(uuid.uuid5(NS, f"{w.name}/board")), "leftValue": "={{ $json.hat_board }}",
                                       "rightValue": "", "operator": {"type": "boolean", "operation": "true", "singleValue": True}}],
                       "combinator": "and"}, "options": {}})
    tb = pin_post(w, "Testboard anlegen", "POST", "/boards", (2860, 220),
                     json_body="={{ JSON.stringify({ name: $('Board suchen').first().json.board_name, privacy: 'SECRET' }) }}")
    bf = w.knoten("Board festlegen", "n8n-nodes-base.code", 2, (3080, 100), {"jsCode":
        "// Board-ID: gefundenes oder in der Sandbox neu angelegtes Board\nlet id = null;\n"
        "try { id = $('Testboard anlegen').first().json.id; } catch (err) { /* Knoten lief nicht */ }\n"
        "if (!id) id = $('Board suchen').first().json.board_id;\n"
        "if (!id) throw new Error('Kein Board: weder gefunden noch angelegt');\n"
        "return [{ json: { board_id: String(id) } }];\n"})
    ma = pin_post(w, "Medium anmelden", "POST", "/media", (3300, 100), json_body='={{ JSON.stringify({ media_type: "video" }) }}')
    up = w.knoten("Upload prüfen", "n8n-nodes-base.code", 2, (3520, 100), code("pinterest_upload.js"))
    vl = datei_lesen(w, "Video lesen", "={{ $('Board suchen').first().json.ordner }}/{{ $('Board suchen').first().json.video }}", (3740, 100))
    felder = ["x-amz-date", "x-amz-signature", "x-amz-security-token", "x-amz-algorithm", "key", "policy",
              "x-amz-credential", "Content-Type"]
    vh = w.knoten("Video hochladen", "n8n-nodes-base.httpRequest", 4.2, (3960, 100), {
        "method": "POST", "url": "={{ $('Medium anmelden').first().json.upload_url }}",
        "sendBody": True, "contentType": "multipart-form-data",
        "bodyParameters": {"parameters": [
            {"name": f, "value": f"={{{{ $('Medium anmelden').first().json.upload_parameters['{f}'] }}}}"} for f in felder
        ] + [{"parameterType": "formBinaryData", "name": "file", "inputDataFieldName": "data"}]},
        "options": {"timeout": 300000},
    }, notes="Formular für den Speicher von Pinterest, ohne eigene Zugangsdaten; die Datei muss das letzte Feld sein (im Test-Workflow geprüft)")
    wa = w.knoten("Verarbeitung abwarten", "n8n-nodes-base.wait", 1.1, (4180, 100), {"amount": 10},
                  webhookId=str(uuid.uuid5(NS, f"{w.name}/wait")))
    ms = pin_post(w, "Status abfragen", "GET", "/media/{{ $('Upload prüfen').first().json.media_id }}", (4400, 100))
    st = w.knoten("Status auswerten", "n8n-nodes-base.code", 2, (4620, 100), code("pinterest_status.js"))
    fe = w.knoten("Fertig?", "n8n-nodes-base.if", 2.2, (4840, 100), {
        "conditions": {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict", "version": 2},
                       "conditions": [{"id": str(uuid.uuid5(NS, f"{w.name}/fertig")), "leftValue": "={{ $json.fertig }}",
                                       "rightValue": True, "operator": {"type": "boolean", "operation": "true", "singleValue": True}}],
                       "combinator": "and"}, "options": {}})
    # Titelbild: ein Standbild aus dem Video (Sekunde), weil das Poster nicht öffentlich erreichbar ist
    body = ("={{ JSON.stringify({ board_id: $('Board festlegen').first().json.board_id, title: $('Board suchen').first().json.titel, "
            "description: $('Board suchen').first().json.beschreibung, "
            "...($('Einstellungen').first().json.mit_link ? { link: $('Board suchen').first().json.link } : {}), "
            "alt_text: $('Board suchen').first().json.alt_text, media_source: { source_type: 'video_id', "
            "media_id: $('Upload prüfen').first().json.media_id, cover_image_key_frame_time: 3 } }) }}")
    pa = pin_post(w, "Pin anlegen", "POST", "/pins", (5060, 0), json_body=body,
                     notes="Im Zugang „Trial“ erscheinen Pins nur im Sandbox-Modus.")
    gp = w.knoten("gepostet bauen", "n8n-nodes-base.code", 2, (5280, 0), code("pinterest_gepostet.js"))
    gs = datei_schreiben(w, "gepostet schreiben", "={{ $json.pfad }}", (5500, 0))
    w.kette(e, fd, fl, gd, gl, gb, ed, el, pw, bl, bs, bv)
    w.verbinde(bv, bf, 0)
    w.verbinde(bv, tb, 1)
    w.verbinde(tb, bf)
    w.kette(bf, ma, up, vl, vh, wa, ms, st, fe)
    w.verbinde(fe, pa, 0)
    w.verbinde(fe, wa, 1)      # noch nicht fertig: nach 10 s erneut prüfen (höchstens 40 Mal, dann Fehler)
    w.kette(pa, gp, gs)
    return w.json()


# --- Workflow 3: Pinterest Test (Trial) -----------------------------------------------
PIN_API = "https://api-sandbox.pinterest.com/v5"   # Trial-Zugriff: nur Sandbox; nach dem Upgrade https://api.pinterest.com/v5
PIN_ANMELDUNG = "Pinterest elfenidee – Zugang"
PIN_UPLOAD_FELDER = ("x-amz-date", "x-amz-signature", "x-amz-security-token", "x-amz-algorithm", "key", "policy",
                     "x-amz-credential", "Content-Type")
PIN_API_AUSDRUCK = "{{ $('Einstellungen').first().json.api }}"
PIN_ORDNER = "{{ $('Pin vorbereiten').first().json.ordner }}"


def pin_anfrage(w: Workflow, name: str, methode: str, pfad: str, pos, body: str | None = None, **extra) -> str:
    p = {"method": methode, "url": f"={PIN_API_AUSDRUCK}{pfad}",
         "authentication": "genericCredentialType", "genericAuthType": "httpHeaderAuth", "options": {}}
    if body:
        p.update({"sendBody": True, "specifyBody": "json", "jsonBody": body})
    return w.knoten(name, "n8n-nodes-base.httpRequest", 4.2, pos, p, notes=f"Zugangsdaten: {PIN_ANMELDUNG}", **extra)


def wenn(w: Workflow, name: str, links: str, pos) -> str:
    return w.knoten(name, "n8n-nodes-base.if", 2.2, pos, {
        "conditions": {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose"},
                       "conditions": [{"id": str(uuid.uuid5(NS, f"{w.name}/{name}")), "leftValue": links,
                                       "rightValue": "", "operator": {"type": "boolean", "operation": "true",
                                                                      "singleValue": True}}],
                       "combinator": "and"}, "options": {}})


def pinterest_test(shop: Shop) -> dict:
    """Ein Pin von Hand, in der Sandbox (Trial). Liest Video und seo.json aus jobs/pinterest/<slug>/."""
    w = Workflow(f"Shop {shop.name} – Pinterest Test (Trial)")
    h = w.knoten("Von Hand starten", "n8n-nodes-base.manualTrigger", 1, (0, 0))
    felder = [("api", PIN_API, "string"), ("jobs", shop.jobs, "string"), ("slug", "", "string"),
              ("board", "", "string"), ("titelbild_sekunde", 3, "number"), ("mit_link", False, "boolean")]
    e = w.knoten("Einstellungen", "n8n-nodes-base.set", 3.4, (220, 0), {
        "mode": "manual",
        "assignments": {"assignments": [
            {"id": str(uuid.uuid5(NS, f"{w.name}/feld/{n}")), "name": n, "value": v, "type": t} for n, v, t in felder]},
        "options": {},
    }, notes="slug: Ordner unter jobs/pinterest/ (Video + seo.json). board: Name; leer = erstes Board. "
             "api: Sandbox für Trial, nach dem Upgrade https://api.pinterest.com/v5. "
             "mit_link: in der Sandbox lehnt Pinterest Pins mit Link ab (Test 17.12.2026), nach dem Upgrade auf true")
    gm = w.knoten("Gepostet-Marke lesen", "n8n-nodes-base.readWriteFile", 1, (440, 0), {
        "fileSelector": f"={JOBS_AUSDRUCK}/pinterest/{{{{ $json.slug }}}}/gepostet.json",
        "options": {"dataPropertyName": "data"}}, alwaysOutputData=True)
    dv = w.knoten("Doppelt verhindern", "n8n-nodes-base.code", 2, (660, 0), code("doppelt_verhindern.js"))
    sl = datei_lesen(w, "Seo lesen", f"={JOBS_AUSDRUCK}/pinterest/{{{{ $('Einstellungen').first().json.slug }}}}/seo.json",
                     (880, 0))
    sx = json_auspacken(w, "Seo auspacken", (1100, 0))
    pv = w.knoten("Pin vorbereiten", "n8n-nodes-base.code", 2, (1320, 0), code("pin_vorbereiten.js"))
    bl = pin_anfrage(w, "Boards laden", "GET", "/boards?page_size=100", (1540, 0))
    bw = w.knoten("Board wählen", "n8n-nodes-base.code", 2, (1760, 0), code("board_waehlen.js"))
    bq = wenn(w, "Board vorhanden?", "={{ $json.hat_board }}", (1980, 0))
    bt = pin_anfrage(w, "Testboard anlegen", "POST", "/boards", (2200, 120),
                     "={{ JSON.stringify({ name: $('Board wählen').first().json.board_name, privacy: 'SECRET' }) }}")
    bf = w.knoten("Board festlegen", "n8n-nodes-base.code", 2, (2420, 0), code("board_festlegen.js"))
    ma = pin_anfrage(w, "Medien anmelden", "POST", "/media", (2640, 0), "={{ JSON.stringify({ media_type: 'video' }) }}")
    up = w.knoten("Upload prüfen", "n8n-nodes-base.code", 2, (2860, 0), code("upload_pruefen.js"))
    vl = datei_lesen(w, "Video lesen", f"={PIN_ORDNER}/{{{{ $('Pin vorbereiten').first().json.video }}}}", (3080, 0))
    felder_upload = [{"name": k, "value": f"={{{{ $('Medien anmelden').first().json.upload_parameters['{k}'] }}}}"}
                     for k in PIN_UPLOAD_FELDER]
    felder_upload.append({"parameterType": "formBinaryData", "name": "file", "inputDataFieldName": "data"})
    vh = w.knoten("Video hochladen", "n8n-nodes-base.httpRequest", 4.2, (3300, 0), {
        "method": "POST", "url": "={{ $('Medien anmelden').first().json.upload_url }}",
        "sendBody": True, "contentType": "multipart-form-data",
        "bodyParameters": {"parameters": felder_upload}, "options": {"timeout": 300000}},
        notes="Formular für den Speicher von Pinterest, ohne eigene Zugangsdaten; die Datei muss das letzte Feld sein")
    wa = w.knoten("Warten", "n8n-nodes-base.wait", 1.1, (3520, 0), {"amount": 10},
                  webhookId=str(uuid.uuid5(NS, f"{w.name}/wait")))
    sa = pin_anfrage(w, "Status abfragen", "GET", "/media/{{ $('Upload prüfen').first().json.media_id }}", (3740, 0))
    sp = w.knoten("Status prüfen", "n8n-nodes-base.code", 2, (3960, 0), code("status_pruefen.js"))
    sf = wenn(w, "Video fertig?", "={{ $json.fertig }}", (4180, 0))
    pa = pin_anfrage(w, "Pin anlegen", "POST", "/pins", (4400, 0),
                     "={{ JSON.stringify({ board_id: $('Board festlegen').first().json.board_id, "
                     "title: $('Pin vorbereiten').first().json.titel, "
                     "description: $('Pin vorbereiten').first().json.beschreibung, "
                     "...($('Einstellungen').first().json.mit_link ? { link: $('Pin vorbereiten').first().json.link } : {}), "
                     "alt_text: $('Pin vorbereiten').first().json.alt_text, "
                     "media_source: { source_type: 'video_id', media_id: $('Upload prüfen').first().json.media_id, "
                     "cover_image_key_frame_time: Number($('Einstellungen').first().json.titelbild_sekunde) } }) }}")
    pe = w.knoten("gepostet.json bauen", "n8n-nodes-base.code", 2, (4620, 0), code("pin_ergebnis.js"))
    ps = datei_schreiben(w, "gepostet.json schreiben", "={{ $json.pfad }}", (4840, 0))
    w.kette(h, e, gm, dv, sl, sx, pv, bl, bw, bq)
    w.verbinde(bq, bf, 0)
    w.verbinde(bq, bt, 1)
    w.kette(bt, bf)
    w.kette(bf, ma, up, vl, vh, wa, sa, sp, sf)
    w.verbinde(sf, pa, 0)
    w.verbinde(sf, wa, 1)
    w.kette(pa, pe, ps)
    return w.json()


# --- Workflow 4: Facebook posten (Phase 7) -------------------------------------
FB_VERSION = "v27.0"   # Graph API, Stand Meta-Doku „Reels Publishing“ (25.12.2026)
FB_CRON = "10 18 * * *"   # 18:10 MEZ (Vorschlag, englische Zielgruppe)


def fb_anfrage(w: Workflow, shop: Shop, name: str, methode: str, url: str, pos, body: str | None = None,
               extra: dict | None = None) -> str:
    """Anfrage mit dem Seiten-Token aus dem Credential „Header Auth“ (Authorization: OAuth …); nie im Repo."""
    p = {"method": methode, "url": url, "authentication": "genericCredentialType", "genericAuthType": "httpHeaderAuth",
         "options": {"timeout": 300000}}
    if body:
        p.update({"sendBody": True, "specifyBody": "json", "jsonBody": body})
    p.update(extra or {})
    return w.knoten(name, "n8n-nodes-base.httpRequest", 4.2, pos, p, notes=f"Zugangsdaten: Facebook {shop.name} – Seite")


def facebook(shop: Shop, cron: str) -> dict:
    """Höchstens ein freigegebenes Reel je Tag auf die Facebook-Seite. Ablauf: start → Upload → finish → Status."""
    w = Workflow(f"Shop {shop.name} – Facebook posten")
    z, h = ausloeser(w, cron)
    e = einstellungen(w, shop, 1, extra=(("page_id", "", "string"), ("video_state", "DRAFT", "string")))
    w.verbinde(z, e)
    w.verbinde(h, e)
    fd = datei_lesen(w, "Freigabe-Datei", f"={JOBS_AUSDRUCK}/facebook/freigabe.txt", (440, 100))
    fl = w.knoten("Freigabe lesen", "n8n-nodes-base.extractFromFile", 1, (660, 100),
                  {"operation": "text", "binaryPropertyName": "data", "options": {}})
    gd = datei_lesen(w, "Gepostet-Dateien", f"={JOBS_AUSDRUCK}/facebook/gepostet/*.json", (880, 100))
    gl = json_auspacken(w, "Gepostet lesen", (1100, 100))
    gb = w.knoten("Gepostet bündeln", "n8n-nodes-base.code", 2, (1320, 100),
                  {"jsCode": "return [{ json: { anzahl: $input.all().length } }];"})
    ed = datei_lesen(w, "Entwurf-Dateien", f"={JOBS_AUSDRUCK}/facebook/entwurf/*/post.json", (1540, 100))
    el = json_auspacken(w, "Entwürfe lesen", (1760, 100))
    pw = w.knoten("Post wählen", "n8n-nodes-base.code", 2, (1980, 100), code("facebook_waehlen.js"),
                  notes="Nur Artikel aus freigabe.txt, höchstens einer je Tag; sonst endet der Lauf ohne Fehler")
    basis = f"=https://graph.facebook.com/{FB_VERSION}/{{{{ $('Einstellungen').first().json.page_id }}}}/video_reels"
    st = fb_anfrage(w, shop, "Upload anmelden", "POST", basis, (2200, 100),
                    body='={{ JSON.stringify({ upload_phase: "start" }) }}')
    up = w.knoten("Upload prüfen", "n8n-nodes-base.code", 2, (2420, 100), code("facebook_upload.js"))
    vl = datei_lesen(w, "Video lesen", "={{ $('Post wählen').first().json.ordner }}/{{ $('Post wählen').first().json.video }}",
                     (2640, 100))
    gr = w.knoten("Größe bestimmen", "n8n-nodes-base.code", 2, (2860, 100), code("facebook_groesse.js"))
    vh = fb_anfrage(w, shop, "Video hochladen", "POST", "={{ $('Upload prüfen').first().json.upload_url }}", (3080, 100),
                    extra={"sendHeaders": True, "headerParameters": {"parameters": [
                        {"name": "offset", "value": "0"}, {"name": "file_size", "value": "={{ $json.bytes }}"}]},
                        "sendBody": True, "contentType": "binaryData", "inputDataFieldName": "data"})
    fi = fb_anfrage(w, shop, "Reel abschließen", "POST", basis, (3300, 100), body=(
        "={{ JSON.stringify({ upload_phase: 'finish', video_id: $('Upload prüfen').first().json.video_id, "
        "video_state: $('Einstellungen').first().json.video_state, "
        "description: $('Post wählen').first().json.text }) }}"))
    gp = w.knoten("gepostet bauen", "n8n-nodes-base.code", 2, (3520, 100), code("facebook_gepostet.js"))
    gs = datei_schreiben(w, "gepostet schreiben", "={{ $json.pfad }}", (3740, 100))
    wa = w.knoten("Verarbeitung abwarten", "n8n-nodes-base.wait", 1.1, (3960, 100), {"amount": 15},
                  webhookId=str(uuid.uuid5(NS, f"{w.name}/wait")))
    sa = fb_anfrage(w, shop, "Status abfragen", "GET",
                    f"=https://graph.facebook.com/{FB_VERSION}/{{{{ $('Upload prüfen').first().json.video_id }}}}?fields=status",
                    (4180, 100))
    sp = w.knoten("Status auswerten", "n8n-nodes-base.code", 2, (4400, 100), code("facebook_status.js"))
    fe = wenn(w, "Fertig?", "={{ $json.fertig }}", (4620, 100))
    w.kette(e, fd, fl, gd, gl, gb, ed, el, pw, st, up, vl, gr, vh, fi, gp, gs, wa, sa, sp, fe)
    w.verbinde(fe, wa, 1)      # noch nicht fertig: nach 15 s erneut prüfen
    return w.json()


def bauen() -> dict[str, str]:
    aus = {}
    for shop in SHOPS:
        for name, f in zip(shop.dateien, (abgleich, galerie)):
            aus[name] = json.dumps(f(shop), ensure_ascii=False, indent=2) + "\n"
    for shop, cron, name in PIN_SHOPS:
        aus[name] = json.dumps(pinterest(shop, cron), ensure_ascii=False, indent=2) + "\n"
    elfenidee = next(s for s in SHOPS if s.name == "elfenidee")
    aus["pinterest-test-elfenidee.json"] = json.dumps(pinterest_test(elfenidee), ensure_ascii=False, indent=2) + "\n"
    aus["facebook-posten-elvesideas.json"] = json.dumps(facebook(SHOPS[0], FB_CRON), ensure_ascii=False, indent=2) + "\n"
    return aus


def main() -> int:
    ziel = HIER / "workflows"
    ziel.mkdir(exist_ok=True)
    for name, inhalt in bauen().items():
        (ziel / name).write_text(inhalt, encoding="utf-8")
        print("gebaut:", ziel / name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
