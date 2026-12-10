"""SEO-Angaben je Video: Dateiname, Titel, Beschreibung, Alt-Text, MP4-Metadaten, VideoObject-Vorlage.

Regeln: .agents/skills/produktvideo/SKILL.md, Abschnitt 7. URLs und Upload-Datum füllt später der Upload-Schritt.
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

from .daten import Produkt, erster_satz, kurzname, satzanfang

ZUSATZ = "machine-embroidery-design"


def slugify(text: str, max_laenge: int = 70) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    if len(text) > max_laenge:
        text = text[:max_laenge].rsplit("-", 1)[0]
    return text


def angaben(produkt: Produkt, stil: dict) -> dict:
    name = satzanfang(kurzname(produkt.name))  # ohne "Machine embroidery …"-Vorsilbe, steht im Titel ohnehin
    formate = stil.get("formate", "")
    beschreibung = erster_satz(produkt.beschreibung, 160)
    if formate:
        beschreibung = f"{beschreibung} Formats: {formate.replace(' · ', ', ')}.".strip()
    return {
        "dateiname": f"{slugify(produkt.name)}-{ZUSATZ}",
        "titel": f"{name} – Machine Embroidery Design",
        "beschreibung": beschreibung,
        "alt_poster": f"{name} machine embroidery design by Elvesideas",
        "produkt_url": produkt.permalink,
    }


def mp4_metadaten(a: dict) -> dict[str, str]:
    return {"title": a["titel"], "comment": a["beschreibung"], "artist": "Elvesideas"}


def schreiben(pfad: Path, a: dict, dateien: dict) -> None:
    video_galerie = dateien.get("galerie", {})
    daten = {
        **a,
        "dateien": dateien,
        "video_object": {  # JSON-LD-Vorlage, Platzhalter füllt der Upload-Schritt
            "@context": "https://schema.org",
            "@type": "VideoObject",
            "name": a["titel"],
            "description": a["beschreibung"],
            "thumbnailUrl": f"<URL von {video_galerie.get('poster', '…')} nach Upload>",
            "contentUrl": f"<URL von {video_galerie.get('video', '…')} nach Upload>",
            "uploadDate": "<Datum des Uploads, ISO 8601>",
            "duration": "PT22.5S",
        },
    }
    Path(pfad).write_text(json.dumps(daten, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
