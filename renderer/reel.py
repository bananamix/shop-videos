"""Template für Facebook-/Instagram-Reels (9:16), getrennt vom Shop-Video.

Ablauf: Stickmaschine im Vollbild mit getipptem Titel → Sticksimulation (mit Stickdatei) → fertige Stickerei und Details im Vollbild mit
Textband → Abschluss mit Logo. Der Ton (Originalton des Videos) läuft über die ganze Länge.
Die Variante bestimmt Reihenfolge (Maschine/Simulation zuerst), Darstellung der Fotos, Übergang und Textlage.
"""
from __future__ import annotations

import io
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from .prototyp import (FPS, WISCHER, Prototyp, aus_kubisch, deckend, fenster_zeichnen, karte, klemmen, mix, naht,
                       platzieren, quadrat, tippen, video_info, weich, zoomfenster)

T_MASCHINE = 7.5      # so lange läuft das Maschinenvideo am Anfang
T_MASCHINE_KURZ = 5.0  # mit Sticksimulation kürzer
T_SIM = 6.0
UEBERGANG = 0.6


class Reel(Prototyp):
    def __init__(self, bilder, *args, **kwargs):
        super().__init__(bilder, *args, **kwargs)
        self.fotos = [quadrat(b.convert("RGB"), 1500) for b in self.bilder[:max(min(len(self.info), 4), 1)]]
        self.t_maschine = 0.0
        if self.video is not None:
            self.t_maschine = T_MASCHINE if self.sim is None else T_MASCHINE_KURZ
        self.t_fotos = self.t_maschine + (T_SIM if self.sim is not None else 0.0)
        self.sim_zuerst = self.v.reel_folge == "sim" and self.sim is not None and self.video is not None
        self.t_wechsel = T_SIM if self.sim_zuerst else self.t_maschine   # Grenze zwischen den beiden Szenen
        self.je_foto = (self.t_ende - self.t_fotos) / len(self.fotos)
        self.hintergruende = [
            ImageEnhance.Brightness(deckend(f, (self.b, self.h)).filter(ImageFilter.GaussianBlur(30))).enhance(0.6)
            for f in self.fotos]
        # dunkler Verlauf unten, damit der Titel lesbar bleibt
        maske = Image.linear_gradient("L").resize((self.b, self.h)).point(lambda v: int(max(v - 100, 0) * 1.25))
        self.verlauf = Image.new("RGB", (self.b, self.h), (8, 38, 36)), maske

    def _video_vorbereiten(self, video: Path, tempo: float) -> None:
        """Hochformat-Bilder für den Anfang, in doppelter Geschwindigkeit."""
        gesamt, self.video_ton = video_info(video)
        dauer = T_MASCHINE + UEBERGANG
        befehl = ["ffmpeg", "-v", "error", "-stream_loop", "-1", "-i", str(video), "-an", "-vf",
                  f"setpts=PTS/2,fps={FPS},scale={self.b}:{self.h}:force_original_aspect_ratio=increase,"
                  f"crop={self.b}:{self.h}",
                  "-frames:v", str(int(dauer * FPS) + 2), "-f", "image2pipe", "-vcodec", "mjpeg", "-q:v", "3", "-"]
        roh = subprocess.run(befehl, capture_output=True, check=True).stdout
        self.video_frames = [b"\xff\xd8" + teil for teil in roh.split(b"\xff\xd8")[1:]]
        if not self.video_frames:
            raise RuntimeError(f"keine Bilder aus {video}")

    def _titel_zeichnen(self, bild: Image.Image, t: float, alpha: float, farbe=(255, 255, 255), y0: int = 1230) -> None:
        ebene = Image.new("RGBA", (self.b, self.h), (0, 0, 0, 0))
        tippen(ebene, self.titel_zeilen, self.titel_font, self.mitte_x, y0, (t - 0.4) / 1.5, farbe + (255,))
        breite = max(self.titel_font.getlength(z) for z in self.titel_zeilen)
        y = y0 + len(self.titel_zeilen) * int(self.titel_font.size * 1.22) + int(self.titel_font.size * 0.22)
        naht(ebene, [(self.mitte_x - breite / 2, y), (self.mitte_x + breite / 2, y)], (t - 2.0) / 0.6,
             farbe + (255,), dicke=6)
        ebene.putalpha(ebene.getchannel("A").point(lambda v: int(v * klemmen(alpha))))
        bild.paste(ebene, (0, 0), ebene)

    def maschine_szene(self, t: float) -> Image.Image:
        i = min(int(t * FPS), len(self.video_frames) - 1)
        bild = Image.open(io.BytesIO(self.video_frames[i])).convert("RGB")
        bild.paste(self.verlauf[0], (0, 0), self.verlauf[1])
        if not self.sim_zuerst:
            self._titel_zeichnen(bild, t, (self.t_maschine - t) / 0.4)
        return bild

    def sim_szene(self, t: float) -> Image.Image:
        """Das Motiv entsteht Stich für Stich; die letzte knappe Sekunde steht es fertig da."""
        bild = self.bg(t)
        beginn = 0.0 if self.sim_zuerst else self.t_maschine
        gestickt = self.sim.bild((t - beginn - 0.2) / (T_SIM - 1.1))
        x, y = (self.b - gestickt.width) // 2, 780 - gestickt.height // 2
        bild.paste(gestickt, (x, y))
        naht(bild, [(x, y), (x + gestickt.width - 1, y), (x + gestickt.width - 1, y + gestickt.height),
                    (x, y + gestickt.height), (x, y)], 1.0, self.petrol_hell, dicke=6)
        if self.video is None or self.sim_zuerst:
            self._titel_zeichnen(bild, t, (T_SIM - t) / 0.4, self.petrol, 1340)
        return bild

    def _vorspann(self, t: float) -> Image.Image:
        """Alles vor den Fotos: Maschinenvideo, dann Simulation, weich überblendet."""
        if self.sim is None:
            return self.maschine_szene(t)
        if self.video is None:
            return self.sim_szene(t)
        erste, zweite = ((self.sim_szene, self.maschine_szene) if self.sim_zuerst
                         else (self.maschine_szene, self.sim_szene))
        if t < self.t_wechsel:
            return erste(t)
        # das Maschinenvideo zählt immer ab seinem eigenen Beginn
        neu = zweite(t - self.t_wechsel) if self.sim_zuerst else zweite(t)
        seit = t - self.t_wechsel
        if seit >= UEBERGANG:
            return neu
        return Image.blend(erste(self.t_wechsel - 0.01), neu, weich(seit / UEBERGANG))

    def foto_szene(self, t: float) -> Image.Image:
        rel = max(t - self.t_fotos, 0.0)
        n = min(int(rel / self.je_foto), len(self.fotos) - 1)
        p = klemmen((rel - n * self.je_foto) / self.je_foto)
        if self.zitat is not None and n == len(self.fotos) - 1:     # letzte Einstellung: Bewertung als Karte
            bild = self.hintergruende[n].copy()
            q = (rel - n * self.je_foto - 0.2) / 0.7
            if q > 0:
                platzieren(bild, self.zitat["ebene"], self.mitte_x, 820, -2.0,
                           skala=1.5 * mix(0.6, 1.0, aus_kubisch(q)), alpha=klemmen(q * 3))
            return bild
        bild = self._foto(n, p, t)
        if n < len(self.info):
            beginn = n * self.je_foto
            a = klemmen((rel - beginn - 0.3) / 0.25)
            if a > 0:
                hub = int(26 * (1 - aus_kubisch((rel - beginn - 0.3) / 0.25)))
                y = 310 - hub if self.v.reel_text == "oben" else 1380 + hub
                platzieren(bild, self._band(n), self.mitte_x, y, 0, alpha=a)
        return bild

    def _foto(self, n: int, p: float, t: float) -> Image.Image:
        """Ein Foto in der Darstellung der Variante; p = Fortschritt der Einstellung."""
        stil = self.v.reel_foto
        mitte_y = 900 if self.v.reel_text == "oben" else 780
        if stil == "rahmen":
            if n == 0:          # fertige Stickerei ganz zeigen, über unscharfem Hintergrund
                bild = self.hintergruende[0].copy()
                kante = int(mix(960, 1040, weich(p)))
                foto = self.fotos[0].resize((kante, kante), Image.BILINEAR)
                bild.paste(foto, ((self.b - kante) // 2, mitte_y - kante // 2))
                return bild
            # Details formatfüllend, abwechselnd nach rechts und links
            cx = mix(0.25, 0.75, weich(p)) if n % 2 else mix(0.75, 0.25, weich(p))
            return zoomfenster(self.fotos[n], (self.b, self.h), mix(1.0, 1.12, p), cx, 0.5)
        bild = self.bg(t)
        foto = self.fotos[n]
        zoom = 1.0 if n == 0 else mix(1.0, 1.15, p)
        if stil == "polaroid":
            winkel = (-4.0 if n % 2 == 0 else 4.0) * (1 - 0.4 * weich(p))
            platzieren(bild, karte(zoomfenster(foto, (1200, 1200), zoom, 0.5, 0.5), 900), self.b / 2, mitte_y, winkel,
                       skala=mix(0.97, 1.03, p))
        elif stil == "fenster":      # hohes Fenster mit weißem Rand
            hoehe = 1060
            rect = (70, mitte_y - hoehe // 2, 1010, mitte_y + hoehe // 2)
            if n == 0:
                rect = (70, mitte_y - 470, 1010, mitte_y + 470)
            cx = mix(0.3, 0.7, weich(p)) if n % 2 else mix(0.7, 0.3, weich(p))
            fenster_zeichnen(bild, rect, lambda w, h: zoomfenster(foto, (w, h), zoom, cx if n else 0.5, 0.5), 18)
        else:                        # rund: Ausschnitt wie im Stickrahmen
            kante = int(mix(940, 1000, weich(p)))
            innen = zoomfenster(foto, (kante, kante), zoom, 0.5, 0.5)
            maske = Image.new("L", (kante * 2, kante * 2), 0)
            ImageDraw.Draw(maske).ellipse([0, 0, kante * 2 - 1, kante * 2 - 1], fill=255)
            x, y = (self.b - kante) // 2, mitte_y - kante // 2
            ImageDraw.Draw(bild).ellipse([x - 28, y - 28, x + kante + 28, y + kante + 28], fill=(190, 146, 100))
            ImageDraw.Draw(bild).ellipse([x - 8, y - 8, x + kante + 8, y + kante + 8], fill=(236, 214, 180))
            bild.paste(innen, (x, y), maske.resize((kante, kante), Image.LANCZOS))
        return bild

    def _uebergang(self, alt: Image.Image, neu: Image.Image, p: float) -> Image.Image:
        art = self.v.reel_uebergang
        if art == "wischer":
            return self._wischen(alt, neu, weich(p))
        if art == "schieben":
            x = int(self.b * weich(p))
            bild = alt.copy()
            bild.paste(alt, (-x, 0))
            bild.paste(neu, (self.b - x, 0))
            return bild
        if art == "zoom":            # das neue Bild wächst aus der Mitte
            s = mix(0.3, 1.0, aus_kubisch(p))
            klein = neu.resize((int(self.b * s), int(self.h * s)), Image.BILINEAR)
            bild = alt.copy()
            maske = Image.new("L", klein.size, int(255 * klemmen(p * 2)))
            bild.paste(klein, ((self.b - klein.width) // 2, (self.h - klein.height) // 2), maske)
            return bild
        return Image.blend(alt, neu, weich(p))

    def frame(self, t: float) -> Image.Image:
        if t < self.t_fotos:
            return self._vorspann(t)
        if t < self.t_ende:
            rel = t - self.t_fotos
            n = min(int(rel / self.je_foto), len(self.fotos) - 1)
            seit = rel - n * self.je_foto
            neu = self.foto_szene(t)
            if seit >= UEBERGANG or (n == 0 and self.t_fotos == 0):
                return neu
            alt = self._vorspann(self.t_fotos - 0.01) if n == 0 else self.foto_szene(self.t_fotos + n * self.je_foto - 0.01)
            return self._uebergang(alt, neu, seit / UEBERGANG)
        te = t - self.t_ende
        ende = self.ende_szene(te)
        if te >= WISCHER:
            return ende
        if self.info_schluss is None:
            self.info_schluss = self.foto_szene(self.t_ende - 0.01)
        return self._wischen(self.info_schluss, ende, weich(te / WISCHER))

    def rendern(self, ziel: Path, poster: Path | None = None) -> None:
        super().rendern(ziel)
        if poster is not None:        # Vorschaubild: die fertige Stickerei
            self.foto_szene(self.t_fotos + self.je_foto * 0.8).save(poster, quality=90)
