"""Zuordnungsliste: Artikelnummer -> Ordner -> Originaldateien (Phase 5, Konzept 3.1a).

Aufruf: python -m renderer.zuordnung <originale> <artikelverzeichnis> [--varianten varianten.json] [--json liste.json] [--md liste.md]

Die SKU steht im Shop in der Variante (bei einfachen Artikeln am Artikel). Die Store API liefert Varianten als eigene
Produkte mit sku und parent; die Liste dafür (öffentlich, ohne Zugangsdaten), Seiten 1…n zu einer Liste zusammenfügen:
  curl -s "https://elvesideas.com/wp-json/wc/store/v1/products?type=variation&per_page=100&page=1"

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
import zipfile
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

BILD = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".heic"}
VIDEO = {".mp4", ".mov", ".m4v", ".webm", ".avi", ".mkv"}
JAHR = re.compile(r"^(?:Elfenidee-Shop-)?(19|20)\d\d$", re.IGNORECASE)   # nur „2016“ und „Elfenidee-Shop-2016“, nicht „6029-KBOsterei-Appli-2030“


def artikelnummern(artikel: Path, varianten: list[dict] | None = None) -> tuple[dict[str, str], list[str]]:
    """{nummer: slug} aus den produkt.json. Zweiter Wert: Artikel ohne jede SKU.

    Nummern sind die SKU des Artikels und die SKUs seiner Varianten. `varianten` ist die Store-API-Liste
    (`type=variation`, je Eintrag sku und parent = Produkt-ID); zusätzlich zählt `variations[].sku` in der produkt.json.
    Hat ein Artikel gar keine SKU, gilt die Produkt-ID als Notlösung."""
    von_eltern: dict[int, list[str]] = defaultdict(list)
    for v in varianten or []:
        von_eltern[int(v["parent"])].append(str(v.get("sku") or "").strip())
    nummern: dict[str, str] = {}
    ohne_sku: list[str] = []
    for datei in sorted(artikel.glob("*/produkt.json")):
        daten = json.loads(datei.read_text(encoding="utf-8"))
        skus = [str(daten.get("sku") or "").strip()]
        skus += [str(v.get("sku") or "").strip() for v in daten.get("variations") or []]
        skus += von_eltern.get(int(daten["id"]), [])
        skus = [x for x in dict.fromkeys(skus) if x]
        if not skus:
            ohne_sku.append(daten["slug"])
            skus = [str(daten["id"])]
        for nummer in skus:
            nummern.setdefault(nummer, daten["slug"])
    # Varianten-SKUs wie „5582-19“: die Ordner heißen meist nur nach der Basisnummer („5582-Obstkringel-Set2“).
    # Die Basisnummer gilt nur, wenn sie eindeutig zu einem Artikel gehört und keine eigene SKU ist.
    basen: dict[str, set[str]] = defaultdict(set)
    for nummer, slug in list(nummern.items()):
        if re.fullmatch(r"\d+-\d+", nummer):
            basen[nummer.split("-")[0]].add(slug)
    for basis, slugs in basen.items():
        if len(slugs) == 1 and basis not in nummern:
            nummern[basis] = next(iter(slugs))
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


def _zips(originale: Path, nummern: dict[str, str]) -> dict[str, list[str]]:
    """Artikel-ZIPs (enthalten die Stickdateien für die Sticksimulation) je Artikel.

    Nennt der ZIP-Name genau einen Artikel (Nummer im Namen), gilt dieser, auch wenn die ZIP im Ordner eines anderen
    Artikels liegt (Beispiel: `5721-Wolly-naeht-13x18.zip` im Ordner `5719-Lilly-naeht-13x18`). Sonst gilt die
    Ordnerregel wie bei den Medien.

    Mehrere ZIPs je Artikel sind normal (Größen, Sets); die Auswahl trifft der Renderer, hier steht nur die Liste."""
    je_artikel: dict[str, list[str]] = defaultdict(list)
    for z in sorted(p for p in originale.rglob("*") if p.is_file() and p.suffix.lower() == ".zip"):
        teile = z.relative_to(originale).parts[:-1]
        slugs = {nummern[n] for n in _treffer(z.stem, nummern)}     # der ZIP-Name nennt das Produkt genau
        if len(slugs) != 1:                                          # sonst gilt der Artikelordner
            gefunden: list[str] = []
            for t in (t for t in teile if not JAHR.match(t)):
                gefunden = _treffer(t, nummern) or gefunden
            slugs = {nummern[n] for n in gefunden}
        if len(slugs) == 1:
            je_artikel[slugs.pop()].append(z.relative_to(originale).as_posix())
    return dict(je_artikel)


KOPIE = re.compile(r"(\(\d+\)|[ _-]+(kopie|copy)( \d+)?)\s*$", re.IGNORECASE)


def ist_sammel_zip(pfad: Path) -> bool:
    """Enthält die ZIP nur weitere ZIPs (Sammelpaket aus Einzelmotiven)? Daraus liest die Sticksimulation nichts."""
    try:
        with zipfile.ZipFile(pfad) as z:
            namen = [i.filename for i in z.infolist() if not i.is_dir()]
    except (zipfile.BadZipFile, OSError):
        return False
    return bool(namen) and all(n.lower().endswith(".zip") for n in namen)


FARBFORMATE = (".vp3", ".pes", ".jef", ".xxx")   # Stickformate mit Garnfarben (DST und EXP haben keine)


def hat_farben(pfad: Path) -> bool:
    """Enthält die ZIP eine Stickdatei mit Garnfarben? Sonderfassungen nur als DST zeigen die Sticksimulation grau."""
    try:
        with zipfile.ZipFile(pfad) as z:
            return any(i.filename.lower().endswith(FARBFORMATE) for i in z.infolist())
    except (zipfile.BadZipFile, OSError):
        return False


def waehle_zip(zips: list[str], nummern: list[str], originale: Path, slug: str | None = None) -> str:
    """Wählt die ZIP, aus der die Sticksimulation das Motiv nimmt (Regel von Clemens, 11.12.2026).

    0. Sammelpakete, die nur ZIPs enthalten, zählen nicht; ZIPs ohne Farbformat (nur DST/EXP) nur, wenn es
       keine andere gibt.
    1. Mit `slug` nur ZIPs, deren Pfad zum Namen passt (passt keine, alle); dann ohne ZIPs aus Ordnern mit fremder
       Artikelnummer oder ALT-Markierung (renderer.namen, Clemens 14.12.2026: doppelt vergebene Nummern).
       Dann nur ZIPs, deren Dateiname eine Artikelnummer des Artikels trägt (`nummern`); gibt es keine, alle.
    2. Ohne Kopien („… (2).zip“, „… Kopie.zip“, „… copy.zip“); bleibt nichts übrig, mit Kopien.
    3. Davon die größte Datei (die vollständigste Fassung, meist die größte Größe oder das Set);
       bei gleicher Größe der Pfad, der alphabetisch zuerst kommt (reproduzierbar)."""
    if not zips:
        raise ValueError("keine ZIP zur Auswahl")
    kandidaten = [z for z in zips if not ist_sammel_zip(originale / z)] or list(zips)
    kandidaten = [z for z in kandidaten if hat_farben(originale / z)] or kandidaten
    from .namen import eigene_pfade, passt
    if slug:
        kandidaten = [z for z in kandidaten if passt(z, slug)] or kandidaten
    kandidaten = eigene_pfade(kandidaten, nummern, slug) or kandidaten
    mit_nummer = [z for z in kandidaten if _treffer(Path(z).stem, {n: n for n in nummern})]
    kandidaten = mit_nummer or kandidaten
    ohne_kopie = [z for z in kandidaten if not KOPIE.search(Path(z).stem)]
    kandidaten = ohne_kopie or kandidaten
    return min(kandidaten, key=lambda z: (-(originale / z).stat().st_size, z))


def liste_laden(pfad: Path) -> dict:
    """liste.json lesen; liegt `download-wahl.json` (renderer.downloads --wahl) daneben, kommt sie als
    `download_wahl` dazu: die ZIP aus den Download-Dateien des Shops (kleinste Variante)."""
    liste = json.loads(Path(pfad).read_text(encoding="utf-8"))
    dl = Path(pfad).with_name("download-wahl.json")
    if dl.is_file():
        liste["download_wahl"] = json.loads(dl.read_text(encoding="utf-8"))
    return liste


def kein_video(liste: dict, slug: str) -> bool:
    """Artikel, deren Download keine Stickdatei ist (in download-wahl.json mit null): bekommen kein Video
    (Clemens, 14.12.2026: das Schnittmuster ist keine Stickdatei)."""
    dw = liste.get("download_wahl", {})
    return slug in dw and dw[slug] is None


def gewaehlte_zip(liste: dict, slug: str, originale: Path, fest: str | None = None) -> str | None:
    """Die ZIP für die Sticksimulation, nach der aktuellen Regel aus der Liste aller ZIPs berechnet (nicht aus
    `stickdatei_wahl` gelesen: so wirken Regeländerungen ohne neuen Zuordnungslauf).

    Reihenfolge: `fest` (`stick_zip` im Auftrag), dann `download_wahl` (renderer.downloads), dann die Regel.
    `fest` (`stick_zip` in auftraege/<shop>/<slug>.yml) gilt vor der Regel: nötig, wenn Artikelnummern in der
    OneDrive-Ablage doppelt vergeben sind (freshly-hatched-chick: Variante 5732 ist auch die Nummer des Osterhasen)."""
    if fest:
        if not (originale / fest).is_file():
            raise ValueError(f"stick_zip nicht gefunden: {fest}")
        return fest
    if kein_video(liste, slug):                       # Download ist keine Stickdatei (z. B. Schnittmuster-PDF)
        return None
    dl = liste.get("download_wahl", {}).get(slug)      # Download-Datei des Shops, kleinste Variante (14.12.2026)
    if dl and (originale / dl).is_file():
        return dl
    zips = liste.get("stickdateien", {}).get(slug)
    if not zips:
        return liste.get("stickdatei_wahl", {}).get(slug)
    nummern = liste.get("artikel", {}).get(slug, {}).get("nummern", [])
    return waehle_zip(zips, nummern, originale, slug)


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
        if len({nummern[n] for n in gefunden}) > 1:
            mehrdeutig.append(f"{rel}: Ordner passt auf {', '.join(sorted(gefunden))}")
            continue
        slug = nummern[gefunden[0]]
        hinweis = [n for n in _treffer(datei.stem, nummern) if nummern[n] != slug]
        if hinweis:
            widerspruch.append(f"{rel}: Dateiname nennt {', '.join(hinweis)}, Ordner {', '.join(gefunden)}")
        artikel[slug].append(datei)

    ergebnis: dict = {"artikel": {}, "doppelte": [], "artikel_ohne_originale": [],
                      "ordner_ohne_artikel": sorted(ordner_ohne_artikel), "dateien_ohne_ordner": ohne_ordner,
                      "mehrdeutig": mehrdeutig, "widerspruch_dateiname": widerspruch}
    for slug, dateien in sorted(artikel.items()):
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
                ergebnis["doppelte"].append({"artikel": slug,
                                             "dateien": [d.relative_to(originale).as_posix() for d in g]})
        rel = [d.relative_to(originale).as_posix() for d in dateien if d not in doppelt]
        ergebnis["artikel"][slug] = {
            "nummern": sorted(n for n, s in nummern.items() if s == slug),
            "bilder": [r for r in rel if Path(r).suffix.lower() in BILD],
            "videos": [r for r in rel if Path(r).suffix.lower() in VIDEO],
        }
    ergebnis["artikel_ohne_originale"] = sorted(set(nummern.values()) - set(artikel))
    ergebnis["stickdateien"] = _zips(originale, nummern)
    ergebnis["stickdatei_wahl"] = {
        slug: waehle_zip(zips, sorted(n for n, sl in nummern.items() if sl == slug), originale, slug)
        for slug, zips in ergebnis["stickdateien"].items()}
    return ergebnis


def bericht(erg: dict, nummern: dict[str, str], ohne_sku: list[str]) -> str:
    z = [f"# Zuordnungsliste Originale", "",
         f"- Artikel im Shop: {len(set(nummern.values()))}, davon mit Originalen: {len(erg['artikel'])}, ohne: {len(erg['artikel_ohne_originale'])}",
         f"- Artikel mit mindestens einem Video: {sum(1 for a in erg['artikel'].values() if a['videos'])}",
         f"- Artikel mit Stickdatei-ZIP (für die Sticksimulation): {len(erg.get('stickdateien', {}))}",
         f"- Doppelte Gruppen: {len(erg['doppelte'])}, Ordner ohne Artikel: {len(erg['ordner_ohne_artikel'])}, "
         f"Dateien ohne Artikelordner: {len(erg['dateien_ohne_ordner'])}",
         f"- Artikel ohne SKU (auch bei Varianten), Zuordnung nur über Produkt-ID, wahrscheinlich ohne Treffer: {len(ohne_sku)}", ""]

    def abschnitt(titel: str, zeilen: list[str]) -> None:
        if zeilen:
            z.extend([f"## {titel}", ""] + [f"- {x}" for x in zeilen] + [""])

    z.extend(["## Artikel mit Originalen", "", "| Artikel | Nummern | Bilder | Videos |", "|---|---|---|---|"])
    z.extend(f"| {s} | {', '.join(a['nummern'])} | {len(a['bilder'])} | {len(a['videos'])} |"
             for s, a in erg["artikel"].items())
    z.append("")
    abschnitt("Artikel mit Video (Videos aus den Originalen)",
              [f"{s}: " + ", ".join(a["videos"]) for s, a in erg["artikel"].items() if a["videos"]])
    abschnitt("Artikel mit mehreren ZIPs (gewählt für die Sticksimulation: Name mit Artikelnummer, keine Kopie, größte)",
              [f"{s}: gewählt {erg['stickdatei_wahl'][s]}; alle: " + ", ".join(z)
               for s, z in erg.get("stickdateien", {}).items() if len(z) > 1])
    abschnitt("Doppelte (gleiche Prüfsumme, die erste Datei gilt)",
              [f"{d['artikel']}: " + " = ".join(d["dateien"]) for d in erg["doppelte"]])
    abschnitt("Artikel ohne Originale (behalten das Video aus den Shop-Bildern)",
              erg["artikel_ohne_originale"])
    abschnitt("Ordner ohne passenden Artikel (erwartet: Artikel, die es nur in elfenidee gibt)", erg["ordner_ohne_artikel"])
    abschnitt("Dateien ohne Artikelordner", erg["dateien_ohne_ordner"])
    abschnitt("Mehrdeutige Ordner", erg["mehrdeutig"])
    abschnitt("Dateiname widerspricht Ordner", erg["widerspruch_dateiname"])
    abschnitt("Artikel ohne SKU im Shop", ohne_sku)
    return "\n".join(z)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("originale", type=Path)
    p.add_argument("artikel", type=Path)
    p.add_argument("--varianten", type=Path, help="Store-API-Liste der Varianten (JSON)")
    p.add_argument("--json", type=Path)
    p.add_argument("--md", type=Path)
    a = p.parse_args(argv)
    varianten = json.loads(a.varianten.read_text(encoding="utf-8")) if a.varianten else None
    nummern, ohne_sku = artikelnummern(a.artikel, varianten)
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
