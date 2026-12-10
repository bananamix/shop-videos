"""Prototyp Phase 5: neuer Stil mit Karten, Tipp-Text, Nahtlinie und Herz (docs/qualitaet-phase5.md).

Aufruf: python -m renderer.prototyp <artikelordner> [--formate galerie,reel] [--ausgabe ordner]

Ablauf (15 s), alles auf Leinen-Hintergrund, kein Freistellen:
  0–2,2 s     Hook: Foto als Polaroid-Karte poppt auf (Unschärfe → scharf), Titel in Schreibschrift wird getippt,
              Nahtlinie darunter
  2,2–4,6 s   Nahaufnahme: die Karte wächst zum Fenster und zoomt auf eine Stichstelle (Bereich mit den
              meisten Kanten), dann zurück in die Collage
  4,6–9,4 s   Info: je Infozeile fliegt eine weitere Karte gedreht ein, Textband
  9,4–12 s    Videoausschnitt (nur mit --video): Zeitraffer aus dem Originalvideo als Karte, mit dem Ton
  ab 12 s     Abschluss: Reißverschluss-Wischer (Galerie) oder Spiralwischer (Reel), Nahtrahmen, Herz poppt und
              schlägt, Logo schreibt sich, Knopf und Domain
Ohne Video wächst die Info-Phase bis 11,5 s und der Abschluss beginnt dort.

Ton: nur aus dem Videoausschnitt (Nähmaschinengeräusch), sonst Stille. Keine Musik.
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

from .clip import FORMATE, FPS, Zeichner, farbe, fokus_ziel, quadrat, weich

GESAMT = 15.0
T_NAH0, T_INFO0 = 2.2, 4.6   # Nahaufnahme von … bis …
T_VIDEO = 2.6               # Dauer des Videoausschnitts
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


def zoomfenster(basis: Image.Image, groesse: tuple[int, int], zoom: float, cx: float, cy: float) -> Image.Image:
    """Ausschnitt der quadratischen Basis im Seitenverhältnis des Fensters; cx, cy = Anteil des freien Raums."""
    w, h = groesse
    ch = basis.height / zoom
    cw = ch * w / h
    if cw > basis.width:
        cw, ch = basis.width, basis.width * h / w
    x0, y0 = cx * (basis.width - cw), cy * (basis.height - ch)
    return basis.resize((w, h), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))


def fenster_zeichnen(bild: Image.Image, rect: tuple[float, float, float, float], inhalt_fn) -> None:
    """Fenster mit weißem Rand und Schatten; inhalt_fn(breite, hoehe) liefert das Foto."""
    x0, y0, x1, y1 = (int(v) for v in rect)
    w, h = max(x1 - x0, 8), max(y1 - y0, 8)
    rand = 14
    schatten = Image.new("L", (w + 2 * rand + 80, h + 2 * rand + 80), 0)
    ImageDraw.Draw(schatten).rectangle([40, 52, 40 + w + 2 * rand, 52 + h + 2 * rand], fill=95)
    schatten = schatten.filter(ImageFilter.GaussianBlur(14))
    bild.paste((30, 30, 30), (x0 - rand - 40, y0 - rand - 40), schatten)
    bild.paste((252, 250, 246), (x0 - rand, y0 - rand, x1 + rand, y1 + rand))
    bild.paste(inhalt_fn(w, h), (x0, y0))


def video_info(pfad: Path) -> tuple[float, bool]:
    """Dauer in Sekunden und ob eine Tonspur da ist."""
    def ffprobe(*args: str) -> str:
        return subprocess.run(["ffprobe", "-v", "error", *args, str(pfad)], capture_output=True, text=True,
                              check=True).stdout.strip()
    dauer = float(ffprobe("-show_entries", "format=duration", "-of", "csv=p=0") or 0)
    ton = bool(ffprobe("-select_streams", "a", "-show_entries", "stream=codec_type", "-of", "csv=p=0"))
    return dauer, ton


def video_frames(pfad: Path, start: float, quell_dauer: float, tempo: float, kante: int,
                 anzahl: int) -> list[Image.Image]:
    """Quadratische Frames im Zeitraffer; zu kurze Videos laufen in Schleife."""
    befehl = ["ffmpeg", "-v", "error", "-stream_loop", "-1", "-ss", f"{start:.3f}", "-t", f"{quell_dauer:.3f}",
              "-i", str(pfad), "-an", "-vf",
              f"setpts=PTS/{tempo},fps={FPS},crop='min(iw,ih)':'min(iw,ih)',scale={kante}:{kante}",
              "-frames:v", str(anzahl), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    roh = subprocess.run(befehl, capture_output=True, check=True).stdout
    groesse = kante * kante * 3
    frames = [Image.frombytes("RGB", (kante, kante), roh[i * groesse:(i + 1) * groesse])
              for i in range(len(roh) // groesse)]
    if not frames:
        raise RuntimeError(f"keine Bilder aus {pfad}")
    while len(frames) < anzahl:
        frames.append(frames[-1])
    return frames


# --- Der Clip -----------------------------------------------------------------
class Prototyp:
    def __init__(self, bilder: list[Image.Image], texte: dict[str, list[str]], fmt: str, stil: dict,
                 stil_ordner: Path, seed: int = 0, video: Path | None = None, tempo: float = 4.0):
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

        # Zeitplan: Hook, Nahaufnahme, Info (Collage), optional Videoausschnitt, Abschluss
        self.video = video
        self.t_nah0, self.t_info0 = T_NAH0, T_INFO0
        self.t_ende = GESAMT - 3.0 if video else GESAMT - 3.5
        self.t_info1 = self.t_ende - T_VIDEO if video else self.t_ende
        info = texte.get("info", [])
        self.n = max(len(info), 2)
        self.je = (self.t_info1 - self.t_info0) / self.n
        self.info = info
        if self.reel:
            self.mitte_x = 490
            self.hero = (490, 680, -3.0, 700)
            self.slots = [(270, 480, -6, 440), (710, 460, 5, 440), (260, 960, 4, 440), (720, 980, -5, 440),
                          (490, 720, 2, 470)]
            self.band_y, self.titel_y, self.titel_breite = 1360, 1120, 860
            self.fenster = (60, 260, 920, 1300)
            self.video_karte_pos = (490, 780, 780)
        else:
            self.mitte_x = 540
            self.hero = (540, 410, -3.0, 560)
            self.slots = [(290, 245, -6, 330), (780, 225, 5, 330), (270, 610, 4, 330), (790, 600, -5, 330),
                          (540, 420, 2, 360)]
            self.band_y, self.titel_y, self.titel_breite = 965, 760, 920
            self.fenster = (50, 50, 1030, 1030)
            self.video_karte_pos = (540, 520, 700)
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
                                "t0": self.t_info0 + i * self.je + 0.1})
        self.titel_zeilen, self.titel_font = self._titel()
        self.baender: dict[int, Image.Image] = {}
        self.ende_ebenen = self.z.abschluss_ebenen((self.b, self.h), texte.get("ende", []))
        self.info_schluss: Image.Image | None = None
        # Nahaufnahme: quadratische Basis und Ziel (Bereich mit den meisten Kanten)
        self.nah_basis = quadrat(bilder[0].convert("RGB"), 1500)
        self.nah_ziel = fokus_ziel(bilder[0], 2.1, random.Random(seed))
        self.collage_schluss: Image.Image | None = None
        self.video_frames: list[Image.Image] = []
        self.video_start = 0.0
        self.video_ton = False
        self.video_ebene = None
        if video is not None:
            self._video_vorbereiten(video, tempo)

    def _video_vorbereiten(self, video: Path, tempo: float) -> None:
        gesamt, self.video_ton = video_info(video)
        sichtbar = self.t_ende - self.t_info1 - 0.2
        quell = sichtbar * tempo
        if 0 < gesamt < quell:            # kurzes Video: weniger Tempo, nie unter Echtzeit
            tempo = max(1.0, gesamt / sichtbar)
            quell = sichtbar * tempo
        self.video_start = max(0.0, (gesamt - quell) / 2)
        self.video_dauer = sichtbar
        breite = self.video_karte_pos[2]
        r = int(breite * 0.035)
        self.video_frames = video_frames(video, self.video_start, quell, tempo, breite - 2 * r,
                                         int(math.ceil(sichtbar * FPS)) + 2)
        self.video_ebene = karte(Image.new("RGB", (breite, breite), (90, 90, 90)), breite)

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
        if t > self.t_nah0 + 0.4:
            return None
        ebene = Image.new("RGBA", (self.b, self.h), (0, 0, 0, 0))
        tippen(ebene, self.titel_zeilen, self.titel_font, self.mitte_x, self.titel_y,
               (t - 0.4) / 1.1, self.petrol + (255,))
        breite = max(self.titel_font.getlength(z) for z in self.titel_zeilen)
        y = self.titel_y + len(self.titel_zeilen) * int(self.titel_font.size * 1.22) + int(self.titel_font.size * 0.22)
        naht(ebene, [(self.mitte_x - breite / 2, y), (self.mitte_x + breite / 2, y)], (t - 1.5) / 0.5,
             self.herz_rot + (255,), dicke=6)
        return mit_alpha(ebene, 1 - (t - self.t_nah0) / 0.4)

    def _band(self, i: int) -> Image.Image:
        if i not in self.baender:
            self.baender[i] = self.z.band(self.info[i], 58, (860 if self.reel else 940))
        return self.baender[i]

    # --- Szenen ---
    def karten_szene(self, t: float) -> Image.Image:
        bild = self.hintergrund.copy()
        # Hook-Karte
        hx, hy, hw, hb = self.hero
        sx, sy, sw, sb = self.slots[0]
        if t < self.t_info0:          # Hook: Karte poppt in der Mitte auf
            p = t / 0.9
            platzieren(bild, self.hero_karte, hx, hy, hw, mix(0.82, 1.0, aus_zurueck(p)), alpha=klemmen(p * 3),
                       unschaerfe=16 * (1 - klemmen(t / 1.1)))
        else:                          # Collage: Karte liegt im ersten Platz
            platzieren(bild, self.hero_karte, sx, sy, sw, sb / hb)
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
        i = int((t - self.t_info0) / self.je)
        if t >= self.t_info0 and 0 <= i < len(self.info) and t < self.t_info1:
            beginn = self.t_info0 + i * self.je
            a = min(klemmen((t - beginn - 0.25) / 0.25), klemmen((beginn + self.je - 0.05 - t) / 0.25))
            if a > 0:
                band = self._band(i)
                hub = int(26 * (1 - aus_kubisch((t - beginn - 0.25) / 0.25)))
                platzieren(bild, band, self.mitte_x, self.band_y + hub, 0, alpha=a)
        return bild

    def _foto_rect(self, cx: float, cy: float, breite: float) -> tuple[float, float, float, float]:
        """Fläche des Fotos innerhalb einer Karte (Rotation vernachlässigt)."""
        r = int(breite * 0.035)
        kante = breite - 2 * r
        hoehe = r + kante + int(breite * 0.13)
        x0, y0 = cx - breite / 2 + r, cy - hoehe / 2 + r
        return x0, y0, x0 + kante, y0 + kante

    def nah_szene(self, t: float) -> Image.Image:
        """Die Hook-Karte wächst zum Fenster, das auf eine Stichstelle zoomt und zurück in die Collage schrumpft."""
        bild = self.hintergrund.copy()
        t0, t1 = self.t_nah0, self.t_info0
        hx, hy, _, hb = self.hero
        sx, sy, _, sb = self.slots[0]
        halb = (t0 + t1) / 2
        raus = 0.5
        if t < halb:
            start, m = self._foto_rect(hx, hy, hb), weich((t - t0) / 0.5)
        else:
            start, m = self._foto_rect(sx, sy, sb), weich((t1 - t) / raus)
        rect = tuple(mix(a, b, m) for a, b in zip(start, self.fenster))
        # Zoom hinein bis kurz vor dem Ende, dann schnell zurück auf das ganze Bild
        ein = klemmen((t - t0) / (t1 - t0 - raus))
        aus = klemmen((t - (t1 - raus)) / raus)
        e = weich(ein) * (1 - weich(aus))
        zoom = mix(1.0, 2.1, e)
        cx, cy = mix(0.5, self.nah_ziel[0], e), mix(0.5, self.nah_ziel[1], e)
        titel = self._titel_ebene(t)          # liegt unter dem Fenster, das wachsende Foto deckt ihn zu
        if titel is not None:
            bild.paste(titel, (0, 0), titel)
        fenster_zeichnen(bild, rect, lambda w, h: zoomfenster(self.nah_basis, (w, h), zoom, cx, cy))
        # Karte blendet beim Wachsen aus und beim Schrumpfen wieder ein
        if t < t0 + 0.35:
            platzieren(bild, self.hero_karte, hx, hy, self.hero[2], 1.0, alpha=1 - klemmen((t - t0) / 0.35))
        elif t > t1 - 0.35:
            platzieren(bild, self.hero_karte, sx, sy, self.slots[0][2], sb / hb, alpha=klemmen((t - (t1 - 0.35)) / 0.35))
        return bild

    def video_szene(self, t: float) -> Image.Image:
        """Collage tritt zurück, die Videokarte fliegt ein und läuft im Zeitraffer."""
        if self.collage_schluss is None:
            self.collage_schluss = self.karten_szene(self.t_info1 - 0.01)
        q = (t - self.t_info1) / 0.7
        bild = Image.blend(self.collage_schluss, self.hintergrund, 0.6 * aus_kubisch(q * 2))
        cx, cy, breite = self.video_karte_pos
        e = aus_kubisch(q)
        r = int(breite * 0.035)
        pad = int(breite * 0.08)
        idx = min(max(int((t - self.t_info1 - 0.2) * FPS), 0), len(self.video_frames) - 1)
        karte_ebene = self.video_ebene.copy()
        karte_ebene.paste(self.video_frames[idx], (pad + r, pad + r))
        platzieren(bild, karte_ebene, cx, mix(self.h + 600, cy, e), mix(14.0, -2.0, e),
                   skala=mix(0.95, 1.0, aus_zurueck(q)))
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
        schreibe = klemmen((te - 0.4) / 1.1)
        if schreibe > 0:
            kante = schreibe * (logo.width + 70)
            spalte = np.clip((kante - np.arange(logo.width, dtype=np.float32)) / 70.0, 0, 1)
            a = np.array(logo.getchannel("A"), dtype=np.float32) * spalte[None, :]
            sichtbar = logo.copy()
            sichtbar.putalpha(Image.fromarray(a.astype(np.uint8), "L"))
            bild.paste(sichtbar, (lx, ly), sichtbar)
        # Knopf und Domain
        for n, (ebene, x, y) in enumerate(self.ende_ebenen[1:]):
            q = klemmen((te - 1.6 - 0.25 * n) / 0.4)
            if q > 0:
                platzieren(bild, ebene, x + ebene.width / 2, y + ebene.height / 2 + 24 * (1 - aus_kubisch(q)), 0, alpha=q)
        return bild

    def frame(self, t: float) -> Image.Image:
        if t < self.t_nah0:
            return self.karten_szene(t)
        if t < self.t_info0:
            return self.nah_szene(t)
        if t < self.t_info1:
            return self.karten_szene(t)
        if self.video is not None and t < self.t_ende:
            return self.video_szene(t)
        te = t - self.t_ende
        ende = self.ende_szene(te)
        if te >= WISCHER:
            return ende
        if self.info_schluss is None:
            self.info_schluss = (self.video_szene(self.t_ende - 0.01) if self.video is not None
                                 else self.karten_szene(self.t_ende - 0.01))
        p = weich(te / WISCHER)
        if self.reel:
            return self.spirale.mischen(self.info_schluss, ende, p)
        return reissverschluss(self.info_schluss, ende, p, self.petrol_hell)

    def rendern(self, ziel: Path, poster: Path | None = None) -> None:
        ziel.parent.mkdir(parents=True, exist_ok=True)
        eingang = ["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{self.b}x{self.h}", "-r", str(FPS), "-i", "-"]
        if self.video is not None and self.video_ton:
            # Ton des Videoausschnitts (normale Geschwindigkeit), angeglichen, ein- und ausgeblendet, an Ort und Stelle
            beginn = self.t_info1 + 0.2
            verzoegerung = int(beginn * 1000)
            ton = [
                "-ss", f"{self.video_start:.3f}", "-t", f"{self.video_dauer:.3f}", "-i", str(self.video),
                "-filter_complex",
                f"[1:a]loudnorm=I=-20:TP=-2:LRA=11,afade=t=in:d=0.25,"
                f"afade=t=out:st={self.video_dauer - 0.4:.2f}:d=0.4,adelay={verzoegerung}|{verzoegerung},"
                f"apad=whole_dur={GESAMT},aformat=sample_rates=44100:channel_layouts=stereo[a]",
                "-map", "0:v", "-map", "[a]",
            ]
        else:
            ton = ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
        befehl = [
            "ffmpeg", "-y", "-loglevel", "error", *eingang, *ton,
            "-t", str(GESAMT), "-c:v", "libx264", "-preset", "medium", "-crf", "23",
            "-pix_fmt", "yuv420p", "-profile:v", "high", "-c:a", "aac", "-b:a", "96k",
            "-movflags", "+faststart", str(ziel),
        ]
        prozess = subprocess.Popen(befehl, stdin=subprocess.PIPE)
        for i in range(int(round(GESAMT * FPS))):
            prozess.stdin.write(self.frame(i / FPS).tobytes())
        prozess.stdin.close()
        if prozess.wait() != 0:
            raise RuntimeError(f"ffmpeg ist fehlgeschlagen ({ziel})")
        if poster is not None:
            self.frame(2.0).save(poster, quality=90)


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
    ap.add_argument("--video", type=Path, help="Originalvideo für den Ausschnitt (mit Ton)")
    ap.add_argument("--tempo", type=float, default=4.0, help="Zeitraffer-Faktor des Videoausschnitts")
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
        clip = Prototyp(bilder, texte(vorlage, werte), fmt, stil, stil_ordner, seed=produkt.id,
                        video=a.video, tempo=a.tempo)
        ziel = a.ausgabe / produkt.slug / f"{produkt.slug}-{fmt}.mp4"
        clip.rendern(ziel, ziel.with_suffix(".jpg"))
        print(f"OK    {ziel} ({time.time() - start:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
