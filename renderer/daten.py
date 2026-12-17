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


# Vorsilben, die im Shop vor vielen Namen stehen und im Video doppelt wären ("Machine embroidery design" steht dort ohnehin)
NAME_VORSILBE = re.compile(r"^(machine embroidery|embroidery design)\s+(design\s+)?", re.I)
NAME_NACHSILBE = re.compile(r"\s*[–-]?\s*(machine embroidery( design)?|embroidery design)$", re.I)
# Beiwerk, das im Titel steht, aber nicht ins Video gehört (Freebie steht für "gratis" – kein Preis im Video)
NAME_BEIWERK = re.compile(r"\s*[–-]\s*(freebie|free standing lace|3d free standing lace)$", re.I)

GROESSEN_REIHENFOLGE = ["small", "medium", "large", "extra large"]


def kurzname(name: str) -> str:
    """Name ohne "Machine embroidery …"-Vorsilbe und ohne Beiwerk wie "– freebie"."""
    kurz = NAME_BEIWERK.sub("", NAME_NACHSILBE.sub("", NAME_VORSILBE.sub("", name))).strip(" –-")
    return kurz or name


def hauptname(name: str) -> str:
    """Teil vor dem Gedankenstrich: "Wild crocus – spring greetings from garden" -> "Wild crocus"."""
    return re.split(r"\s+[–-]\s+|:\s+", name, maxsplit=1)[0].strip()


def _zahl(wert: str) -> float:
    return float(wert.replace(",", "."))


def masse_aus_kurzbeschreibung(text: str) -> tuple[float, float] | None:
    """Eindeutige Maße "Size in cm: 9,70 x 16,63" -> (9.7, 16.63). Bei Spannen, Sets oder Listen: None."""
    m = re.search(r"size in cm\s*:\s*([\d,.]+)\s*x\s*([\d,.]+)\s*(?:cm\s*)?(?=size in inch|colou?rs|stitches|$)", text, re.I)
    if not m:
        return None
    try:
        return _zahl(m.group(1)), _zahl(m.group(2))
    except ValueError:
        return None


def ganzzahl_nach(text: str, wort: str) -> int | None:
    """Eindeutige Zahl nach "Stitches:" oder "Colors:" ("33.120" -> 33120). Bei Spannen ("3 – 6", "to", "/"): None."""
    m = re.search(wort + r"\s*:\s*([\d.]+)\s*(?=size|colou?rs|stitches|$)", text, re.I)
    if not m or re.fullmatch(r"\d{1,3}(\.\d{3})*|\d+", m.group(1)) is None:
        return None
    return int(m.group(1).replace(".", ""))


def _cm(wert: float) -> str:
    return f"{wert:.1f}".rstrip("0").rstrip(".")


# --- Deutsche Shops (elfenidee): Texte stehen in der Langbeschreibung, Kategorien sind deutsch ---
NAME_VORSILBE_DE = re.compile(r"^((ITH|FSL)\s+)?stickdatei(en)?\s+", re.I)
NAME_RAHMEN_DE = re.compile(r"(\s+[–-])?\s+\d+\s*[x×]\s*\d+\s*cm(\s+Stickrahmen)?$|\s+[–-]\s+Stickdatei(en)?$", re.I)
GRATIS_KATEGORIE_DE = "kostenlose stickdateien - kostproben"
# Kategorien, die keine Themen sind (Größe, Technik, Sammelkategorien): kein Hashtag
KATEGORIE_OHNE_HASHTAG_DE = re.compile(r"rahmen$|^(alle stickdateien|sticktechniken|aktuelles|beliebt|neuheiten|sonstige designs)$|kostenlose|effektfolie", re.I)


def kurzname_de(name: str) -> str:
    kurz = NAME_RAHMEN_DE.sub("", NAME_VORSILBE_DE.sub("", name)).strip(" –-")
    return kurz or name


def zahl_de(wert: float, stellen: int = 1) -> str:
    return f"{wert:.{stellen}f}".rstrip("0").rstrip(".").replace(".", ",") if stellen else str(int(wert))


def _einzelwert_de(text: str, wort: str) -> str | None:
    """Wert nach "Wort:" bis zum nächsten Stichwort; None, wenn mehrere Motive/Spannen (Doppelpunkt im Wert, "bis", "je")."""
    m = re.search(wort + r"\s*:\s*(.+?)(?=\s+(?:Motivgrößen?|Farben|Stiche)\s*:|$)", text)
    if not m:
        return None
    wert = m.group(1).strip()
    return None if ":" in wert else wert


