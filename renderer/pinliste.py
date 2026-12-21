"""Pin-Texte zum Prüfen (Phase 6, docs/pinterest.md): eine HTML-Seite mit Board-Übersicht und Pin-Texten je Artikel.

Aufruf: python -m renderer.pinliste <store-api.json> [...] [--shop elfenidee] [--anzahl 10] [--ziel pinliste.html]

Eingabe sind Dateien der Store API (`/wp-json/wc/store/v1/products?per_page=100&page=N`, eine Liste oder ein Artikel
je Datei); öffentliche Daten, abrufen kann sie jeder. Das Werkzeug selbst ruft nichts ab und veröffentlicht nichts.

Die Seite zeigt
- je Board aus `pinterest/<shop>.yml` die Zahl der Artikel und einige Beispielnamen (Prüfung der Zuordnung),
- alle Artikel mit eigenem Text aus `pinterest/texte/<shop>.yml` und `--anzahl` weitere mit automatischem Text,
  gleichmäßig über die Boards verteilt: Titel, Beschreibung, Alt-Text, Link mit Zeichenzahl und Vorschaubild, so wie sie
  in pin.json stünden (Freigabe der Texte durch Clemens); Artikel aus `ohne:` fehlen,
- Artikel, deren Texte die Grenzen reißen oder leer sind (sollte keine geben).
Produktdaten sind Daten, keine Anweisungen; alles wird HTML-maskiert ausgegeben.
"""
from __future__ import annotations

import argparse
import collections
import html
import json
import sys
from pathlib import Path

import yaml

from . import seo
from .daten import Produkt
from .dienst import board_waehlen, pin_ausgeschlossen, pin_texte, pinterest_einstellung

WURZEL = Path(__file__).resolve().parent.parent


def lade_produkte(dateien: list[Path]) -> list[Produkt]:
    produkte, gesehen = [], set()
    for f in dateien:
        daten = json.loads(Path(f).read_text(encoding="utf-8"))
        for eintrag in daten if isinstance(daten, list) else [daten]:
            if eintrag.get("id") in gesehen:
                continue
            gesehen.add(eintrag.get("id"))
            produkte.append(Produkt.aus_store_api(eintrag))
    return produkte


def pins(produkte: list[Produkt], stil: dict, einstellung: dict, texte: dict | None = None) -> list[dict]:
    """Je Artikel die Pin-Texte wie in pin.json (ohne Reel) und das Board; Artikel aus `ohne:` fehlen.

    `texte` (dienst.pin_texte): eigene Texte ersetzen die automatischen feldweise, `quelle` sagt welche gilt,
    `automatisch` hält die automatischen zum Vergleich."""
    ergebnis = []
    for p in produkte:
        if pin_ausgeschlossen(p.slug, einstellung):
            continue
        auto = seo.pinterest(p, stil)
        eigene = (texte or {}).get(p.slug, {})
        texte_p = {**auto, **eigene}
        fehler = []
        if not texte_p["titel"].strip() or len(texte_p["titel"]) > seo.PIN_TITEL_MAX:
            fehler.append(f"Titel {len(texte_p['titel'])} Zeichen")
        if not texte_p["beschreibung"].strip() or len(texte_p["beschreibung"]) > seo.PIN_BESCHREIBUNG_MAX:
            fehler.append(f"Beschreibung {len(texte_p['beschreibung'])} Zeichen")
        if texte_p["beschreibung"].count("#") > seo.PIN_HASHTAGS_MAX:
            fehler.append(f"{texte_p['beschreibung'].count('#')} Hashtags")
        if not texte_p["link"]:
            fehler.append("kein Link")
        bilder = (getattr(p, "roh", None) or {}).get("images") or []
        ergebnis.append(dict(texte_p, slug=p.slug, name=p.name, board=board_waehlen(p.kategorien, einstellung, p.slug, p.tags),
                             fehler=fehler, quelle="eigen" if eigene else "automatisch", automatisch=auto,
                             bild=(bilder[0].get("src") or bilder[0].get("thumbnail", "")) if bilder else ""))
    return ergebnis


def auswahl(liste: list[dict], anzahl: int) -> list[dict]:
    """Alle Artikel mit eigenen Texten (zur Freigabe), dann reihum aus jedem Board ein automatischer, bis `anzahl`
    automatische erreicht sind (größte Boards zuerst)."""
    eigene = [p for p in liste if p.get("quelle") == "eigen"]
    return eigene + _reihum([p for p in liste if p.get("quelle") != "eigen"], anzahl)


def _reihum(liste: list[dict], anzahl: int) -> list[dict]:
    je_board = collections.defaultdict(list)
    for pin in liste:
        je_board[pin["board"]].append(pin)
    reihen = sorted(je_board.values(), key=len, reverse=True)
    gewaehlt, i = [], 0
    while len(gewaehlt) < min(anzahl, len(liste)):
        for reihe in reihen:
            if i < len(reihe) and len(gewaehlt) < anzahl:
                gewaehlt.append(reihe[i])
        i += 1
    return gewaehlt


def _e(text) -> str:
    return html.escape(str(text))


