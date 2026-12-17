"""Sticksimulation: zeichnet die Stiche einer Stickdatei in Maschinenreihenfolge und Garnfarben.

Eingabe ist eine Stickdatei (PES, VP3, JEF …) oder die ZIP des Artikels. Die Datei ist das bezahlte Produkt:
sie wird nur gelesen und nie ins Repo oder in die Ausgabe kopiert.
"""
from __future__ import annotations

import math
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

import pyembroidery
from PIL import Image, ImageDraw

BEVORZUGT = (".vp3", ".pes", ".jef", ".xxx", ".exp", ".dst")   # vorne: mit Garnfarben
FORMATORDNER = {"vp3", "pes", "jef", "xxx", "exp", "dst", "hus", "vip", "sew", "vp4", "pec", "edr", "inf", "art", "emb",
                "pdf", "bmp", "jpg"}
# Formate ohne Garnfarben (DST, EXP): Farbe je Farbwechsel aus dieser Palette statt Schwarz
PALETTE = [(196, 62, 72), (62, 128, 176), (234, 170, 48), (84, 156, 92), (150, 90, 170), (230, 120, 60),
           (60, 160, 160), (120, 80, 60), (220, 110, 150), (90, 90, 90)]
SUPER = 2                                                       # doppelt zeichnen, dann verkleinern


def _motivname(dateiname: str) -> str:
    """Pfad in der ZIP ohne Endung und ohne Ordner, die nur ein Format bezeichnen („PES/“, „DST-Format/“):
    so gehören alle Formate eines Motivs zusammen, auch wenn die ZIP je Format einen Ordner hat."""
    teile = list(Path(dateiname).with_suffix("").parts)
    def nur_format(t: str) -> bool:
        w = "".join(c for c in t.lower() if c.isalnum())
        for zusatz in ("format", "formats", "dateien", "files"):
            w = w.replace(zusatz, "")
        return w in FORMATORDNER
    behalten = [t for t in teile[:-1] if not nur_format(t)] + teile[-1:]
    return str(Path(*behalten))


def _eintraege(z: zipfile.ZipFile) -> dict[str, list[zipfile.ZipInfo]]:
    """Stickdateien der ZIP je Motiv: Schlüssel ist der Pfad ohne Endung (klein), Wert die Dateien je Format."""
    motive: dict[str, list[zipfile.ZipInfo]] = {}
    for i in z.infolist():
        name = i.filename
        if i.is_dir() or "__MACOSX" in name or Path(name).name.startswith("."):
            continue
        endung = Path(name).suffix.lower()
        if endung in BEVORZUGT:
            motive.setdefault(_motivname(name).lower(), []).append(i)
    return motive


def _bestes_format(dateien: list[zipfile.ZipInfo]) -> zipfile.ZipInfo:
    return min(dateien, key=lambda i: BEVORZUGT.index(Path(i.filename).suffix.lower()))


def motive(pfad: Path) -> list[str]:
    """Namen der Motive in einer Artikel-ZIP (Pfad in der ZIP ohne Endung), sortiert. Bei einer Stickdatei: ihr Name."""
    if pfad.suffix.lower() != ".zip":
        return [pfad.stem]
    with zipfile.ZipFile(pfad) as z:
        return sorted(_motivname(_bestes_format(d).filename) for d in _eintraege(z).values())


