"""Clip aus Bildern und Texten bauen: Bilder als Einzelbilder in Python (Pillow) erzeugen, an ffmpeg pipen.

Formate:
  galerie  1080×1080 (1:1), Produktgalerie im Shop
  reel     1080×1920 (9:16), Instagram/Facebook Reels

Ablauf (15 s): hook 3 s (erstes Bild) → info 8 s (weitere Bilder, je eine Textzeile) → ende 4 s (Logo, Call to Action).
"""
from __future__ import annotations

import math
import subprocess
import textwrap
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FPS = 30
UEBERBLENDUNG = 0.4  # Sekunden

FORMATE = {"galerie": (1080, 1080), "reel": (1080, 1920)}

# Reels: Bereiche, die Instagram mit Bedienelementen überdeckt (ungefähr, ungeprüft gegen echte Screenshots).
REEL_OBEN_FREI = 220
REEL_UNTEN_FREI = 400
REEL_RECHTS_FREI = 160


def farbe(hexwert: str, alpha: int = 255) -> tuple[int, int, int, int]:
    h = hexwert.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha


@dataclass
class Szene:
    bild: Image.Image | None   # None = Abschluss-Karte
    dauer: float
    zeilen: list[str]
    art: str                   # hook | info | ende


class Zeichner:
    def __init__(self, stil: dict, stil_ordner: Path):
        self.stil = stil
        schrift = stil.get("schrift", {})
        self.pfad_fett = self._schrift(schrift.get("fett"), schrift.get("ersatz"))
        self.pfad_halb = self._schrift(schrift.get("halbfett"), self.pfad_fett)
        logo = stil_ordner / stil.get("logo", "logo.png")
        self.logo = Image.open(logo).convert("RGBA") if logo.exists() else None

    @staticmethod
    def _schrift(pfad: str | None, ersatz: str | None) -> str:
        for p in (pfad, ersatz):
            if p and Path(p).exists():
                return p
        raise FileNotFoundError(f"keine Schrift gefunden: {pfad} / {ersatz}")

    def font(self, groesse: int, fett: bool = True) -> ImageFont.FreeTypeFont:
        return ImageFont.truetype(self.pfad_fett if fett else self.pfad_halb, groesse)

    # --- Textbausteine -------------------------------------------------------
    def umbrechen(self, text: str, font: ImageFont.FreeTypeFont, max_breite: int) -> list[str]:
        """Auf höchstens 2 Zeilen umbrechen; passt es nicht, Schrift verkleinern lässt der Aufrufer.

        Zwei Zeilen werden möglichst gleich lang gemacht. Ein Trennpunkt "·" am Zeilenrand fällt weg,
        damit nicht "· vp3" allein in der zweiten Zeile steht.
        """
        woerter = text.split()
        if font.getlength(text) <= max_breite:
            return [text]
        beste = None
        for i in range(1, len(woerter)):
            a = " ".join(woerter[:i]).rstrip(" ·").strip()
            b = " ".join(woerter[i:]).lstrip("· ").strip()
            if not a or not b:
                continue
            breite = max(font.getlength(a), font.getlength(b))
            if breite <= max_breite and (beste is None or breite < beste[0]):
                beste = (breite, [a, b])
        if beste:
            return beste[1]
        zeilen, aktuell = [], ""
        for w in woerter:
            probe = f"{aktuell} {w}".strip()
            if font.getlength(probe) <= max_breite:
                aktuell = probe
            else:
                if aktuell:
                    zeilen.append(aktuell)
                aktuell = w
        if aktuell:
            zeilen.append(aktuell)
        return zeilen

    def textblock(self, text: str, max_breite: int, groesse: int, fett: bool = True,
                  min_groesse: int = 30) -> tuple[list[str], ImageFont.FreeTypeFont]:
        while True:
            font = self.font(groesse, fett)
            zeilen = self.umbrechen(text, font, max_breite)
            if len(zeilen) <= 2 and all(font.getlength(z) <= max_breite for z in zeilen):
                return zeilen, font
            if groesse <= min_groesse:
                return zeilen[:2], font
            groesse -= 4

    def band(self, breite: int, text: str, groesse: int, max_breite: int) -> Image.Image:
        """Abgerundetes Petrol-Band mit weißem Text, als RGBA-Ebene in passender Größe."""
        zeilen, font = self.textblock(text, max_breite - 80, groesse)
        hoehe_zeile = int(font.size * 1.25)
        b = int(max(font.getlength(z) for z in zeilen)) + 80
        h = hoehe_zeile * len(zeilen) + 48
        ebene = Image.new("RGBA", (b, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(ebene)
        d.rounded_rectangle([0, 0, b - 1, h - 1], radius=28, fill=farbe(self.stil["farben"]["petrol"], 228))
        y = 24
        for z in zeilen:
            w = font.getlength(z)
            d.text(((b - w) / 2, y), z, font=font, fill=farbe(self.stil["farben"]["text_hell"]))
            y += hoehe_zeile
        return ebene

    def abschluss(self, groesse: tuple[int, int], zeilen: list[str], hintergrund: Image.Image) -> Image.Image:
        """Abschluss-Karte: weicher, aufgehellter Hintergrund, Logo, Knopf mit Call to Action, Domain."""
        b, h = groesse
        karte = hintergrund.copy().convert("RGBA")
        schleier = Image.new("RGBA", groesse, farbe(self.stil["farben"]["hintergrund_ende"], 225))
        karte = Image.alpha_composite(karte, schleier)
        d = ImageDraw.Draw(karte)
        nutzbar_b = b - 2 * 140 if h > b else b - 2 * 110
        mitte_y = h * 0.42 if h > b else h * 0.36
        # Logo oder Domainname
        if self.logo is not None:
            logo = self.logo.copy()
            logo.thumbnail((nutzbar_b, int(h * 0.22)), Image.LANCZOS)
            karte.alpha_composite(logo, (int((b - logo.width) / 2), int(mitte_y - logo.height / 2)))
            unter_logo = mitte_y + logo.height / 2
        else:
            font = self.font(96)
            text = self.stil.get("domain", "")
            d.text(((b - font.getlength(text)) / 2, mitte_y - 60), text, font=font,
                   fill=farbe(self.stil["farben"]["petrol"]))
            unter_logo = mitte_y + 60
        # Call to Action als Knopf
        cta = zeilen[0] if zeilen else ""
        font = self.font(64)
        w = font.getlength(cta)
        kb, kh = int(w + 120), 120
        kx, ky = int((b - kb) / 2), int(unter_logo + 70)
        d.rounded_rectangle([kx, ky, kx + kb, ky + kh], radius=60, fill=farbe(self.stil["farben"]["petrol"]))
        d.text((kx + 60, ky + (kh - font.size * 1.2) / 2), cta, font=font, fill=farbe(self.stil["farben"]["text_hell"]))
        # weitere Zeilen (Domain)
        font2 = self.font(46, fett=False)
        y = ky + kh + 44
        for z in zeilen[1:]:
            d.text(((b - font2.getlength(z)) / 2, y), z, font=font2, fill=farbe(self.stil["farben"]["petrol"]))
            y += int(font2.size * 1.4)
        return karte.convert("RGB")


# --- Bildbewegung -------------------------------------------------------------
def quadrat(bild: Image.Image, kante: int) -> Image.Image:
    """Mittig quadratisch zuschneiden und auf Kantenlänge bringen."""
    b, h = bild.size
    s = min(b, h)
    bild = bild.crop(((b - s) // 2, (h - s) // 2, (b - s) // 2 + s, (h - s) // 2 + s))
    return bild.resize((kante, kante), Image.LANCZOS)


def ken_burns(basis: Image.Image, t: float, kante: int, richtung: int) -> Image.Image:
    """Langsamer Zoom 1,00 → 1,08 mit leichter Verschiebung. t von 0 bis 1."""
    z = 1.0 + 0.08 * (0.5 - 0.5 * math.cos(math.pi * t))
    seite = basis.width / z
    rest = basis.width - seite
    dx = rest * (0.5 + 0.35 * richtung * (t - 0.5))
    dy = rest * 0.5
    return basis.resize((kante, kante), Image.BILINEAR, box=(dx, dy, dx + seite, dy + seite))


def unscharf_hintergrund(bild: Image.Image, groesse: tuple[int, int]) -> Image.Image:
    b, h = groesse
    s = max(b, h)
    hg = quadrat(bild, s).crop(((s - b) // 2, (s - h) // 2, (s - b) // 2 + b, (s - h) // 2 + h))
    hg = hg.filter(ImageFilter.GaussianBlur(40))
    return Image.blend(hg, Image.new("RGB", groesse, (20, 40, 38)), 0.35)


# --- Zusammenbau ------------------------------------------------------------
def einblenden(alpha_ebene: Image.Image, faktor: float) -> Image.Image:
    if faktor >= 1:
        return alpha_ebene
    e = alpha_ebene.copy()
    e.putalpha(e.getchannel("A").point(lambda a: int(a * faktor)))
    return e


def szenen_bauen(bilder: list[Image.Image], texte: dict[str, list[str]], dauer: float = 15.0) -> list[Szene]:
    hook, ende = 3.0, 4.0
    info_bilder = bilder[1:5] or bilder[:1]
    info_zeilen = texte.get("info", [])
    n = max(len(info_bilder), len(info_zeilen), 1)
    n = min(n, 4)
    je = (dauer - hook - ende) / n
    szenen = [Szene(bilder[0], hook, texte.get("hook", []), "hook")]
    for i in range(n):
        zeile = [info_zeilen[i]] if i < len(info_zeilen) else []
        szenen.append(Szene(info_bilder[i % len(info_bilder)], je, zeile, "info"))
    szenen.append(Szene(None, ende, texte.get("ende", []), "ende"))
    return szenen


def bild_einer_szene(z: Zeichner, sz: Szene, fmt: str, t: float, nr: int,
                     cache: dict) -> Image.Image:
    b, h = FORMATE[fmt]
    schluessel = (id(sz), fmt)
    if schluessel not in cache:
        c: dict = {}
        if sz.bild is not None:
            c["basis"] = quadrat(sz.bild, 1200)
            if fmt == "reel":
                c["hg"] = unscharf_hintergrund(sz.bild, (b, h))
        if sz.art == "hook" and sz.zeilen:
            if fmt == "reel":
                zeilen, font = z.textblock(sz.zeilen[0], b - 2 * REEL_RECHTS_FREI, 76)
                c["titel"] = (zeilen, font)
            else:
                c["band"] = z.band(b, sz.zeilen[0], 64, b - 120)
        if sz.art == "info" and sz.zeilen:
            c["band"] = z.band(b, sz.zeilen[0], 52, b - 160 if fmt == "galerie" else b - 2 * REEL_RECHTS_FREI)
        cache[schluessel] = c
    c = cache[schluessel]

    if sz.art == "ende":
        return c["karte"]

    kante = 1080
    vorder = ken_burns(c["basis"], t, kante, 1 if nr % 2 == 0 else -1)
    if fmt == "galerie":
        rahmen = vorder.convert("RGBA")
        bild_y = 0
    else:
        rahmen = c["hg"].convert("RGBA")
        bild_y = int((h - kante) / 2) - 40
        rahmen.paste(vorder, (0, bild_y))
    einblend = min(1.0, (t * sz.dauer) / 0.5)
    if "band" in c:
        band = einblenden(c["band"], einblend)
        y = (bild_y + kante - band.height - 60) if fmt == "galerie" else min(bild_y + kante - band.height / 2, h - REEL_UNTEN_FREI - band.height)
        rahmen.alpha_composite(band, (int((b - band.width) / 2), int(y)))
    if "titel" in c:
        zeilen, font = c["titel"]
        ebene = Image.new("RGBA", (b, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(ebene)
        zh = int(font.size * 1.2)
        y = max(REEL_OBEN_FREI, bild_y - zh * len(zeilen) - 50)
        for zl in zeilen:
            d.text(((b - font.getlength(zl)) / 2, y), zl, font=font, fill=(255, 255, 255, 255),
                   stroke_width=3, stroke_fill=(16, 66, 64, 255))
            y += zh
        rahmen.alpha_composite(einblenden(ebene, einblend))
    return rahmen.convert("RGB")


def rendern(bilder: list[Image.Image], texte: dict[str, list[str]], fmt: str,
            stil: dict, stil_ordner: Path, ziel: Path, cover: Path | None = None) -> None:
    b, h = FORMATE[fmt]
    z = Zeichner(stil, stil_ordner)
    szenen = szenen_bauen(bilder, texte)
    cache: dict = {}
    # Abschluss-Karte einmal vorbereiten (Hintergrund = erstes Bild)
    hg = quadrat(bilder[0], max(b, h)).crop((0, 0, b, h)) if fmt == "galerie" else unscharf_hintergrund(bilder[0], (b, h))
    karte = z.abschluss((b, h), szenen[-1].zeilen, hg)
    cache[(id(szenen[-1]), fmt)] = {"karte": karte}

    ziel.parent.mkdir(parents=True, exist_ok=True)
    befehl = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{b}x{h}", "-r", str(FPS), "-i", "-",
        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
        "-shortest", "-c:v", "libx264", "-preset", "medium", "-crf", "23",
        "-pix_fmt", "yuv420p", "-profile:v", "high", "-c:a", "aac", "-b:a", "64k",
        "-movflags", "+faststart", str(ziel),
    ]
    prozess = subprocess.Popen(befehl, stdin=subprocess.PIPE)
    vorher: Image.Image | None = None
    cover_bild = None
    for nr, sz in enumerate(szenen):
        frames = int(round(sz.dauer * FPS))
        for i in range(frames):
            t = i / max(frames - 1, 1)
            bild = bild_einer_szene(z, sz, fmt, t, nr, cache)
            ueber = int(UEBERBLENDUNG * FPS)
            if vorher is not None and i < ueber:
                bild = Image.blend(vorher, bild, (i + 1) / (ueber + 1))
            prozess.stdin.write(bild.tobytes())
            if sz.art == "hook" and i == int(frames * 0.7):
                cover_bild = bild
        vorher = bild
    prozess.stdin.close()
    if prozess.wait() != 0:
        raise RuntimeError(f"ffmpeg ist fehlgeschlagen ({ziel})")
    if cover and cover_bild is not None:
        cover_bild.save(cover, quality=90)