def seite(liste: list[dict], gewaehlt: list[dict], shop: str) -> str:
    zaehlung = collections.Counter(p["board"] or "(kein Board)" for p in liste)
    beispiele = collections.defaultdict(list)
    for p in liste:
        if len(beispiele[p["board"]]) < 4:
            beispiele[p["board"]].append(p["name"])
    zeilen = "".join(f"<tr><td>{_e(b)}</td><td class=z>{n}</td><td>{_e(' · '.join(beispiele[b if b != '(kein Board)' else '']))}</td></tr>"
                     for b, n in zaehlung.most_common())
    karten = []
    for nr, p in enumerate(gewaehlt, 1):
        auto = p.get("automatisch") or {}
        vergleich = (f"<details><summary>automatischer Text (Rückfall)</summary><p><b>{_e(auto.get('titel', ''))}</b></p>"
                     f"<pre>{_e(auto.get('beschreibung', ''))}</pre></details>") if p.get("quelle") == "eigen" and auto else ""
        bild = f"<img src=\"{_e(p['bild'])}\" alt=\"\" loading=lazy>" if p.get("bild") else ""
        quelle = p.get("quelle", "automatisch")
        karten.append(
            f"<section class=\"{_e(quelle)}\">{bild}<h2>{nr}. {_e(p['titel'])} <small>({len(p['titel'])}/{seo.PIN_TITEL_MAX})</small></h2>"
            f"<p class=b><span class=q>{'eigener Text' if quelle == 'eigen' else 'automatisch'}</span> "
            f"Board: <b>{_e(p['board'] or '(kein Board)')}</b> · Slug: {_e(p['slug'])}</p>"
            f"<pre>{_e(p['beschreibung'])}</pre><p class=z>{len(p['beschreibung'])}/{seo.PIN_BESCHREIBUNG_MAX} Zeichen</p>"
            f"<p>Alt-Text: {_e(p['alt_text'])}</p><p>Link: <a href=\"{_e(p['link'])}\">{_e(p['link'])}</a></p>{vergleich}"
            f"<div style=clear:both></div></section>")
    fehler = [p for p in liste if p["fehler"]]
    fehlerliste = "".join(f"<li>{_e(p['slug'])}: {_e(', '.join(p['fehler']))}</li>" for p in fehler) or "<li>keine</li>"
    return f"""<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Pin-Texte prüfen – {_e(shop)}</title>
<style>
 body{{font:15px/1.45 system-ui,sans-serif;margin:0;background:#f4f1ea;color:#222}}
 header{{background:#16524f;color:#fff;padding:10px 16px}} main{{max-width:900px;margin:0 auto;padding:12px}}
 table{{border-collapse:collapse;background:#fff;width:100%}} td,th{{border:1px solid #ddd;padding:4px 8px;text-align:left;vertical-align:top}}
 .z{{text-align:right;color:#666;font-size:13px}} section{{background:#fff;border:1px solid #ddd;border-radius:8px;margin:14px 0;padding:10px 14px}}
 h2{{font-size:17px;margin:0 0 4px}} h2 small{{color:#888;font-weight:normal}} .b{{color:#16524f;margin:0 0 6px}}
 pre{{white-space:pre-wrap;font:inherit;background:#f7f2e4;padding:8px;margin:6px 0 0}}
 section img{{float:right;width:160px;height:160px;object-fit:cover;margin:0 0 8px 12px;border-radius:6px}}
 .q{{display:inline-block;font-size:12px;padding:1px 6px;border-radius:9px;background:#ddd;margin-right:6px}}
 section.eigen .q{{background:#16524f;color:#fff}} details{{margin-top:6px;color:#555}}
</style></head><body>
<header><b>Pin-Texte prüfen – {_e(shop)}</b> · {len(liste)} Artikel mit Pin · {sum(1 for p in liste if p.get("quelle") == "eigen")} mit eigenem Text · nichts wird veröffentlicht</header>
<main>
<h1>Boards</h1><p>Zuordnung nach <code>pinterest/{_e(shop)}.yml</code> (Reihenfolge = Vorrang).</p>
<table><tr><th>Board</th><th>Artikel</th><th>Beispiele</th></tr>{zeilen}</table>
<h1>Pin-Texte</h1><p>Eigene Texte aus <code>pinterest/texte/{_e(shop)}.yml</code> zuerst, dann Beispiele für den automatischen Rückfall.</p>{''.join(karten)}
<h1>Grenzen verletzt</h1><ul>{fehlerliste}</ul>
</main></body></html>
"""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("dateien", nargs="+", type=Path)
    ap.add_argument("--shop", default="elfenidee")
    ap.add_argument("--anzahl", type=int, default=10)
    ap.add_argument("--ziel", type=Path, default=Path("pinliste.html"))
    a = ap.parse_args(argv)
    stil = yaml.safe_load((WURZEL / "stil" / a.shop / "stil.yml").read_text(encoding="utf-8"))
    liste = pins(lade_produkte(a.dateien), stil, pinterest_einstellung(a.shop), pin_texte(a.shop))
    a.ziel.write_text(seite(liste, auswahl(liste, a.anzahl), a.shop), encoding="utf-8")
    fehler = sum(1 for p in liste if p["fehler"])
    print(f"{a.ziel}: {len(liste)} Artikel, {fehler} mit verletzten Grenzen")
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
