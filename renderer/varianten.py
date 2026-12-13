"""Stilvarianten für den Prototyp (docs/qualitaet-phase5.md): 25 ähnliche, aber unterschiedliche Abläufe.

Jeder Artikel in `stil/<shop>/artikel_varianten.yml` hat seine feste Variante, sonst wird sie reproduzierbar aus der Produkt-ID gewählt (wie Bewegung und Übergang im bisherigen Renderer);
`--variante N` erzwingt eine. Definitionen: `stil/<shop>/varianten.yml`.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, fields
from pathlib import Path

import yaml

from .daten import _text

ERLAUBT = {
    "schrift": {"kaushan", "dancing", "caveat", "satisfy"},
    "hintergrund": {"creme", "salbei", "sand", "rose", "nebel"},
    "hook": {"karte", "karte_gross", "vollbild"},
    "nah": {"fenster", "vollbild"},
    "nah_bewegung": {"zoom", "schwenk"},
    "layout": {"raster", "streu", "treppe"},
    "eintritt": {"kante", "oben", "pop", "gleiten"},
    "wischer": {"reissverschluss", "spirale", "kreis", "schieben"},
    "slot": {"karte", "fenster"},
    "naht": {"herz", "hell"},
    "rahmen": {"naht", "doppelt", "keiner"},
    "reel_foto": {"rahmen", "polaroid", "fenster", "rund"},
    "reel_uebergang": {"blende", "wischer", "schieben", "zoom"},
    "reel_text": {"unten", "oben"},
    "reel_folge": {"maschine", "sim"},
    "form": {"karten", "rahmen", "kamerafahrt"},   # Grundform des Galerie-Videos (kamerafahrt = E, bisher veröffentlicht, clip.py) (docs/qualitaet-phase5.md, Grundformen)
    "welt": {"hell", "anthrazit", "nacht", "walnuss"},   # Farbwelt der Grundformen außer "karten"
}

# Hintergrundfarben des Leinens (RGB)
TINTEN = {"creme": (246, 243, 238), "salbei": (231, 240, 235), "sand": (244, 236, 223),
          "rose": (248, 236, 236), "nebel": (235, 241, 246)}

# Plätze der fünf Karten je Layout und Format: (Mitte x, Mitte y, Winkel, Breite). Platz 0 gehört der Hook-Karte.
LAYOUTS = {
    "raster": {
        "galerie": [(290, 245, -6, 330), (780, 225, 5, 330), (270, 610, 4, 330), (790, 600, -5, 330),
                    (540, 420, 2, 360)],
        "reel": [(270, 480, -6, 440), (710, 460, 5, 440), (260, 960, 4, 440), (720, 980, -5, 440),
                 (490, 720, 2, 470)],
    },
    "streu": {
        "galerie": [(300, 300, -9, 380), (770, 240, 7, 320), (250, 650, 6, 320), (800, 640, -7, 350),
                    (540, 450, -2, 300)],
        "reel": [(280, 470, -9, 470), (700, 420, 7, 420), (250, 950, 6, 420), (705, 1000, -7, 450),
                 (490, 720, -2, 380)],
    },
    "treppe": {      # Diagonale von links oben nach rechts unten, zwei kleine Karten als Akzent
        "galerie": [(230, 235, -6, 360), (470, 345, 4, 360), (710, 455, -4, 360), (850, 215, 6, 260),
                    (300, 700, -5, 260)],
        "reel": [(240, 420, -6, 420), (440, 640, 4, 420), (640, 860, -4, 420), (790, 360, 6, 300),
                 (300, 1090, -5, 300)],
    },
}


@dataclass(frozen=True)
class Variante:
    name: str
    schrift: str = "kaushan"
    hintergrund: str = "creme"
    hook: str = "karte"
    nah: str = "fenster"
    nah_bewegung: str = "zoom"
    layout: str = "raster"
    eintritt: str = "kante"
    wischer: str = "reissverschluss"
    slot: str = "karte"
    naht: str = "herz"
    rahmen: str = "naht"      # Rahmen im Abschluss
    reel_foto: str = "rahmen"        # Darstellung der Fotos im Reel
    reel_uebergang: str = "blende"   # Wechsel zwischen den Fotos im Reel
    reel_text: str = "unten"         # Lage der Textbänder im Reel
    reel_folge: str = "maschine"     # was im Reel zuerst kommt: Maschinenvideo oder Simulation
    form: str = "karten"             # Grundform: karten = Leinen und Karten, rahmen = Stickrahmen-Bühne, kamerafahrt = bisher veröffentlicht (E)
    welt: str = "walnuss"            # Farbwelt für form != karten (Standard seit 12.12.2026, Entscheidung Clemens)

    def __post_init__(self):
        for feld, erlaubt in ERLAUBT.items():
            if getattr(self, feld) not in erlaubt:
                raise ValueError(f"Variante '{self.name}': {feld} = {getattr(self, feld)!r}, erlaubt: {sorted(erlaubt)}")


def laden(stil_ordner: Path) -> list[Variante]:
    daten = yaml.safe_load((stil_ordner / "varianten.yml").read_text(encoding="utf-8"))
    bekannt = {f.name for f in fields(Variante)}
    ergebnis = []
    for eintrag in daten["varianten"]:
        unbekannt = set(eintrag) - bekannt
        if unbekannt:
            raise ValueError(f"Variante '{eintrag.get('name')}': unbekannte Felder {sorted(unbekannt)}")
        ergebnis.append(Variante(**eintrag))
    return ergebnis


def fuer_artikel(stil_ordner: Path, varianten: list[Variante], slug: str) -> Variante | None:
    """Fest zugeordnete Variante aus artikel_varianten.yml, sonst None."""
    datei = stil_ordner / "artikel_varianten.yml"
    if not datei.is_file():
        return None
    name = (yaml.safe_load(datei.read_text(encoding="utf-8")) or {}).get(slug)
    if name is None:
        return None
    for v in varianten:
        if v.name == name:
            return v
    raise ValueError(f"artikel_varianten.yml: {slug} verweist auf unbekannte Variante {name!r}")


def grundform_fest(stil_ordner: Path, slug: str) -> str | None:
    """Grundform des Artikels aus artikel_grundformen.yml, sonst None (dann gilt die Form der Variante)."""
    datei = stil_ordner / "artikel_grundformen.yml"
    if not datei.is_file():
        return None
    form = (yaml.safe_load(datei.read_text(encoding="utf-8")) or {}).get(slug)
    if form is not None and form not in ERLAUBT["form"]:
        raise ValueError(f"artikel_grundformen.yml: {slug} hat unbekannte Grundform {form!r}")
    return form


def waehlen(varianten: list[Variante], produkt_id: int, nummer: int | None = None) -> Variante:
    """nummer zählt ab 1 (wie in der Doku); sonst reproduzierbar aus der Produkt-ID."""
    if nummer is not None:
        return varianten[(nummer - 1) % len(varianten)]
    return varianten[random.Random(produkt_id).randrange(len(varianten))]


def vorname(name: str) -> str:
    """Erstes Wort des Namens, nur Buchstaben, erster Buchstabe groß; „Anonymous“ und Leeres ergeben ""."""
    erstes = (_text(name).split() or [""])[0]
    erstes = "".join(c for c in erstes if c.isalpha() or c in "-'")
    if len(erstes) < 2 or erstes.lower() in {"anonymous", "anonym", "guest", "customer"}:
        return ""
    return erstes[0].upper() + erstes[1:]


def bewertung_waehlen(bewertungen: list[dict], produkt_id: int, max_zeichen: int = 66) -> dict | None:
    """Kürzeste Auswahl: eine 5-Sterne-Bewertung, die als Zitat auf die Karte passt (Entscheidung Clemens, 10.12.2026).

    Eingabe ist die Liste der Store API (`/wp-json/wc/store/v1/products/reviews`). Der Text wird nur angezeigt
    (HTML entfernt), nie ausgeführt. Vom Namen wird nur der Vorname übernommen (`vorname`, sonst leer)."""
    kandidaten = []
    for b in bewertungen:
        if int(b.get("product_id", 0)) != int(produkt_id) or int(b.get("rating", 0)) != 5:
            continue
        text = _text(b.get("review", ""))
        if 12 <= len(text) <= max_zeichen:
            kandidaten.append({"text": text, "rating": 5, "verified": bool(b.get("verified")),
                               "vorname": vorname(b.get("reviewer", ""))})
    kandidaten.sort(key=lambda k: (-k["rating"], -len(k["text"])))
    return kandidaten[0] if kandidaten else None
