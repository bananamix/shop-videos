"""Aufruf: python -m renderer.render <artikelordner> [--shop elvesideas] [--datum JJJJ-MM-TT] [--ausgabe ausgabe]

Der Artikelordner enthält produkt.json (Store API) und bilder/. Optional auftrag.yml:
  vorlage_galerie: standard     # Vorlage erzwingen
  vorlage_reel: xmas
  ohne_bilder: [856]            # Bild-IDs nicht verwenden (z. B. fremde Fotos)
  video: false                  # Artikel überspringen
"""
from __future__ import annotations

import argparse
import datetime as dt
import sys
import time
from pathlib import Path

import yaml
from PIL import Image

from . import clip
from .daten import Produkt
from .vorlagen import VorlagenFehler, alle_vorlagen, fuelle, texte, waehle

WURZEL = Path(__file__).resolve().parent.parent


def bilder_laden(ordner: Path, produkt: Produkt, ohne: set[int]) -> list[Image.Image]:
    dateien = sorted((ordner / "bilder").glob("*"))
    nach_id: dict[int, Path] = {}
    for f in dateien:
        try:
            nach_id.setdefault(int(f.stem.split("-")[1]), f)
        except (IndexError, ValueError):
            continue
    bilder = []
    for bid in produkt.bild_ids:
        if bid in ohne or bid not in nach_id:
            continue
        bilder.append(Image.open(nach_id[bid]).convert("RGB"))
    if not bilder:
        raise VorlagenFehler("keine verwendbaren Bilder")
    return bilder


def verarbeiten(ordner: Path, shop: str, datum: dt.date, ausgabe: Path) -> list[str]:
    stil_ordner = WURZEL / "stil" / shop
    stil = yaml.safe_load((stil_ordner / "stil.yml").read_text(encoding="utf-8"))
    vorlagen = alle_vorlagen(WURZEL / "vorlagen" / shop)
    produkt = Produkt.aus_datei(ordner / "produkt.json")
    auftrag_datei = ordner / "auftrag.yml"
    auftrag = yaml.safe_load(auftrag_datei.read_text(encoding="utf-8")) if auftrag_datei.exists() else {}
    if auftrag.get("video") is False:
        return [f"{produkt.slug}: übersprungen (video: false)"]
    werte = produkt.platzhalter(stil)
    bilder = bilder_laden(ordner, produkt, set(auftrag.get("ohne_bilder", [])))
    ziel = ausgabe / produkt.slug
    ziel.mkdir(parents=True, exist_ok=True)
    meldungen = []
    for verwendung, fmt, datei in (("galerie", "galerie", "galerie_1x1"), ("reel", "reel", "reel_9x16")):
        vorlage = waehle(vorlagen, produkt, verwendung, datum, auftrag.get(f"vorlage_{verwendung}"))
        t = texte(vorlage, werte)
        start = time.time()
        clip.rendern(bilder, t, fmt, stil, stil_ordner, ziel / f"{datei}.mp4", ziel / f"{datei}_cover.jpg")
        groesse = (ziel / f"{datei}.mp4").stat().st_size / 1e6
        meldungen.append(f"{produkt.slug}: {datei} mit Vorlage '{vorlage.name}', {time.time() - start:.0f} s, {groesse:.1f} MB")
        if verwendung == "reel":
            (ziel / "caption.txt").write_text(fuelle(vorlage.caption, werte) + "\n", encoding="utf-8")
    return meldungen


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ordner", nargs="+", type=Path)
    ap.add_argument("--shop", default="elvesideas")
    ap.add_argument("--datum", type=dt.date.fromisoformat, default=dt.date.today())
    ap.add_argument("--ausgabe", type=Path, default=WURZEL / "ausgabe")
    a = ap.parse_args(argv)
    fehler = 0
    for ordner in a.ordner:
        try:
            for m in verarbeiten(ordner, a.shop, a.datum, a.ausgabe):
                print("OK   ", m)
        except (VorlagenFehler, FileNotFoundError) as e:
            fehler += 1
            print("FEHLER", ordner, "–", e, file=sys.stderr)
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
