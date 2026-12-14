"""Namensprobe: Passt ein Ordner- oder Dateiname der Originale zum Artikel? (Clemens, 14.12.2026)

Die Zuordnung geht über die Artikelnummer im Namen. In der OneDrive-Ablage sind Nummern aber teils doppelt vergeben:
`5249-Buch-offen-1010` und `6044-SA-Bitcoin1010/5249-BitcoinSet1010` tragen dieselbe Nummer; das Video von
„Buch offen“ zeigte deshalb das Bitcoin-Set (Animation und Foto). Die Namensprobe vergleicht die Wörter im Pfad
(ohne Jahresordner und allgemeine Wörter wie „Stickdatei“) mit den Wörtern des Slugs:

  passt      ein Wort (ab 4 Buchstaben) des einen steckt im anderen („christbaum“ in „Christbaumkugeln-Set“)
  fremd      kein gemeinsames Wort

Regel: Hat ein Artikel Dateien, deren Pfad passt, fallen die fremden weg (ZIP, Fotos, Videos). Passt keine (zum
Beispiel englische Slugs bei elvesideas und deutsche Ordner), bleibt alles wie bisher. Mit `streng` (elfenidee,
renderer.medien --namen-streng) ist eine ZIP, deren Pfad nicht zum Artikel passt, ein Fehler: Dann muss
`stick_zip` in auftraege/<shop>/<slug>.yml stehen, sonst entsteht kein Video im neuen Stil.

Übersicht für alle Artikel: python -m renderer.namen <liste.json> <originale>
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

JAHR = re.compile(r"^(?:Elfenidee-Shop-)?(19|20)\d\d$", re.IGNORECASE)
UMLAUTE = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})
ALLGEMEIN = {
    "elfenidee", "elvesideas", "shop", "aktuell", "veroeffentlicht", "freebies", "freebie", "photoshop",
    "stickdatei", "stickdateien", "stickmuster", "embroidery", "machine", "design", "designs", "file", "files",
    "fotos", "foto", "bilder", "bild", "video", "videos", "final", "neu", "alt", "kopie", "copy", "groesse",
    "groessen", "rahmen", "stickrahmen", "set", "sets", "mit", "und", "fuer", "der", "die", "das", "the", "and",
    "for", "with", "dateien", "datei", "zip",
}


def woerter(text: str) -> list[str]:
    """Wörter aus Buchstaben, klein, Umlaute ausgeschrieben; Zahlen trennen („BitcoinSet1010“ → bitcoinset)."""
    text = text.lower().translate(UMLAUTE)
    return [w for w in re.findall(r"[a-z]+", text) if len(w) >= 4 and w not in ALLGEMEIN]


def passt(rel_pfad: str, slug: str) -> bool:
    teile = [t for t in Path(rel_pfad).parts if not JAHR.match(t)]
    teile[-1] = Path(teile[-1]).stem if teile else ""
    pfad_w = [w for t in teile for w in woerter(t)]
    slug_w = woerter(slug)
    pfad_j, slug_j = "".join(pfad_w), "".join(slug_w)
    return any(w in slug_j for w in pfad_w) or any(w in pfad_j for w in slug_w)


def nach_namen(pfade: list[str], slug: str) -> list[str]:
    """Nur die passenden Pfade, wenn es welche gibt; sonst alle (Reihenfolge bleibt)."""
    gut = [p for p in pfade if passt(p, slug)]
    return gut or list(pfade)


def fremde(pfade: list[str], slug: str) -> set[str]:
    """Pfade, die wegfallen, weil andere Pfade des Artikels zum Namen passen."""
    return set(pfade) - set(nach_namen(pfade, slug))


def uebersicht(liste: dict, originale: Path) -> str:
    from .zuordnung import gewaehlte_zip
    zeilen_zip, zeilen_fremd, fehler = [], [], []
    for slug in sorted(liste.get("artikel", {}) | liste.get("stickdateien", {})):
        info = liste.get("artikel", {}).get(slug, {})
        try:
            z = gewaehlte_zip(liste, slug, originale)
        except Exception as e:  # noqa: BLE001
            fehler.append(f"- {slug}: {e}")
            continue
        if z and not passt(z, slug):
            zeilen_zip.append(f"- {slug}: {z}")
        weg = fremde(info.get("bilder", []) + info.get("videos", []), slug)
        if weg:
            ordner = sorted({str(Path(p).parent) for p in weg})
            zeilen_fremd.append(f"- {slug}: {len(weg)} Dateien aus {', '.join(ordner)}")
    teile = ["# Namensprobe", "",
             f"## ZIP passt nicht zum Namen ({len(zeilen_zip)}): stick_zip im Auftrag setzen oder bestätigen", "",
             *zeilen_zip, "",
             f"## Fotos/Videos aus fremd benannten Ordnern, fallen weg ({len(zeilen_fremd)})", "", *zeilen_fremd]
    if fehler:
        teile += ["", f"## Fehler ({len(fehler)})", "", *fehler]
    return "\n".join(teile) + "\n"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("liste", type=Path, help="JSON von renderer.zuordnung")
    p.add_argument("originale", type=Path)
    a = p.parse_args(argv)
    print(uebersicht(json.loads(a.liste.read_text(encoding="utf-8")), a.originale), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
