"""Prototyp Phase 5: neuer Stil mit Karten, Tipp-Text, Nahtlinie und Herz (docs/qualitaet-phase5.md).

Aufruf: python -m renderer.prototyp <artikelordner> [--formate galerie,reel] [--ausgabe ordner]

Ablauf (15 s), alles auf Leinen-Hintergrund, kein Freistellen:
  0–2,5 s    Hook: Foto als Polaroid-Karte poppt auf (Unschärfe → scharf), Titel in Schreibschrift wird getippt,
             Nahtlinie darunter
  2,5–11,5 s Info: Karte rückt in die Collage, je Infozeile fliegt eine weitere Karte gedreht ein, Textband
  11,5–15 s  Abschluss: Reißverschluss-Wischer (Galerie) oder Spiralwischer (Reel), Nahtrahmen, Herz poppt und
             schlägt, Logo schreibt sich, Knopf und Domain

Ton: vorerst Stille (das Nähmaschinengeräusch kommt aus den Originalvideos, die noch fehlen).
Der bisherige Renderer (`clip.py`) bleibt unverändert.
"""
from __future__ import annotations

import argparse
import datetime as dt
import math
import random
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .clip import (FORMATE, FPS, REEL_RECHTS_FREI, Zeichner, farbe, quadrat, weich)

HOOK_ENDE = 2.5
INFO_ENDE = 11.5
GESAMT = 15.0
WISCHER = 0.7           # Dauer des Übergangs in den Abschluss
CREME = (246, 243, 238)


# --- Easing und Hilfen -------------------------------------------------------
def klemmen(t: float) -> float:
    return max(0.0, min(1.0, t))


def aus_kubisch(t: float) -> float:
    return 1 - (1 - klemmen(t)) ** 3


def aus_zurueck(t: float, s: float = 1.70158) -> float:
    """Landet mit leichtem Überschwingen (Wert kurz über 1)."""
    t = klemmen(t) - 1
    return 1 + (s + 1) * t ** 3 + s * t ** 2


def mix(a: float, b: float, p: float) -> float:
    return a + (b - a) * p


# --- Gestaltungselemente -----------------------------------------------------
def leinen(groesse: tuple[int, int], seed: int = 7) -> Image.Image:
    """Leinen-Hintergrund, rein berechnet (feines Gewebe, leichtes Rauschen)."""
    b, h = groesse
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:b]
    gewebe = 2.2 * np.sin(x * 1.9) * np.sin(y * 0.35) + 2.2 * np.sin(y * 1.9) * np.sin(x * 0.35)
    rauschen = rng.normal(0, 1.6, (h, b))
    ebene = np.array(CREME, dtype=np.float32)[None, None, :] + (gewebe + rauschen)[:, :, None]
    return Image.fromarray(np.clip(ebene, 0, 255).astype(np.uint8), "RGB")


def karte(bild: Image.Image, breite: int, rand: float = 0.035, unten: float = 0.13) -> Image.Image:
    """Polaroid-Karte (weißer Rand, weicher Schatten) als RGBA-Ebene."""
    r, u = int(breite * rand), int(breite * unten)
    foto = quadrat(bild.convert("RGB"), breite - 2 * r)
    hoehe = r + foto.height + u
    papier = Image.new("RGBA", (breite, hoehe), (252, 250, 246, 255))
    papier.paste(foto, (r, r))
    pad = int(breite * 0.08)
    groesse = (breite + 2 * pad, hoehe + 2 * pad)
    schatten = Image.new("RGBA", groesse, (0, 0, 0, 0))
    ImageDraw.Draw(schatten).rectangle([pad + 6, pad + 14, pad + breite + 6, pad + hoehe + 14], fill=(30, 30, 30, 95))
    schatten = schatten.filter(ImageFilter.GaussianBlur(pad * 0.35))
    schatten.alpha_composite(papier, (pad, pad))
    return schatten