def _lesen(pfad: Path, motiv: str | None = None):
    """Liest ein Motiv. Ohne `motiv`: das größte Motiv im besten vorhandenen Format (bisheriges Verhalten)."""
    if pfad.suffix.lower() != ".zip":
        return pyembroidery.read(str(pfad))
    with zipfile.ZipFile(pfad) as z, tempfile.TemporaryDirectory() as tmp:
        eintraege = _eintraege(z)
        if motiv is not None:
            dateien = eintraege.get(motiv.lower()) or eintraege.get(_motivname(motiv + ".x").lower())
            if not dateien:
                raise ValueError(f"Motiv {motiv!r} nicht in {pfad.name}")
            wahl = _bestes_format(dateien)
        else:
            wahl = None
            for endung in BEVORZUGT:
                treffer = [i for d in eintraege.values() for i in d if i.filename.lower().endswith(endung)]
                if treffer:             # mehrere Motive (Set, Schriftzug): das größte zeigen
                    wahl = max(treffer, key=lambda i: i.file_size)
                    break
            if wahl is None:
                raise ValueError(f"keine Stickdatei in {pfad.name}")
        ziel = Path(tmp) / f"muster{Path(wahl.filename).suffix.lower()}"
        ziel.write_bytes(z.read(wahl))
        return pyembroidery.read(str(ziel))


def kennzahlen(pfad: Path, motiv: str | None = None) -> dict[str, int]:
    """Farben, Stiche, Fadenschnitte und Sprungstiche des Motivs (Schnitte und Sprünge: siehe `spruenge`).
    Farben: verschiedene Garnfarben in Farbblöcken mit Stichen (eine Farbe, die zweimal vorkommt, zählt einmal;
    leere Blöcke am Anfang oder Ende zählen nicht). Ohne Garnfarben in der Datei (DST): Blöcke mit Stichen.
    Die rohen TRIM-Befehle zählen nicht: Jedes Format speichert sie anders (VP3, PES, JEF und DST ergeben für
    dasselbe Motiv verschiedene Zahlen)."""
    muster = _lesen(pfad, motiv)
    if muster is None or not muster.stitches:
        raise ValueError(f"Stickdatei nicht lesbar: {pfad.name}")
    stiche_, block, je_block = 0, 0, Counter()
    for _, _, befehl in muster.stitches:
        art = befehl & pyembroidery.COMMAND_MASK
        if art == pyembroidery.STITCH:
            stiche_ += 1
            je_block[block] += 1
        elif art == pyembroidery.COLOR_CHANGE:
            block += 1
    garne = [(t.get_red(), t.get_green(), t.get_blue()) for t in muster.threadlist]
    if garne and len(garne) > max(je_block, default=0):
        farben = len({garne[b] for b in je_block})
    else:
        farben = len(je_block)
    ohne, mit = spruenge(muster)
    return {"farben": farben, "stiche": stiche_, "spruenge": ohne, "schnitte": mit}


def spruenge(muster, grenze: int = 120, mindest: int = 30) -> tuple[int, int]:
    """Wege ohne sichtbaren Faden (JUMP, TRIM oder ein Stich über 12 mm) zwischen zwei genähten Stellen in derselben
    Farbe, getrennt nach (ohne Fadenschnitt, mit Fadenschnitt). Der Weg zum Anfang einer Farbe zählt nicht.
    Wege unter 3 mm (`mindest`, 30 Einheiten, Luftlinie zwischen letztem und nächstem genähten Punkt) zählen nicht:
    die Maschine schneidet sie in der Regel nicht und sie sind unauffällig (Clemens, 12.12.2026).
    Nur die Wege ohne Schnitt sind Sprungstiche, die man von Hand abschneiden muss; die mit Schnitt erledigt die
    Maschine („trims“). Die rohen JUMP- und TRIM-Befehle taugen nicht, jedes Format schreibt Wege anders.
    Gegenprobe 12.12.2026: doodle-bird-love-letter in allen Formaten 0 Wege; doodle-motorhome in allen Formaten
    7 Wege (15 bis 156 mm), alle mit Schnitt; nur EXP 17 ohne Schnitt, weil EXP keine Fadenschnitte kennt."""
    ohne, mit, genaeht, im_sprung, schnitt, vorher, von = 0, 0, False, False, False, None, None
    for x, y, befehl in muster.stitches:
        art = befehl & pyembroidery.COMMAND_MASK
        if art == pyembroidery.STITCH:
            if vorher is not None and (x - vorher[0]) ** 2 + (y - vorher[1]) ** 2 > grenze ** 2:
                im_sprung = True
            else:
                if im_sprung and genaeht and von is not None and (x - von[0]) ** 2 + (y - von[1]) ** 2 >= mindest ** 2:
                    if schnitt:
                        mit += 1
                    else:
                        ohne += 1
                im_sprung, genaeht, schnitt = False, True, False
                von = (x, y)
            vorher = (x, y)
        elif art in (pyembroidery.JUMP, pyembroidery.TRIM):
            im_sprung = True
            if art == pyembroidery.TRIM:
                schnitt = True
            else:
                vorher = (x, y)
        elif art == pyembroidery.COLOR_CHANGE:
            genaeht, im_sprung, schnitt, vorher, von = False, False, False, None, None
    return ohne, mit


