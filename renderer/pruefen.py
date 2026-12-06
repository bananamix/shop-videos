"""Stichprobe: alle Vorlagen gegen viele Artikel prüfen, ohne zu rendern.

Aufruf:
  python -m renderer.pruefen produkte.json [weitere.json …] [--shop elvesideas] [--datum JJJJ-MM-TT] [--anzahl 20]

Eingabe sind Antworten der öffentlichen Store API (/wp-json/wc/store/v1/products?per_page=100&page=N),
als Liste oder einzelnes Produkt. Das Werkzeug lädt nichts und veröffentlicht nichts.

Je Vorlage werden die Artikel geprüft, zu denen sie passt (Tags/Kategorien, Monat egal), höchstens --anzahl.
Ergebnis (Markdown): je Vorlage Anzahl ok/Fehler, dann die Fehler und alle erzeugten Texte zum Ansehen.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

from .daten import Produkt
from .vorlagen import Vorlage, VorlagenFehler, alle_vorlagen, caption, texte

WURZEL = Path(__file__).resolve().parent.parent


def produkte_laden(dateien: list[Path]) -> list[Produkt]:
    produkte: dict[int, Produkt] = {}
    for f in dateien:
        daten = json.loads(Path(f).read_text(encoding="utf-8"))
        for d in daten if isinstance(daten, list) else [daten]:
            produkte.setdefault(d["id"], Produkt.aus_store_api(d))
    return list(produkte.values())


def pruefe(vorlage: Vorlage, produkt: Produkt, stil: dict) -> tuple[dict[str, list[str]] | None, str]:
    """(Texte, "") wenn alles passt, sonst (None, Fehlertext)."""
    werte = produkt.platzhalter(stil)
    try:
        t = texte(vorlage, werte)
        if "reel" in vorlage.verwendung and vorlage.caption:
            caption(vorlage, werte)
        return t, ""
    except VorlagenFehler as e:
        return None, str(e)


def bericht(vorlagen: list[Vorlage], produkte: list[Produkt], stil: dict, anzahl: int) -> tuple[str, int]:
    zeilen = ["# Stichprobe Vorlagen", "",
              f"{len(produkte)} Artikel, höchstens {anzahl} je Vorlage (passend nach Tags/Kategorien, Monat egal).", "",
              "| Vorlage | geprüft | ok | Fehler |", "|---|---|---|---|"]
    details = []
    fehler_gesamt = 0
    for v in vorlagen:
        passend = [p for p in produkte if v.passt_inhaltlich(p)][:anzahl]
        ok, fehler, beispiele = 0, [], []
        for p in passend:
            t, f = pruefe(v, p, stil)
            if t is None:
                fehler.append(f"- `{p.slug}`: {f}")
            else:
                ok += 1
                info = " · ".join(f"„{z}“" for z in t.get("info", []))
                beispiele.append(f"| `{p.slug}` | {' / '.join(t.get('hook', []))} | {info} |")
        fehler_gesamt += len(fehler)
        zeilen.append(f"| {v.name} | {len(passend)} | {ok} | {len(fehler)} |")
        details += ["", f"## {v.name}", ""] + (fehler or ["Keine Fehler."])
        if beispiele:
            details += ["", "| Artikel | Hook | Info-Zeilen |", "|---|---|---|"] + beispiele
    return "\n".join(zeilen + details) + "\n", fehler_gesamt


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dateien", nargs="+", type=Path)
    ap.add_argument("--shop", default="elvesideas")
    ap.add_argument("--anzahl", type=int, default=20)
    a = ap.parse_args(argv)
    stil = yaml.safe_load((WURZEL / "stil" / a.shop / "stil.yml").read_text(encoding="utf-8"))
    text, fehler = bericht(alle_vorlagen(WURZEL / "vorlagen" / a.shop), produkte_laden(a.dateien), stil, a.anzahl)
    print(text)
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
