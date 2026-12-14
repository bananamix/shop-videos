"""Herkunftsprobe: Gehört eine Originaldatei wirklich zum Artikel? (Clemens, 14.12.2026)

Die Zuordnung geht über die Artikelnummer im tiefsten Ordner. In der OneDrive-Ablage sind Nummern aber teils doppelt
vergeben: `6044-SA-Bitcoin1010/5249-BitcoinSet1010` trägt dieselbe Nummer 5249 wie `5249-Buch-offen-1010`; das Video
von „Buch offen“ zeigte deshalb das Bitcoin-Set (Animation und Foto). Zwei Proben:

  Nummer (entscheidet)  Ein Ordner im Pfad beginnt mit einer Nummer, die nicht zum Artikel gehört (6044 bei „Buch
                        offen“), und kein Wort des Pfads passt zum Slug; oder ein Ordner ist als „ALT“ markiert („5463-Erntedank-16x26 (ALT!! Neu=5747)“). Solche Pfade
                        fallen weg: ZIPs, Fotos, Videos, Motivwahl; mit „ALT“ markierte nur, wenn anderes übrig bleibt.
                        Mit `streng` (elfenidee, renderer.medien --namen-streng) ist eine solche ZIP ein Fehler, dann
                        muss `stick_zip` in auftraege/<shop>/<slug>.yml stehen.
  Name (nur Hinweis)    Kein Wort des Pfads passt zum Slug. Oft nur anders benannt („Happy-WoWa“ für
                        elfenkritzeleien-wohnwagen, „catset“ für drei-katzen-cartoon); deshalb nur zum Nachsehen in der
                        Übersicht und als Vorrang bei der ZIP-Wahl, nie ein Grund zum Weglassen. (Erste Fassung vom
                        selben Tag ließ nach dem Namen weg; die Übersicht aller 465 Artikel zeigte, dass dabei vor allem
                        eigene Fotos verloren gingen.)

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
    """Ein Wort (ab 4 Buchstaben) steckt im anderen, oder zwei Wörter beginnen gleich (ab 6 Buchstaben):
    „christbaeume“ passt zu „christbaeumchen“, „herbstblattranke“ zu „herbstgluehen“."""
    teile = [t for t in Path(rel_pfad).parts if not JAHR.match(t)]
    if teile:
        teile[-1] = Path(teile[-1]).stem
    pfad_w = [w for t in teile for w in woerter(t)]
    slug_w = woerter(slug)
    pfad_j, slug_j = "".join(pfad_w), "".join(slug_w)
    if any(w in slug_j for w in pfad_w) or any(w in pfad_j for w in slug_w):
        return True
    return any(len(_gemeinsam(a, b)) >= 6 for a in pfad_w for b in slug_w)


def _gemeinsam(a: str, b: str) -> str:
    n = 0
    while n < min(len(a), len(b)) and a[n] == b[n]:
        n += 1
    return a[:n]


ORDNERNUMMER = re.compile(r"^(\d{3,5})(?!\d)")
ALT = re.compile(r"\bALT\b")


def _basen(nummern: list[str] | set[str]) -> set[str]:
    return {str(n).split("-")[0] for n in nummern}


def fremd(rel_pfad: str, nummern: list[str] | set[str], slug: str | None = None) -> str | None:
    """Grund, warum der Pfad nicht zum Artikel gehört, sonst None. Ohne bekannte Nummern: keine Nummernprobe.
    Mit `slug` zählt eine fremde Nummer nur, wenn auch der Name des Pfads nicht zum Artikel passt."""
    eigene = _basen(nummern)
    ordner = [t for t in Path(rel_pfad).parts[:-1] if not JAHR.match(t)]
    if eigene and not (slug and passt(rel_pfad, slug)):
        for t in ordner:
            m = ORDNERNUMMER.match(t)
            if m and m.group(1) not in eigene:
                return f"Ordner mit fremder Nummer {m.group(1)}"
    if any(ALT.search(t) for t in ordner):
        return "als ALT markierter Ordner"
    return None


def eigene_pfade(pfade: list[str], nummern: list[str] | set[str], slug: str | None = None) -> list[str]:
    """Ohne Pfade aus Ordnern mit fremder Nummer; als ALT markierte nur, wenn anderes übrig bleibt."""
    ohne_nummer = [p for p in pfade if not (fremd(p, nummern, slug) or "").startswith("Ordner mit fremder")]
    ohne_alt = [p for p in ohne_nummer if fremd(p, nummern, slug) is None]
    return ohne_alt or ohne_nummer


def fremde(pfade: list[str], nummern: list[str] | set[str], slug: str | None = None) -> set[str]:
    return set(pfade) - set(eigene_pfade(pfade, nummern, slug))


def nach_namen(pfade: list[str], slug: str) -> list[str]:
    """Pfade, deren Name zum Artikel passt, vorn (nur Vorrang, nichts fällt weg)."""
    return sorted(pfade, key=lambda p: not passt(p, slug))


def uebersicht(liste: dict, originale: Path) -> str:
    from .zuordnung import gewaehlte_zip
    zip_fremd, zip_name, weg_zeilen, fehler = [], [], [], []
    for slug in sorted(liste.get("artikel", {}) | liste.get("stickdateien", {}) | liste.get("download_wahl", {})):
        info = liste.get("artikel", {}).get(slug, {})
        nummern = info.get("nummern", [])
        try:
            z = gewaehlte_zip(liste, slug, originale)
        except Exception as e:  # noqa: BLE001
            fehler.append(f"- {slug}: {e}")
            continue
        if z and z == liste.get("download_wahl", {}).get(slug):
            pass                                          # Download-Datei des Shops: gilt als richtig
        elif z and fremd(z, nummern, slug):
            zip_fremd.append(f"- {slug}: {z} ({fremd(z, nummern, slug)})")
        elif z and not passt(z, slug):
            zip_name.append(f"- {slug}: {z}")
        weg = fremde(info.get("bilder", []) + info.get("videos", []), nummern, slug)
        if weg:
            ordner = sorted({str(Path(p).parent) for p in weg})
            weg_zeilen.append(f"- {slug}: {len(weg)} Dateien aus {', '.join(ordner)}")
    teile = ["# Herkunftsprobe", "",
             f"## ZIP aus Ordner mit fremder Nummer oder ALT ({len(zip_fremd)}): ohne stick_zip kein Video (elfenidee)", "",
             *zip_fremd, "",
             f"## Fotos/Videos aus Ordnern mit fremder Nummer oder ALT, fallen weg ({len(weg_zeilen)})", "", *weg_zeilen, "",
             f"## Nur Hinweis: ZIP-Name passt nicht zum Slug ({len(zip_name)})", "", *zip_name]
    if fehler:
        teile += ["", f"## Fehler ({len(fehler)})", "", *fehler]
    return "\n".join(teile) + "\n"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("liste", type=Path, help="JSON von renderer.zuordnung")
    p.add_argument("originale", type=Path)
    a = p.parse_args(argv)
    from .zuordnung import liste_laden
    print(uebersicht(liste_laden(a.liste), a.originale), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
