"""Aufruf: python -m renderer.render <artikelordner> [--shop elvesideas] [--datum JJJJ-MM-TT] [--formate galerie,reel]

Der Artikelordner enthält produkt.json (Store API) und bilder/. Optional auftrag.yml:
  vorlage_galerie: standard     # Vorlage erzwingen
  vorlage_reel: standard
  ohne_bilder: [856]            # Bild-IDs nicht verwenden
  mit_bilder: [870]             # Bild trotz Datenblatt-Erkennung verwenden
  video: false                  # Artikel überspringen
  name_video: ITH Gotteslob Einband   # kürzerer Name in den Videotexten (nur dort; Titel, Dateiname und SEO bleiben)

Mit `medien` (Ordner <slug> aus renderer.medien: stick.<endung>, stick.yml, zusatz/NN.jpg) entsteht das Galerie-Video
im neuen Stil (renderer.prototyp) mit Sticksimulation und Zusatzfotos; ohne bleibt es beim bisherigen Schnitt (clip.py).
"""
from __future__ import annotations

import argparse
import datetime as dt
import sys
import time
from pathlib import Path

import yaml
import numpy as np
from PIL import Image

from . import clip, seo
from .daten import Produkt
from .vorlagen import VorlagenFehler, alle_vorlagen, caption, texte, waehle

WURZEL = Path(__file__).resolve().parent.parent


DATENBLATT_WEISS = 0.5  # Anteil reinweißer Pixel, ab dem ein Bild als Datenblatt gilt


def ist_datenblatt(bild: Image.Image, grenze: float = DATENBLATT_WEISS) -> bool:
    """Datenblätter (Tabellen mit Stichzahl, Maßen) haben viel reinweißen Hintergrund.

    Fotos von Stickereien auf Stoff liegen bei 0–10 % reinweiß, Datenblätter bei ~78 % (gemessen 30.11.2026).
    """
    klein = bild.convert("L")
    klein.thumbnail((200, 200))
    hist = klein.histogram()
    return sum(hist[245:]) / max(sum(hist), 1) > grenze


SCHWARZ_MAX = 3.0   # Mittel des Randes darunter: reines Schwarz, kein Foto auf dunklem Stoff (dort 30 bis 140)


def ist_vorschau(bild: Image.Image, mittel_max: float = 40.0, rauschen_max: float = 1.0) -> bool:
    """Gerenderte Vorschau aus der Stickprogramm-Software (Hatch u. a.): glatter dunkler Hintergrund ohne Rauschen.

    Der Rand (äußere 6 % rundum) ist fast reines Schwarz (Mittel unter 3, auch mit JPEG-Rauschen) oder dunkel (Mittel unter 40 von 255) und ohne Rauschen: die Streuung der Unterschiede
    benachbarter Pixel liegt unter 1. Echte Fotos auf dunklem Stoff haben Textur und Sensorrauschen am Rand (deutlich
    darüber), auch nach dem Verkleinern auf 800 Pixel. Eingeführt am 13.12.2026 nach einer Rückmeldung von Clemens
    (Dragonfly Set: Vorschau statt Foto im Video). Gemessen am selben Tag an den Shopbildern des Dragonfly Sets:
    Hatch-Vorschauen mit Rand 0,0 (Rauschen 0) und 0,6 (Rauschen 1,7 bis 2,7); echte Fotos 31 bis 230."""
    g = bild.convert("L")
    g.thumbnail((800, 800))
    a = np.asarray(g, dtype=np.float64)
    r = max(2, int(round(min(a.shape) * 0.06)))
    baender = [a[:r], a[-r:], a[:, :r].T, a[:, -r:].T]          # Zeilen entlang der Ränder
    rand = np.concatenate([b.ravel() for b in baender])
    diff = np.concatenate([np.diff(b, axis=1).ravel() for b in baender])
    if rand.mean() < SCHWARZ_MAX:                               # fast reines Schwarz: nur JPEG-Rauschen am Motiv
        return True
    return bool(rand.mean() < mittel_max and diff.std() < rauschen_max)


