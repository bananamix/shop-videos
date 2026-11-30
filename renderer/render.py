"""Aufruf: python -m renderer.render <artikelordner> [--shop elvesideas] [--datum JJJJ-MM-TT] [--formate galerie,reel]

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

from . import clip, seo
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


def verarbeiten(ordner: Path, shop: str, datum: dt.date, ausgabe: Path,
                formate: tuple[str, ...] = ("galerie", "reel")) -> list[str]:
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
    seo_info = seo.angaben(produkt, stil)
    meldungen = []
    seo_dateien = {}
    for verwendung, fmt, endung in (("galerie", "galerie", ""), ("reel", "reel", "-reel")):
        if fmt not in formate:
            continue
        vorlage = waehle(vorlagen, produkt, verwendung, datum, auftrag.get(f"vorlage_{verwendung}"))
        t = texte(vorlage, werte)
        basis = f"{seo_info['dateiname']}{endung}"
        start = time.time()
        plan = clip.rendern(bilder, t, fmt, stil, stil_ordner, ziel / f"{basis}.mp4", ziel / f"{basis}-poster.jpg",
                            seed=produkt.id, metadaten=seo.mp4_metadaten(seo_info))
        groesse = (ziel / f"{basis}.mp4").stat().st_size / 1e6
        meldungen.append(f"{produkt.slug}: {basis}.mp4 mit Vorlage '{vorlage.name}', "
                         f"{time.time() - start:.0f} s, {groesse:.1f} MB | " + " ".join(plan))
        seo_dateien[fmt] = {"video": f"{basis}.mp4", "poster": f"{basis}-poster.jpg", "vorlage": vorlage.name,
                            "schnitt": plan}
        if verwendung == "reel":
            (ziel / "caption.txt").write_text(fuelle(vorlage.caption, werte) + "\n", encoding="utf-8")
    seo.schreiben(ziel / "seo.json", seo_info, seo_dateien)
    return meldungen


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ordner", nargs="+", type=Path)
    ap.add_argument("--shop", default="elvesideas")
    ap.add_argument("--datum", type=dt.date.fromisoformat, default=dt.date.today())
    ap.add_argument("--ausgabe", type=Path, default=WURZEL / "ausgabe")
    ap.add_argument("--formate", default="galerie,reel", help="galerie, reel oder beides (Komma)")
    a = ap.parse_args(argv)
    fehler = 0
    for ordner in a.ordner:
        try:
            for m in verarbeiten(ordner, a.shop, a.datum, a.ausgabe, tuple(a.formate.split(","))):
                print("OK   ", m)
        except (VorlagenFehler, FileNotFoundError) as e:
            fehler += 1
            print("FEHLER", ordner, "–", e, file=sys.stderr)
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
