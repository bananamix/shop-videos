"""Medien für den Renderer-Dienst vorbereiten (Phase 5): Stickdatei und Zusatzfotos je Artikel.

Aufruf (bei adm-cab, liest die Originale nur, schreibt nur in --ziel):
  python -m renderer.medien <liste.json> <originale> --ziel <medien-ordner> --nur <slug>,<slug>
      [--motivwahl <motivwahl.json>] [--zusatz <zusatzbilder.json>]
      [--bewertungen <reviews.json> --artikel <ordner mit slug/produkt.json>] [--ton <aufnahme mit Nähmaschine>]
      [--auftraege auftraege/elvesideas]

Der Dienst läuft ohne Netz und sieht die Originale nicht. Er bekommt diesen Ordner schreibgeschützt als /medien:

  <ziel>/<slug>/stick.<endung>   die Stickdatei des gewählten Motivs (eine Datei, nicht die ganze ZIP)
  <ziel>/<slug>/stick.yml        drehen, motiv, zip (Herkunft); grundform und welt, falls im Auftrag gesetzt
  <ziel>/<slug>/zusatz/NN.jpg    Zusatzfotos (längste Seite höchstens 1600 Pixel)
  <ziel>/<slug>/video.mp4        Videoausschnitt (video_waehlen: ohne Musik-/Werbefassungen, mit Ton vor stumm, größtes; der bewegte Abschnitt mit der Maschine (videoabschnitt), sonst die Mitte, höchstens VIDEO_SEK Sekunden,
                                 1080 Pixel, mit Ton); ohne Video zeigt der Renderer eine Kamerafahrt über ein Foto
  <ziel>/<slug>/ton.m4a          nur mit --ton, wenn das Video fehlt oder stumm ist: Nähmaschinenton einer anderen Aufnahme
                                 (Mitte, höchstens VIDEO_SEK Sekunden), damit auch die Kamerafahrt Ton hat
  <ziel>/<slug>/bewertung.yml    Zitat-Karte: eine 5-Sterne-Bewertung (Store API products/reviews), nur wenn passend

Nur Artikel mit einem Ordner hier werden vom Dienst im neuen Stil mit Sticksimulation gerendert (siehe
docs/server.md). Motiv und Drehung kommen aus motivwahl.json (Vorschlag oder fester Eintrag in auftraege/),
die Zusatzfotos aus zusatzbilder.json (Feld `zusatz`). Fehlt eine der beiden Dateien, gilt: größtes Motiv ohne
Drehung beziehungsweise keine Zusatzfotos. Die Stickdateien sind das bezahlte Produkt: der Ordner bleibt auf dem
Server (im Backup des Stacks), nie ins Repo.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import yaml
from PIL import Image, ImageOps

from .sticksim import BEVORZUGT, _bestes_format, _eintraege, _motivname
from .videoabschnitt import aktionsabschnitt

ZUSATZ_KANTE = 1600
VIDEO_SEK = 30          # reicht für den Ausschnitt im Zeitraffer (T_VIDEO × Tempo 4 ≈ 16 s), Rest als Spielraum
VIDEO_KANTE = 1080


def stickdatei_kopieren(zip_pfad: Path, motiv: str | None, ziel: Path) -> str:
    """Schreibt die Stickdatei des Motivs (bestes Format) als `ziel`.<endung>. Ergebnis: Name des Motivs."""
    with zipfile.ZipFile(zip_pfad) as z:
        eintraege = _eintraege(z)
        if not eintraege:
            raise ValueError(f"keine Stickdatei in {zip_pfad.name}")
        if motiv is None:       # wie sticksim ohne Angabe: das größte Motiv im besten vorhandenen Format
            for endung in BEVORZUGT:
                treffer = [i for d in eintraege.values() for i in d if i.filename.lower().endswith(endung)]
                if treffer:
                    wahl = max(treffer, key=lambda i: i.file_size)
                    break
        else:
            dateien = eintraege.get(motiv.lower()) or eintraege.get(_motivname(motiv + ".x").lower())
            if not dateien:
                raise ValueError(f"Motiv {motiv!r} nicht in {zip_pfad.name}")
            wahl = _bestes_format(dateien)
        ziel = ziel.with_suffix(Path(wahl.filename).suffix.lower())
        ziel.write_bytes(z.read(wahl))
        return _motivname(wahl.filename)


def zusatzfoto_kopieren(quelle: Path, ziel: Path, drehen: int = 0) -> None:
    """Kopiert ein Zusatzfoto verkleinert; `drehen` in Grad im Uhrzeigersinn (Vielfache von 90, `zusatz_drehen`)."""
    bild = ImageOps.exif_transpose(Image.open(quelle)).convert("RGB")
    bild = {0: bild, 90: bild.transpose(Image.ROTATE_270), 180: bild.transpose(Image.ROTATE_180),
            270: bild.transpose(Image.ROTATE_90)}[int(drehen) % 360]
    bild.thumbnail((ZUSATZ_KANTE, ZUSATZ_KANTE), Image.LANCZOS)
    bild.save(ziel, quality=88)


def video_kopieren(quelle: Path, ziel: Path) -> None:
    """Schneidet den Abschnitt mit der Maschine heraus (`videoabschnitt`: der längste bewegte Abschnitt, ohne Intro
    und Abspann mit deutscher Schrift, höchstens VIDEO_SEK s); ohne erkennbaren Abschnitt die Mitte. Verkleinert auf
    VIDEO_KANTE, H.264 mit Ton. Der Renderer passt das Tempo an die Länge an (nie unter Echtzeit)."""
    dauer = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                  str(quelle)], capture_output=True, text=True, check=True).stdout.strip() or 0)
    gefunden = aktionsabschnitt(quelle, VIDEO_SEK)
    start, laenge = gefunden if gefunden else (max(0.0, (dauer - VIDEO_SEK) / 2), VIDEO_SEK)
    skal = f"scale='if(gt(iw,ih),min({VIDEO_KANTE},iw),-2)':'if(gt(iw,ih),-2,min({VIDEO_KANTE},ih))'"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{start:.2f}", "-i", str(quelle), "-t", f"{laenge:.2f}",
                    "-vf", skal, "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(ziel)], check=True)


def ton_kopieren(quelle: Path, ziel: Path) -> None:
    """Nur die Tonspur: Mitte der Aufnahme (höchstens VIDEO_SEK s), AAC. Fehler, wenn die Aufnahme keinen Ton hat."""
    ton = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_type",
                          "-of", "csv=p=0", str(quelle)], capture_output=True, text=True, check=True).stdout.strip()
    if not ton:
        raise ValueError(f"{quelle.name} hat keine Tonspur")
    dauer = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                  str(quelle)], capture_output=True, text=True, check=True).stdout.strip() or 0)
    start = max(0.0, (dauer - VIDEO_SEK) / 2)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{start:.2f}", "-i", str(quelle), "-t", str(VIDEO_SEK),
                    "-vn", "-c:a", "aac", "-b:a", "128k", str(ziel)], check=True)


# Fassungen mit Musik oder eingeblendeter Werbung (Dateinamen aus OneDrive, z. B. "WoMo-Reggae-NEU-Werbung.MOV",
# "…-Latinmusic.MOV", "Teaser-GifLilly-mWZ.MOV"): nie als Videoausschnitt, der Ton soll nur die Maschine sein.
OHNE_VIDEO_MUSTER = re.compile(r"reggae|latin|musi[ck]|werbung|teaser|gif", re.IGNORECASE)


def hat_ton(pfad: Path) -> bool:
    return bool(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_type",
                                "-of", "csv=p=0", str(pfad)], capture_output=True, text=True).stdout.strip())


def video_waehlen(videos: list[Path], fest: str | None = None) -> Path | None:
    """Originalvideo für den Ausschnitt: fester Dateiname aus auftraege/ (`video_datei`), sonst ohne Musik- und
    Werbefassungen, mit Tonspur vor stumm, dann das größte. None, wenn nichts übrig bleibt."""
    if fest:
        treffer = [v for v in videos if v.name == fest]
        if not treffer:
            raise ValueError(f"video_datei {fest!r} nicht unter den Videos des Artikels")
        return treffer[0]
    gute = [v for v in videos if not OHNE_VIDEO_MUSTER.search(v.name)]
    if not gute:
        return None
    return max(gute, key=lambda v: (hat_ton(v), v.stat().st_size, v.name))


def auftrag_lesen(auftraege: Path | None, slug: str) -> dict:
    datei = auftraege / f"{slug}.yml" if auftraege is not None else None
    if datei is None or not datei.is_file():
        return {}
    return yaml.safe_load(datei.read_text(encoding="utf-8")) or {}


def vorbereiten(slug: str, liste: dict, originale: Path, ziel: Path, motivwahl: dict | None = None,
                zusatz: dict | None = None, bewertungen: list | None = None, produkt_id: int | None = None,
                mit_video: bool = True, ton: Path | None = None, auftrag: dict | None = None,
                namen_streng: bool = False) -> dict:
    """Legt <ziel>/<slug>/ neu an. Ergebnis: was geschrieben wurde (für die Ausgabe).

    Herkunftsprobe (renderer.namen): Fotos und Videos aus Ordnern mit fremder Nummer oder ALT fallen weg; mit
    `namen_streng` bricht der Artikel ab, wenn die ZIP aus so einem Ordner kommt und kein `stick_zip` im Auftrag steht."""
    from .namen import fremd, fremde, passt
    from .zuordnung import gewaehlte_zip
    auftrag = auftrag or {}
    zip_rel = gewaehlte_zip(liste, slug, originale, auftrag.get("stick_zip"))
    if not zip_rel:
        raise ValueError("keine Stickdatei-ZIP für diesen Artikel")
    info = liste.get("artikel", {}).get(slug, {})
    nummern = info.get("nummern", [])
    sicher = bool(auftrag.get("stick_zip")) or zip_rel == liste.get("download_wahl", {}).get(slug)  # Auftrag oder Shop-Download
    grund = None if sicher else fremd(zip_rel, nummern, slug)
    if namen_streng and grund:
        raise ValueError(f"ZIP aus {grund} ({zip_rel}): stick_zip im Auftrag festlegen")
    zip_passt = sicher or (grund is None and passt(zip_rel, slug))
    weg = fremde(info.get("bilder", []) + info.get("videos", []), nummern, slug)
    wahl = (motivwahl or {}).get(slug, {})
    if wahl.get("zip") and wahl["zip"] != zip_rel:       # Motivwahl lief mit einer anderen ZIP: Motiv und Drehung gelten nicht
        wahl = {}
    if wahl.get("fehler"):
        raise ValueError(f"Motivwahl fehlgeschlagen: {wahl['fehler']}")
    ordner = ziel / slug
    shutil.rmtree(ordner, ignore_errors=True)
    ordner.mkdir(parents=True)
    try:
        motiv = stickdatei_kopieren(originale / zip_rel, auftrag.get("stick_motiv") or wahl.get("motiv"), ordner / "stick")
        drehen = int(wahl.get("drehen") or 0)
        if auftrag.get("stick_drehen") is not None:        # fester Wert gilt vor dem Vorschlag
            drehen = int(auftrag["stick_drehen"])
        drehen = (drehen + int(auftrag.get("stick_drehen_plus") or 0)) % 360    # zusätzlich drehen (gegen den Uhrzeigersinn)
        (ordner / "stick.yml").write_text(
            yaml.safe_dump({"drehen": drehen, "motiv": motiv, "zip": zip_rel,
                            **{k: auftrag[k] for k in ("grundform", "welt") if auftrag.get(k)}},
                           allow_unicode=True), encoding="utf-8")
        fotos = []
        for i, rel in enumerate((r for r in (zusatz or {}).get(slug, {}).get("zusatz", []) if r not in weg), 1):
            (ordner / "zusatz").mkdir(exist_ok=True)
            zusatzfoto_kopieren(originale / rel, ordner / "zusatz" / f"{i:02d}.jpg", int(auftrag.get("zusatz_drehen") or 0))
            fotos.append(rel)
        videos = [originale / v for v in info.get("videos", []) if v not in weg]
        mit_video = mit_video and auftrag.get("video_ausschnitt", True) is not False
        video = video_waehlen(videos, auftrag.get("video_datei")) if mit_video and videos else None
        if video is not None:
            video_kopieren(video, ordner / "video.mp4")
        ton_genutzt = ton is not None and (video is None or not hat_ton(video))
        if ton_genutzt:         # ohne eigenes Video oder mit stummem: Nähmaschinenton aus einer anderen Aufnahme
            ton_kopieren(ton, ordner / "ton.m4a")
        bewertung = None
        if bewertungen and produkt_id is not None:
            from .varianten import bewertung_waehlen
            bewertung = bewertung_waehlen(bewertungen, produkt_id)
            if bewertung:
                (ordner / "bewertung.yml").write_text(yaml.safe_dump(bewertung, allow_unicode=True), encoding="utf-8")
    except Exception:
        shutil.rmtree(ordner, ignore_errors=True)       # nie ein halber Ordner: der Dienst hielte ihn für fertig
        raise
    return {"motiv": motiv, "drehen": drehen, "zusatzfotos": len(fotos), "bewertung": bool(bewertung),
            "zip_passt": zip_passt, "fremd": len(weg),
            "video": video.relative_to(originale).as_posix() if video is not None else None,
            "ton": ton.name if ton_genutzt else None}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("liste", type=Path, help="JSON von renderer.zuordnung")
    p.add_argument("originale", type=Path)
    p.add_argument("--ziel", type=Path, required=True)
    p.add_argument("--nur", required=True, help="Artikel (Slugs, mit Komma getrennt)")
    p.add_argument("--motivwahl", type=Path, help="motivwahl.json von renderer.motivwahl")
    p.add_argument("--zusatz", type=Path, help="zusatzbilder.json von renderer.zusatzbilder")
    p.add_argument("--bewertungen", type=Path, help="JSON der Store API /wp-json/wc/store/v1/products/reviews")
    p.add_argument("--artikel", type=Path, help="Ordner mit <slug>/produkt.json (für die Produkt-ID)")
    p.add_argument("--ohne-video", action="store_true", help="keinen Videoausschnitt (dann Kamerafahrt)")
    p.add_argument("--ton", type=Path, help="Aufnahme mit Nähmaschinenton für Artikel ohne eigenes Video (oder stummes)")
    p.add_argument("--auftraege", type=Path, help="Ordner mit <slug>.yml (video_datei, video_ausschnitt)")
    p.add_argument("--namen-streng", action="store_true",
                   help="Artikel abbrechen, wenn der Pfad der ZIP nicht zum Artikelnamen passt (renderer.namen)")
    a = p.parse_args(argv)
    bewertungen = json.loads(a.bewertungen.read_text(encoding="utf-8")) if a.bewertungen else None
    from .zuordnung import liste_laden
    liste = liste_laden(a.liste)
    motivwahl = json.loads(a.motivwahl.read_text(encoding="utf-8")) if a.motivwahl else None
    zusatz = json.loads(a.zusatz.read_text(encoding="utf-8")) if a.zusatz else None
    fehler = 0
    for slug in (s.strip() for s in a.nur.split(",") if s.strip()):
        from .zuordnung import kein_video
        if kein_video(liste, slug):
            print(f"AUSGELASSEN {slug}: Download ist keine Stickdatei, kein Video")
            continue
        try:
            pid = None
            if a.artikel and (a.artikel / slug / "produkt.json").is_file():
                pid = int(json.loads((a.artikel / slug / "produkt.json").read_text(encoding="utf-8"))["id"])
            r = vorbereiten(slug, liste, a.originale, a.ziel, motivwahl, zusatz, bewertungen, pid, not a.ohne_video, a.ton,
                            auftrag_lesen(a.auftraege, slug), a.namen_streng)
            print(f"OK     {slug}: Motiv {Path(r['motiv']).name}, {r['drehen']}°, {r['zusatzfotos']} Zusatzfotos, "
                  f"{'mit' if r['bewertung'] else 'ohne'} Bewertung, "
                  f"{'Video ' + Path(r['video']).name if r['video'] else 'Kamerafahrt'}"
                  f"{', Ton ' + r['ton'] if r['ton'] else ''}"
                  + (f", {r['fremd']} Dateien aus Ordnern mit fremder Nummer/ALT weggelassen" if r["fremd"] else "")
                  + ("" if r["zip_passt"] else " – Hinweis: ZIP-Name passt nicht zum Artikel"))
        except Exception as e:  # noqa: BLE001 – ein Artikel darf die übrigen nicht aufhalten
            fehler += 1
            print(f"FEHLER {slug}: {e}", file=sys.stderr)
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
