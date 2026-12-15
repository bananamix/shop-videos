"""Textvorlagen laden, passende Vorlage wählen, Platzhalter füllen und prüfen."""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .daten import Produkt

PLATZHALTER = re.compile(r"\{([a-z_]+)\}")


class VorlagenFehler(ValueError):
    """Text passt nicht in die Vorlage (zu lang, Pflichtfeld leer, unbekannter Platzhalter)."""


@dataclass
class Vorlage:
    name: str
    prioritaet: int
    verwendung: list[str]
    tags: list[str]
    monate: list[int]
    szenen: dict
    caption: str
    regeln: dict
    kategorien: list[str] = field(default_factory=list)

    @classmethod
    def laden(cls, pfad: Path) -> "Vorlage":
        d = yaml.safe_load(Path(pfad).read_text(encoding="utf-8"))
        passt = d.get("passt_wenn") or {}
        return cls(
            name=d["name"],
            prioritaet=int(d.get("prioritaet", 0)),
            verwendung=list(d.get("verwendung", ["galerie", "reel"])),
            tags=[t.lower() for t in passt.get("tags", [])],
            monate=[int(m) for m in passt.get("monate", [])],
            szenen=d["szenen"],
            caption=d.get("caption", ""),
            regeln=d.get("regeln", {}),
            kategorien=[k.lower() for k in passt.get("kategorien", [])],
        )

    def passt_inhaltlich(self, produkt: Produkt) -> bool:
        """Tags und Kategorien (je mindestens eine Übereinstimmung), ohne Monat und Verwendung."""
        if self.tags and not {t.lower() for t in produkt.tags} & set(self.tags):
            return False
        if self.kategorien and not {k.lower() for k in produkt.kategorien} & set(self.kategorien):
            return False
        return True

    def passt(self, produkt: Produkt, verwendung: str, datum: dt.date) -> bool:
        if verwendung not in self.verwendung:
            return False
        if self.monate and datum.month not in self.monate:
            return False
        return self.passt_inhaltlich(produkt)


def alle_vorlagen(ordner: Path) -> list[Vorlage]:
    return [Vorlage.laden(p) for p in sorted(Path(ordner).glob("*.yml"))]


def waehle(vorlagen: list[Vorlage], produkt: Produkt, verwendung: str,
           datum: dt.date | None = None, erzwungen: str | None = None) -> Vorlage:
    """Erzwungene Vorlage (auftrag.yml) > höchste Priorität unter den passenden."""
    datum = datum or dt.date.today()
    if erzwungen:
        for v in vorlagen:
            if v.name == erzwungen:
                return v
        raise VorlagenFehler(f"Vorlage '{erzwungen}' gibt es nicht")
    passende = [v for v in vorlagen if v.passt(produkt, verwendung, datum)]
    if not passende:
        raise VorlagenFehler(f"keine Vorlage für Verwendung '{verwendung}'")
    return max(passende, key=lambda v: v.prioritaet)


def fuelle(text: str, werte: dict[str, str]) -> str:
    def ersetze(m: re.Match) -> str:
        schluessel = m.group(1)
        if schluessel not in werte:
            raise VorlagenFehler(f"unbekannter Platzhalter {{{schluessel}}}")
        return werte[schluessel]
    return PLATZHALTER.sub(ersetze, text).strip()


def zeilen_umbruch(text: str, max_zeichen: int) -> list[str] | None:
    """Text auf höchstens 2 Zeilen zu je max_zeichen umbrechen (nur an Leerzeichen); None, wenn es nicht geht."""
    if len(text) <= max_zeichen:
        return [text]
    woerter = text.split()
    for i in range(len(woerter) - 1, 0, -1):  # erste Zeile so voll wie möglich
        # "·" am Zeilenrand fällt weg (wie im Clip, `Clip.umbrechen`): "23900 stitches · 10 colours · 10 trims"
        a, b = " ".join(woerter[:i]).rstrip(" ·"), " ".join(woerter[i:]).lstrip("· ")
        if a and b and len(a) <= max_zeichen:
            return [a, b] if len(b) <= max_zeichen else None
    return None


