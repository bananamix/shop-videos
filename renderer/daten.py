"""Produktdaten (WooCommerce Store API) in Platzhalter für die Textvorlagen übersetzen.

Eingabe ist die öffentliche Antwort von /wp-json/wc/store/v1/products/<id>.
Hier stehen keine Zugangsdaten und keine Kundendaten.
"""
from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass, field
from pathlib import Path


def _text(wert: str) -> str:
    """HTML-Entities auflösen, Tags entfernen, Leerraum glätten."""
    wert = re.sub(r"<[^>]+>", " ", wert or "")
    wert = html.unescape(wert).replace("\xa0", " ")
    return re.sub(r"\s+", " ", wert).strip()


def satzanfang(wert: str) -> str:
    """Ersten Buchstaben groß schreiben, Rest unverändert ("carrots, onions" -> "Carrots, onions")."""
    return wert[:1].upper() + wert[1:] if wert else wert


def erster_satz(wert: str, max_zeichen: int = 140) -> str:
    teile = re.split(r"(?<=[.!?])\s+", _text(wert))
    satz = teile[0] if teile else ""
    return satz if len(satz) <= max_zeichen else satz[: max_zeichen - 1].rstrip() + "…"


@dataclass
class Produkt:
    id: int
    name: str
    slug: str
    permalink: str
    beschreibung: str
    tags: list[str]
    kategorien: list[str]
    attribute: dict[str, list[str]]
    bild_ids: list[int]
    roh: dict = field(repr=False, default_factory=dict)

    @classmethod
    def aus_store_api(cls, daten: dict) -> "Produkt":
        attribute: dict[str, list[str]] = {}
        for a in daten.get("attributes", []):
            name = _text(a.get("name", "")).rstrip(":").strip()
            # "Select size:" -> "size", "Select type:" -> "type"
            name = re.sub(r"^select\s+", "", name, flags=re.I).lower()
            attribute[name] = [_text(t["name"]) for t in a.get("terms", [])]
        bild_ids: list[int] = []
        for b in daten.get("images", []):
            if b["id"] not in bild_ids:  # Hauptbild steht oft zusätzlich in der Galerie
                bild_ids.append(b["id"])
        return cls(
            id=daten["id"],
            name=_text(daten["name"]),
            slug=daten["slug"],
            permalink=daten.get("permalink", ""),
            beschreibung=_text(daten.get("description", "")),
            tags=[_text(t["name"]) for t in daten.get("tags", [])],
            kategorien=[_text(k["name"]) for k in daten.get("categories", [])],
            attribute=attribute,
            bild_ids=bild_ids,
            roh=daten,
        )

    @classmethod
    def aus_datei(cls, pfad: Path) -> "Produkt":
        return cls.aus_store_api(json.loads(Path(pfad).read_text(encoding="utf-8")))

    def varianten_text(self) -> str:
        """Kurze Zeile zu den Varianten, leer wenn es keine gibt."""
        groessen = self.attribute.get("size")
        if groessen:
            reihenfolge = ["small", "medium", "large", "extra large"]
            groessen = sorted(groessen, key=lambda g: reihenfolge.index(g.lower()) if g.lower() in reihenfolge else 99)
            if len(groessen) == 1:
                return f"Size: {groessen[0]}"
            return f"{len(groessen)} sizes: " + " · ".join(groessen)
        typen = [t.lower() for t in self.attribute.get("type", [])]
        if "one design" in typen and "separate files" in typen:
            return "One design or separate files"
        return ""

    def platzhalter(self, stil: dict) -> dict[str, str]:
        hashtags = " ".join("#" + re.sub(r"[^a-z0-9]", "", t.lower()) for t in self.tags)
        return {
            "name": self.name,
            "name_satz": satzanfang(self.name),
            "varianten": self.varianten_text(),
            "formate": stil.get("formate", ""),
            "domain": stil.get("domain", ""),
            "link": self.permalink,
            "beschreibung_kurz": erster_satz(self.beschreibung),
            "tag_hashtags": hashtags,
        }
