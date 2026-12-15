"""Prototyp Phase 5: neuer Stil mit Karten, Tipp-Text, Nahtlinie und Herz (docs/qualitaet-phase5.md).

Aufruf: python -m renderer.prototyp <artikelordner> [--formate galerie,reel] [--variante N] [--video datei]
        [--bewertungen datei] [--bogen bogen.jpg] [--ausgabe ordner]

Ablauf (22,5 s = 150 % der ersten Fassung), alles auf getöntem Leinen, kein Freistellen:
  Hook         Foto als Polaroid-Karte poppt auf (oder füllt das Format) und bewegt sich leicht, Titel in
               Schreibschrift wird getippt, Nahtlinie darunter
  Nahaufnahme  Karte wächst zum Fenster (oder Vollbild) und zoomt bzw. schwenkt über eine Stichstelle
  Collage      je Infozeile kommt eine weitere Karte (Eintritt je nach Variante), Textband; mit Bewertung
               zusätzlich eine Zitat-Karte
  Ausschnitt   Videoausschnitt im Zeitraffer mit Ton – ohne Video eine Kamerafahrt über ein Bild
  Abschluss    Wischer (je Variante), Nahtrahmen, Herz poppt und schlägt, Logo schreibt sich, Knopf, Domain

25 Varianten (stil/<shop>/varianten.yml) kombinieren dieselben Bausteine verschieden; die Wahl folgt der
Produkt-ID. Ton: nur aus dem Videoausschnitt (Nähmaschinengeräusch), sonst Stille. Keine Musik.
Der bisherige Renderer (`clip.py`) hat dieselbe Gesamtdauer (22,5 s) und bleibt sonst unverändert.
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import math
import random
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .clip import FORMATE, FPS, TON_PEGEL, Zeichner, farbe, fokus_ziel, quadrat, weich
from .varianten import fuer_artikel as variante_fuer_artikel
from .varianten import LAYOUTS, TINTEN, Variante, bewertung_waehlen, laden as varianten_laden, waehlen as variante_waehlen

DAUER = 1.5             # Faktor gegenüber der ersten Fassung (Clemens, 10.12.2026): 15 s → 22,5 s
GESAMT = 15.0 * DAUER
T_NAH0, T_INFO0 = 2.2 * DAUER, 4.6 * DAUER   # Nahaufnahme von … bis …
T_VIDEO = 2.6 * DAUER                       # Dauer des Videoausschnitts bzw. der Kamerafahrt
ENDE_DAUER = 3.0 * DAUER                    # Abschluss
WISCHER = 0.8                               # Dauer des Übergangs in den Abschluss
SCHLEIFE = 0.9                              # Überblendung der letzten Sekunde in das erste Bild (nahtlose Endlosschleife)
TITEL_FERTIG = 2.0                          # der Titel ist ganz getippt (ab 0,5 s, 1,5 s lang)
# Mindestzeit für Text (stil.yml: text_min_sek, elfenidee 3 s, Clemens 14.12.2026): jeder Text steht so lange voll
# sichtbar; Hook, Collage und Abschluss werden dafür länger, das Video insgesamt auch. Ohne Angabe gilt der feste
# Zeitplan von 22,5 s. Ein-/Ausblenden zählt nicht mit:
BAND_EIN_AUS = 0.8                          # Textband der Collage: voll ab 0,5 s nach Beginn, bis 0,3 s vor Ende
ZITAT_EIN = 0.6                             # Zitat-Karte: lesbar etwa 0,6 s nach dem Aufpoppen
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
def leinen(groesse: tuple[int, int], seed: int = 7, tinte: tuple = CREME) -> Image.Image:
    """Leinen-Hintergrund, rein berechnet (feines Gewebe, leichtes Rauschen)."""
    b, h = groesse
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:b]
    gewebe = 2.2 * np.sin(x * 1.9) * np.sin(y * 0.35) + 2.2 * np.sin(y * 1.9) * np.sin(x * 0.35)
    rauschen = rng.normal(0, 1.6, (h, b))
    ebene = np.array(tinte, dtype=np.float32)[None, None, :] + (gewebe + rauschen)[:, :, None]
    return Image.fromarray(np.clip(ebene, 0, 255).astype(np.uint8), "RGB")


def karte(bild: Image.Image, breite: int, rand: float = 0.035, unten: float = 0.13) -> Image.Image:
    """Polaroid-Karte (weißer Rand, weicher Schatten) als RGBA-Ebene."""
    r, u = int(breite * rand), int(breite * unten)
    foto = quadrat(bild.convert("RGB"), breite - 2 * r)
    hoehe = r + foto.height + u
    papier = Image.new("RGBA", (breite, hoehe), (252, 250, 246, 255))
    papier.paste(foto, (r, r))
    return mit_schatten(papier)


def mit_schatten(papier: Image.Image) -> Image.Image:
    breite, hoehe = papier.size
    pad = int(breite * 0.08)
    schatten = Image.new("RGBA", (breite + 2 * pad, hoehe + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(schatten).rectangle([pad + 6, pad + 14, pad + breite + 6, pad + hoehe + 14], fill=(30, 30, 30, 95))
    schatten = schatten.filter(ImageFilter.GaussianBlur(pad * 0.35))
    schatten.alpha_composite(papier, (pad, pad))
    return schatten


def schreibfont(pfad: str, groesse: int) -> ImageFont.FreeTypeFont:
    """Schreibschrift laden; variable Schriften (Dancing Script, Caveat) in Fett, damit sie auch klein tragen."""
    font = ImageFont.truetype(pfad, groesse)
    try:
        font.set_variation_by_name("Bold")
    except (OSError, AttributeError, ValueError):
        pass
    return font


def umbrechen_frei(text: str, font: ImageFont.FreeTypeFont, max_breite: float) -> list[str]:
    zeilen, aktuell = [], ""
    for wort in text.split():
        probe = f"{aktuell} {wort}".strip()
        if aktuell and font.getlength(probe) > max_breite:
            zeilen.append(aktuell)
            aktuell = wort
        else:
            aktuell = probe
    return zeilen + ([aktuell] if aktuell else [])


def zitat_karte(text: str, rating: int, verifiziert: bool, breite: int, schrift_pfad: str, herz: Image.Image | None,
                inter_pfad: str, petrol: tuple, vorname: str = "", verifiziert_text: str = "Verified buyer") -> Image.Image:
    """Karte mit Herzen als Sternen, dem Zitat (höchstens 4 kurze Zeilen), Vorname und „Verified buyer“."""
    r = int(breite * 0.07)
    hoehe = int(breite * 1.12)
    papier = Image.new("RGBA", (breite, hoehe), (252, 250, 246, 255))
    d = ImageDraw.Draw(papier)
    hs = int(breite * 0.095)
    if herz is not None:
        h = herz.copy()
        h.thumbnail((hs, hs), Image.LANCZOS)
        gesamt = rating * (h.width + 8) - 8
        for k in range(rating):
            papier.alpha_composite(h, ((breite - gesamt) // 2 + k * (h.width + 8), r))
    innen = breite - 2 * r
    unten = (44 if verifiziert else 0) + (int(breite * 0.12) if vorname else 0)
    for groesse in range(50, 25, -2):
        font = schreibfont(schrift_pfad, groesse)
        zeilen = umbrechen_frei(f"\u201c{text}\u201d", font, innen)
        if len(zeilen) <= 4 and all(font.getlength(z) <= innen for z in zeilen):
            break
    zh = int(groesse * 1.22)
    frei_oben, frei_unten = r + hs + 16, hoehe - r - unten
    y = frei_oben + (frei_unten - frei_oben - zh * len(zeilen)) / 2
    for z in zeilen:
        d.text(((breite - font.getlength(z)) / 2, y), z, font=font, fill=petrol + (255,))
        y += zh
    klein = ImageFont.truetype(inter_pfad, max(20, int(breite * 0.058)))
    y_unten = hoehe - r
    if verifiziert:
        t = verifiziert_text
        y_unten -= klein.size * 1.1
        d.text(((breite - klein.getlength(t)) / 2, y_unten), t, font=klein, fill=(110, 110, 110, 255))
    if vorname:
        namefont = schreibfont(schrift_pfad, max(30, int(breite * 0.085)))
        t = f"\u2013 {vorname}"
        d.text(((breite - namefont.getlength(t)) / 2, y_unten - namefont.size * 1.45), t, font=namefont,
               fill=petrol + (255,))
    return mit_schatten(papier)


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


def kreis_wischer(alt: Image.Image, neu: Image.Image, p: float, farbe_: tuple, mitte: tuple[float, float]) -> Image.Image:
    """Das neue Bild wächst als Kreis aus der Mitte, am Rand läuft eine Naht."""
    b, h = alt.size
    r = klemmen(p) * math.hypot(max(mitte[0], b - mitte[0]), max(mitte[1], h - mitte[1])) * 1.02
    if r < 2:
        return alt
    maske = Image.new("L", (b, h), 0)
    ImageDraw.Draw(maske).ellipse([mitte[0] - r, mitte[1] - r, mitte[0] + r, mitte[1] + r], fill=255)
    aus = Image.composite(neu, alt, maske.filter(ImageFilter.GaussianBlur(1.5)))
    if p < 0.98:
        ring = [(mitte[0] + r * math.cos(a * math.pi / 45), mitte[1] + r * math.sin(a * math.pi / 45)) for a in range(91)]
        naht(aus, ring, 1.0, farbe_, dicke=7, strich=26, luecke=16, versatz=-p * 300)
    return aus


def schieben_wischer(alt: Image.Image, neu: Image.Image, p: float, farbe_: tuple) -> Image.Image:
    """Das neue Bild schiebt sich von rechts über das alte (das alte weicht ein Stück), mit Nahtkante."""
    b, h = alt.size
    p = klemmen(p)
    x = int((1 - p) * b)
    aus = Image.new("RGB", (b, h))
    aus.paste(alt, (-int(p * b * 0.18), 0))
    if x < b:
        aus.paste(neu.crop((0, 0, b - x, h)), (x, 0))
    if 0 < x < b:
        naht(aus, [(x, -10), (x, h + 10)], 1.0, farbe_, dicke=8, strich=30, luecke=18, versatz=p * 200)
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


def fenster_zeichnen(bild: Image.Image, rect: tuple[float, float, float, float], inhalt_fn, rand: int = 14) -> None:
    """Fenster mit weißem Rand und Schatten (rand 0 = Vollbild ohne beides); inhalt_fn(breite, hoehe) liefert das Foto."""
    x0, y0, x1, y1 = (int(v) for v in rect)
    w, h = max(x1 - x0, 8), max(y1 - y0, 8)
    if rand <= 0:
        bild.paste(inhalt_fn(w, h), (x0, y0))
        return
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


def deckend(bild: Image.Image, groesse: tuple[int, int]) -> Image.Image:
    """Bild so skalieren und mittig beschneiden, dass es die Größe vollständig füllt."""
    w, h = groesse
    faktor = max(w / bild.width, h / bild.height)
    nb, nh = bild.width * faktor, bild.height * faktor
    x0, y0 = max((nb - w) / 2 / faktor, 0.0), max((nh - h) / 2 / faktor, 0.0)
    x1, y1 = min((nb + w) / 2 / faktor, bild.width), min((nh + h) / 2 / faktor, bild.height)
    return bild.resize((w, h), Image.BILINEAR, box=(x0, y0, x1, y1))


def video_frames(pfad: Path, start: float, quell_dauer: float, tempo: float, kante: int,
                 anzahl: int) -> list[bytes]:
    """Quadratische Frames im Zeitraffer als JPEG (spart Speicher); zu kurze Videos laufen in Schleife."""
    befehl = ["ffmpeg", "-v", "error", "-stream_loop", "-1", "-ss", f"{start:.3f}", "-t", f"{quell_dauer:.3f}",
              "-i", str(pfad), "-an", "-vf",
              f"setpts=PTS/{tempo},fps={FPS},crop='min(iw,ih)':'min(iw,ih)',scale={kante}:{kante}",
              "-frames:v", str(anzahl), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    roh = subprocess.run(befehl, capture_output=True, check=True).stdout
    groesse = kante * kante * 3
    frames = []
    for i in range(len(roh) // groesse):
        puffer = io.BytesIO()
        Image.frombytes("RGB", (kante, kante), roh[i * groesse:(i + 1) * groesse]).save(puffer, "JPEG", quality=92)
        frames.append(puffer.getvalue())
    if not frames:
        raise RuntimeError(f"keine Bilder aus {pfad}")
    while len(frames) < anzahl:
        frames.append(frames[-1])
    return frames


# --- Der Clip -----------------------------------------------------------------
def leben(t: float, phase: float, stark: float = 1.0) -> tuple[float, float, float]:
    """Leichtes Schweben einer gelandeten Karte: (dx, dy, Winkel)."""
    return (3.0 * stark * math.sin(1.1 * t + phase), 3.0 * stark * math.cos(0.9 * t + phase * 1.3),
            0.7 * stark * math.sin(0.8 * t + phase))


def mit_zusatz(bilder: list[Image.Image], zusatz: list[Image.Image] | None, karten: int = 4) -> list[Image.Image]:
    """Hauptbild, dann die Detailbilder aus dem Shop, dazwischen die zusätzlichen Originale (höchstens 3).

    Die Zusatzbilder stehen auf der zweiten und der letzten sichtbaren Karte (bei `karten` Karten: Plätze 2, `karten`,
    3 der Detailliste von 1 an gezählt), die übrigen Plätze füllen die Shopbilder der Reihe nach."""
    if not zusatz:
        return list(bilder)
    details, extras = list(bilder[1:]), list(zusatz[:3])
    gesamt = len(details) + len(extras)
    plaetze: list[int] = []
    for p in (1, karten - 1, 2):                      # Index in der Detailliste
        if p < gesamt and p not in plaetze:
            plaetze.append(p)
    plaetze += [p for p in range(gesamt) if p not in plaetze]
    plaetze = sorted(plaetze[:len(extras)])           # Zusatzbilder in der Reihenfolge ihrer Auswahl
    ergebnis: list[Image.Image | None] = [None] * gesamt
    for p, e in zip(plaetze, extras):
        ergebnis[p] = e
    rest = iter(details)
    return [bilder[0]] + [e if e is not None else next(rest) for e in ergebnis]


class Prototyp:
    tonquelle: Path | None = None      # Ton aus einer anderen Aufnahme (Video stumm oder mit Musik)

    def __init__(self, bilder: list[Image.Image], texte: dict[str, list[str]], fmt: str, stil: dict,
                 stil_ordner: Path, seed: int = 0, video: Path | None = None, tempo: float = 4.0,
                 variante: Variante | None = None, bewertung: dict | None = None, stickdatei: Path | None = None, drehen: int = 0,
                 motiv: str | None = None, zusatz: list[Image.Image] | None = None):
        bilder = self.bilder = mit_zusatz(bilder, zusatz, 3 if bewertung is not None or fmt == "reel" else 4)
        self.v = v = variante or Variante(name="klassik")
        self.fmt = fmt
        self.b, self.h = FORMATE[fmt]
        self.reel = self.h > self.b
        self.stil = stil
        self.z = Zeichner(stil, stil_ordner)
        f = stil["farben"]
        self.petrol = farbe(f["petrol"])[:3]
        self.petrol_hell = farbe(f["petrol_hell"])[:3]
        self.herz_rot = farbe(f["herz"])[:3]
        schrift = stil.get("schrift", {})
        pfad = stil_ordner / schrift.get("schreib_liste", {}).get(v.schrift, schrift.get("schreib", ""))
        self.schreib_pfad = str(pfad) if pfad.is_file() else self.z.pfad_fett
        self.texte = texte
        self.rng = random.Random(seed)
        self.hg_gross = leinen((self.b + 80, self.h + 80), tinte=TINTEN[v.hintergrund])
        herz = stil_ordner / "herz.png"
        self.herz = Image.open(herz).convert("RGBA") if herz.exists() else None
        self.spirale: Spirale | None = None
        self.sim = None
        if stickdatei is not None:
            from .sticksim import Sticksimulation
            self.sim = Sticksimulation(stickdatei, leinen((600, 600), tinte=TINTEN["creme"]), drehen=drehen,
                                       motiv=motiv)
        self.naht_farbe = self.herz_rot if v.naht == "herz" else self.petrol_hell
        self.slots = LAYOUTS[v.layout]["reel" if self.reel else "galerie"]
        voll_hook = v.hook == "vollbild"
        self.titel_farbe = (255, 255, 255) if voll_hook else self.petrol
        self.titel_naht = (255, 255, 255) if voll_hook else self.naht_farbe

        # Zeitplan: Hook, Nahaufnahme, Collage, Videoausschnitt/Kamerafahrt, Abschluss
        self.video = video
        info = texte.get("info", [])
        self.info = info
        self.text_min = m = float(stil.get("text_min_sek") or 0)
        plus = max(0.0, TITEL_FERTIG + m - T_NAH0) if m else 0.0      # Titel steht m Sekunden fertig da
        self.t_nah0, self.t_info0 = T_NAH0 + plus, T_INFO0 + plus
        spanne = GESAMT - ENDE_DAUER - T_VIDEO - T_INFO0
        self.zitat_dauer = max(1.9, m + ZITAT_EIN) if m else 1.9
        if m:
            spanne = max(spanne, self._info_bedarf(m, bewertung is not None))
        self.t_info1 = self.t_info0 + spanne
        self.t_ende = self.t_info1 + T_VIDEO
        self.n = max(len(info), 2)
        self.je = (self.t_info1 - self.t_info0) / self.n
        if self.reel:
            self.mitte_x = 490
            self.hero = {"karte": (490, 680, -3.0, 700), "karte_gross": (490, 700, 4.0, 780),
                         "vollbild": (490, 680, -3.0, 700)}[v.hook]
            self.titel_y = {"karte": 1120, "karte_gross": 1180, "vollbild": 1130}[v.hook]
            self.band_y, self.titel_breite = 1360, 860
            self.fenster = (60, 260, 920, 1300)
            self.video_karte_pos = (490, 780, 780)
        else:
            self.mitte_x = 540
            self.hero = {"karte": (540, 410, -3.0, 560), "karte_gross": (540, 400, 4.0, 620),
                         "vollbild": (540, 410, -3.0, 560)}[v.hook]
            self.titel_y = {"karte": 760, "karte_gross": 790, "vollbild": 800}[v.hook]
            self.band_y, self.titel_breite = 965, 920
            self.fenster = (50, 50, 1030, 1030)
            self.video_karte_pos = (540, 520, 700)
        weitere = bilder[1:] or bilder[:1]
        self.hero_karte = karte(bilder[0], self.hero[3])
        self.karten = []
        mit_zitat = bewertung is not None
        for i in range(min(self.n, 3 if mit_zitat else 4)):
            slot = self.slots[[1, 2, 3, 4][i]]
            cx, cy = slot[0], slot[1]
            start = {"kante": [(-320, cy), (self.b + 320, cy), (cx, -380), (cx, self.h + 380)][i % 4],
                     "oben": (cx, -420), "pop": (cx, cy),
                     "gleiten": (-360 if i % 2 == 0 else self.b + 360, cy)}[v.eintritt]
            drall = self.rng.choice([-1, 1]) * self.rng.uniform(25, 40)
            self.karten.append({"ebene": karte(weitere[i % len(weitere)], slot[3]), "slot": slot, "start": start,
                                "drall": drall, "t0": self.t_info0 + i * self.je + 0.1, "phase": i * 1.7 + 0.5})
        self.zitat = None
        if mit_zitat:
            slot = self.slots[4]
            ebene = zitat_karte(bewertung["text"], bewertung["rating"], bewertung["verified"], int(slot[3] * 1.12),
                                self.schreib_pfad, self.herz, self.z.pfad_halb, self.petrol,
                                bewertung.get("vorname", ""),
                                "Verifizierter Kauf" if self.stil.get("sprache") == "de" else "Verified buyer")
            self.zitat = {"ebene": ebene, "slot": slot, "t0": self.t_info1 - self.zitat_dauer, "phase": 4.1}
        self.titel_zeilen, self.titel_font = self._titel()
        self.baender: dict[int, Image.Image] = {}
        self.ende_ebenen = self.z.abschluss_ebenen((self.b, self.h), texte.get("ende", []))
        ende_dauer = ENDE_DAUER
        if m:       # die letzte Ebene (Domain) ist ganz eingeblendet, dann m Sekunden lesbar vor der Schleifenblende
            ende_dauer = max(ende_dauer, self._ende_fertig() + m + SCHLEIFE)
        self.gesamt = self.t_ende + ende_dauer
        self.info_schluss: Image.Image | None = None
        # Nahaufnahme: quadratische Basis und Ziel (Bereich mit den meisten Kanten)
        self.nah_basis = quadrat(bilder[0].convert("RGB"), 1500)
        self.nah_ziel = fokus_ziel(bilder[0], 2.1, random.Random(seed))
        self.zoom0 = 1.10 if voll_hook else 1.0
        self.scrim = None
        if voll_hook:
            verlauf = np.clip((np.arange(self.h, dtype=np.float32) / self.h - 0.42) / 0.58, 0, 1) ** 1.3 * 170
            ebene = np.zeros((self.h, self.b, 4), dtype=np.uint8)
            ebene[:, :, 0], ebene[:, :, 1], ebene[:, :, 2] = 8, 38, 36
            ebene[:, :, 3] = verlauf[:, None].astype(np.uint8)
            self.scrim = Image.fromarray(ebene, "RGBA")
        # Ausschnitt: Video oder Kamerafahrt über ein Bild
        self.collage_schluss: Image.Image | None = None
        self.video_frames: list[bytes] = []
        self.video_start = 0.0
        self.video_ton = False
        self.slot_sichtbar = self.t_ende - self.t_info1 - 0.2
        breite = self.video_karte_pos[2]
        self.slot_ebene = karte(Image.new("RGB", (breite, breite), (90, 90, 90)), breite)
        if video is not None:
            self._video_vorbereiten(video, tempo)
        else:
            kam = (bilder[1] if len(bilder) > 1 else bilder[0]).convert("RGB")
            self.kam_basis = quadrat(kam, 1500)
            rng = random.Random(seed + 11)
            a = fokus_ziel(kam, 1.7, rng)
            b = a
            for _ in range(8):
                b = fokus_ziel(kam, 1.7, rng)
                if math.dist(a, b) > 0.3:
                    break
            if math.dist(a, b) <= 0.3:
                b = (1 - a[0], 1 - a[1])
            self.kam_pfad = (a, b)

    def _info_bedarf(self, m: float, mit_zitat: bool) -> float:
        """Zeit für die Collage, damit jedes Textband m Sekunden voll sichtbar ist (die Zitat-Karte liegt darin)."""
        return max(len(self.info), 1) * (m + BAND_EIN_AUS)

    def _ende_fertig(self) -> float:
        """Sekunde im Abschluss, ab der alle Ebenen (Logo, Spruch, Knopf, Domain) ganz eingeblendet sind."""
        return max(1.5, 1.6 + 0.25 * max(len(self.ende_ebenen) - 2, 0) + 0.4)

    def _video_vorbereiten(self, video: Path, tempo: float) -> None:
        gesamt, self.video_ton = video_info(video)
        sichtbar = self.slot_sichtbar
        quell = sichtbar * tempo
        if 0 < gesamt < quell:            # kurzes Video: weniger Tempo, nie unter Echtzeit
            tempo = max(1.0, gesamt / sichtbar)
            quell = sichtbar * tempo
        self.video_start = max(0.0, (gesamt - quell) / 2)
        self.video_dauer = sichtbar
        kante = max(self.fenster[2] - self.fenster[0], self.fenster[3] - self.fenster[1])
        self.video_frames = video_frames(video, self.video_start, quell, tempo, kante,
                                         int(math.ceil(sichtbar * FPS)) + 2)

    # --- Teile ---
    def bg(self, t: float) -> Image.Image:
        """Leinen, das ganz leicht driftet."""
        ox, oy = 40 + int(34 * math.sin(t * 0.32)), 40 + int(34 * math.cos(t * 0.27))
        return self.hg_gross.crop((ox, oy, ox + self.b, oy + self.h))

    def _titel(self):
        text = " ".join(self.texte.get("hook", [])).strip()
        # erst eine Zeile (bis 76 px), sonst zwei Zeilen, so groß wie möglich
        for groesse in range(116, 75, -4):
            font = schreibfont(self.schreib_pfad, groesse)
            if font.getlength(text) <= self.titel_breite:
                return [text], font
        for groesse in range(104, 51, -4):
            font = schreibfont(self.schreib_pfad, groesse)
            zeilen = self.z.umbrechen(text, font, self.titel_breite)
            if len(zeilen) <= 2 and all(font.getlength(z) <= self.titel_breite for z in zeilen):
                return zeilen, font
        return self.z.umbrechen(text, font, self.titel_breite)[:2], font

    def _titel_ebene(self, t: float) -> Image.Image | None:
        if t > self.t_nah0 + 0.4:
            return None
        ebene = Image.new("RGBA", (self.b, self.h), (0, 0, 0, 0))
        tippen(ebene, self.titel_zeilen, self.titel_font, self.mitte_x, self.titel_y,
               (t - 0.5) / 1.5, self.titel_farbe + (255,))
        breite = max(self.titel_font.getlength(z) for z in self.titel_zeilen)
        y = self.titel_y + len(self.titel_zeilen) * int(self.titel_font.size * 1.22) + int(self.titel_font.size * 0.22)
        naht(ebene, [(self.mitte_x - breite / 2, y), (self.mitte_x + breite / 2, y)], (t - 2.1) / 0.6,
             self.titel_naht + (255,), dicke=6)
        return mit_alpha(ebene, 1 - (t - self.t_nah0) / 0.4)

    def _band(self, i: int) -> Image.Image:
        if i not in self.baender:
            self.baender[i] = self.z.band(self.info[i], 58, (860 if self.reel else 940))
        return self.baender[i]

    def _vollbild_hook(self, t: float) -> Image.Image:
        zoom = mix(1.0, self.zoom0, weich(t / self.t_nah0))
        bild = zoomfenster(self.nah_basis, (self.b, self.h), zoom, 0.5, 0.5)
        unscharf = 16 * (1 - klemmen(t / 1.1))
        if unscharf > 0.5:
            bild = bild.filter(ImageFilter.GaussianBlur(unscharf))
        bild = bild.convert("RGBA")
        bild.alpha_composite(self.scrim)
        return bild.convert("RGB")

    # --- Szenen ---
    def karten_szene(self, t: float) -> Image.Image:
        voll_hook = self.v.hook == "vollbild" and t < self.t_nah0
        bild = self._vollbild_hook(t) if voll_hook else self.bg(t)
        hx, hy, hw, hb = self.hero
        sx, sy, sw, sb = self.slots[0]
        if t < self.t_info0:          # Hook: Karte poppt in der Mitte auf und schwebt leicht
            if not voll_hook:
                p = t / 0.9
                frei = klemmen((t - 0.8) / 0.6)
                extra = 1 + 0.03 * klemmen(t / self.t_nah0)
                platzieren(bild, self.hero_karte, hx, hy + 6 * frei * math.sin(t * 1.5),
                           hw + 0.7 * frei * math.sin(t * 1.1), mix(0.82, 1.0, aus_zurueck(p)) * extra,
                           alpha=klemmen(p * 3), unschaerfe=16 * (1 - klemmen(t / 1.1)))
        else:                          # Collage: Karte liegt im ersten Platz
            dx, dy, da = leben(t, 0.0)
            platzieren(bild, self.hero_karte, sx + dx, sy + dy, sw + da, sb / hb)
        for k in self.karten:
            self._karte_zeichnen(bild, k, t)
        if self.zitat is not None:
            self._zitat_zeichnen(bild, t)
        titel = self._titel_ebene(t) if t < self.t_nah0 + 0.4 else None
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

    def _karte_zeichnen(self, bild: Image.Image, k: dict, t: float) -> None:
        q = (t - k["t0"]) / 0.8
        if q <= 0:
            return
        sx_, sy_, winkel, _ = k["slot"]
        start, modus = k["start"], self.v.eintritt
        e = aus_kubisch(q)
        skala, alpha, unscharf = 1.0, 1.0, 0.0
        if modus == "kante":
            cx, cy, a = mix(start[0], sx_, e), mix(start[1], sy_, e), winkel + k["drall"] * (1 - e)
            skala = mix(0.9, 1.0, aus_zurueck(q))
        elif modus == "oben":      # fällt von oben und federt nach
            cx, cy = sx_, mix(start[1], sy_, aus_zurueck(q))
            a = winkel + k["drall"] * 0.4 * (1 - e)
        elif modus == "gleiten":   # gleitet gerade von der Seite herein
            cx, cy, a = mix(start[0], sx_, e), sy_, winkel + 6 * (1 - e) * (1 if start[0] < 0 else -1)
        else:                      # pop: wächst am Platz auf, Unschärfe → scharf
            cx, cy, a = sx_, sy_, winkel + k["drall"] * 0.25 * (1 - e)
            skala = mix(0.3, 1.0, aus_zurueck(q))
            alpha, unscharf = klemmen(q * 3), 10 * (1 - klemmen(q * 1.5))
        s = klemmen((q - 0.9) / 0.5)       # nach der Landung schwebt die Karte leicht
        dx, dy, da = leben(t, k["phase"], s)
        platzieren(bild, k["ebene"], cx + dx, cy + dy, a + da, skala, alpha, unscharf)

    def _zitat_zeichnen(self, bild: Image.Image, t: float) -> None:
        z = self.zitat
        q = (t - z["t0"]) / 0.8
        if q <= 0:
            return
        sx_, sy_, winkel, _ = z["slot"]
        dx, dy, da = leben(t, z["phase"], klemmen((q - 0.9) / 0.5))
        platzieren(bild, z["ebene"], sx_ + dx, sy_ + dy, winkel + 5 * (1 - aus_kubisch(q)) + da,
                   skala=mix(0.3, 1.0, aus_zurueck(q)), alpha=klemmen(q * 3), unschaerfe=10 * (1 - klemmen(q * 1.5)))

    def _foto_rect(self, cx: float, cy: float, breite: float) -> tuple[float, float, float, float]:
        """Fläche des Fotos innerhalb einer Karte (Rotation vernachlässigt)."""
        r = int(breite * 0.035)
        kante = breite - 2 * r
        hoehe = r + kante + int(breite * 0.13)
        x0, y0 = cx - breite / 2 + r, cy - hoehe / 2 + r
        return x0, y0, x0 + kante, y0 + kante

    def _nah_pfad(self, ein: float, aus: float) -> tuple[float, float, float]:
        """Zoom und Mittelpunkt der Nahaufnahme: hineinzoomen (zoom) oder zoomen und über das Detail schwenken."""
        a = weich(ein)
        if self.v.nah_bewegung == "schwenk":
            zoom = mix(self.zoom0, 1.75, klemmen(a * 2.5))
            cx, cy = mix(0.12, 0.88, a), mix(0.5, self.nah_ziel[1], klemmen(a * 2.5))
        else:
            zoom = mix(self.zoom0, 2.1, a)
            cx, cy = mix(0.5, self.nah_ziel[0], a), mix(0.5, self.nah_ziel[1], a)
        r = weich(aus)                    # zum Schluss zurück auf das ganze Bild
        return mix(zoom, 1.0, r), mix(cx, 0.5, r), mix(cy, 0.5, r)

    def nah_szene(self, t: float) -> Image.Image:
        """Die Hook-Karte (oder das Vollbild) wächst zum Fenster, zoomt/schwenkt und schrumpft in die Collage."""
        bild = self.bg(t)
        t0, t1 = self.t_nah0, self.t_info0
        hx, hy, _, hb = self.hero
        sx, sy, _, sb = self.slots[0]
        voll = (0, 0, self.b, self.h)
        ziel = voll if self.v.nah == "vollbild" else self.fenster
        halb = (t0 + t1) / 2
        raus = 0.6
        if t < halb:
            start = voll if self.v.hook == "vollbild" else self._foto_rect(hx, hy, hb)
            m = weich((t - t0) / 0.6)
        else:
            start, m = self._foto_rect(sx, sy, sb), weich((t1 - t) / raus)
        rect = tuple(mix(a, b, m) for a, b in zip(start, ziel))
        ein = klemmen((t - t0) / (t1 - t0 - raus))
        aus = klemmen((t - (t1 - raus)) / raus)
        zoom, cx, cy = self._nah_pfad(ein, aus)
        titel = self._titel_ebene(t)          # liegt unter dem Fenster, das wachsende Foto deckt ihn zu
        if titel is not None:
            bild.paste(titel, (0, 0), titel)
        flaeche = (rect[2] - rect[0]) * (rect[3] - rect[1]) / (self.b * self.h)
        rand = int(14 * (1 - klemmen((flaeche - 0.85) / 0.15)))      # Vollbild hat keinen Rand
        def inhalt(w: int, h: int) -> Image.Image:
            if self.sim is None:
                return zoomfenster(self.nah_basis, (w, h), zoom, cx, cy)
            # Sticksimulation statt Nahaufnahme, am Ende Wechsel zum Foto
            gestickt = deckend(self.sim.bild((t - t0 - 0.3) / (t1 - t0 - 1.3)), (w, h))
            foto = klemmen((t - (t1 - 0.7)) / 0.5)
            return Image.blend(gestickt, zoomfenster(self.nah_basis, (w, h), 1.0, 0.5, 0.5), foto) if foto else gestickt

        fenster_zeichnen(bild, rect, inhalt, rand)
        if self.v.hook != "vollbild" and t < t0 + 0.35:
            platzieren(bild, self.hero_karte, hx, hy, self.hero[2], 1.0, alpha=1 - klemmen((t - t0) / 0.35))
        elif t > t1 - 0.35:
            platzieren(bild, self.hero_karte, sx, sy, self.slots[0][2], sb / hb, alpha=klemmen((t - (t1 - 0.35)) / 0.35))
        return bild

    def _slot_bild(self, zeit: float, w: int, h: int) -> Image.Image:
        """Inhalt der Videokarte: ein Bild des Videoausschnitts, sonst die Kamerafahrt über ein Foto."""
        if self.video is not None:
            i = min(max(int(zeit * FPS), 0), len(self.video_frames) - 1)
            return deckend(Image.open(io.BytesIO(self.video_frames[i])).convert("RGB"), (w, h))
        e = weich(zeit / self.slot_sichtbar)
        (ax, ay), (bx, by) = self.kam_pfad
        return zoomfenster(self.kam_basis, (w, h), mix(1.45, 1.95, e), mix(ax, bx, e), mix(ay, by, e))

    def slot_szene(self, t: float) -> Image.Image:
        """Collage tritt zurück, Video (oder Kamerafahrt) kommt als Karte oder großes Fenster."""
        if self.collage_schluss is None:
            self.collage_schluss = self.karten_szene(self.t_info1 - 0.01)
        q = (t - self.t_info1) / 0.7
        bild = Image.blend(self.collage_schluss, self.bg(t), 0.6 * aus_kubisch(q * 2))
        zeit = max(t - self.t_info1 - 0.2, 0.0)
        if self.v.slot == "karte":
            cx, cy, breite = self.video_karte_pos
            e = aus_kubisch(q)
            r, pad = int(breite * 0.035), int(breite * 0.08)
            kante = breite - 2 * r
            ebene = self.slot_ebene.copy()
            ebene.paste(self._slot_bild(zeit, kante, kante), (pad + r, pad + r))
            platzieren(bild, ebene, cx, mix(self.h + 600, cy, e), mix(14.0, -2.0, e),
                       skala=mix(0.95, 1.0, aus_zurueck(q)))
        else:
            x0, y0, x1, y1 = self.fenster
            m = mix(0.35, 1.0, aus_zurueck(q))
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            rect = (mx - (x1 - x0) / 2 * m, my - (y1 - y0) / 2 * m, mx + (x1 - x0) / 2 * m, my + (y1 - y0) / 2 * m)
            fenster_zeichnen(bild, rect, lambda w, h: self._slot_bild(zeit, w, h))
        return bild

    def ende_szene(self, te: float) -> Image.Image:
        bild = self.bg(self.t_ende + te)
        if self.reel:
            rahmen = [(60, 440), (920, 440), (920, 1180), (60, 1180), (60, 440)]
        else:
            rahmen = [(50, 50), (1030, 50), (1030, 1030), (50, 1030), (50, 50)]
        if self.v.rahmen != "keiner":
            naht(bild, rahmen, weich(te / 1.6), self.petrol_hell, dicke=6, versatz=te * 20)
        if self.v.rahmen == "doppelt":
            innen = [(x + (22 if x < self.b / 2 else -22), y + (22 if y < (self.h if self.reel else 1080) / 2 + (-40 if self.reel else 0) else -22))
                     for x, y in rahmen]
            naht(bild, innen, weich((te - 0.3) / 1.6), self.herz_rot, dicke=4, strich=14, luecke=14, versatz=-te * 20)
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

    def _wischen(self, alt: Image.Image, neu: Image.Image, p: float) -> Image.Image:
        w = self.v.wischer
        if w == "spirale":
            if self.spirale is None:
                self.spirale = Spirale((self.b, self.h), (self.b / 2, self.h * 0.45))
            return self.spirale.mischen(alt, neu, p)
        if w == "kreis":
            return kreis_wischer(alt, neu, p, self.petrol_hell, (self.b / 2, self.h * 0.45))
        if w == "schieben":
            return schieben_wischer(alt, neu, p, self.petrol_hell)
        return reissverschluss(alt, neu, p, self.petrol_hell)

    def frame(self, t: float) -> Image.Image:
        if t < self.t_nah0:
            return self.karten_szene(t)
        if t < self.t_info0:
            return self.nah_szene(t)
        if t < self.t_info1:
            return self.karten_szene(t)
        if t < self.t_ende:
            return self.slot_szene(t)
        te = t - self.t_ende
        ende = self.ende_szene(te)
        if te >= WISCHER:
            return ende
        if self.info_schluss is None:
            self.info_schluss = self.slot_szene(self.t_ende - 0.01)
        return self._wischen(self.info_schluss, ende, weich(te / WISCHER))

    def schleifenbild(self, i: int) -> Image.Image:
        """Bild i des Videos; die letzten SCHLEIFE Sekunden blenden in das erste Bild über,
        damit das Video beim Wiederholen ohne Sprung von vorn beginnt."""
        gesamt = int(round(self.gesamt * FPS))
        n = max(1, int(round(SCHLEIFE * FPS)))
        bild = self.frame(i / FPS)
        if i < gesamt - n:
            return bild
        if getattr(self, "_erstes_bild", None) is None:
            self._erstes_bild = self.frame(0.0)
        a = weich((i - (gesamt - n) + 1) / (n + 1))     # nach dem letzten Bild folgt Bild 0 = Alpha 1
        return Image.blend(bild.convert("RGB"), self._erstes_bild.convert("RGB"), a)

    def rendern(self, ziel: Path, poster: Path | None = None, metadaten: dict[str, str] | None = None) -> None:
        ziel.parent.mkdir(parents=True, exist_ok=True)
        meta: list[str] = []
        for k, v in (metadaten or {}).items():
            meta += ["-metadata", f"{k}={v}"]
        eingang = ["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{self.b}x{self.h}", "-r", str(FPS), "-i", "-"]
        quelle = self.tonquelle or (self.video if self.video_ton else None)
        if quelle is not None:
            # Originalton des Videos über die ganze Länge (kürzere Aufnahmen laufen in Schleife)
            ton = [
                "-stream_loop", "-1", "-t", str(self.gesamt), "-i", str(quelle),
                "-filter_complex",
                f"[1:a]loudnorm=I=-20:TP=-2:LRA=11,volume={TON_PEGEL},afade=t=in:d=0.25,"
                f"afade=t=out:st={self.gesamt - 0.8:.2f}:d=0.8,aformat=sample_rates=44100:channel_layouts=stereo[a]",
                "-map", "0:v", "-map", "[a]",
            ]
        else:
            ton = ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
        befehl = [
            "ffmpeg", "-y", "-loglevel", "error", *eingang, *ton,
            "-t", str(self.gesamt), "-c:v", "libx264", "-preset", "medium", "-crf", "23",
            "-pix_fmt", "yuv420p", "-profile:v", "high", "-c:a", "aac", "-b:a", "96k",
            *meta, "-movflags", "+faststart", str(ziel),
        ]
        prozess = subprocess.Popen(befehl, stdin=subprocess.PIPE)
        for i in range(int(round(self.gesamt * FPS))):
            prozess.stdin.write(self.schleifenbild(i).tobytes())
        prozess.stdin.close()
        if prozess.wait() != 0:
            raise RuntimeError(f"ffmpeg ist fehlgeschlagen ({ziel})")
        if poster is not None:
            self.frame(self.t_nah0 - 0.3).save(poster, quality=90)


def bogen(varianten: list[Variante], ziel: Path, bauen) -> None:
    """Kontaktbogen: je Variante eine Zeile mit sechs Standbildern (Hook, Nahaufnahme, Collage, Ausschnitt, Wischer, Ende)."""
    zeilen = []
    for v in varianten:
        c = bauen(v)
        zeiten = [c.t_nah0 - 0.4, (c.t_nah0 + c.t_info0) / 2 + 0.2, c.t_info1 - 0.3,
                  (c.t_info1 + c.t_ende) / 2 + 0.3, c.t_ende + WISCHER * 0.45, c.gesamt - 0.3]
        zeilen.append((v, [c.frame(t) for t in zeiten]))
    breite = 240 if zeilen[0][1][0].width == zeilen[0][1][0].height else 135
    hoehe = int(breite * zeilen[0][1][0].height / zeilen[0][1][0].width)
    blatt = Image.new("RGB", (breite * 6 + 5 * 4, (hoehe + 4) * len(zeilen)), (255, 255, 255))
    d = ImageDraw.Draw(blatt)
    schrift = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 15)
    for r, (v, bilder) in enumerate(zeilen):
        for s, b in enumerate(bilder):
            blatt.paste(b.resize((breite, hoehe), Image.LANCZOS), (s * (breite + 4), r * (hoehe + 4)))
        d.rectangle([4, r * (hoehe + 4) + 4, 4 + d.textlength(f"{r + 1} {v.name}", font=schrift) + 10,
                     r * (hoehe + 4) + 26], fill=(22, 82, 79))
        d.text((9, r * (hoehe + 4) + 6), f"{r + 1} {v.name}", font=schrift, fill=(255, 255, 255))
    blatt.save(ziel, quality=88)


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
    ap.add_argument("--variante", type=int, help="Variante 1–25 erzwingen (sonst artikel_varianten.yml bzw. Produkt-ID)")
    ap.add_argument("--bewertungen", type=Path, help="JSON-Liste der Store API (products/reviews) für die Zitat-Karte")
    ap.add_argument("--video", type=Path, help="Originalvideo für den Ausschnitt (mit Ton)")
    ap.add_argument("--stickdatei", type=Path, help="Stickdatei oder Artikel-ZIP für die Sticksimulation")
    ap.add_argument("--ton", type=Path, help="Aufnahme, deren Ton verwendet wird (statt dem von --video)")
    ap.add_argument("--drehen", type=int, default=0, help="Simulation um 90/180/270 Grad drehen")
    ap.add_argument("--zusatz", type=Path, nargs="*", default=[],
                    help="zusätzliche Originalfotos (aus renderer.zusatzbilder), werden unter die Detailbilder gemischt")
    ap.add_argument("--motiv", help="Motiv in der ZIP (Name wie in renderer.motivwahl, sonst das größte)")
    ap.add_argument("--tempo", type=float, default=4.0, help="Zeitraffer-Faktor des Videoausschnitts")
    ap.add_argument("--bogen", type=Path, help="statt Videos: Kontaktbogen aller Varianten (JPEG) im ersten Format")
    a = ap.parse_args(argv)
    stil_ordner = WURZEL / "stil" / a.shop
    stil = yaml.safe_load((stil_ordner / "stil.yml").read_text(encoding="utf-8"))
    produkt = Produkt.aus_datei(a.ordner / "produkt.json")
    werte = produkt.platzhalter(stil)
    bilder = bilder_laden(a.ordner, produkt, set())
    vorlagen = alle_vorlagen(WURZEL / "vorlagen" / a.shop)
    varianten = varianten_laden(stil_ordner)
    bewertung = None
    if a.bewertungen:
        import json
        bewertung = bewertung_waehlen(json.loads(a.bewertungen.read_text(encoding="utf-8")), produkt.id)
    formate = a.formate.split(",")
    zusatz = [Image.open(f).convert("RGB") for f in a.zusatz]

    def bauen(fmt: str, variante: Variante) -> Prototyp:
        vorlage = waehle(vorlagen, produkt, "galerie" if fmt == "galerie" else "reel", a.datum, None)
        if fmt == "reel":             # Facebook/Instagram haben ein eigenes Template
            from .reel import Reel
            klasse = Reel
        else:
            klasse = Prototyp
        clip = klasse(bilder, texte(vorlage, werte), fmt, stil, stil_ordner, seed=produkt.id, video=a.video,
                      tempo=a.tempo, variante=variante, bewertung=bewertung, stickdatei=a.stickdatei, drehen=a.drehen,
                      motiv=a.motiv, zusatz=zusatz)
        clip.tonquelle = a.ton
        return clip

    if a.bogen:
        bogen(varianten, a.bogen, lambda v: bauen(formate[0], v))
        print("OK   ", a.bogen)
        return 0
    fest = None if a.variante else variante_fuer_artikel(stil_ordner, varianten, produkt.slug)
    variante = fest or variante_waehlen(varianten, produkt.id, a.variante)
    for fmt in formate:
        start = time.time()
        clip = bauen(fmt, variante)
        ziel = a.ausgabe / produkt.slug / f"{produkt.slug}-{fmt}.mp4"
        clip.rendern(ziel, ziel.with_suffix(".jpg"))
        print(f"OK    {ziel} (Variante {variante.name}, {time.time() - start:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