def kennzahlen_text(k: dict[str, int], sprache: str = "en") -> str:
    """Zeile für die Collage, z. B. "approx. 11800 stitches · 10 colours · no jump stitches" oder
    "approx. 49300 stitches · 13 colours · 3 jump stitches". Nur Stiche, Farben und Sprungstiche: jeder Weg ab 3 mm
    zählt als Sprungstich, mit oder ohne Fadenschnitt (`spruenge` + `schnitte`); „trims“ werden nicht genannt
    (Clemens, 13.12.2026: bei der Hippie-Fledermaus, Farbe 450, liegen drei Blumen mehr als 3 mm auseinander).
    Ohne Sprungstiche steht „no jump stitches“ da (Verkaufsargument).
    Stiche auf Hunderter gerundet (ab 1.000): Die Formate einer ZIP weichen um einige Dutzend Stiche
    voneinander ab (doodle-bird-love-letter: 11,776 bis 11,798), eine genaue Zahl wäre nur scheinbar genau."""
    stiche = k["stiche"] if k["stiche"] < 1000 else int(round(k["stiche"] / 100) * 100)
    if sprache == "de":     # elfenidee: "11.800 Stiche · 10 Farben · keine Sprungstiche" (Clemens, 14.12.2026)
        teile = [f"ca. {stiche:,} Stiche".replace(",", "."), f"{k['farben']} Farbe" + ("n" if k["farben"] != 1 else "")]
        if "spruenge" in k:
            n = k["spruenge"] + k.get("schnitte", 0)
            teile.append("keine Sprungstiche" if n == 0 else f"{n} Sprungstich" + ("e" if n != 1 else ""))
        return " · ".join(teile)
    teile = [f"approx. {stiche} stitches", f"{k['farben']} colour" + ("s" if k["farben"] != 1 else "")]
    if "spruenge" in k:
        n = k["spruenge"] + k.get("schnitte", 0)    # jeder Weg ab 3 mm zählt, mit oder ohne Fadenschnitt
        teile.append("no jump stitches" if n == 0 else f"{n} jump stitch" + ("es" if n != 1 else ""))
    return " · ".join(teile)