def platzieren(leinwand: Image.Image, ebene: Image.Image, cx: float, cy: float, winkel: float,
               skala: float = 1.0, alpha: float = 1.0, unschaerfe: float = 0.0) -> None:
    e = ebene
    if abs(skala - 1) > 0.002:
        e = e.resize((max(1, int(e.width * skala)), max(1, int(e.height * skala))), Image.BILINEAR)
    if unschaerfe > 0.5:
        e = e.filter(ImageFilter.GaussianBlur(unschaerfe))
    e = e.rotate(winkel, resample=Image.BICUBIC, expand=True)
    if alpha < 0.999:
        e.putalpha(e.getchannel("A").point(lambda v: int(v * alpha)))
    leinwand.paste(e, (int(cx - e.width / 2), int(cy - e.height / 2)), e)


def mit_alpha(ebene: Image.Image, faktor: float) -> Image.Image:
    if faktor >= 0.999:
        return ebene
    e = ebene.copy()
    e.putalpha(e.getchannel("A").point(lambda v: int(v * max(0.0, faktor))))
    return e


def naht(bild: Image.Image, punkte: list[tuple[float, float]], p: float, farbe_: tuple, dicke: int = 6,
         strich: int = 26, luecke: int = 16, versatz: float = 0.0) -> None:
    """Gestrichelte Nahtlinie entlang der Punkte, bis zum Anteil p der Länge gezeichnet."""
    segmente = list(zip(punkte[:-1], punkte[1:]))
    gesamt = sum(math.dist(a, b) for a, b in segmente)
    ziel = klemmen(p) * gesamt
    if ziel <= 0:
        return
    d = ImageDraw.Draw(bild)
    r = dicke / 2
    pos = 0.0
    for (ax, ay), (bx, by) in segmente:
        laenge = math.dist((ax, ay), (bx, by))
        if laenge == 0:
            continue
        ux, uy = (bx - ax) / laenge, (by - ay) / laenge
        s = -((versatz) % (strich + luecke))
        while s < laenge:
            a, b = max(s, 0.0), min(s + strich, laenge)
            if pos + a >= ziel:
                return
            b = min(b, ziel - pos)
            if b > a:
                d.line([(ax + ux * a, ay + uy * a), (ax + ux * b, ay + uy * b)], fill=farbe_, width=dicke)
                for q in (a, b):
                    d.ellipse([ax + ux * q - r, ay + uy * q - r, ax + ux * q + r, ay + uy * q + r], fill=farbe_)
            s += strich + luecke
        pos += laenge
        if pos >= ziel:
            return


def tippen(bild: Image.Image, zeilen: list[str], font: ImageFont.FreeTypeFont, mitte_x: float, y: float,
           p: float, fill: tuple) -> None:
    """Zeigt den Anteil p aller Buchstaben; der Umbruch steht von Anfang an fest."""
    rest = int(round(klemmen(p) * sum(len(z) for z in zeilen)))
    d = ImageDraw.Draw(bild)
    zh = int(font.size * 1.22)
    for i, zeile in enumerate(zeilen):
        k = min(len(zeile), max(rest, 0))
        if k > 0:
            d.text((mitte_x - font.getlength(zeile) / 2, y + i * zh), zeile[:k], font=font, fill=fill)
        rest -= len(zeile)


def reissverschluss(alt: Image.Image, neu: Image.Image, p: float, farbe_: tuple) -> Image.Image:
    """Neues Bild öffnet sich von links nach rechts, an der Kante läuft eine Naht."""
    b, h = alt.size
    kante = int(klemmen(p) * (b + 30))
    aus = alt.copy()
    if kante > 0:
        aus.paste(neu.crop((0, 0, min(kante, b), h)), (0, 0))
    if 0 < kante < b + 20:
        naht(aus, [(kante, -10), (kante, h + 10)], 1.0, farbe_, dicke=8, strich=30, luecke=18, versatz=-kante * 0.8)
    return aus


class Spirale:
    """Spiralwischer: neues Bild wird im Uhrzeigersinn aufgedeckt (mit leichtem Drall nach außen)."""

    def __init__(self, groesse: tuple[int, int], mitte: tuple[float, float]):
        b, h = groesse
        y, x = np.mgrid[0:h, 0:b].astype(np.float32)
        winkel = (np.arctan2(x - mitte[0], -(y - mitte[1])) % (2 * np.pi)) / (2 * np.pi)
        radius = np.hypot(x - mitte[0], y - mitte[1])
        self.wert = (winkel + 0.12 * radius / radius.max()) % 1.0 * 0.88 + 0.12 * radius / radius.max()

    def mischen(self, alt: Image.Image, neu: Image.Image, p: float) -> Image.Image:
        maske = np.clip((p * 1.04 - self.wert) / 0.03, 0, 1) * 255
        return Image.composite(neu, alt, Image.fromarray(maske.astype(np.uint8), "L"))