def bilder_laden(ordner: Path, produkt: Produkt, ohne: set[int], mit: set[int] | None = None,
                 meldungen: list[str] | None = None) -> list[Image.Image]:
    """Bilder in Shop-Reihenfolge; ohne_bilder und Datenblätter fallen weg (mit_bilder erzwingt ein Bild)."""
    mit = mit or set()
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
        bild = Image.open(nach_id[bid]).convert("RGB")
        if bid not in mit and ist_datenblatt(bild):
            if meldungen is not None:
                meldungen.append(f"{produkt.slug}: Bild {bid} als Datenblatt erkannt, nicht verwendet")
            continue
        bilder.append(bild)
    if not bilder:
        raise VorlagenFehler("keine verwendbaren Bilder")
    # Vorschaubilder aus der Stickprogramm-Software fallen weg, solange echte Fotos übrig bleiben
    fotos = [b for b in bilder if not ist_vorschau(b)]
    if fotos and len(fotos) < len(bilder):
        if meldungen is not None:
            meldungen.append(f"{produkt.slug}: {len(bilder) - len(fotos)} Vorschaubild(er) der Stickprogramm-Software nicht verwendet")
        bilder = fotos
    return bilder


def medien_lesen(medien: Path | None) -> dict | None:
    """Stickdatei, Drehung und Zusatzfotos aus einem Medienordner; None, wenn keine Stickdatei darin liegt."""
    if medien is None or not medien.is_dir():
        return None
    stick = sorted(medien.glob("stick.*"))
    stick = [f for f in stick if f.suffix.lower() != ".yml"]
    if not stick:
        return None
    angaben = yaml.safe_load((medien / "stick.yml").read_text(encoding="utf-8")) if (medien / "stick.yml").is_file() else {}
    zusatz = [Image.open(f).convert("RGB") for f in sorted((medien / "zusatz").glob("*.jpg"))]
    bewertung = None
    if (medien / "bewertung.yml").is_file():
        b = yaml.safe_load((medien / "bewertung.yml").read_text(encoding="utf-8")) or {}
        if b.get("text"):
            bewertung = {"text": str(b["text"]), "rating": int(b.get("rating", 5)), "verified": bool(b.get("verified")),
                         "vorname": str(b.get("vorname") or "")}
    video = medien / "video.mp4"
    ton = medien / "ton.m4a"
    angaben = angaben or {}
    return {"stick": stick[0], "drehen": int(angaben.get("drehen") or 0), "zusatz": zusatz,
            "grundform": angaben.get("grundform"), "welt": angaben.get("welt"),
            "bewertung": bewertung, "video": video if video.is_file() else None, "ton": ton if ton.is_file() else None}


def prototyp_galerie(bilder: list[Image.Image], t: dict[str, list[str]], produkt: Produkt, stil: dict,
                     stil_ordner: Path, medien: dict, mp4: Path, poster: Path, metadaten: dict[str, str]) -> list[str]:
    """Galerie-Video im neuen Stil: Variante je Artikel, Sticksimulation, Zusatzfotos in der Collage."""
    import dataclasses

    from .grundform_rahmen import klasse_fuer
    from .varianten import ERLAUBT, fuer_artikel, laden, waehlen
    varianten = laden(stil_ordner)
    variante = fuer_artikel(stil_ordner, varianten, produkt.slug) or waehlen(varianten, produkt.id)
    # Grundform und Farbwelt aus dem Auftrag (stick.yml) gelten vor der Variante, z. B. für Probevideos
    for feld, name in (("form", "grundform"), ("welt", "welt")):
        wert = medien.get(name)
        if wert:
            if wert not in ERLAUBT[feld]:
                raise VorlagenFehler(f"{name}: {wert!r} unbekannt, erlaubt: {', '.join(sorted(ERLAUBT[feld]))}")
            variante = dataclasses.replace(variante, **{feld: wert})
    clip_ = klasse_fuer(variante, "galerie")(bilder, t, "galerie", stil, stil_ordner, seed=produkt.id, variante=variante,
                     stickdatei=medien["stick"], drehen=medien["drehen"], zusatz=medien["zusatz"],
                     bewertung=medien.get("bewertung"), video=medien.get("video"))
    if medien.get("ton"):                   # ton.m4a gibt es nur, wenn das Video fehlt oder stumm ist
        clip_.tonquelle = medien["ton"]     # Nähmaschinenton statt Stille
    clip_.rendern(mp4, poster, metadaten=metadaten)
    if medien.get("video"):
        bild = "Videoausschnitt mit Nähmaschinenton" if medien.get("ton") else "Videoausschnitt"
    else:
        bild = "Kamerafahrt mit Nähmaschinenton" if medien.get("ton") else "Kamerafahrt ohne Ton"
    form = "" if variante.form == "karten" else f", Grundform {variante.form} ({variante.welt})"
    return [f"neuer Stil, Variante {variante.name}{form}", f"Sticksimulation {medien['stick'].suffix}, {medien['drehen']}°",
            f"{len(medien['zusatz'])} Zusatzfotos", "mit Bewertung" if medien.get("bewertung") else "ohne Bewertung",
            bild]


