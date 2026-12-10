"""Zuordnungsliste: Artikelnummer -> Ordner -> Originaldateien (Phase 5, Konzept 3.1a).

Aufruf: python -m renderer.zuordnung <originale> <artikelverzeichnis> [--json liste.json] [--md liste.md]

<originale>: Wurzel der Originale (Ordner je Erstellungsjahr, darin Unterordner mit Artikelnummer im Namen).
<artikelverzeichnis>: Ordner mit je einem Unterordner pro Artikel und produkt.json (wie beispiele/).

Regeln:
- Der Ordnername ist die Hauptzuordnung, der Dateiname nur ein Hinweis (widerspricht er dem Ordner, wird das gemeldet).
- Doppelte erkennt die Prüfsumme (SHA-256), nicht der Name. Je Gruppe gilt die erste Datei (Pfad sortiert) als Original.
- Liest nur, verändert nichts, schreibt nur die Berichte.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

BILD = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".heic"}
VIDEO = {".mp4", ".mov", ".m4v", ".webm", ".avi", ".mkv"}
JAHR = re.compile(r"^(19|20)\d\d$")


def artikelnummern(artikel: Path) -> tuple[dict[str, str], list[str]]:
    """{nummer: slug} aus den produkt.json; Nummer = sku, sonst Produkt-ID. Zweiter Wert: Artikel ohne sku."""
    nummern: dict[str, str] = {}
    ohne_sku: list[str] = []
    for datei in sorted(artikel.glob("*/produkt.json")):
        daten = json.loads(datei.read_text(encoding="utf-8"))
        sku = str(daten.get("sku") or "").strip()
        if not sku:
            ohne_sku.append(daten["slug"])
        nummer = sku or str(daten["id"])
        nummern.setdefault(nummer, daten["slug"])
    return nummern, ohne_sku


def _treffer(text: str, nummern: dict[str, str]) -> list[str]:
    """Artikelnummern, die als eigenes Zahl-/Wortstück im Text stehen (5432 passt nicht auf 54321)."""
    return [n for n in nummern if re.search(rf"(?<![0-9A-Za-z]){re.escape(n)}(?![0-9A-Za-z])", text)]


def _pruefsumme(pfad: Path) -> str:
    h = hashlib.sha256()
    with pfad.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def zuordnen(originale: Path, nummern: dict[str, str]) -> dict:
    medien = sorted(p for p in originale.rglob("*") if p.is_file() and p.suffix.lower() in BILD | VIDEO)
    artikel: dict[str, list[Path]] = defaultdict(list)
    ordner_ohne_artikel: set[str] = set()
    ohne_ordner: list[str] = []
    mehrdeutig: list[str] = []
    widerspruch: list[str] = []
    for datei in medien:
        teile = datei.relative_to(originale).parts[:-1]
        ordner = [t for t in teile if not JAHR.match(t)]
        gefunden: list[str] = []
        for t in ordner:  # tiefster passender Ordner gewinnt
            gefunden = _treffer(t, nummern) or gefunden
        rel = datei.relative_to(originale).as_posix()
        if not gefunden:
            if ordner:
                ordner_ohne_artikel.add("/".join(teile))
            else:
                ohne_ordner.append(rel)
            continue
        if len(gefunden) > 1:
            mehrdeutig.append(f"{rel}: Ordner passt auf {', '.join(sorted(gefunden))}")
            continue
        nummer = gefunden[0]
        hinweis = [n for n in _treffer(datei.stem, nummern) if n != nummer]
        if hinweis:
            widerspruch.append(f"{rel}: Dateiname nennt {', '.join(hinweis)}, Ordner {nummer}")
        artikel[nummer].append(datei)

    ergebnis: dict = {"artikel": {}, "doppelte": [], "artikel_ohne_originale": [],
                      "ordner_ohne_artikel": sorted(ordner_ohne_artikel), "dateien_ohne_ordner": ohne_ordner,
                      "mehrdeutig": mehrdeutig, "widerspruch_dateiname": widerspruch}
    for nummer, dateien in sorted(artikel.items()):
        nach_groesse: dict[int, list[Path]] = defaultdict(list)
        for d in dateien:
            nach_groesse[d.stat().st_size].append(d)
        gruppen: dict[str, list[Path]] = defaultdict(list)
        for gleich in nach_groesse.values():
            if len(gleich) > 1:
                for d in gleich:
                    gruppen[_pruefsumme(d)].append(d)
        doppelt = {d for g in gruppen.values() if len(g) > 1 for d in g[1:]}
        for g in gruppen.values():
            if len(g) > 1:
                ergebnis["doppelte"].append({"artikel": nummer,
                                             "dateien": [d.relative_to(originale).as_posix() for d in g]})
        rel = [d.relative_to(originale).as_posix() for d in dateien if d not in doppelt]
        ergebnis["artikel"][nummer] = {
            "slug": nummern[nummer],
            "bilder": [r for r in rel if Path(r).suffix.lower() in BILD],
            "videos": [r for r in rel if Path(r).suffix.lower() in VIDEO],
        }
    ergebnis["artikel_ohne_originale"] = sorted(n for n in nummern if n not in artikel)
    return ergebnis


def bericht(erg: dict, nummern: dict[str, str], ohne_sku: list[str]) -> str:
    z = [f"# Zuordnungsliste Originale", "",
         f"- Artikel im Shop: {len(nummern)}, davon mit Originalen: {len(erg['artikel'])}, ohne: {len(erg['artikel_ohne_originale'])}",
         f"- Doppelte Gruppen: {len(erg['doppelte'])}, Ordner ohne Artikel: {len(erg['ordner_ohne_artikel'])}, "
         f"Dateien ohne Artikelordner: {len(erg['dateien_ohne_ordner'])}",
         f"- Artikel ohne SKU im Shop (Zuordnung über Produkt-ID, wahrscheinlich ohne Treffer): {len(ohne_sku)}", ""]

    def abschnitt(titel: str, zeilen: list[str]) -> None:
        if zeilen:
            z.extend([f"## {titel}", ""] + [f"- {x}" for x in zeilen] + [""])

    z.extend(["## Artikel mit Originalen", "", "| Nr. | Artikel | Bilder | Videos |", "|---|---|---|---|"])
    z.extend(f"| {n} | {a['slug']} | {len(a['bilder'])} | {len(a['videos'])} |" for n, a in erg["artikel"].items())
    z.append("")
    abschnitt("Doppelte (gleiche Prüfsumme, die erste Datei gilt)",
              [f"{d['artikel']}: " + " = ".join(d["dateien"]) for d in erg["doppelte"]])
    abschnitt("Artikel ohne Originale (behalten das Video aus den Shop-Bildern)",
              [f"{n} ({nummern[n]})" for n in erg["artikel_ohne_originale"]])
    abschnitt("Ordner ohne passenden Artikel", erg["ordner_ohne_artikel"])
    abschnitt("Dateien ohne Artikelordner", erg["dateien_ohne_ordner"])
    abschnitt("Mehrdeutige Ordner", erg["mehrdeutig"])
    abschnitt("Dateiname widerspricht Ordner", erg["widerspruch_dateiname"])
    abschnitt("Artikel ohne SKU im Shop", ohne_sku)
    return "\n".join(z)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("originale", type=Path)
    p.add_argument("artikel", type=Path)
    p.add_argument("--json", type=Path)
    p.add_argument("--md", type=Path)
    a = p.parse_args(argv)
    nummern, ohne_sku = artikelnummern(a.artikel)
    erg = zuordnen(a.originale, nummern)
    text = bericht(erg, nummern, ohne_sku)
    if a.json:
        a.json.write_text(json.dumps(erg, indent=1, ensure_ascii=False), encoding="utf-8")
    if a.md:
        a.md.write_text(text, encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
