"""Textvorlagen laden, passende Vorlage wählen, Platzhalter füllen und prüfen."""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass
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
        )

    def passt(self, produkt: Produkt, verwendung: str, datum: dt.date) -> bool:
        if verwendung not in self.verwendung:
            return False
        if self.tags and not {t.lower() for t in produkt.tags} & set(self.tags):
            return False
        if self.monate and datum.month not in self.monate:
            return False
        return True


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


def texte(vorlage: Vorlage, werte: dict[str, str]) -> dict[str, list[str]]:
    """Alle Szenen füllen. Leere optionale Zeilen fallen weg, leere Pflichtzeilen sind ein Fehler.

    Rückgabe: {szene: [zeile, ...]}
    """
    max_zeichen = int(vorlage.regeln.get("max_zeichen_zeile", 40))
    ergebnis: dict[str, list[str]] = {}
    for szene, zeilen in vorlage.szenen.items():
        fertig = []
        for z in zeilen:
            if isinstance(z, str):
                z = {"text": z}
            wert = fuelle(z["text"], werte)
            if not wert:
                if z.get("pflicht"):
                    raise VorlagenFehler(f"{vorlage.name}/{szene}: Pflichtzeile '{z['text']}' ist leer")
                continue
            if len(wert) > max_zeichen * 2:
                raise VorlagenFehler(
                    f"{vorlage.name}/{szene}: '{wert}' hat {len(wert)} Zeichen, erlaubt sind 2 × {max_zeichen}")
            fertig.append(wert)
        ergebnis[szene] = fertig
    return ergebnis
