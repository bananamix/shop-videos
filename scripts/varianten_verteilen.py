#!/usr/bin/env python3
"""Feste Stilvariante je Artikel verteilen (stil/<shop>/artikel_varianten.yml), Regel wie bei elvesideas (12.12.2026):

- jedes Template (stil/<shop>/varianten.yml) gleich oft, höchstens aufgerundet Artikel ÷ Templates
- Artikel einer Serie (gleiches erstes Wort im Slug nach Vorsilben wie „stickdatei“, „ith“, „fsl“) bekommen
  verschiedene Templates, solange es genug gibt
- reproduzierbar: gleiche Artikelliste → gleiche Zuordnung; vorhandene Einträge bleiben, wenn `--behalten`

Aufruf: python3 scripts/varianten_verteilen.py <shop> <store-api.json> [weitere.json …] [--behalten] > stil/<shop>/artikel_varianten.yml
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import yaml

WURZEL = Path(__file__).resolve().parent.parent
VORSILBEN = {"stickdatei", "stickdateien", "ith", "fsl", "set", "mini", "machine", "embroidery", "design"}


def serie(slug: str) -> str:
    teile = [t for t in slug.split("-") if t and not t.isdigit()]
    rest = [t for t in teile if t not in VORSILBEN]
    return (rest or teile or [slug])[0]


def verteilen(slugs: list[str], templates: list[str], fest: dict[str, str] | None = None) -> dict[str, str]:
    fest = {s: t for s, t in (fest or {}).items() if s in slugs and t in templates}
    grenze = math.ceil(len(slugs) / len(templates))
    zaehler = defaultdict(int)
    for t in fest.values():
        zaehler[t] += 1
    gruppen: dict[str, list[str]] = defaultdict(list)
    for s in sorted(slugs):
        gruppen[serie(s)].append(s)
    ergebnis = dict(fest)
    for name in sorted(gruppen, key=lambda g: (-len(gruppen[g]), g)):       # große Serien zuerst
        in_serie = {ergebnis[s] for s in gruppen[name] if s in ergebnis}
        for s in gruppen[name]:
            if s in ergebnis:
                continue
            if len(in_serie) >= len(templates):
                in_serie = set()
            def rang(t: str) -> tuple:
                h = hashlib.sha1(f"{s}/{t}".encode()).hexdigest()
                return (zaehler[t] >= grenze, t in in_serie, zaehler[t], h)
            t = min(templates, key=rang)
            ergebnis[s] = t
            zaehler[t] += 1
            in_serie.add(t)
    return ergebnis


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("shop")
    ap.add_argument("dateien", nargs="+", type=Path, help="Store-API-JSON (Listen von Produkten)")
    ap.add_argument("--behalten", action="store_true", help="vorhandene Einträge in artikel_varianten.yml behalten")
    a = ap.parse_args(argv)
    stil = WURZEL / "stil" / a.shop
    templates = [v["name"] for v in yaml.safe_load((stil / "varianten.yml").read_text(encoding="utf-8"))["varianten"]]
    slugs = sorted({p["slug"] for d in a.dateien for p in json.loads(d.read_text(encoding="utf-8"))})
    fest = {}
    if a.behalten and (stil / "artikel_varianten.yml").is_file():
        fest = yaml.safe_load((stil / "artikel_varianten.yml").read_text(encoding="utf-8")) or {}
    erg = verteilen(slugs, templates, fest)
    gruppen: dict[str, list[str]] = defaultdict(list)
    for s in sorted(erg):
        gruppen[serie(s)].append(s)
    print(f"# Jeder Artikel hat ein festes Template (Name aus varianten.yml): {len(erg)} Artikel von {a.shop}, "
          f"{len(templates)} Templates, jedes höchstens {math.ceil(len(erg) / len(templates))}-mal.")
    print("# Erzeugt mit scripts/varianten_verteilen.py (Regel wie elvesideas, 12.12.2026); Artikel einer Serie haben")
    print("# verschiedene Templates (Gruppen nur zur Übersicht). Neue Artikel ohne Eintrag: Wahl aus der Produkt-ID.")
    einzeln = []
    for name in sorted(gruppen):
        if len(gruppen[name]) == 1:
            einzeln += gruppen[name]
            continue
        print(f"\n# Serie {name}")
        for s in gruppen[name]:
            print(f"{s}: {erg[s]}")
    print("\n# Einzelne Artikel")
    for s in einzeln:
        print(f"{s}: {erg[s]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
