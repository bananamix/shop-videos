"""Grundform „Stickrahmen-Bühne“ (docs/qualitaet-phase5.md, Grundformen): alles spielt in einem runden Holzrahmen.

Ablauf (22,5 s, gleiche Zeitmarken wie die Grundform „Leinen und Karten“):
  0–3,3 s     fertiges Motiv (Foto) im Rahmen, der Rahmen setzt auf, der Titel schreibt sich darunter
  3,3–6,9 s   Sticksimulation auf Stoff im Rahmen, am Ende Wechsel zum Foto
  6,9 s–…     je Infozeile ein Foto im Rahmen, Wechsel wie ein Uhrzeiger, Text unter dem Rahmen; Zitat als Stoffbild
  …–18 s      Videoausschnitt oder Kamerafahrt im Rahmen
  18–22,5 s   der Stoffkreis öffnet sich zum Abschluss (Logo, Knopf, Domain, wie bei allen Grundformen)
Farbwelten: hell (Leinen), anthrazit, nacht, walnuss. Nur Galerie (1:1); Reels bleiben bei der bisherigen Form.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from .clip import quadrat, weich
from .prototyp import (WISCHER, Prototyp, aus_kubisch, aus_zurueck, klemmen, leinen, mix, naht,
                       schreibfont, tippen, zoomfenster, deckend)
from .varianten import TINTEN

# Farbwelten: (Mitte, Rand) des Hintergrunds, Textfarbe
WELTEN = {
    "anthrazit": ((66, 66, 72), (30, 30, 34), (244, 240, 232)),
    "nacht": ((40, 56, 82), (16, 24, 40), (240, 238, 232)),
    "walnuss": ((84, 62, 46), (38, 27, 20), (246, 238, 226)),
}
HOLZ = (206, 162, 112)
STICHZEILE_GEWICHT = 1.5      # Anteil der Stichzeile, wenn für STICHZEILE_SEKUNDEN kein Platz ist (und für text_min_sek)
STICHZEILE_SEKUNDEN = 2.6     # Die Zeile mit den Stichen bekommt diesen Zeitabschnitt (davon ~2 s voll lesbar: Einblenden 0,4 s, Ausblenden 0,2 s)
INFOZEILE_MIN = 0.9           # so kurz darf eine andere Infozeile höchstens werden, damit die Stichzeile Platz bekommt
FOTO_HALTEN = 0.7             # s, die das fertige Foto nach der Sticksimulation länger steht
TEXT_EIN_AUS = 0.6            # Text unter dem Rahmen: voll ab 0,4 s nach Beginn, bis 0,2 s vor Ende
UHRZEIGER = 0.6               # Dauer des Wechsels im Rahmen (Zitat-Stoff ist danach lesbar)


def _ist_stichzeile(zeile: str) -> bool:
    """Infozeile mit der Stichzahl (elvesideas „stitches“, elfenidee „Stiche“)."""
    return "stitches" in zeile or "Stiche" in zeile


def _kreismaske(d: int) -> Image.Image:
    gross = Image.new("L", (d * 4, d * 4), 0)
    ImageDraw.Draw(gross).ellipse([0, 0, d * 4 - 1, d * 4 - 1], fill=255)
    return gross.resize((d, d), Image.LANCZOS)


def _winkelkarte(d: int) -> np.ndarray:
    """Winkel jedes Pixels ab 12 Uhr im Uhrzeigersinn (0…2π) für den Uhrzeiger-Wechsel."""
    y, x = np.mgrid[0:d, 0:d].astype(np.float32) - (d - 1) / 2
    return (np.arctan2(x, -y) + 2 * np.pi) % (2 * np.pi)


def stickrahmen(r_innen: int, breite: int = 30) -> tuple[Image.Image, Image.Image]:
    """Holzring mit Spannschraube oben (RGBA) und sein Schatten (RGBA), beide gleich groß, Mitte = Kreismitte."""
    r_aussen = r_innen + breite
    s = 2
    kante = 2 * (r_aussen + 70)
    m = kante * s / 2
    y, x = np.mgrid[0:kante * s, 0:kante * s].astype(np.float32) - m + 0.5
    rad = np.hypot(x, y) / s
    winkel = np.arctan2(y, x)
    ring = (rad >= r_innen) & (rad <= r_aussen)
    licht = 0.86 + 0.22 * np.cos(winkel + 2.35)                     # Licht von links oben
    rundung = 1 - 0.35 * ((rad - (r_innen + r_aussen) / 2) / (breite / 2)) ** 2
    maserung = 1 + 0.035 * np.sin(rad * 1.7 + 3 * np.sin(winkel * 5))
    hell = np.clip(licht * rundung * maserung, 0.4, 1.25)
    rgba = np.zeros((kante * s, kante * s, 4), np.float32)
    for k in range(3):
        rgba[..., k] = np.clip(HOLZ[k] * hell, 0, 255)
    rgba[..., 3] = ring * 255
    innenring = (rad >= r_innen) & (rad <= r_innen + 4)          # Fuge zwischen Innen- und Außenring
    rgba[innenring, :3] *= 0.62
    bild = Image.fromarray(rgba.astype(np.uint8), "RGBA").resize((kante, kante), Image.LANCZOS)
    d = ImageDraw.Draw(bild)
    cx, top = kante / 2, kante / 2 - r_aussen
    d.rounded_rectangle([cx - 40, top - 26, cx + 40, top + breite * 0.6], radius=10, fill=(170, 172, 176, 255),
                        outline=(120, 122, 126, 255), width=3)
    d.rounded_rectangle([cx - 13, top - 52, cx + 13, top - 22], radius=6, fill=(196, 198, 202, 255),
                        outline=(120, 122, 126, 255), width=3)
    for i in range(4):
        d.line([(cx - 11, top - 47 + i * 7), (cx + 11, top - 47 + i * 7)], fill=(130, 132, 136, 255), width=2)
    schatten = Image.new("RGBA", (kante, kante), (0, 0, 0, 0))
    ImageDraw.Draw(schatten).ellipse([cx - r_aussen + 16, kante / 2 - r_aussen + 26, cx + r_aussen + 16,
                                      kante / 2 + r_aussen + 26], fill=(0, 0, 0, 120))
    return bild, schatten.filter(ImageFilter.GaussianBlur(22))


def kreis_foto(bild: Image.Image, d: int) -> Image.Image:
    """Foto für den Rahmen (d × d): immer formatfüllend, mittig zugeschnitten. Der Kreis nimmt die Ecken, die Ränder
    liegen hinter dem Holzring (Clemens, 13.12.2026). Vorher kamen Originale (Zusatzfotos) ganz verkleinert in den
    Kreis, mit unscharfer Kopie ringsum; das sah nach Bild im Bild aus. Schrift am Rand eines Originals geht damit
    wieder an der Kante verloren: `ohne_zusatz` in `auftraege/` schließt ein solches Foto aus."""
    return quadrat(bild.convert("RGB"), d)


class Stickrahmen(Prototyp):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.reel:
            raise ValueError("Grundform rahmen gibt es nur für die Galerie (1:1)")
        # Rahmen etwas höher und kleiner: Der Text darunter endet spätestens bei y ≈ 940, damit die Leiste
        # eines Videoplayers (Galerie im Shop, Medienwiedergabe) ihn nicht verdeckt (Clemens, 12.12.2026)
        self.kreis_mitte = (540, 400)
        self.r = 300
        self.text_oben = self.kreis_mitte[1] + self.r + 30 + 26     # unter dem Holzring (30 px breit)
        self.d = 2 * self.r
        self.maske = _kreismaske(self.d)
        self.winkel = _winkelkarte(self.d)
        self.ring, self.ring_schatten = stickrahmen(self.r)
        welt = self.v.welt
        if welt == "hell":
            self.hg = leinen((self.b + 80, self.h + 80), tinte=TINTEN[self.v.hintergrund])
            self.textfarbe = self.petrol
        else:
            mitte, rand, self.textfarbe = WELTEN[welt]
            y, x = np.mgrid[0:self.h + 80, 0:self.b + 80].astype(np.float32)
            abstand = np.clip(np.hypot(x - (self.b + 80) / 2, y - self.kreis_mitte[1] - 40) / 820, 0, 1) ** 1.4
            rgb = np.stack([mix(mitte[k], rand[k], abstand) for k in range(3)], -1)
            rgb += np.random.default_rng(7).normal(0, 2.2, rgb.shape)
            self.hg = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")
        self.stoff = leinen((self.d, self.d), tinte=TINTEN["creme"])
        # alle Fotos (Shop und Zusatz) füllen den Kreis ganz, die Ränder liegen hinter dem Ring
        self.fotos = [kreis_foto(b, self.d) for b in self.bilder]
        # Titel unter dem Rahmen: eine Zeile so groß wie möglich, sonst zwei
        text = " ".join(self.texte.get("hook", [])).strip()
        self.titel_zeilen, self.titel_font = [text], schreibfont(self.schreib_pfad, 56)
        for groesse in range(104, 55, -4):
            font = schreibfont(self.schreib_pfad, groesse)
            if font.getlength(text) <= 940:
                self.titel_zeilen, self.titel_font = [text], font
                break
        else:
            font = schreibfont(self.schreib_pfad, 60)
            self.titel_zeilen, self.titel_font = self.z.umbrechen(text, font, 940)[:2], font
        self.zitat_stoff = None
        if self.zitat is not None:
            stoff = self.stoff.copy().convert("RGBA")
            karte = self.zitat["ebene"]
            f = self.d * 0.8 / karte.width
            karte = karte.resize((int(karte.width * f), int(karte.height * f)), Image.LANCZOS)
            stoff.alpha_composite(karte, ((self.d - karte.width) // 2, (self.d - karte.height) // 2))
            self.zitat_stoff = stoff.convert("RGB")
        # Das Foto soll am Ende der Sticksimulation länger stehen bleiben (Clemens, 13.12.2026, dragonfly-set):
        # Die Infozeilen beginnen 0,7 s später, die Simulation selbst läuft unverändert lang.
        self.t_info0 += FOTO_HALTEN
        n = len(self.info)
        self.ende_info = self.t_info1 - (self.zitat_dauer if self.zitat_stoff is not None else 0.0)
        self.je = (self.ende_info - self.t_info0) / max(n, 1)
        # Die Zeile mit den Stichen steht rund 2 s voll lesbar (Clemens, 14.12.2026; vorher 50 % länger, ~1 s): fester Zeitabschnitt,
        # die übrigen Zeilen teilen sich den Rest, mindestens INFOZEILE_MIN je Zeile. Bleibt dafür zu wenig Zeit (Zitatkarte), gilt der Anteil wie bisher (Gewicht 1,5).
        gesamt = self.ende_info - self.t_info0
        stich = [k for k, z in enumerate(self.info) if _ist_stichzeile(z)]
        gewicht = [STICHZEILE_GEWICHT if _ist_stichzeile(z) else 1.0 for z in self.info]
        summe = sum(gewicht) or 1.0
        dauern = [gesamt * g / summe for g in gewicht]
        rest = len(self.info) - len(stich)
        if stich and rest:
            platz = (gesamt - INFOZEILE_MIN * rest) / len(stich)
            ziel = min(STICHZEILE_SEKUNDEN, platz)
            if ziel > dauern[stich[0]]:
                dauern = [ziel if k in stich else (gesamt - ziel * len(stich)) / rest for k in range(len(self.info))]
        self.dauern, self.grenzen, t = [], [], self.t_info0
        for d in dauern:
            self.grenzen.append(t)
            self.dauern.append(d)
            t += d
        self.schluss: Image.Image | None = None

    def _info_bedarf(self, m: float, mit_zitat: bool) -> float:
        """Mit Mindestzeit m (stil.yml text_min_sek): jede Infozeile m Sekunden voll sichtbar, die Stichzeile im
        Verhältnis länger; dazu das stehende Foto nach der Simulation und der Zitat-Stoff."""
        gewicht = sum(STICHZEILE_GEWICHT if _ist_stichzeile(z) else 1.0 for z in self.info)
        return FOTO_HALTEN + gewicht * (m + TEXT_EIN_AUS) + (self.zitat_dauer if mit_zitat else 0.0)

    # --- Bausteine ---
    def hintergrund(self, t: float) -> Image.Image:
        ox, oy = 40 + int(20 * math.sin(t * 0.3)), 40 + int(20 * math.cos(t * 0.25))
        return self.hg.crop((ox, oy, ox + self.b, oy + self.h)).copy()

    def _rahmen(self, bild: Image.Image, inhalt: Image.Image, skala: float = 1.0) -> None:
        cx, cy = self.kreis_mitte
        if abs(skala - 1) > 0.002:
            d = max(2, int(self.d * skala))
            inhalt = inhalt.resize((d, d), Image.BILINEAR)
            maske = self.maske.resize((d, d), Image.BILINEAR)
            ring = self.ring.resize((int(self.ring.width * skala),) * 2, Image.BILINEAR)
            schatten = self.ring_schatten.resize(ring.size, Image.BILINEAR)
        else:
            maske, ring, schatten = self.maske, self.ring, self.ring_schatten
        bild.paste(schatten, (int(cx - schatten.width / 2), int(cy - schatten.height / 2)), schatten)
        bild.paste(inhalt, (int(cx - inhalt.width / 2), int(cy - inhalt.height / 2)), maske)
        bild.paste(ring, (int(cx - ring.width / 2), int(cy - ring.height / 2)), ring)

    def _uhrzeiger(self, alt: Image.Image, neu: Image.Image, p: float) -> Image.Image:
        if p <= 0:
            return alt
        if p >= 1:
            return neu
        maske = np.clip((p * 2 * np.pi * 1.04 - self.winkel) / 0.12, 0, 1)
        return Image.composite(neu, alt, Image.fromarray((maske * 255).astype(np.uint8), "L"))

    def _text(self, bild: Image.Image, text: str, alpha: float, hub: float = 0.0) -> None:
        if alpha <= 0 or not text:
            return
        zeilen, font = self.z.textblock(text, 940, 62)
        zh = int(font.size * 1.25)
        ebene = Image.new("RGBA", (self.b, zh * len(zeilen) + 30), (0, 0, 0, 0))
        d = ImageDraw.Draw(ebene)
        for i, z in enumerate(zeilen):
            d.text(((self.b - font.getlength(z)) / 2, i * zh), z, font=font, fill=self.textfarbe + (255,))
        breite = max(font.getlength(z) for z in zeilen)
        y_strich = zh * len(zeilen) + 12
        d.line([(self.b / 2 - min(breite, 300) / 2, y_strich), (self.b / 2 + min(breite, 300) / 2, y_strich)],
               fill=self.herz_rot + (255,), width=4)
        if alpha < 1:
            ebene.putalpha(ebene.getchannel("A").point(lambda v: int(v * alpha)))
        bild.paste(ebene, (0, int(self.text_oben + hub)), ebene)

    def _foto(self, i: int, t: float, dauer: float) -> Image.Image:
        """Foto i im Rahmen, langsam näher (das Bild lebt, ohne zu wackeln)."""
        n = i % len(self.fotos)
        return zoomfenster(self.fotos[n], (self.d, self.d), mix(1.0, 1.08, klemmen(t / dauer)), 0.5, 0.5)

    def _slot_bild(self, zeit: float, w: int, h: int) -> Image.Image:
        """Kamerafahrt im Rahmen: beginnt mit dem Quadrat des Fotos und geht nur leicht näher (1,0 → 1,2).
        Der Kreis schneidet schon die Ecken ab; mit der Nahfahrt aus Grundform A (1,45 → 1,95) blieb im Rahmen
        nur ein Ausschnitt (Probe doodle-motorhome, Clemens 12.12.2026)."""
        if self.video is not None:
            return super()._slot_bild(zeit, w, h)
        e = weich(zeit / self.slot_sichtbar)
        (ax, ay), (bx, by) = self.kam_pfad
        return zoomfenster(self.kam_basis, (w, h), mix(1.0, 1.2, e), mix(0.5, bx, e), mix(0.5, by, e))

    # --- Szenen ---
    def _inhalt(self, t: float) -> tuple[Image.Image, str | None, float]:
        """Inhalt des Rahmens, Text darunter und dessen Sichtbarkeit."""
        t0, t1 = self.t_nah0, self.t_info0 - FOTO_HALTEN      # Ende der Simulation; danach steht das Foto
        if t < t0:
            return self._foto(0, t, t1), None, 0.0
        if t < t1:
            if self.sim is None:
                return self._foto(0, t, t1), None, 0.0
            p = (t - t0 - 0.45) / (t1 - t0 - 1.2)
            gestickt = deckend(self.sim.bild(p), (self.d, self.d))
            if t < t0 + 0.45:
                return Image.blend(self._foto(0, t, t1), gestickt, weich((t - t0) / 0.45)), None, 0.0
            foto = klemmen((t - (t1 - 0.6)) / 0.5)
            return (Image.blend(gestickt, self.fotos[0], weich(foto)) if foto else gestickt), None, 0.0
        if t < self.t_info0:                                       # das fertige Foto steht noch einen Moment
            return self.fotos[0], None, 0.0
        if t < self.ende_info:
            i = max(k for k, g in enumerate(self.grenzen) if g <= t + 1e-9) if self.grenzen else 0
            beginn, je = (self.grenzen[i], self.dauern[i]) if self.grenzen else (t1, self.je)
            neu = self._foto(i + 1, t - beginn, je)
            alt = self.fotos[0] if i == 0 else self._foto(i, self.dauern[i - 1], self.dauern[i - 1])
            bild = self._uhrzeiger(alt, neu, aus_kubisch((t - beginn) / 0.6))
            a = min(klemmen((t - beginn - 0.15) / 0.25), klemmen((beginn + je - t) / 0.2))
            return bild, self.info[i] if i < len(self.info) else None, a
        if t < self.t_info1:
            i = len(self.info)
            letzte = self.dauern[-1] if self.dauern else self.je
            alt = self._foto(i, letzte, letzte)
            return self._uhrzeiger(alt, self.zitat_stoff, aus_kubisch((t - self.ende_info) / 0.6)), None, 0.0
        zeit = max(t - self.t_info1 - 0.2, 0.0)
        neu = self._slot_bild(zeit, self.d, self.d)
        if self.schluss is None:
            self.schluss = self._inhalt(self.t_info1 - 0.01)[0]
        return self._uhrzeiger(self.schluss, neu, aus_kubisch((t - self.t_info1) / 0.6)), None, 0.0

    def szene(self, t: float) -> Image.Image:
        bild = self.hintergrund(t)
        inhalt, text, a = self._inhalt(t)
        skala = mix(0.72, 1.0, aus_zurueck(klemmen(t / 0.8))) * (1 + 0.006 * math.sin(t * 1.3))
        self._rahmen(bild, inhalt, skala)
        if t < self.t_nah0 + 0.4:          # Titel schreibt sich unter dem Rahmen
            ebene = Image.new("RGBA", (self.b, self.h), (0, 0, 0, 0))
            y = self.text_oben
            zh = int(self.titel_font.size * 1.22)
            tippen(ebene, self.titel_zeilen, self.titel_font, self.b / 2, y, (t - 0.5) / 1.5, self.textfarbe + (255,))
            breite = max(self.titel_font.getlength(z) for z in self.titel_zeilen)
            unter = y + zh * len(self.titel_zeilen) + 8
            naht(ebene, [(self.b / 2 - breite / 2, unter), (self.b / 2 + breite / 2, unter)], (t - 2.1) / 0.6,
                 self.herz_rot + (255,), dicke=5)
            if t > self.t_nah0:
                ebene.putalpha(ebene.getchannel("A").point(lambda v: int(v * (1 - (t - self.t_nah0) / 0.4))))
            bild.paste(ebene, (0, 0), ebene)
        self._text(bild, text, a, hub=18 * (1 - a))
        return bild

    def frame(self, t: float) -> Image.Image:
        if t < self.t_ende:
            return self.szene(t)
        te = t - self.t_ende
        ende = self.ende_szene(te)
        if te >= WISCHER:
            return ende
        if self.info_schluss is None:
            self.info_schluss = self.szene(self.t_ende - 0.01)
        # der Stoffkreis öffnet sich bis zum Bildrand
        p = weich(te / WISCHER)
        r = mix(self.r, 820, p)
        cx, cy = self.kreis_mitte
        maske = Image.new("L", (self.b, self.h), 0)
        ImageDraw.Draw(maske).ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
        return Image.composite(ende, self.info_schluss, maske.filter(ImageFilter.GaussianBlur(2)))


def klasse_fuer(variante, fmt: str):
    """Renderer-Klasse zur Grundform der Variante (Reels immer die bisherige Form)."""
    if fmt == "galerie" and getattr(variante, "form", "karten") == "rahmen":
        return Stickrahmen
    from . import prototyp                  # über das Modul, damit Tests die Klasse ersetzen können
    return prototyp.Prototyp