def stiche(pfad: Path, motiv: str | None = None, drehen: int = 0) -> list[tuple[tuple, tuple, tuple]]:
    """Sichtbare Stiche als (von, nach, Farbe) in Einheiten der Datei (0,1 mm), gedreht um `drehen` Grad
    (gegen den Uhrzeigersinn; beliebiger Winkel, Vielfache von 90 ohne Rundungsfehler)."""
    muster = _lesen(pfad, motiv)
    if muster is None or not muster.stitches:
        raise ValueError(f"Stickdatei nicht lesbar: {pfad.name}")
    farben = [(t.get_red(), t.get_green(), t.get_blue()) for t in muster.threadlist] or PALETTE
    ergebnis, nr, vorher = [], 0, None
    for x, y, befehl in muster.stitches:
        art = befehl & pyembroidery.COMMAND_MASK
        if art == pyembroidery.STITCH:
            # über 12 mm ist kein Stich, sondern ein Weg ohne sichtbaren Faden
            if vorher is not None and (x - vorher[0]) ** 2 + (y - vorher[1]) ** 2 <= 120 ** 2:
                ergebnis.append((vorher, (x, y), farben[nr % len(farben)]))
            vorher = (x, y)
        elif art == pyembroidery.COLOR_CHANGE:
            nr, vorher = nr + 1, None
        else:                       # Sprung, Fadenschnitt: Nadel bewegt sich ohne Faden
            vorher = (x, y) if art == pyembroidery.JUMP else None
    if not ergebnis:
        raise ValueError(f"keine Stiche in {pfad.name}")
    for _ in range(drehen // 90 % 4):          # je 90° gegen den Uhrzeigersinn
        ergebnis = [((a[1], -a[0]), (b[1], -b[0]), f) for a, b, f in ergebnis]
    rest = drehen % 90
    if rest:                                    # z. B. 45°: gleiche Drehrichtung wie die 90°-Schritte
        c, sn = math.cos(math.radians(rest)), math.sin(math.radians(rest))
        ergebnis = [((a[0] * c + a[1] * sn, -a[0] * sn + a[1] * c), (b[0] * c + b[1] * sn, -b[0] * sn + b[1] * c), f)
                    for a, b, f in ergebnis]
    return ergebnis


def _ton(farbe: tuple[int, int, int], faktor: float) -> tuple[int, ...]:
    return tuple(max(0, min(255, int(c * faktor + (255 - c) * max(faktor - 1, 0)))) for c in farbe)


class Sticksimulation:
    def __init__(self, pfad: Path, hintergrund: Image.Image, kante: int = 1040, rand: float = 0.07,
                 drehen: int = 0, motiv: str | None = None):
        stiche_ = stiche(pfad, motiv, drehen)
        xs = [p[0] for s in stiche_ for p in s[:2]]
        ys = [p[1] for s in stiche_ for p in s[:2]]
        gross = kante * SUPER
        faktor = gross * (1 - 2 * rand) / max(max(xs) - min(xs), max(ys) - min(ys), 1)
        mx, my = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2

        def punkt(p):
            return (gross / 2 + (p[0] - mx) * faktor, gross / 2 + (p[1] - my) * faktor)

        self.stiche = [(punkt(a), punkt(b), f) for a, b, f in stiche_]
        # Anteil der Stiche, an dem der n-te Farbblock beginnt (für die mitlaufende Farbanzeige)
        self.farbwechsel = [i / len(stiche_) for i in range(1, len(stiche_)) if stiche_[i][2] != stiche_[i - 1][2]]
        self.dicke = max(int(3.6 * faktor), 3)           # Garn ist etwa 0,36 mm dick (Einheit 0,1 mm)
        self.kante = kante
        self.leer = hintergrund.convert("RGB").resize((gross, gross))
        self._neu()

    def _neu(self) -> None:
        self.flaeche, self.fertig = self.leer.copy(), 0

    def bild(self, p: float, nadel: bool = True) -> Image.Image:
        """Zustand nach dem Anteil p (0…1) aller Stiche."""
        bis = int(len(self.stiche) * max(0.0, min(1.0, p)))
        if bis < self.fertig:
            self._neu()
        d = ImageDraw.Draw(self.flaeche)
        for a, b, f in self.stiche[self.fertig:bis]:
            d.line([a, b], fill=_ton(f, 0.72), width=self.dicke)                   # Schattenkante
            d.line([a, b], fill=f, width=max(self.dicke - 2, 1))
            d.line([a, b], fill=_ton(f, 1.18), width=max(self.dicke // 4, 1))      # Glanz
        self.fertig = bis
        bild = self.flaeche.resize((self.kante, self.kante), Image.LANCZOS)
        if nadel and 0 < bis < len(self.stiche):
            x, y = (c / SUPER for c in self.stiche[bis - 1][1])
            z = ImageDraw.Draw(bild)
            z.ellipse([x - 11, y - 11, x + 11, y + 11], outline=(60, 60, 60), width=3)
            z.line([(x, y), (x + 34, y - 70)], fill=(120, 125, 130), width=5)
        return bild