def grundform_von(medien: dict | None, produkt: Produkt, stil_ordner: Path) -> str:
    """Grundform des Galerie-Videos: stick.yml (Auftrag) gilt vor der festen Variante des Artikels, sonst `karten`."""
    from .varianten import fuer_artikel, laden, waehlen
    if medien and medien.get("grundform"):
        return medien["grundform"]
    varianten = laden(stil_ordner)
    return (fuer_artikel(stil_ordner, varianten, produkt.slug) or waehlen(varianten, produkt.id)).form


def video_sekunden(pfad: Path) -> float | None:
    """Länge eines gerenderten Videos (für seo.json); None, wenn ffprobe sie nicht liefert."""
    import subprocess
    try:
        aus = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(pfad)],
                             capture_output=True, text=True, timeout=60).stdout.strip()
        return round(float(aus), 1)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def mit_stickzeile(t: dict[str, list[str]], zeile: str, max_info: int) -> dict[str, list[str]]:
    """Die Zeile mit Stichen und Farben kommt immer in die Collage (je Zeile eine Karte mit Foto):
    fehlt sie, weil die Vorlage schon genug Infozeilen hat, ersetzt sie die letzte."""
    info = list(t.get("info", []))
    if zeile not in info:
        info = (info[:max_info - 1] if len(info) >= max_info else info) + [zeile]
    return dict(t, info=info)