# --- Der Clip -----------------------------------------------------------------
class Prototyp:
    def __init__(self, bilder: list[Image.Image], texte: dict[str, list[str]], fmt: str, stil: dict,
                 stil_ordner: Path, seed: int = 0):
        self.fmt = fmt
        self.b, self.h = FORMATE[fmt]
        self.reel = self.h > self.b
        self.stil = stil
        self.z = Zeichner(stil, stil_ordner)
        f = stil["farben"]
        self.petrol = farbe(f["petrol"])[:3]
        self.petrol_hell = farbe(f["petrol_hell"])[:3]
        self.herz_rot = farbe(f["herz"])[:3]
        pfad = stil_ordner / stil.get("schrift", {}).get("schreib", "")
        self.schreib_pfad = str(pfad) if pfad.is_file() else self.z.pfad_fett
        self.texte = texte
        self.rng = random.Random(seed)
        self.hintergrund = leinen((self.b, self.h))
        herz = stil_ordner / "herz.png"
        self.herz = Image.open(herz).convert("RGBA") if herz.exists() else None
        self.spirale = Spirale((self.b, self.h), (self.b / 2, self.h * 0.45)) if self.reel else None

        info = texte.get("info", [])
        self.n = max(len(info), 2)
        self.je = (INFO_ENDE - HOOK_ENDE) / self.n
        self.info = info
        if self.reel:
            self.mitte_x = 490
            self.hero = (490, 680, -3.0, 700)
            self.slots = [(270, 480, -6, 440), (710, 460, 5, 440), (260, 960, 4, 440), (720, 980, -5, 440),
                          (490, 720, 2, 470)]
            self.band_y, self.titel_y, self.titel_breite = 1360, 1120, 860
        else:
            self.mitte_x = 540
            self.hero = (540, 410, -3.0, 560)
            self.slots = [(290, 245, -6, 330), (780, 225, 5, 330), (270, 610, 4, 330), (790, 600, -5, 330),
                          (540, 420, 2, 360)]
            self.band_y, self.titel_y, self.titel_breite = 965, 760, 920
        weitere = bilder[1:] or bilder[:1]
        self.hero_karte = karte(bilder[0], self.hero[3])
        order = [1, 2, 3, 4]
        self.karten = []
        for i in range(self.n):
            slot = self.slots[order[i % 4] if i < 4 else order[i % 4]]
            quelle = weitere[i % len(weitere)]
            richtung = i % 4
            cx, cy = slot[0], slot[1]
            start = [(-320, cy), (self.b + 320, cy), (cx, -380), (cx, self.h + 380)][richtung]
            drall = self.rng.choice([-1, 1]) * self.rng.uniform(25, 40)
            self.karten.append({"ebene": karte(quelle, slot[3]), "slot": slot, "start": start, "drall": drall,
                                "t0": HOOK_ENDE + i * self.je + 0.1})
        self.titel_zeilen, self.titel_font = self._titel()
        self.baender: dict[int, Image.Image] = {}
        self.ende_ebenen = self.z.abschluss_ebenen((self.b, self.h), texte.get("ende", []))
        self.info_schluss: Image.Image | None = None

    # --- Teile ---
    def _titel(self):
        text = " ".join(self.texte.get("hook", [])).strip()
        # erst eine Zeile (bis 76 px), sonst zwei Zeilen, so groß wie möglich
        for groesse in range(104, 75, -4):
            font = ImageFont.truetype(self.schreib_pfad, groesse)
            if font.getlength(text) <= self.titel_breite:
                return [text], font
        for groesse in range(96, 51, -4):
            font = ImageFont.truetype(self.schreib_pfad, groesse)
            zeilen = self.z.umbrechen(text, font, self.titel_breite)
            if len(zeilen) <= 2 and all(font.getlength(z) <= self.titel_breite for z in zeilen):
                return zeilen, font
        return self.z.umbrechen(text, font, self.titel_breite)[:2], font

    def _titel_ebene(self, t: float) -> Image.Image | None:
        if t > HOOK_ENDE + 0.4:
            return None
        ebene = Image.new("RGBA", (self.b, self.h), (0, 0, 0, 0))
        tippen(ebene, self.titel_zeilen, self.titel_font, self.mitte_x, self.titel_y,
               (t - 0.5) / 1.5, self.petrol + (255,))
        breite = max(self.titel_font.getlength(z) for z in self.titel_zeilen)
        y = self.titel_y + len(self.titel_zeilen) * int(self.titel_font.size * 1.22) + int(self.titel_font.size * 0.22)
        naht(ebene, [(self.mitte_x - breite / 2, y), (self.mitte_x + breite / 2, y)], (t - 1.9) / 0.5,
             self.herz_rot + (255,), dicke=6)
        return mit_alpha(ebene, 1 - (t - HOOK_ENDE) / 0.4)

    def _band(self, i: int) -> Image.Image:
        if i not in self.baender:
            self.baender[i] = self.z.band(self.info[i], 58, (860 if self.reel else 940))
        return self.baender[i]

    # --- Szenen ---
    def karten_szene(self, t: float) -> Image.Image:
        bild = self.hintergrund.copy()
        # Hook-Karte
        hx, hy, hw, hb = self.hero
        p = t / 0.9
        sx, sy, sw, sb = self.slots[0]
        m = weich((t - HOOK_ENDE) / 0.8)
        cx, cy, w = mix(hx, sx, m), mix(hy, sy, m), mix(hw, sw, m)
        skala = mix(mix(0.82, 1.0, aus_zurueck(p)), sb / hb, m)
        platzieren(bild, self.hero_karte, cx, cy, w, skala, alpha=klemmen(p * 3),
                   unschaerfe=16 * (1 - klemmen(t / 1.1)))
        # weitere Karten in Eintrittsreihenfolge
        for k in self.karten:
            q = (t - k["t0"]) / 0.8
            if q <= 0:
                continue
            slot = k["slot"]
            e = aus_kubisch(q)
            platzieren(bild, k["ebene"], mix(k["start"][0], slot[0], e), mix(k["start"][1], slot[1], e),
                       slot[2] + k["drall"] * (1 - e), skala=mix(0.9, 1.0, aus_zurueck(q)))
        titel = self._titel_ebene(t)
        if titel is not None:
            bild.paste(titel, (0, 0), titel)
        # Textband der laufenden Einstellung
        i = int((t - HOOK_ENDE) / self.je)
        if 0 <= i < len(self.info) and t < INFO_ENDE:
            beginn = HOOK_ENDE + i * self.je
            a = min(klemmen((t - beginn - 0.35) / 0.35), klemmen((beginn + self.je - 0.05 - t) / 0.3))
            if a > 0:
                band = self._band(i)
                hub = int(26 * (1 - aus_kubisch((t - beginn - 0.35) / 0.35)))
                platzieren(bild, band, self.mitte_x, self.band_y + hub, 0, alpha=a)
        return bild

    def ende_szene(self, te: float) -> Image.Image:
        bild = self.hintergrund.copy()
        # Nahtrahmen
        if self.reel:
            rahmen = [(60, 440), (920, 440), (920, 1180), (60, 1180), (60, 440)]
        else:
            rahmen = [(50, 50), (1030, 50), (1030, 1030), (50, 1030), (50, 50)]
        naht(bild, rahmen, weich(te / 1.6), self.petrol_hell, dicke=6, versatz=te * 20)
        logo, lx, ly = self.ende_ebenen[0]
        # Herz: poppt über dem Logo auf und schlägt zweimal
        if self.herz is not None and te > 0.2:
            groesse = 150 if self.reel else 120
            q = (te - 0.2) / 0.5
            puls = 1 + 0.08 * max(0.0, math.sin((te - 0.9) * 2 * math.pi * 1.4)) ** 2 if te > 0.9 else 1
            herz = self.herz.copy()
            herz.thumbnail((groesse, groesse), Image.LANCZOS)
            hy = max(230 if self.reel else 60, ly - herz.height - 20) + herz.height / 2
            platzieren(bild, herz, self.b / 2, hy, 0, skala=max(aus_zurueck(q), 0.01) * puls, alpha=klemmen(q * 4))
        # Logo schreibt sich von links nach rechts
        schreibe = klemmen((te - 0.5) / 1.4)
        if schreibe > 0:
            kante = schreibe * (logo.width + 70)
            spalte = np.clip((kante - np.arange(logo.width, dtype=np.float32)) / 70.0, 0, 1)
            a = np.array(logo.getchannel("A"), dtype=np.float32) * spalte[None, :]
            sichtbar = logo.copy()
            sichtbar.putalpha(Image.fromarray(a.astype(np.uint8), "L"))
            bild.paste(sichtbar, (lx, ly), sichtbar)
        # Knopf und Domain
        for n, (ebene, x, y) in enumerate(self.ende_ebenen[1:]):
            q = klemmen((te - 2.0 - 0.3 * n) / 0.45)
            if q > 0:
                platzieren(bild, ebene, x + ebene.width / 2, y + ebene.height / 2 + 24 * (1 - aus_kubisch(q)), 0, alpha=q)
        return bild

    def frame(self, t: float) -> Image.Image:
        if t < INFO_ENDE:
            return self.karten_szene(t)
        te = t - INFO_ENDE
        ende = self.ende_szene(te)
        if te >= WISCHER:
            return ende
        if self.info_schluss is None:
            self.info_schluss = self.karten_szene(INFO_ENDE - 0.01)
        p = weich(te / WISCHER)
        if self.reel:
            return self.spirale.mischen(self.info_schluss, ende, p)
        return reissverschluss(self.info_schluss, ende, p, self.petrol_hell)

    def rendern(self, ziel: Path, poster: Path | None = None) -> None:
        ziel.parent.mkdir(parents=True, exist_ok=True)
        befehl = [
            "ffmpeg", "-y", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{self.b}x{self.h}", "-r", str(FPS), "-i", "-",
            "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
            "-shortest", "-c:v", "libx264", "-preset", "medium", "-crf", "23",
            "-pix_fmt", "yuv420p", "-profile:v", "high", "-c:a", "aac", "-b:a", "64k",
            "-movflags", "+faststart", str(ziel),
        ]
        prozess = subprocess.Popen(befehl, stdin=subprocess.PIPE)
        for i in range(int(round(GESAMT * FPS))):
            prozess.stdin.write(self.frame(i / FPS).tobytes())
        prozess.stdin.close()
        if prozess.wait() != 0:
            raise RuntimeError(f"ffmpeg ist fehlgeschlagen ({ziel})")
        if poster is not None:
            self.frame(2.3).save(poster, quality=90)


