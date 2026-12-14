"""Übersicht aller Animationsbilder (fertig gestickt, so gedreht wie im Video) zum Entscheiden vorab (Clemens, 15.12.2026).

Aufruf (auf dem Server, nach renderer.motivwahl über alle Artikel):
  python -m renderer.drehbogen <motivwahl.json> <liste.json> <originale> --ausgabe <ordner> [--auftraege auftraege/elfenidee]
  [--nur 3,8,36]   nur diese Nummern (Nachkontrolle nach Korrekturen; Nummern bleiben wie in der vollen Übersicht)

Je Artikel eine Kachel: links ein Originalfoto (das, mit dem die Motivwahl am besten übereinstimmte), rechts die
Sticksimulation mit Motiv und Drehung wie im Video (Vorschlag der Motivwahl bzw. `stick_motiv`/`stick_drehen` im
Auftrag, dazu `stick_drehen_plus`, gleiche Rechnung wie renderer.medien). Kacheln laufend nummeriert, 12 je Seite:
<ausgabe>/seite-01.jpg … und uebersicht.md (Nummer, Artikel, Motiv, Drehung).

Korrektur je Artikel in auftraege/<shop>/<slug>.yml: `stick_drehen_plus: 90|180|270` (gegen den Uhrzeigersinn).
Die Seiten zeigen die Stickmotive (bezahltes Produkt): sie bleiben außerhalb des Repos.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .motivwahl import _fest, _foto_laden
from .sticksim import Sticksimulation

KANTE = 300
SPALTEN, ZEILEN = 3, 4
HINTERGRUND = (250, 248, 242)


def video_drehung(wahl: dict, fest: dict) -> tuple[str, int]:
    """Motiv und Drehung wie in renderer.medien.vorbereiten."""
    motiv = fest.get("stick_motiv") or wahl.get("motiv")
    drehen = int(wahl.get("drehen") or 0)
    if fest.get("stick_drehen") is not None:
        drehen = int(fest["stick_drehen"])
    return motiv, (drehen + int(fest.get("stick_drehen_plus") or 0)) % 360


def foto_fuer(slug: str, wahl: dict, liste: dict, originale: Path) -> Path | None:
    bilder = liste.get("artikel", {}).get(slug, {}).get("bilder", [])
    name = (wahl.get("kandidaten") or [{}])[0].get("foto")
    treffer = [b for b in bilder if name and Path(b).name == name] or bilder[:1]
    return originale / treffer[0] if treffer else None


def kachel(nr: int, slug: str, zip_pfad: Path, motiv: str, drehen: int, foto: Path | None, plus: int) -> Image.Image:
    schrift = ImageFont.load_default(size=17)
    klein = ImageFont.load_default(size=14)
    k = Image.new("RGB", (2 * KANTE + 30, KANTE + 64), "white")
    d = ImageDraw.Draw(k)
    bild = _foto_laden(foto) if foto else None
    if bild is not None:
        bild.thumbnail((KANTE, KANTE))
        k.paste(bild, (10, 10))
    else:
        d.text((20, KANTE // 2), "kein Foto", fill="gray", font=schrift)
    try:
        sim = Sticksimulation(zip_pfad, Image.new("RGB", (8, 8), HINTERGRUND), kante=KANTE, rand=0.05,
                              drehen=drehen, motiv=motiv)
        k.paste(sim.bild(1.0, nadel=False), (KANTE + 20, 10))
    except Exception as fehler:  # noqa: BLE001 – eine Kachel darf die Seite nicht aufhalten
        d.text((KANTE + 30, 20), f"nicht lesbar: {fehler}"[:40], fill="red", font=klein)
    d.text((10, KANTE + 16), f"{nr:03d}  {slug}"[:62], fill="black", font=schrift)
    d.text((10, KANTE + 40), f"{Path(motiv).name}"[:44] + f"  ·  im Video {drehen}°"
           + (f" (Auftrag +{plus}°)" if plus else ""), fill=(0, 90, 120), font=klein)
    return k


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("motivwahl", type=Path)
    p.add_argument("liste", type=Path)
    p.add_argument("originale", type=Path)
    p.add_argument("--ausgabe", type=Path, required=True)
    p.add_argument("--auftraege", type=Path)
    p.add_argument("--nur", help="nur diese Nummern (z. B. 3,8,36), Nummern wie in der vollen Übersicht")
    a = p.parse_args(argv)
    nur = {int(x) for x in a.nur.split(",")} if a.nur else None
    wahl_alle = json.loads(a.motivwahl.read_text(encoding="utf-8"))
    from .zuordnung import liste_laden
    liste = liste_laden(a.liste)
    a.ausgabe.mkdir(parents=True, exist_ok=True)
    zeilen = ["# Animationsbilder (wie im Video gedreht)", "",
              "Korrektur: `stick_drehen_plus: 90|180|270` in auftraege/<shop>/<slug>.yml (gegen den Uhrzeigersinn).", "",
              "| Nr. | Artikel | Motiv | im Video | Hinweis |", "|---|---|---|---|---|"]
    kacheln: list[Image.Image] = []
    nr = 0
    for slug in sorted(wahl_alle):
        wahl = wahl_alle[slug]
        if wahl.get("fehler") or not wahl.get("zip"):
            zeilen.append(f"| – | {slug} | | | {wahl.get('fehler', 'keine ZIP')} |")
            continue
        nr += 1
        if nur and nr not in nur:
            continue
        fest = _fest(a.auftraege, slug)
        motiv, drehen = video_drehung(wahl, fest)
        plus = int(fest.get("stick_drehen_plus") or 0) % 360
        print(f"[{nr}] {slug}", file=sys.stderr, flush=True)
        kacheln.append(kachel(nr, slug, a.originale / wahl["zip"], motiv, drehen,
                              foto_fuer(slug, wahl, liste, a.originale), plus))
        zeilen.append(f"| {nr:03d} | {slug} | {Path(motiv).name} | {drehen}° | "
                      f"{'' if wahl.get('sicher') else 'Motivwahl unsicher'} |")
    je_seite = SPALTEN * ZEILEN
    for s in range(0, len(kacheln), je_seite):
        teil = kacheln[s:s + je_seite]
        w, h = teil[0].size
        seite = Image.new("RGB", (SPALTEN * (w + 10) + 10, ((len(teil) - 1) // SPALTEN + 1) * (h + 10) + 10), (225, 225, 225))
        for i, k in enumerate(teil):
            seite.paste(k, (10 + (i % SPALTEN) * (w + 10), 10 + (i // SPALTEN) * (h + 10)))
        seite.save(a.ausgabe / f"seite-{s // je_seite + 1:02d}.jpg", quality=82)
    (a.ausgabe / "uebersicht.md").write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    print(f"{len(kacheln)} Artikel auf {(len(kacheln) - 1) // je_seite + 1 if kacheln else 0} Seiten in {a.ausgabe}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
