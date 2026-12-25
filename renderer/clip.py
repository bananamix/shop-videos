"""Clip aus Bildern und Texten bauen (Regeln: .agents/skills/produktvideo/SKILL.md).

Einzelbilder entstehen in Python (Pillow) und gehen per Pipe an ffmpeg.

Formate:
  galerie  1080×1080 (1:1), Produktgalerie im Shop
  reel     1080×1920 (9:16), Instagram/Facebook Reels

Ablauf (22,5 s = 150 %, Entscheidung Clemens 10.12.2026): Hook 3,75 s (Hauptbild, Zoom out) → 4 Detail-Einstellungen
à 3,375 s (je eine Textzeile) → Abschluss 5,25 s (Logo, Call to Action). Jede Einstellung bewegt sich, Bewegungen und Übergänge
wechseln und werden reproduzierbar aus der Produkt-ID gewählt.
"""
from __future__ import annotations

import io
import math
import random
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

# Lautstärke des Tons nach dem Angleichen (loudnorm), Anteil 0–1; 15 % laut Clemens, 15.12.2026 (beide Shops; 30 % war zu laut)
TON_PEGEL = 0.15

FPS = 30
GESAMT_DAUER = 22.5    # Sekunden
UEBERGANG = 0.5        # Sekunden
TEXT_EIN = 0.4         # Sekunden für Einblenden/Hochgleiten
TEXT_HUB = 28          # Pixel, um die Text nach oben gleitet

FORMATE = {"galerie": (1080, 1080), "reel": (1080, 1920)}

# Reels: Bereiche, die Instagram mit Bedienelementen überdeckt (ungefähr, ungeprüft).
REEL_OBEN_FREI = 220
REEL_UNTEN_FREI = 400
REEL_RECHTS_FREI = 160

# Galerie: unten bleibt dieser Streifen ohne Text, damit die Player-Leiste der Medienwiedergabe nichts verdeckt
# (Grundform E, 13.12.2026; wie bei Grundform B).
GALERIE_UNTEN_FREI = 120
GALERIE_NAME_OBEN = 40   # Abstand des Namensbands auf den Galeriefotos zum oberen Rand

BASIS = 1400           # Arbeitsgröße der Bilder (Reserve für Zoom/Schwenk)

# Bewegungen: (Zoom Start, Zoom Ende, Mittelpunkt Start, Mittelpunkt Ende).
# Mittelpunkt in Anteilen des freien Raums (0 = links/oben, 1 = rechts/unten).
BEWEGUNGEN = {
    "zoom_in":      (1.00, 1.22, (0.5, 0.5), (0.5, 0.5)),
    "zoom_out":     (1.25, 1.00, (0.5, 0.5), (0.5, 0.5)),
    "schwenk_re":   (1.22, 1.22, (0.0, 0.5), (1.0, 0.5)),
    "schwenk_li":   (1.22, 1.22, (1.0, 0.5), (0.0, 0.5)),
    "schwenk_hoch": (1.22, 1.22, (0.5, 1.0), (0.5, 0.0)),
    "schwenk_runter": (1.22, 1.22, (0.5, 0.0), (0.5, 1.0)),
    "diagonal":     (1.28, 1.20, (0.0, 0.0), (1.0, 1.0)),
    "detail":       (1.05, 1.32, (0.5, 0.5), None),  # Ziel: zufälliger Bildbereich
}
UEBERGAENGE = ["blende", "schieben_li", "schieben_re", "schieben_hoch", "wischen", "kreis", "zoom"]


def farbe(hexwert: str, alpha: int = 255) -> tuple[int, int, int, int]:
    h = hexwert.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha


def weich(t: float) -> float:
    """Easing in-out (kubisch)."""
    t = max(0.0, min(1.0, t))
    return 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


@dataclass
class Szene:
    bild: Image.Image
    dauer: float
    zeilen: list[str]
    art: str                       # hook | info | ende
    bewegung: tuple = ()
    uebergang: str = "blende"      # Übergang *in* diese Szene
    cache: dict = field(default_factory=dict)
    sim: object = None             # Sticksimulation (nur art == "stick")
    zitat: dict | None = None      # Bewertung (nur art == "zitat")
    frames: list | None = None     # Bilder des Nähvideos als JPEG (nur art == "naehvideo")
    name: str = ""                 # Name der Stickdatei: Bewertungs- und Abschlusskarte, in der Galerie auch Fotos