@dataclass
class Produkt:
    id: int
    name: str
    slug: str
    permalink: str
    beschreibung: str
    kurzbeschreibung: str
    tags: list[str]
    kategorien: list[str]
    attribute: dict[str, list[str]]
    bild_ids: list[int]
    roh: dict = field(repr=False, default_factory=dict)
    name_video: str = ""   # auftrag.yml: name_video – kürzerer Name für die Texte im Video, wenn der Shopname nicht auf 2 Zeilen passt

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
            kurzbeschreibung=_text(daten.get("short_description", "")),
            tags=[_text(t["name"]) for t in daten.get("tags", [])],
            kategorien=[_text(k["name"]) for k in daten.get("categories", [])],
            attribute=attribute,
            bild_ids=bild_ids,
            roh=daten,
        )

    @classmethod
    def aus_datei(cls, pfad: Path) -> "Produkt":
        return cls.aus_store_api(json.loads(Path(pfad).read_text(encoding="utf-8")))

    @property
    def sku(self) -> str:
        """Artikelnummer: SKU des Produkts, sonst die erste SKU einer Variante, sonst leer."""
        kandidaten = [self.roh.get("sku")] + [v.get("sku") for v in self.roh.get("variations") or []]
        return next((str(k).strip() for k in kandidaten if k and str(k).strip()), "")

    def varianten_text(self) -> str:
        """Kurze Zeile zu den Varianten, leer wenn es keine gibt."""
        groessen = self.attribute.get("size")
        if groessen:
            r = GROESSEN_REIHENFOLGE
            groessen = sorted(groessen, key=lambda g: r.index(g.lower()) if g.lower() in r else 99)
            if len(groessen) == 1:
                return f"Size: {groessen[0]}"
            return f"{len(groessen)} sizes: " + " · ".join(groessen)
        typen = [t.lower() for t in self.attribute.get("type", [])]
        if "one design" in typen and "separate files" in typen:
            return "One design or separate files"
        if len(typen) > 1:  # Motive zur Auswahl; die Namen sind teils deutsch, daher nur die Anzahl
            return f"{len(typen)} motifs to choose from"
        return ""

    def art_text(self) -> str:
        """Art des Designs: FSL und In-the-hoop gesondert, sonst allgemein."""
        kategorien = {k.lower() for k in self.kategorien}
        if "fsl" in kategorien or re.search(r"free standing lace|\bfsl\b", self.name, re.I):
            return "Free standing lace (FSL)"
        if "in the hoop" in {t.lower() for t in self.tags} or re.search(r"\bith\b|in the hoop", self.name, re.I):
            return "In-the-hoop design"
        return "Machine embroidery design"

    def ist_gratis(self) -> bool:
        """Gratis-Designs stehen im Shop in der Kategorie "free embroidery"."""
        return "free embroidery" in {k.lower() for k in self.kategorien}

    def masse_text(self) -> str:
        """ "Size: 9.7 × 16.6 cm (3.8 × 6.5 in)" – nur bei eindeutigen Maßen und ohne Größenauswahl.

        Zoll werden aus cm berechnet, weil die Zoll-Angaben im Shop nicht immer stimmen.
        """
        if self.attribute.get("size"):
            return ""
        masse = masse_aus_kurzbeschreibung(self.kurzbeschreibung)
        if not masse:
            return ""
        b, h = masse
        return f"Size: {_cm(b)} × {_cm(h)} cm ({b / 2.54:.1f} × {h / 2.54:.1f} in)"

    def stiche_text(self) -> str:
        stiche = ganzzahl_nach(self.kurzbeschreibung, "stitches")
        farben = ganzzahl_nach(self.kurzbeschreibung, "colou?rs")
        teile = []
        if farben:
            teile.append(f"{farben} colour" + ("s" if farben > 1 else ""))
        if stiche:
            teile.append(f"approx. {stiche} stitches")
        return " · ".join(teile)

    def hashtags(self) -> str:
        """Tags und Art als Hashtags, ohne Doppelte."""
        roh = list(self.tags)
        art = self.art_text()
        if art.startswith("Free standing"):
            roh += ["freestandinglace", "fsl"]
        elif art.startswith("In-the-hoop"):
            roh += ["inthehoop", "ith"]
        if self.ist_gratis():
            roh += ["freeembroidery", "freebie"]
        tags: list[str] = []
        for t in roh:
            h = re.sub(r"[^a-z0-9]", "", t.lower())
            if h and h not in tags:
                tags.append(h)
        return " ".join("#" + h for h in tags)

    # --- deutsch ---
    def ist_gratis_de(self) -> bool:
        return GRATIS_KATEGORIE_DE in {k.lower() for k in self.kategorien}

    def art_text_de(self) -> str:
        kategorien = {k.lower() for k in self.kategorien}
        if "free standing lace" in kategorien or re.match(r"fsl\b", self.name, re.I):
            return "Free Standing Lace (FSL)"
        if "ith" in kategorien or re.match(r"ith\b", self.name, re.I):
            return "In-the-Hoop-Stickdatei"
        return "Stickdatei für die Stickmaschine"

    def varianten_text_de(self) -> str:
        rahmen = []
        for t in self.attribute.get("stickrahmengröße", []):
            m = re.fullmatch(r"(\d+)\s*x\s*(\d+)\s*cm", t)
            if m:
                rahmen.append((int(m.group(1)) * int(m.group(2)), f"{m.group(1)}×{m.group(2)}"))
        if len(rahmen) < 2:
            return ""
        if len(rahmen) > 3:   # passt nicht auf 2 Zeilen zu 28 Zeichen
            return f"{len(rahmen)} Rahmengrößen"
        return f"{len(rahmen)} Rahmengrößen: " + " · ".join(r for _, r in sorted(rahmen)) + " cm"

    def masse_text_de(self) -> str:
        if self.attribute.get("stickrahmengröße") and len(self.attribute["stickrahmengröße"]) > 1:
            return ""
        w = _einzelwert_de(self.beschreibung, r"Motivgröße")
        m = re.fullmatch(r"([\d,.]+)\s*x\s*([\d,.]+)\s*cm", w or "")
        if not m:
            return ""
        return f"Größe: {zahl_de(_zahl(m.group(1)))} × {zahl_de(_zahl(m.group(2)))} cm"

    def stiche_text_de(self) -> str:
        farben = _einzelwert_de(self.beschreibung, "Farben")
        stiche = _einzelwert_de(self.beschreibung, "Stiche")
        teile = []
        if farben and re.fullmatch(r"\d+", farben):
            teile.append(f"{farben} Farbe" + ("n" if int(farben) != 1 else ""))
        m = re.fullmatch(r"ca\.\s*(\d+)", stiche or "")
        if m:
            teile.append(f"ca. {int(m.group(1)):,}".replace(",", ".") + " Stiche")
        return " · ".join(teile)

    def hashtags_de(self) -> str:
        roh = ["Stickdatei", "Stickmaschine", "Embroidery"] + [k for k in self.kategorien if not KATEGORIE_OHNE_HASHTAG_DE.search(k)]
        if self.ist_gratis_de():
            roh += ["Freebie", "KostenloseStickdatei"]
        tags: list[str] = []
        for t in roh:
            h = re.sub(r"[^a-z0-9äöüß]", "", t.lower())
            if h and h not in tags:
                tags.append(h)
        return " ".join("#" + h for h in tags)

    def platzhalter_de(self, stil: dict) -> dict[str, str]:
        kurz = kurzname_de(self.name_video or self.name)
        gratis = self.ist_gratis_de()
        return {
            "name": self.name,
            "name_satz": satzanfang(kurz),
            "name_haupt": satzanfang(hauptname(kurz)),
            "art": self.art_text_de(),
            "gratis": "Gratis-Download" if gratis else "",
            "download": "Gratis-Download" if gratis else "Sofort-Download",
            "varianten": self.varianten_text_de(),
            "masse": self.masse_text_de(),
            "stiche": self.stiche_text_de(),
            "formate": stil.get("formate", ""),
            "formate_zeile": f"Formate: {stil['formate']}" if stil.get("formate") else "",
            "domain": stil.get("domain", ""),
            "link": self.permalink,
            "beschreibung_kurz": erster_satz(self.kurzbeschreibung or self.beschreibung),
            "tag_hashtags": self.hashtags_de(),
        }

    def platzhalter(self, stil: dict) -> dict[str, str]:
        if stil.get("sprache") == "de":
            return self.platzhalter_de(stil)
        kurz = kurzname(self.name_video or self.name)
        return {
            "name": self.name,
            "name_satz": satzanfang(kurz),
            "name_haupt": satzanfang(hauptname(kurz)),
            "art": self.art_text(),
            "gratis": "Free download" if self.ist_gratis() else "",
            "download": "Free download" if self.ist_gratis() else "Instant download",
            "varianten": self.varianten_text(),
            "masse": self.masse_text(),
            "stiche": self.stiche_text(),
            "formate": stil.get("formate", ""),
            "domain": stil.get("domain", ""),
            "link": self.permalink,
            "beschreibung_kurz": erster_satz(self.beschreibung),
            "tag_hashtags": self.hashtags(),
        }
