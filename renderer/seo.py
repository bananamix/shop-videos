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


PIN_KERN_DE = re.compile(r"^(?:FSL|ITH)\s+|\s+[–-]\s+(?:\d+\s+)?(?:FSL\s+|ITH\s+)?Stickdatei(?:en)?(?:\s+für\s.+)?$", re.I)


def pin_kern_de(name: str) -> str:
    """Motivname ohne Wörter, die der Pin-Titel ohnehin nennt (Stickdatei, FSL, ITH, Rahmengröße)."""
    kern = PIN_KERN_DE.sub("", kurzname_de(name)).strip(" –-")
    return satzanfang(kern or kurzname_de(name))


def pinterest_de(produkt: Produkt, stil: dict) -> dict:
    """Deutsche Pin-Texte für elfenidee (Entscheidung 16 im Konzept, 15.12.2026): gleiche Grenzen wie englisch.

    Rückfall, wenn `pinterest/texte/<shop>.yml` für den Artikel nichts hat: Suchbegriff vorn im Titel, jede Angabe nur
    einmal (Clemens 20.12.2026: keine Wiederholung von „Stickdatei für die Stickmaschine“, keine Formatliste).

    Gratis-Artikel: Der Hinweis kommt aus `stil.yml: pin_gratis_hinweis` (z. B. ob eine Anmeldung nötig ist), damit der Pin
    nichts verspricht, was der Shop nicht hält; ohne Angabe „Gratis-Download.“
    """
    kern = pin_kern_de(produkt.name)
    art = produkt.art_text_de()
    art_kurz = {"Free Standing Lace (FSL)": "FSL Stickdatei", "In-the-Hoop-Stickdatei": "ITH Stickdatei"}.get(art, "Stickdatei")
    titel = _kuerzen(f"{kern} – {art_kurz} für die Stickmaschine", PIN_TITEL_MAX)
    teile = [_einleitung_de(produkt)]
    for zusatz in (produkt.varianten_text_de(), produkt.masse_text_de(), produkt.stiche_text_de()):
        if zusatz:
            teile.append(f"{zusatz}.")
    domain = stil.get("domain", "")
    if produkt.ist_gratis_de():
        teile.append(stil.get("pin_gratis_hinweis") or "Gratis-Download.")
        if domain:
            teile.append(f"{satzanfang(von_marke(stil))} – {domain}")
    elif domain:
        teile.append(f"Sofort-Download {von_marke(stil)} – {domain}")
    basis = " ".join(t for t in teile if t)
    tags = " ".join(produkt.hashtags_de().split()[:PIN_HASHTAGS_MAX])
    beschreibung = _kuerzen(basis, PIN_BESCHREIBUNG_MAX - len(tags) - 2) + (f"\n\n{tags}" if tags else "")
    return {
        "titel": titel,
        "beschreibung": beschreibung,
        "alt_text": f"{kern} – {art_kurz} {von_marke(stil)}",
        "link": produkt.permalink,
    }


def facebook(produkt: Produkt, stil: dict) -> dict:
    """Facebook-Caption zum Reel (Phase 7): eigene Texte, nicht die von Instagram. Ohne Hashtag-Block, mit Link in den Shop.

    Aufbau: Motiv und Art, ein bis zwei Sätze zum Artikel, Link. Kein Preis. Bei `sprache: de` deutsch.
    """
    marke = stil.get("marke", "Elvesideas")
    if stil.get("sprache") == "de":
        art = produkt.art_text_de()
        art_kurz = {"Free Standing Lace (FSL)": "FSL Stickdatei", "In-the-Hoop-Stickdatei": "ITH Stickdatei"}.get(art, "Stickdatei")
        kopf = f"{pin_kern_de(produkt.name)} – {art_kurz} für die Stickmaschine"
        saetze = [_einleitung_de(produkt)]
        saetze += [f"{z}." for z in (produkt.varianten_text_de(), produkt.masse_text_de(), produkt.stiche_text_de()) if z]
        if produkt.ist_gratis_de():
            saetze.append(stil.get("pin_gratis_hinweis") or "Gratis-Download.")
            aufruf = f"Hier bei {marke} herunterladen"
        else:
            aufruf = f"Sofort-Download bei {marke}"
    else:
        kopf = f"{satzanfang(kurzname(produkt.name))} – {produkt.art_text()}"
        saetze = [erster_satz(produkt.beschreibung, 200)]
        if produkt.stiche_text():
            saetze.append(f"{produkt.stiche_text()}.")
        formate = stil.get("formate", "")
        if formate:
            saetze.append(f"Formats: {formate.replace(' · ', ', ')}.")
        if produkt.ist_gratis():
            saetze.append("Free download.")
            aufruf = f"Get it at {marke}"
        else:
            aufruf = f"Instant download at {marke}"
    link = produkt.permalink
    teile = [kopf, " ".join(s for s in saetze if s), f"{aufruf}: {link}" if link else ""]
    return {"text": "\n\n".join(t for t in teile if t), "link": link}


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
        "facebook": facebook(produkt, stil),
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