class Zeichner:
    def __init__(self, stil: dict, stil_ordner: Path):
        self.stil = stil
        self.stil_ordner = stil_ordner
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

    # --- Text ----------------------------------------------------------------
    def umbrechen(self, text: str, font: ImageFont.FreeTypeFont, max_breite: int) -> list[str]:
        """Höchstens 2 möglichst gleich lange Zeilen; "·" am Zeilenrand fällt weg.
        Passt ein Umbruch an einem "·", gilt er vor allen anderen ("49300 stitches · 13 colours" bleibt
        zusammen, statt "13" und "colours" zu trennen)."""
        if font.getlength(text) <= max_breite:
            return [text]
        woerter = text.split()
        beste, beste_punkt = None, None
        for i in range(1, len(woerter)):
            a = " ".join(woerter[:i]).rstrip(" ·").strip()
            b = " ".join(woerter[i:]).lstrip("· ").strip()
            if not a or not b:
                continue
            breite = max(font.getlength(a), font.getlength(b))
            if breite > max_breite:
                continue
            if beste is None or breite < beste[0]:
                beste = (breite, [a, b])
            if "·" in (woerter[i - 1], woerter[i]) and (beste_punkt is None or breite < beste_punkt[0]):
                beste_punkt = (breite, [a, b])
        wahl = beste_punkt or beste
        return wahl[1] if wahl else [text]

    def textblock(self, text: str, max_breite: int, groesse: int, min_groesse: int = 34):
        while True:
            font = self.font(groesse)
            zeilen = self.umbrechen(text, font, max_breite)
            if len(zeilen) <= 2 and all(font.getlength(z) <= max_breite for z in zeilen):
                return zeilen, font
            if groesse <= min_groesse:
                return zeilen[:2], font
            groesse -= 4

    def band(self, text: str, groesse: int, max_breite: int) -> Image.Image:
        """Abgerundetes Petrol-Band mit weißem Text als RGBA-Ebene."""
        zeilen, font = self.textblock(text, max_breite - 80, groesse)
        zh = int(font.size * 1.25)
        b = int(max(font.getlength(z) for z in zeilen)) + 80
        h = zh * len(zeilen) + 48
        ebene = Image.new("RGBA", (b, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(ebene)
        d.rounded_rectangle([0, 0, b - 1, h - 1], radius=28, fill=farbe(self.stil["farben"]["petrol"], 232))
        y = 24
        for z in zeilen:
            d.text(((b - font.getlength(z)) / 2, y), z, font=font, fill=farbe(self.stil["farben"]["text_hell"]))
            y += zh
        return ebene

    def abschluss_ebenen(self, groesse: tuple[int, int], zeilen: list[str], name: str = "") -> list[tuple[Image.Image, int, int]]:
        """Logo, Knopf und Domain als einzelne Ebenen (für versetztes Einblenden)."""
        b, h = groesse
        nutzbar = b - 2 * (REEL_RECHTS_FREI if h > b else 110)
        mitte_y = h * 0.42 if h > b else h * 0.36
        ebenen = []
        if self.logo is not None:
            logo = self.logo.copy()
            logo.thumbnail((nutzbar, int(h * 0.22)), Image.LANCZOS)
            ebenen.append((logo, int((b - logo.width) / 2), int(mitte_y - logo.height / 2)))
            unter = mitte_y + logo.height / 2
            spruch = self.stil.get("slogan")       # Spruch unter dem Logo (elfenidee, Clemens 14.12.2026)
            if spruch:
                font = self.font(50, fett=False)
                e = Image.new("RGBA", (int(font.getlength(spruch)) + 4, int(font.size * 1.3)), (0, 0, 0, 0))
                ImageDraw.Draw(e).text((2, 0), spruch, font=font, fill=farbe(self.stil["farben"]["petrol"]))
                ebenen.append((e, int((b - e.width) / 2), int(unter + 18)))
                unter += 18 + e.height
        else:
            font = self.font(96)
            text = self.stil.get("domain", "")
            e = Image.new("RGBA", (int(font.getlength(text)) + 4, 130), (0, 0, 0, 0))
            ImageDraw.Draw(e).text((2, 0), text, font=font, fill=farbe(self.stil["farben"]["petrol"]))
            ebenen.append((e, int((b - e.width) / 2), int(mitte_y - 60)))
            unter = mitte_y + 70
        if name:                       # Name der Stickdatei noch einmal (Clemens, 23.12.2026)
            umbruch, font = self.textblock(name, nutzbar, 56)
            hoehe = int(font.size * 1.25)
            unter += 40
            for z in umbruch:
                e = Image.new("RGBA", (int(font.getlength(z)) + 4, int(font.size * 1.35)), (0, 0, 0, 0))
                ImageDraw.Draw(e).text((2, 0), z, font=font, fill=farbe(self.stil["farben"]["petrol"]))
                ebenen.append((e, int((b - e.width) / 2), int(unter)))
                unter += hoehe
        cta = zeilen[0] if zeilen else ""
        font = self.font(64)
        kb, kh = int(font.getlength(cta) + 120), 120
        knopf = Image.new("RGBA", (kb, kh), (0, 0, 0, 0))
        d = ImageDraw.Draw(knopf)
        d.rounded_rectangle([0, 0, kb - 1, kh - 1], radius=60, fill=farbe(self.stil["farben"]["petrol"]))
        d.text((60, (kh - font.size * 1.2) / 2), cta, font=font, fill=farbe(self.stil["farben"]["text_hell"]))
        ky = int(unter + 70)
        ebenen.append((knopf, int((b - kb) / 2), ky))
        font2 = self.font(46, fett=False)
        y = ky + kh + 44
        for z in zeilen[1:]:
            e = Image.new("RGBA", (int(font2.getlength(z)) + 4, int(font2.size * 1.3)), (0, 0, 0, 0))
            ImageDraw.Draw(e).text((2, 0), z, font=font2, fill=farbe(self.stil["farben"]["petrol"]))
            ebenen.append((e, int((b - e.width) / 2), y))
            y += int(font2.size * 1.4)
        return ebenen


# --- Bild und Bewegung ------------------------------------------------------
def quadrat(bild: Image.Image, kante: int) -> Image.Image:
    b, h = bild.size
    s = min(b, h)
    bild = bild.crop(((b - s) // 2, (h - s) // 2, (b - s) // 2 + s, (h - s) // 2 + s))
    return bild.resize((kante, kante), Image.LANCZOS)


def kamera(basis: Image.Image, t: float, kante: int, bewegung: tuple) -> Image.Image:
    """Ausschnitt nach Bewegung (Zoom + Mittelpunkt) mit Easing."""
    z0, z1, (x0, y0), (x1, y1) = bewegung
    e = weich(t)
    z = z0 + (z1 - z0) * e
    seite = basis.width / z
    frei = basis.width - seite
    cx = (x0 + (x1 - x0) * e) * frei
    cy = (y0 + (y1 - y0) * e) * frei
    return basis.resize((kante, kante), Image.BILINEAR, box=(cx, cy, cx + seite, cy + seite))


def kamera_hoch(basis: Image.Image, t: float, groesse: tuple[int, int], bewegung: tuple) -> Image.Image:
    """Bildfüllender Ausschnitt im Hochformat aus dem quadratischen Foto (Reel 9:16, Pinterest).

    Zoom und Höhe wie `kamera`; waagerecht läuft die Kamera immer langsam über das Motiv (von 0,25 nach 0,75 der freien
    Breite oder umgekehrt), damit vom quadratischen Foto im schmalen Ausschnitt nach und nach alles zu sehen ist.
    """
    b, h = groesse
    z0, z1, (x0, y0), (x1, y1) = bewegung
    e = weich(t)
    z = z0 + (z1 - z0) * e
    seite_h = basis.width / z
    seite_b = seite_h * b / h
    xa, xe = (0.25, 0.75) if x1 >= x0 else (0.75, 0.25)
    cx = (xa + (xe - xa) * e) * (basis.width - seite_b)
    cy = (y0 + (y1 - y0) * e) * (basis.width - seite_h)
    return basis.resize((b, h), Image.BILINEAR, box=(cx, cy, cx + seite_b, cy + seite_h))


def leinen_hoch(groesse: tuple[int, int], sim_kante: int) -> Image.Image:
    """Leinen für das ganze Hochformat, im selben Maßstab wie der Hintergrund der Sticksimulation (600 px → sim_kante)."""
    from .prototyp import leinen
    b, h = groesse
    f = 600 / sim_kante
    return leinen((round(b * f), round(h * f))).resize((b, h), Image.BILINEAR)


def weicher_rand(groesse: tuple[int, int], rand: int) -> Image.Image:
    """Maske mit weich auslaufendem Rand, damit die quadratische Simulation ohne Kante im Leinen liegt."""
    b, h = groesse
    m = Image.new("L", (b, h), 255)
    d = ImageDraw.Draw(m)
    for i in range(rand):
        d.rectangle([i, i, b - 1 - i, h - 1 - i], outline=int(255 * i / rand))
    return m


def unscharf_hintergrund(bild: Image.Image, groesse: tuple[int, int]) -> Image.Image:
    b, h = groesse
    s = max(b, h)
    hg = quadrat(bild, s).crop(((s - b) // 2, (s - h) // 2, (s - b) // 2 + b, (s - h) // 2 + h))
    hg = hg.filter(ImageFilter.GaussianBlur(40))
    return Image.blend(hg, Image.new("RGB", groesse, (20, 40, 38)), 0.35)


# --- Übergänge -------------------------------------------------------------
def uebergang(alt: Image.Image, neu: Image.Image, p: float, art: str) -> Image.Image:
    p = weich(p)
    b, h = neu.size
    if art == "blende":
        return Image.blend(alt, neu, p)
    if art in ("schieben_li", "schieben_re", "schieben_hoch"):
        rahmen = Image.new("RGB", (b, h))
        if art == "schieben_li":      # neues Bild kommt von rechts
            rahmen.paste(alt, (int(-p * b), 0)); rahmen.paste(neu, (int(b - p * b), 0))
        elif art == "schieben_re":    # neues Bild kommt von links
            rahmen.paste(alt, (int(p * b), 0)); rahmen.paste(neu, (int(-b + p * b), 0))
        else:                         # neues Bild kommt von unten
            rahmen.paste(alt, (0, int(-p * h))); rahmen.paste(neu, (0, int(h - p * h)))
        return rahmen
    if art == "wischen":
        kante = 120
        maske = Image.new("L", (b, h), 0)
        d = ImageDraw.Draw(maske)
        grenze = -kante + p * (b + 2 * kante)
        links = int(grenze - kante)
        if links > 0:
            d.rectangle([0, 0, links, h], fill=255)
        for i in range(kante):  # weiche Kante: links neues Bild (255), rechts altes (0)
            x = links + i
            if 0 <= x < b:
                d.line([(x, 0), (x, h)], fill=int(255 * (1 - i / kante)))
        return Image.composite(neu, alt, maske)
    if art == "kreis":
        maske = Image.new("L", (b, h), 0)
        r = p * math.hypot(b, h) / 2 * 1.05
        ImageDraw.Draw(maske).ellipse([b / 2 - r, h / 2 - r, b / 2 + r, h / 2 + r], fill=255)
        maske = maske.filter(ImageFilter.GaussianBlur(18))
        return Image.composite(neu, alt, maske)
    if art == "zoom":
        z = 1 + 0.25 * p
        s = b / z, h / z
        gross = alt.resize((b, h), Image.BILINEAR, box=((b - s[0]) / 2, (h - s[1]) / 2, (b + s[0]) / 2, (h + s[1]) / 2))
        return Image.blend(gross, neu, p)
    return Image.blend(alt, neu, p)


# --- Schnittplan ------------------------------------------------------------
def fokus_ziel(bild: Image.Image, zoom: float, rng: random.Random, raster: int = 4) -> tuple[float, float]:
    """Bildbereich mit den meisten Kanten (Stiche statt leerer Stoff) als Ziel für den Detail-Zoom.

    Gibt den Mittelpunkt als Anteil des freien Raums zurück (wie in BEWEGUNGEN).
    """
    klein = quadrat(bild, raster * 30).convert("L").filter(ImageFilter.FIND_EDGES)
    zellen = []
    for gy in range(raster):
        for gx in range(raster):
            ausschnitt = klein.crop((gx * 30, gy * 30, gx * 30 + 30, gy * 30 + 30))
            zellen.append((sum(ausschnitt.getdata()), gx, gy))
    zellen.sort(reverse=True)
    _, gx, gy = rng.choice(zellen[:3])
    halb = 0.5 / zoom
    def anteil(p: float) -> float:
        return max(0.0, min(1.0, (p - halb) / (1 - 2 * halb)))
    return anteil((gx + 0.5) / raster), anteil((gy + 0.5) / raster)



STICK_DAUER = 3.9      # Sekunden der Sticksimulation (Grundform E); der Hook ist dann 3,0 s statt 3,75 s
STICK_HOOK = 3.0
TEXT_VOLL_AB = 0.3 + TEXT_EIN  # Sekunde in der Szene, ab der der Text ganz eingeblendet ist
NAEHVIDEO_DAUER = 4.0  # Sekunden Originalvideo (Zeitraffer) nach der Sticksimulation, falls vorhanden (Clemens, 15.12.2026)
NAEHVIDEO_TEMPO = 4.0  # Zeitraffer wie in den anderen Grundformen
STICK_FOTO_REEL = 1.8  # Reel: so lange steht das Foto nach der Simulation zusätzlich still, gleich groß und mittig wie die
                       # Simulation; zusammen mit dem Ende der Blende ist es 2,0 s voll sichtbar (Clemens 20.12.2026:
                       # jedes Bild mindestens 2 s, die Gesamtlänge darf dafür wachsen)
ZITAT_DAUER = 3.0     # Sekunden der Zitatkarte (Bewertung), vor dem Abschluss; sie verlängert das Video (22,5 s → 25,5 s)


def schnittplan(bilder: list[Image.Image], texte: dict[str, list[str]], seed: int,
                dauer: float = GESAMT_DAUER, sim: object = None, zitat: dict | None = None,
                text_min: float = 0.0, naehvideo: list | None = None, foto_halten: float = 0.0,
                datei_name: str = "", foto_name: str = "") -> list[Szene]:
    """Szenen mit Bewegung und Übergang; reproduzierbar über seed, keine direkten Wiederholungen.

    Mit `sim` (Sticksimulation) folgt auf den Hook eine Szene, in der das Motiv Stich für Stich entsteht und am Ende
    zum Foto wechselt; die Infoszenen werden dafür kürzer (Gesamtdauer bleibt 22,5 s).
    Mit `zitat` (Bewertung: text, rating, verified, vorname) folgt nach den Infoszenen eine Szene mit der Zitatkarte;
    sie verlängert das Video um ZITAT_DAUER (Clemens, 14.12.2026: Infoszenen nicht kürzen), `dauer` ist die Länge ohne Karte.

    `text_min` (stil.yml text_min_sek, elfenidee 3 s): jede Szene mit Text steht mindestens so lange voll lesbar;
    Hook und Infoszenen werden dafür länger, die Gesamtdauer auch.
    `naehvideo` (Bilder aus naehvideo_bilder): nach der Sticksimulation NAEHVIDEO_DAUER Sekunden echtes Nähvideo; das
    Video wird dafür länger, die übrigen Szenen bleiben gleich.
    `foto_halten` (Reel: STICK_FOTO_REEL): die Szene der Sticksimulation wird um so viele Sekunden länger, das Foto am
    Ende steht so lange still; das Video wird dafür länger."""
    rng = random.Random(seed)
    hook_d, ende_d = (STICK_HOOK if sim is not None else 2.5 * 1.5), 3.5 * 1.5
    info_zeilen = texte.get("info", [])
    n = 4  # = vorlagen.MAX_INFO_ZEILEN
    je = (dauer - hook_d - ende_d - (STICK_DAUER if sim is not None else 0.0)) / n
    if text_min:
        hook_d = max(hook_d, TEXT_VOLL_AB + text_min)
        je = max(je, TEXT_VOLL_AB + text_min)
        ende_d = max(ende_d, 0.25 + 0.2 * 3 + TEXT_EIN + text_min)     # bis zu 4 Ebenen (Logo, Spruch, Knopf, Domain)
    # Detailbilder: alle außer dem Hauptbild, bei zu wenigen Bildern wiederverwenden
    weitere = bilder[1:] or bilder[:1]
    info_bilder = [weitere[i % len(weitere)] for i in range(n)]

    szenen = [Szene(bilder[0], hook_d, texte.get("hook", []), "hook", BEWEGUNGEN["zoom_out"], "blende")]
    if sim is not None:
        szenen.append(Szene(bilder[0], STICK_DAUER + foto_halten, [], "stick", (1.0, 1.0, (0.5, 0.5), (0.5, 0.5)), "blende", sim=sim))
    if naehvideo:
        szenen.append(Szene(bilder[0], NAEHVIDEO_DAUER, [], "naehvideo", (1.0, 1.0, (0.5, 0.5), (0.5, 0.5)), "blende",
                            frames=naehvideo))
    letzte_bew, letzter_ueb = "zoom_out", None
    benutzte_ueb: list[str] = []
    for i in range(n):
        kandidaten = [k for k in BEWEGUNGEN if k not in (letzte_bew, "zoom_out")]
        # wird ein Bild wiederverwendet, eine deutlich andere Bewegung nehmen
        name = rng.choice(kandidaten)
        z0, z1, start, ziel = BEWEGUNGEN[name]
        if ziel is None:  # Detail: auf einen Bildbereich mit viel Struktur (Stiche) zoomen
            ziel = fokus_ziel(info_bilder[i], z1, rng)
        erlaubt = [u for u in UEBERGAENGE if u != letzter_ueb and (len(set(benutzte_ueb)) < 3 or u in benutzte_ueb)]
        ueb = rng.choice(erlaubt)
        benutzte_ueb.append(ueb)
        zeile = [info_zeilen[i]] if i < len(info_zeilen) else []
        szenen.append(Szene(info_bilder[i], je, zeile, "info", (z0, z1, start, ziel), ueb, name=foto_name))
        letzte_bew, letzter_ueb = name, ueb
    if zitat:
        szenen.append(Szene(bilder[0], ZITAT_DAUER, [], "zitat", (1.0, 1.12, (0.5, 0.5), (0.5, 0.5)), "blende", zitat=zitat, name=datei_name))
    szenen.append(Szene(bilder[0], ende_d, texte.get("ende", []), "ende", (1.06, 1.16, (0.3, 0.4), (0.7, 0.6)), "blende", name=datei_name))
    return szenen


def beschreibung(szenen: list[Szene]) -> list[str]:
    """Für das Log: welche Bewegung und welcher Übergang je Szene."""
    aus = []
    for s in szenen:
        bew = next((k for k, v in BEWEGUNGEN.items() if v[0] == s.bewegung[0] and v[1] == s.bewegung[1]
                    and v[2] == s.bewegung[2]), "abschluss")
        art = {"stick": "simulation", "zitat": "karte", "naehvideo": "zeitraffer"}.get(s.art, bew)
        aus.append(f"{s.art}:{art}/{s.uebergang}")
    return aus


# --- Einzelbild -------------------------------------------------------------
def mit_alpha(ebene: Image.Image, faktor: float) -> Image.Image:
    if faktor >= 1:
        return ebene
    e = ebene.copy()
    e.putalpha(e.getchannel("A").point(lambda a: int(a * max(0.0, faktor))))
    return e


def _zitat_ebene(z: Zeichner, zitat: dict, breite: int) -> Image.Image:
    """Karte mit Herzen, Zitat, Vorname und „Verified buyer“ (wie in den anderen Grundformen, `prototyp.zitat_karte`)."""
    from .prototyp import zitat_karte
    schrift = z.stil.get("schrift", {})
    pfad = z.stil_ordner / schrift.get("schreib", "")
    herz = z.stil_ordner / "herz.png"
    return zitat_karte(zitat["text"], zitat["rating"], zitat["verified"], breite,
                       str(pfad) if pfad.is_file() else z.pfad_fett,
                       Image.open(herz).convert("RGBA") if herz.exists() else None,
                       z.pfad_halb, farbe(z.stil["farben"]["petrol"])[:3], zitat.get("vorname", ""))


def bild_der_szene(z: Zeichner, sz: Szene, fmt: str, t: float, sek: float) -> Image.Image:
    b, h = FORMATE[fmt]
    c = sz.cache
    if not c:
        c["basis"] = quadrat(sz.bild, BASIS)
        if sz.art == "zitat":       # Foto unscharf und abgedunkelt als Hintergrund der Karte
            c["basis"] = Image.blend(c["basis"].filter(ImageFilter.GaussianBlur(22)).convert("RGB"),
                                     Image.new("RGB", c["basis"].size, (24, 24, 28)), 0.38)
            c["karte"] = _zitat_ebene(z, sz.zitat, (560 if sz.name else 640) if fmt == "galerie" else 700)
            if sz.name:             # Name der Stickdatei unter der Karte, als Band wie die Infozeilen
                c["band"] = z.band(sz.name, 52, b - 160 if fmt == "galerie" else b - 2 * REEL_RECHTS_FREI)
        if sz.art == "hook" and sz.zeilen:     # Titel im Band wie die Infozeilen: auf unruhigen Fotos lesbar (Clemens 20.12.2026)
            c["band"] = z.band(sz.zeilen[0], 64, b - 120 if fmt == "galerie" else b - 2 * REEL_RECHTS_FREI)
        elif sz.art == "info" and sz.zeilen:
            c["band"] = z.band(sz.zeilen[0], 52, b - 160 if fmt == "galerie" else b - 2 * REEL_RECHTS_FREI)
        if sz.art == "info" and sz.name:     # Name der Stickdatei auf den Galeriefotos (Clemens, 25.12.2026)
            c["namensband"] = z.band(sz.name, 52, b - 160)
        if sz.art == "ende":
            c["ebenen"] = z.abschluss_ebenen((b, h), sz.zeilen, sz.name)
            c["schleier"] = Image.new("RGBA", (b, h), farbe(z.stil["farben"]["hintergrund_ende"], 222))

    kante = 1080
    if sz.art == "naehvideo":   # Originalvideo im Zeitraffer, bildfüllend
        from .prototyp import deckend
        roh = sz.frames[min(int(sek * FPS), len(sz.frames) - 1)]
        return deckend(Image.open(io.BytesIO(roh)).convert("RGB"), (b, h))
    if sz.art == "stick":       # Motiv entsteht Stich für Stich, am Ende Wechsel zum Foto (wie im Prototyp)
        from .prototyp import deckend, klemmen
        sim = sz.sim.bild((sek - 0.3) / (STICK_DAUER - 1.3))
        ruhe = (1.0, 1.0, (0.5, 0.5), (0.5, 0.5))
        if fmt == "reel":           # Simulation quadratisch mittig im Leinen, das das ganze Hochformat füllt
            if "leinen" not in c:
                c["leinen"] = leinen_hoch((b, h), sz.sim.kante)
                c["maske"] = weicher_rand((b, b), 70)
                # Foto am Ende gleich groß und mittig wie die Simulation (Clemens 20.12.2026), nicht bildfüllend
                c["schluss"] = c["leinen"].copy()
                c["schluss"].paste(quadrat(sz.bild, b), (0, (h - b) // 2), c["maske"])
            gestickt = c["leinen"].copy()
            gestickt.paste(sim.resize((b, b), Image.LANCZOS), (0, (h - b) // 2), c["maske"])
            schluss = c["schluss"]
        else:
            gestickt = deckend(sim, (b, h))
            schluss = kamera(c["basis"], 0.0, kante, ruhe)
        foto = klemmen((sek - (STICK_DAUER - 0.7)) / 0.5)
        if foto:
            gestickt = Image.blend(gestickt.convert("RGB"), schluss.convert("RGB"), foto)
        return gestickt.convert("RGB")
    if fmt == "galerie":
        rahmen = kamera(c["basis"], t, kante, sz.bewegung).convert("RGBA")
    else:                       # Hochformat bildfüllend (Pinterest, 20.12.2026), kein Quadrat mit unscharfem Rand
        rahmen = kamera_hoch(c["basis"], t, (b, h), sz.bewegung).convert("RGBA")

    if sz.art == "zitat":
        from .prototyp import platzieren
        p = weich((sek - 0.1) / 0.5)
        mitte_y = kante / 2 - (135 if "band" in c else 20) if fmt == "galerie" else h / 2 - (60 if "band" in c else 0)
        platzieren(rahmen, c["karte"], b / 2, mitte_y, -2.0 + (1 - p) * 4, skala=0.86 + 0.14 * p + 0.02 * sek / ZITAT_DAUER,
                   alpha=p)
        if "band" in c:
            band = c["band"]
            unten = GALERIE_UNTEN_FREI if fmt == "galerie" else REEL_UNTEN_FREI
            rahmen.alpha_composite(mit_alpha(band, p), (int((b - band.width) / 2), h - unten - band.height))
        return rahmen.convert("RGB")

    if sz.art == "ende":
        rahmen = Image.alpha_composite(rahmen, c["schleier"])
        for i, (ebene, x, y) in enumerate(c["ebenen"]):
            p = weich((sek - 0.25 - 0.2 * i) / TEXT_EIN)
            rahmen.alpha_composite(mit_alpha(ebene, p), (x, int(y + (1 - p) * TEXT_HUB)))
        return rahmen.convert("RGB")

    p = weich((sek - 0.3) / TEXT_EIN)
    hub = int((1 - p) * TEXT_HUB)
    if "band" in c:
        band = c["band"]
        if fmt == "galerie":
            y = kante - band.height - GALERIE_UNTEN_FREI
        else:
            y = h - REEL_UNTEN_FREI - band.height
        rahmen.alpha_composite(mit_alpha(band, p), (int((b - band.width) / 2), int(y + hub)))
    if "namensband" in c:       # oben, ohne Einblenden: bleibt über die Fotos hinweg ruhig stehen
        band = c["namensband"]
        rahmen.alpha_composite(band, (int((b - band.width) / 2), GALERIE_NAME_OBEN))
    return rahmen.convert("RGB")


# --- Rendern ----------------------------------------------------------------
def naehvideo_bilder(video: Path, kante: int = 1080) -> list[bytes]:
    """NAEHVIDEO_DAUER Sekunden aus der Mitte des Videos im Zeitraffer (kurze Videos langsamer, nie unter Echtzeit)."""
    from .prototyp import video_frames, video_info
    gesamt, _ = video_info(video)
    tempo = NAEHVIDEO_TEMPO
    if 0 < gesamt < NAEHVIDEO_DAUER * tempo:
        tempo = max(1.0, gesamt / NAEHVIDEO_DAUER)
    quell = NAEHVIDEO_DAUER * tempo
    start = max(0.0, (gesamt - quell) / 2)
    return video_frames(video, start, quell, tempo, kante, int(math.ceil(NAEHVIDEO_DAUER * FPS)) + 2)


def rendern(bilder: list[Image.Image], texte: dict[str, list[str]], fmt: str, stil: dict,
            stil_ordner: Path, ziel: Path, cover: Path | None = None, seed: int = 0,
            metadaten: dict[str, str] | None = None, tonquelle: Path | None = None,
            stickdatei: Path | None = None, drehen: int = 0, motiv: str | None = None,
            bewertung: dict | None = None, naehvideo: Path | None = None) -> list[str]:
    """tonquelle: Aufnahme für den Nähmaschinenton (Schleife, Lautstärke angeglichen); ohne sie bleibt der Clip stumm.
    stickdatei (Datei oder Artikel-ZIP, `drehen` Grad gegen den Uhrzeigersinn): Sticksimulation nach dem Hook (Galerie und Reel)."""
    b, h = FORMATE[fmt]
    z = Zeichner(stil, stil_ordner)
    sim = None
    if stickdatei is not None:
        from .prototyp import leinen
        from .sticksim import Sticksimulation
        sim = Sticksimulation(stickdatei, leinen((600, 600)), drehen=drehen, motiv=motiv)
    nv_bilder = naehvideo_bilder(naehvideo, kante=max(b, h)) if naehvideo is not None else None
    szenen = schnittplan(bilder, texte, seed * 10 + (1 if fmt == "reel" else 0), sim=sim, zitat=bewertung,
                         text_min=float(stil.get("text_min_sek") or 0), naehvideo=nv_bilder,
                         foto_halten=STICK_FOTO_REEL if fmt == "reel" else 0.0,
                         datei_name=(texte.get("hook") or [""])[0],
                         foto_name=(texte.get("hook") or [""])[0] if fmt == "galerie" else "")
    gesamt = sum(sz.dauer for sz in szenen)      # 22,5 s, mit Zitatkarte 25,5 s (länger mit text_min_sek)

    ziel.parent.mkdir(parents=True, exist_ok=True)
    meta = []
    for k, v in (metadaten or {}).items():
        meta += ["-metadata", f"{k}={v}"]
    if tonquelle is not None:
        ton = ["-stream_loop", "-1", "-t", f"{gesamt:.2f}", "-i", str(tonquelle),
               "-filter_complex",
               f"[1:a]loudnorm=I=-20:TP=-2:LRA=11,volume={TON_PEGEL},afade=t=in:d=0.25,"
               f"afade=t=out:st={gesamt - 0.8:.2f}:d=0.8,aformat=sample_rates=44100:channel_layouts=stereo[a]",
               "-map", "0:v", "-map", "[a]"]
    else:
        ton = ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
    befehl = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{b}x{h}", "-r", str(FPS), "-i", "-",
        *ton,
        "-shortest", "-c:v", "libx264", "-preset", "medium", "-crf", "23",
        "-pix_fmt", "yuv420p", "-profile:v", "high", "-c:a", "aac", "-b:a", "64k",
        *meta, "-movflags", "+faststart", str(ziel),
    ]
    prozess = subprocess.Popen(befehl, stdin=subprocess.PIPE)
    vorher: Image.Image | None = None
    cover_bild = None
    ueber = int(UEBERGANG * FPS)
    for sz in szenen:
        frames = int(round(sz.dauer * FPS))
        letztes = None
        for i in range(frames):
            bild = bild_der_szene(z, sz, fmt, i / max(frames - 1, 1), i / FPS)
            if vorher is not None and i < ueber:
                bild = uebergang(vorher, bild, (i + 1) / (ueber + 1), sz.uebergang)
            prozess.stdin.write(bild.tobytes())
            if sz.art == "hook" and i == int(frames * 0.8):
                cover_bild = bild
            letztes = bild
        vorher = letztes
        sz.cache.clear()
    prozess.stdin.close()
    if prozess.wait() != 0:
        raise RuntimeError(f"ffmpeg ist fehlgeschlagen ({ziel})")
    if cover and cover_bild is not None:
        cover_bild.save(cover, quality=90)
    return beschreibung(szenen)
