"""Übersicht aller Animationsbilder (fertig gestickt, so gedreht wie im Video) zum Entscheiden vorab (Clemens, 15.12.2026).

Aufruf (auf dem Server, nach renderer.motivwahl über alle Artikel):
  python -m renderer.drehbogen <motivwahl.json> <liste.json> <originale> --ausgabe <ordner> [--auftraege auftraege/elfenidee]
  [--nur 3,8,36]   nur diese Nummern (Nachkontrolle nach Korrekturen; Nummern bleiben wie in der vollen Übersicht)
  [--varianten 117,235]  je Nummer alle vier Drehungen nebeneinander (varianten-NN.jpg): der Wert unter dem
                   richtigen Bild ist `stick_drehen` (fest, unabhängig vom Vorschlag der Motivwahl)
  [--motive 83,84] je Nummer alle Motive der ZIP (motive-NNN.jpg, motive.md mit den Namen für `stick_motiv`)

Je Artikel eine Kachel: links ein Originalfoto (das, mit dem die Motivwahl am besten übereinstimmte), rechts die
Sticksimulation mit Motiv und Drehung wie im Video (Vorschlag der Motivwahl bzw. `stick_motiv`/`stick_drehen` im
Auftrag, dazu `stick_drehen_plus`, gleiche Rechnung wie renderer.medien). Kacheln laufend nummeriert, 12 je Seite:
<ausgabe>/seite-01.jpg … und uebersicht.md (Nummer, Artikel, Motiv, Drehung).

Korrektur je Artikel in auftraege/<shop>/<slug>.yml: `stick_drehen: 0|90|180|270`, die Drehung im Video (fest; ein
Zuschlag mit `stick_drehen_plus` hängt vom Vorschlag der Motivwahl ab und ändert sich mit ihm).
Die Seiten zeigen die Stickmotive (bezahltes Produkt): sie bleiben außerhalb des Repos.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .motivwahl import _fest, _foto_laden
from .sticksim import Sticksimulation, motive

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


def _sim(zip_pfad: Path, motiv: str, drehen: int, kante: int = KANTE) -> Image.Image:
    return Sticksimulation(zip_pfad, Image.new("RGB", (8, 8), HINTERGRUND), kante=kante, rand=0.05,
                           drehen=drehen, motiv=motiv).bild(1.0, nadel=False)


def reihe(titel: str, foto: Path | None, bilder: list[tuple[str, Image.Image | str]], markiert: int | None = None) -> Image.Image:
    """Foto links, daneben Bilder mit Beschriftung (für Varianten und Motive); `markiert`: Index mit Rahmen."""
    schrift = ImageFont.load_default(size=17)
    k = Image.new("RGB", ((len(bilder) + 1) * (KANTE + 10) + 10, KANTE + 64), "white")
    d = ImageDraw.Draw(k)
    bild = _foto_laden(foto) if foto else None
    if bild is not None:
        bild.thumbnail((KANTE, KANTE))
        k.paste(bild, (10, 10))
    d.text((10, KANTE + 16), titel[:60], fill="black", font=schrift)
    for i, (text, b) in enumerate(bilder, 1):
        x = 10 + i * (KANTE + 10)
        if isinstance(b, Image.Image):
            k.paste(b, (x, 10))
        else:
            d.text((x + 10, 20), b[:40], fill="red", font=schrift)
        if markiert == i - 1:
            d.rectangle((x - 3, 7, x + KANTE + 2, KANTE + 12), outline=(0, 120, 60), width=4)
        d.text((x, KANTE + 40), text[:36], fill=(0, 90, 120), font=schrift)
    return k


def varianten(nr: int, slug: str, zip_pfad: Path, motiv: str, foto: Path | None, aktuell: int) -> Image.Image:
    """Alle vier Drehungen; die Zahl unter dem richtigen Bild ist der Wert für `stick_drehen`."""
    bilder = []
    for w in (0, 90, 180, 270):
        try:
            bilder.append((f"{w}°" + ("  (jetzt)" if w == aktuell % 360 else ""), _sim(zip_pfad, motiv, w)))
        except Exception as fehler:  # noqa: BLE001
            bilder.append((f"{w}°", f"nicht lesbar: {fehler}"))
    return reihe(f"{nr:03d}  {slug}", foto, bilder, markiert=[0, 90, 180, 270].index(aktuell % 360)
                 if aktuell % 90 == 0 else None)


def motivbogen(nr: int, slug: str, zip_pfad: Path, motiv: str, foto: Path | None, drehen: int,
               hoechstens: int = 12) -> tuple[Image.Image, list[str]]:
    """Alle Motive der ZIP (bis `hoechstens`), nummeriert; Ergebnis: Bild und Motivnamen in dieser Reihenfolge."""
    namen = motive(zip_pfad)[:hoechstens]
    bilder = []
    for i, m in enumerate(namen, 1):
        try:
            bilder.append((f"M{i}  {Path(m).name}", _sim(zip_pfad, m, drehen)))
        except Exception as fehler:  # noqa: BLE001
            bilder.append((f"M{i}", f"nicht lesbar: {fehler}"))
    markiert = namen.index(motiv) if motiv in namen else None
    return reihe(f"{nr:03d}  {slug}  ({len(motive(zip_pfad))} Motive)", foto, bilder, markiert), namen


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("motivwahl", type=Path)
    p.add_argument("liste", type=Path)
    p.add_argument("originale", type=Path)
    p.add_argument("--ausgabe", type=Path, required=True)
    p.add_argument("--auftraege", type=Path)
    p.add_argument("--nur", help="nur diese Nummern (z. B. 3,8,36), Nummern wie in der vollen Übersicht")
    p.add_argument("--varianten", help="für diese Nummern alle vier Drehungen zeigen (varianten-NN.jpg)")
    p.add_argument("--motive", help="für diese Nummern alle Motive der ZIP zeigen (motive-NNN.jpg, motive.md)")
    a = p.parse_args(argv)
    zahlen = lambda t: {int(x) for x in t.split(",") if x.strip()} if t else set()
    nur, var, mot = zahlen(a.nur), zahlen(a.varianten), zahlen(a.motive)
    alle = not (nur or var or mot)
    wahl_alle = json.loads(a.motivwahl.read_text(encoding="utf-8"))
    from .zuordnung import liste_laden
    liste = liste_laden(a.liste)
    a.ausgabe.mkdir(parents=True, exist_ok=True)
    zeilen = ["# Animationsbilder (wie im Video gedreht)", "",
              "Korrektur: `stick_drehen: 0|90|180|270` in auftraege/<shop>/<slug>.yml (Drehung im Video, fest).", "",
              "| Nr. | Artikel | Motiv | im Video | Hinweis |", "|---|---|---|---|---|"]
    kacheln: list[Image.Image] = []
    var_reihen: list[Image.Image] = []
    mot_zeilen = ["# Motive je Artikel (für `stick_motiv`)", ""]
    nr = 0
    for slug in sorted(wahl_alle):
        wahl = wahl_alle[slug]
        if wahl.get("fehler") or not wahl.get("zip"):
            zeilen.append(f"| – | {slug} | | | {wahl.get('fehler', 'keine ZIP')} |")
            continue
        nr += 1
        if not (alle or nr in nur or nr in var or nr in mot):
            continue
        fest = _fest(a.auftraege, slug)
        motiv, drehen = video_drehung(wahl, fest)
        plus = int(fest.get("stick_drehen_plus") or 0) % 360
        print(f"[{nr}] {slug}", file=sys.stderr, flush=True)
        foto = foto_fuer(slug, wahl, liste, a.originale)
        zip_pfad = a.originale / wahl["zip"]
        if nr in var:
            var_reihen.append(varianten(nr, slug, zip_pfad, motiv, foto, drehen))
        if nr in mot:
            bild, namen = motivbogen(nr, slug, zip_pfad, motiv, foto, drehen)
            bild.save(a.ausgabe / f"motive-{nr:03d}.jpg", quality=82)
            mot_zeilen += [f"## {nr:03d} {slug} ({wahl['zip']})", *(f"- M{i}: `{m}`" for i, m in enumerate(namen, 1)), ""]
        if not (alle or nr in nur):
            continue
        kacheln.append(kachel(nr, slug, zip_pfad, motiv, drehen, foto, plus))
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
    for s in range(0, len(var_reihen), 4):
        teil = var_reihen[s:s + 4]
        w, h = teil[0].size
        seite = Image.new("RGB", (w + 20, len(teil) * (h + 10) + 10), (225, 225, 225))
        for i, k in enumerate(teil):
            seite.paste(k, (10, 10 + i * (h + 10)))
        seite.save(a.ausgabe / f"varianten-{s // 4 + 1:02d}.jpg", quality=82)
    if mot:
        (a.ausgabe / "motive.md").write_text("\n".join(mot_zeilen), encoding="utf-8")
    (a.ausgabe / "uebersicht.md").write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    print(f"{len(kacheln)} Artikel auf {(len(kacheln) - 1) // je_seite + 1 if kacheln else 0} Seiten in {a.ausgabe}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
