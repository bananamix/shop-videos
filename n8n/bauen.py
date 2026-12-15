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


def code(datei: str, je_item: bool = False) -> dict:
    p = {"jsCode": (HIER / "src" / datei).read_text(encoding="utf-8")}
    if je_item:
        p["mode"] = "runOnceForEachItem"
    return p


class Workflow:
    def __init__(self, name: str):
        self.name = name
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


def einstellungen(w: Workflow, shop: Shop, anzahl: int, pos=(220, 100)) -> str:
    felder = [("shop", shop.url, "string"), ("jobs", shop.jobs, "string"), ("anzahl", anzahl, "number"),
              ("start", "={{ $now.toISO() }}", "string")]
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


def bauen() -> dict[str, str]:
    aus = {}
    for shop in SHOPS:
        for name, f in zip(shop.dateien, (abgleich, galerie)):
            aus[name] = json.dumps(f(shop), ensure_ascii=False, indent=2) + "\n"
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