MAX_INFO_ZEILEN = 4  # so viele Detail-Einstellungen hat der Clip (clip.schnittplan)
INSTAGRAM_CAPTION_MAX = 2200
INSTAGRAM_HASHTAGS_MAX = 30


def caption(vorlage: Vorlage, werte: dict[str, str]) -> str:
    """Caption füllen; Hashtags aus regeln.ohne_hashtags fallen weg (z. B. #xmas im Oster-Reel), dann prüfen."""
    text = fuelle(vorlage.caption, werte)
    for h in vorlage.regeln.get("ohne_hashtags", []):
        text = re.sub(r"[ \t]*#" + re.escape(h.lstrip("#").lower()) + r"\b", "", text, flags=re.I)
    gesehen: set[str] = set()                   # doppelte Hashtags (feste und aus Kategorien) nur einmal

    def einmal(m: re.Match) -> str:
        tag = m.group(2).lower()
        if tag in gesehen:
            return ""
        gesehen.add(tag)
        return m.group(0)
    text = re.sub(r"([ \t]*)#(\w+)", einmal, text)
    caption_pruefen(text)
    return text


def caption_pruefen(caption: str) -> None:
    """Grenzen von Instagram: 2200 Zeichen, 30 Hashtags; keine leeren Platzhalterreste."""
    if len(caption) > INSTAGRAM_CAPTION_MAX:
        raise VorlagenFehler(f"Caption hat {len(caption)} Zeichen, erlaubt sind {INSTAGRAM_CAPTION_MAX}")
    anzahl = len(re.findall(r"(?<!\w)#\w", caption))
    if anzahl > INSTAGRAM_HASHTAGS_MAX:
        raise VorlagenFehler(f"Caption hat {anzahl} Hashtags, erlaubt sind {INSTAGRAM_HASHTAGS_MAX}")


def texte(vorlage: Vorlage, werte: dict[str, str]) -> dict[str, list[str]]:
    """Alle Szenen füllen. Leere optionale Zeilen fallen weg, leere Pflichtzeilen sind ein Fehler.

    Rückgabe: {szene: [zeile, ...]}
    """
    max_zeichen = int(vorlage.regeln.get("max_zeichen_zeile", 40))
    max_info = int(vorlage.regeln.get("max_info_zeilen", MAX_INFO_ZEILEN))
    ergebnis: dict[str, list[str]] = {}
    for szene, zeilen in vorlage.szenen.items():
        fertig = []
        for z in zeilen:
            if isinstance(z, str):
                z = {"text": z}
            wert = _erste_passende(z["text"], werte, max_zeichen, f"{vorlage.name}/{szene}")
            if not wert:
                if z.get("pflicht"):
                    raise VorlagenFehler(f"{vorlage.name}/{szene}: Pflichtzeile '{z['text']}' ist leer")
                continue
            fertig.append(wert)
        if szene == "info":
            fertig = fertig[:max_info]  # Reihenfolge in der Vorlage = Vorrang
        ergebnis[szene] = fertig
    return ergebnis


def _erste_passende(text: str | list[str], werte: dict[str, str], max_zeichen: int, ort: str) -> str:
    """Bei einer Liste von Alternativen die erste nicht leere, die auf 2 Zeilen passt."""
    alternativen = text if isinstance(text, list) else [text]
    zu_lang = []
    for t in alternativen:
        wert = fuelle(t, werte)
        if not wert:
            continue
        if zeilen_umbruch(wert, max_zeichen) is not None:
            return wert
        zu_lang.append(wert)
    if zu_lang:
        raise VorlagenFehler(f"{ort}: '{zu_lang[0]}' ({len(zu_lang[0])} Zeichen) passt nicht auf 2 Zeilen "
                             f"zu {max_zeichen}" + (" (auch keine Alternative)" if len(alternativen) > 1 else ""))
    return ""
