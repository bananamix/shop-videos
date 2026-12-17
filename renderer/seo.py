"""SEO-Angaben je Video: Dateiname, Titel, Beschreibung, Alt-Text, MP4-Metadaten, VideoObject-Vorlage.

Regeln: .agents/skills/produktvideo/SKILL.md, Abschnitt 7. URLs und Upload-Datum füllt später der Upload-Schritt.
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

from .daten import Produkt, erster_satz, kurzname, kurzname_de, satzanfang

ZUSATZ = "machine-embroidery-design"


def slugify(text: str, max_laenge: int = 70) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    if len(text) > max_laenge:
        text = text[:max_laenge].rsplit("-", 1)[0]
    return text


def dateiname(produkt: Produkt) -> str:
    """Beginnt mit der SKU (Clemens, 13.12.2026): `<sku>-<name>-machine-embroidery-design`; ohne SKU wie bisher ohne Nummer."""
    teile = [slugify(produkt.sku), slugify(produkt.name, 60), ZUSATZ]
    return "-".join(t for t in teile if t)


def von_marke(stil: dict) -> str:
    """„by Elvesideas“ bzw. „von Elfenidee“ (stil.yml: marke, von; Clemens 14.12.2026)."""
    return f"{stil.get('von', 'by')} {stil.get('marke', 'Elvesideas')}"


PIN_TITEL_MAX = 100          # Pinterest zeigt etwa 40 Zeichen, erlaubt sind 100: Suchbegriff nach vorn
PIN_BESCHREIBUNG_MAX = 500
PIN_HASHTAGS_MAX = 4         # Pinterest empfiehlt wenige Hashtags; sie stehen am Ende der Beschreibung


def _kuerzen(text: str, maximum: int) -> str:
    return text if len(text) <= maximum else text[: maximum - 1].rsplit(" ", 1)[0].rstrip(" ,;:–-") + "…"


def pinterest(produkt: Produkt, stil: dict) -> dict:
    """Pin-Texte für Pinterest (Phase 6): Suchbegriff im Titel, Schlüsselwörter in der Beschreibung, Link zur Produktseite.

    Unabhängig von der Grundform des Videos. Kein Preis (Angebote wechseln wöchentlich); „Free download“ nur bei Gratis-Artikeln.
    Board und Veröffentlichung legt der Workflow nach Freigabe fest, nicht der Renderer.
    Bei `sprache: de` (elfenidee) deutsche Texte, siehe `pinterest_de`.
    """
    if stil.get("sprache") == "de":
        return pinterest_de(produkt, stil)
    name = satzanfang(kurzname(produkt.name))
    art = produkt.art_text()
    titel = _kuerzen(f"{name} – {art}", PIN_TITEL_MAX)
    teile = [erster_satz(produkt.beschreibung, 200)]
    teile.append(f"{art} for your embroidery machine.")
    if produkt.ist_gratis():
        teile.append("Free download.")
    stiche = produkt.stiche_text()
    if stiche:
        teile.append(f"{stiche}.")
    formate = stil.get("formate", "")
    if formate:
        teile.append(f"Formats: {formate.replace(' · ', ', ')}.")
    domain = stil.get("domain", "")
    if domain:
        teile.append(f"{satzanfang(von_marke(stil))} – {domain}")
    basis = " ".join(t for t in teile if t)
    tags = " ".join(produkt.hashtags().split()[:PIN_HASHTAGS_MAX])
    beschreibung = _kuerzen(basis, PIN_BESCHREIBUNG_MAX - len(tags) - 2) + (f"\n\n{tags}" if tags else "")
    return {
        "titel": titel,
        "beschreibung": beschreibung,
        "alt_text": f"{name} {art.lower()} {von_marke(stil)}",
        "link": produkt.permalink,
    }


# Technische Angaben stehen in der deutschen Langbeschreibung oft vorn; als erster Satz taugen sie nicht
TECHNIK_DE = re.compile(r"^\s*(Motivgrößen?|Farben|Stiche|Stickrahmen|Rahmengrößen?)\s*:", re.I)


def _einleitung_de(produkt: Produkt) -> str:
    for quelle in (produkt.kurzbeschreibung, produkt.beschreibung):
        satz = erster_satz(quelle, 200)
        if satz and not TECHNIK_DE.match(satz):
            return satz
    return ""


def pinterest_de(produkt: Produkt, stil: dict) -> dict:
    """Deutsche Pin-Texte für elfenidee (Entscheidung 16 im Konzept, 15.12.2026): gleiche Grenzen wie englisch.

    Gratis-Artikel: Der Hinweis kommt aus `stil.yml: pin_gratis_hinweis` (z. B. ob eine Anmeldung nötig ist), damit der Pin
    nichts verspricht, was der Shop nicht hält; ohne Angabe „Gratis-Download.“
    """
    name = satzanfang(kurzname_de(produkt.name))
    art = produkt.art_text_de()
    titel = _kuerzen(f"{name} – {art}", PIN_TITEL_MAX)
    teile = [_einleitung_de(produkt)]
    if produkt.ist_gratis_de():
        teile.append(stil.get("pin_gratis_hinweis") or "Gratis-Download.")
    else:
        teile.append(f"{art} zum Sofort-Download.")
    for zusatz in (produkt.varianten_text_de(), produkt.masse_text_de(), produkt.stiche_text_de()):
        if zusatz:
            teile.append(f"{zusatz}.")
    formate = stil.get("formate", "")
    if formate:
        teile.append(f"Formate: {formate.replace(' · ', ', ')}.")
    domain = stil.get("domain", "")
    if domain:
        teile.append(f"{satzanfang(von_marke(stil))} – {domain}")
    basis = " ".join(t for t in teile if t)
    tags = " ".join(produkt.hashtags_de().split()[:PIN_HASHTAGS_MAX])
    beschreibung = _kuerzen(basis, PIN_BESCHREIBUNG_MAX - len(tags) - 2) + (f"\n\n{tags}" if tags else "")
    return {
        "titel": titel,
        "beschreibung": beschreibung,
        "alt_text": f"{name} – {art} {von_marke(stil)}",
        "link": produkt.permalink,
    }


def angaben(produkt: Produkt, stil: dict) -> dict:
    name = satzanfang(kurzname(produkt.name))  # ohne "Machine embroidery …"-Vorsilbe, steht im Titel ohnehin
    formate = stil.get("formate", "")
    beschreibung = erster_satz(produkt.beschreibung, 160)
    if formate:
        beschreibung = f"{beschreibung} Formats: {formate.replace(' · ', ', ')}.".strip()
    return {
        "dateiname": dateiname(produkt),
        "titel": f"{name} – Machine Embroidery Design",
        "beschreibung": beschreibung,
        "alt_poster": f"{name} machine embroidery design {von_marke(stil)}",
        "produkt_url": produkt.permalink,
        "pinterest": pinterest(produkt, stil),
        "marke": stil.get("marke", "Elvesideas"),
    }


def mp4_metadaten(a: dict) -> dict[str, str]:
    return {"title": a["titel"], "comment": a["beschreibung"], "artist": a.get("marke", "Elvesideas")}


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
            "duration": f"PT{video_galerie.get('sekunden', 22.5):g}S",   # Länge des Galerie-Videos (elfenidee länger)
        },
    }
    Path(pfad).write_text(json.dumps(daten, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
