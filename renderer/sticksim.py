"""Sticksimulation: zeichnet die Stiche einer Stickdatei in Maschinenreihenfolge und Garnfarben.

Eingabe ist eine Stickdatei (PES, VP3, JEF …) oder die ZIP des Artikels. Die Datei ist das bezahlte Produkt:
sie wird nur gelesen und nie ins Repo oder in die Ausgabe kopiert.
"""
from __future__ import annotations

import tempfile
import zipfile
from pathlib import Path

import pyembroidery
from PIL import Image, ImageDraw

BEVORZUGT = (".vp3", ".pes", ".jef", ".xxx", ".exp", ".dst")   # vorne: mit Garnfarben
SUPER = 2                                                       # doppelt zeichnen, dann verkleinern


def _lesen(pfad: Path):
    if pfad.suffix.lower() != ".zip":
        return pyembroidery.read(str(pfad))
    with zipfile.ZipFile(pfad) as z, tempfile.TemporaryDirectory() as tmp:
        for endung in BEVORZUGT:
            treffer = [i for i in z.infolist() if i.filename.lower().endswith(endung)]
            if treffer:                 # mehrere Motive (Set, Schriftzug): das größte zeigen
                ziel = Path(tmp) / f"muster{endung}"
                ziel.write_bytes(z.read(max(treffer, key=lambda i: i.file_size)))
                return pyembroidery.read(str(ziel))
    raise ValueError(f"keine Stickdatei in {pfad.name}")


def _ton(farbe: tuple[int, int, int], faktor: float) -> tuple[int, ...]:
    return tuple(max(0, min(255, int(c * faktor + (255 - c) * max(faktor - 1, 0)))) for c in farbe)


class Sticksimulation:
    def __init__(self, pfad: Path, hintergrund: Image.Image, kante: int = 1040, rand: float = 0.07,
                 drehen: int = 0):
        muster = _lesen(pfad)
        if muster is None or not muster.stitches:
            raise ValueError(f"Stickdatei nicht lesbar: {pfad.name}")
        farben = [(t.get_red(), t.get_green(), t.get_blue()) for t in muster.threadlist] or [(40, 40, 40)]
        stiche, nr, vorher = [], 0, None
        for x, y, befehl in muster.stitches:
            art = befehl & pyembroidery.COMMAND_MASK
            if art == pyembroidery.STITCH:
                # über 12 mm ist kein Stich, sondern ein Weg ohne sichtbaren Faden
                if vorher is not None and (x - vorher[0]) ** 2 + (y - vorher[1]) ** 2 <= 120 ** 2:
                    stiche.append((vorher, (x, y), farben[nr % len(farben)]))
                vorher = (x, y)
            elif art == pyembroidery.COLOR_CHANGE:
                nr, vorher = nr + 1, None
            else:                       # Sprung, Fadenschnitt: Nadel bewegt sich ohne Faden
                vorher = (x, y) if art == pyembroidery.JUMP else None
        if not stiche:
            raise ValueError(f"keine Stiche in {pfad.name}")
        for _ in range(drehen // 90 % 4):          # je 90° gegen den Uhrzeigersinn
            stiche = [((a[1], -a[0]), (b[1], -b[0]), f) for a, b, f in stiche]
        xs = [p[0] for s in stiche for p in s[:2]]
        ys = [p[1] for s in stiche for p in s[:2]]
        gross = kante * SUPER
        faktor = gross * (1 - 2 * rand) / max(max(xs) - min(xs), max(ys) - min(ys), 1)
        mx, my = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2

        def punkt(p):
            return (gross / 2 + (p[0] - mx) * faktor, gross / 2 + (p[1] - my) * faktor)

        self.stiche = [(punkt(a), punkt(b), f) for a, b, f in stiche]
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