def main(argv: list[str] | None = None) -> int:
    from .daten import Produkt
    from .render import WURZEL, bilder_laden
    from .vorlagen import alle_vorlagen, texte, waehle

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ordner", type=Path)
    ap.add_argument("--shop", default="elvesideas")
    ap.add_argument("--datum", type=dt.date.fromisoformat, default=dt.date.today())
    ap.add_argument("--ausgabe", type=Path, default=WURZEL / "ausgabe" / "prototyp")
    ap.add_argument("--formate", default="galerie,reel")
    a = ap.parse_args(argv)
    stil_ordner = WURZEL / "stil" / a.shop
    stil = yaml.safe_load((stil_ordner / "stil.yml").read_text(encoding="utf-8"))
    produkt = Produkt.aus_datei(a.ordner / "produkt.json")
    werte = produkt.platzhalter(stil)
    bilder = bilder_laden(a.ordner, produkt, set())
    vorlagen = alle_vorlagen(WURZEL / "vorlagen" / a.shop)
    for fmt in a.formate.split(","):
        vorlage = waehle(vorlagen, produkt, "galerie" if fmt == "galerie" else "reel", a.datum, None)
        start = time.time()
        clip = Prototyp(bilder, texte(vorlage, werte), fmt, stil, stil_ordner, seed=produkt.id)
        ziel = a.ausgabe / produkt.slug / f"{produkt.slug}-{fmt}.mp4"
        clip.rendern(ziel, ziel.with_suffix(".jpg"))
        print(f"OK    {ziel} ({time.time() - start:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