def verarbeiten(ordner: Path, shop: str, datum: dt.date, ausgabe: Path,
                formate: tuple[str, ...] = ("galerie", "reel"), medien: Path | None = None) -> list[str]:
    stil_ordner = WURZEL / "stil" / shop
    stil = yaml.safe_load((stil_ordner / "stil.yml").read_text(encoding="utf-8"))
    vorlagen = alle_vorlagen(WURZEL / "vorlagen" / shop)
    produkt = Produkt.aus_datei(ordner / "produkt.json")
    auftrag_datei = ordner / "auftrag.yml"
    auftrag = yaml.safe_load(auftrag_datei.read_text(encoding="utf-8")) if auftrag_datei.exists() else {}
    if auftrag.get("video") is False:
        return [f"{produkt.slug}: übersprungen (video: false)"]
    if auftrag.get("name_video"):
        produkt.name_video = str(auftrag["name_video"])
    werte = produkt.platzhalter(stil)
    meldungen: list[str] = []
    bilder = bilder_laden(ordner, produkt, set(auftrag.get("ohne_bilder", [])),
                          set(auftrag.get("mit_bilder", [])), meldungen)
    stick = medien_lesen(medien)
    if stick is not None and not stick.get("grundform"):     # Auftrag (stick.yml) gilt vor artikel_grundformen.yml
        from .varianten import grundform_fest
        stick["grundform"] = grundform_fest(stil_ordner, produkt.slug)
    if stick is not None and stil.get("galerie_grundform"):  # stil.yml: eine Grundform für alle Galerie-Videos des Shops
        stick["grundform"] = stil["galerie_grundform"]
    if stick is not None and stil.get("galerie_ton") is False:   # Galerie-Videos ohne Ton (Clemens, 15.12.2026)
        stick["ton"] = None
    stick_zeile = None
    if stick is not None:           # Stiche und Farben aus der Stickdatei statt aus dem Shop-Text
        from .sticksim import kennzahlen, kennzahlen_text
        stick_zeile = kennzahlen_text(kennzahlen(stick["stick"]), stil.get("sprache", "en"))
    ziel = ausgabe / produkt.slug
    ziel.mkdir(parents=True, exist_ok=True)
    seo_info = seo.angaben(produkt, stil)
    seo_dateien = {}
    for verwendung, fmt, endung in (("galerie", "galerie", ""), ("reel", "reel", "-reel")):
        if fmt not in formate:
            continue
        vorlage = waehle(vorlagen, produkt, verwendung, datum, auftrag.get(f"vorlage_{verwendung}"))
        # Reel (Pinterest, Clemens 20.12.2026): dieselbe ruhige Kamerafahrt mit Sticksimulation wie die Galerie, im Hochformat
        kamerafahrt = stick is not None and grundform_von(stick, produkt, stil_ordner) == "kamerafahrt"
        neuer_stil = stick is not None and fmt == "galerie" and not kamerafahrt
        mit_zeile = (neuer_stil or kamerafahrt) and stick_zeile
        t = texte(vorlage, dict(werte, stiche=stick_zeile) if mit_zeile else werte)
        if mit_zeile:
            t = mit_stickzeile(t, stick_zeile, int(vorlage.regeln.get("max_info_zeilen", 4)))
        post = caption(vorlage, werte) if verwendung == "reel" else ""  # vor dem Rendern prüfen
        basis = f"{seo_info['dateiname']}{endung}"
        start = time.time()
        if neuer_stil:
            plan = prototyp_galerie(bilder, t, produkt, stil, stil_ordner, stick, ziel / f"{basis}.mp4",
                                    ziel / f"{basis}-poster.jpg", seo.mp4_metadaten(seo_info))
        else:
            extra = {}
            clip_bilder = bilder
            if kamerafahrt:         # Grundform E: Sticksimulation, Nähvideo, Zusatzfotos unter den Detailbildern, Ton
                from .prototyp import mit_zusatz
                clip_bilder = mit_zusatz(bilder, stick["zusatz"])
                ton = stick.get("ton") if fmt == "galerie" or stil.get("reel_ton") else None   # Reel ohne Ton (20.12.2026)
                extra = {"tonquelle": ton, "stickdatei": stick["stick"], "drehen": stick["drehen"],
                         "bewertung": stick.get("bewertung"), "naehvideo": stick.get("video")}
            plan = clip.rendern(clip_bilder, t, fmt, stil, stil_ordner, ziel / f"{basis}.mp4", ziel / f"{basis}-poster.jpg",
                                seed=produkt.id, metadaten=seo.mp4_metadaten(seo_info), **extra)
            if kamerafahrt:
                plan = [f"Grundform kamerafahrt, Sticksimulation {stick['stick'].suffix}, "
                        f"{'mit' if stick.get('video') else 'ohne'} Nähvideo, {len(stick['zusatz'])} Zusatzfotos, "
                        f"{'Nähmaschinenton' if extra['tonquelle'] else 'ohne Ton'}, "
                        f"{'mit' if stick.get('bewertung') else 'ohne'} Bewertung"] + plan
        groesse = (ziel / f"{basis}.mp4").stat().st_size / 1e6
        meldungen.append(f"{produkt.slug}: {basis}.mp4 mit Vorlage '{vorlage.name}', "
                         f"{time.time() - start:.0f} s, {groesse:.1f} MB | " + " ".join(plan))
        seo_dateien[fmt] = {"video": f"{basis}.mp4", "poster": f"{basis}-poster.jpg", "vorlage": vorlage.name,
                            "schnitt": plan}
        sekunden = video_sekunden(ziel / f"{basis}.mp4")
        if sekunden:
            seo_dateien[fmt]["sekunden"] = sekunden
        if verwendung == "reel":
            (ziel / "caption.txt").write_text(post + "\n", encoding="utf-8")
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
