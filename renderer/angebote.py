"""Wochenangebote als Video (Facebook-Reel 9:16, 45 s) – Plan: docs/facebook-wochenangebote.md.

Aus den Artikeln im Angebot (Store API) werden die vier mit dem höchsten Rabatt gewählt. Gibt es weniger als vier,
entsteht kein Video (Entscheidung Clemens, 21.12.2026). Im Video steht nur der Rabatt in Prozent, kein Preis.

Ohne hörbaren Ton (Clemens, 22.12.2026); die Datei hat eine stumme AAC-Spur, weil Meta für Reels AAC/Stereo/48 kHz vorgibt.
Aufbau: Intro 4 s · 4 Artikel zu je 9 s · Abschluss 5 s. Der Renderer erzeugt nur die Datei; Posten macht n8n nach Freigabe.
"""
from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .clip import farbe, kamera_hoch, quadrat, weich
from .daten import Produkt

WURZEL = Path(__file__).resolve().parent.parent
B, H, FPS = 1080, 1920, 30
ANZAHL = 4
T_INTRO, T_ARTIKEL, T_ENDE = 4.0, 9.0, 5.0
GESAMT = T_INTRO + ANZAHL * T_ARTIKEL + T_ENDE          # 45 s
SICHER_OBEN, SICHER_UNTEN, SICHER_RECHTS = 220, 400, 160   # Instagram/Facebook verdecken das (Werte ungeprüft)
BEWEGUNGEN = [(1.00, 1.28, (0.5, 0.45), (0.5, 0.55)),    # immer hineinzoomen; kamera_hoch schwenkt dazu seitlich,
              (1.05, 1.34, (0.7, 0.55), (0.3, 0.45)),     # die Richtung ergibt sich aus x1 >= x0
              (1.00, 1.30, (0.3, 0.50), (0.7, 0.50))]


BILDER_JE_ARTIKEL = 3
UEBERBLENDEN = 0.9    # weiche Überblendung zwischen den Fotos eines Artikels, Sekunden


@dataclass
class Angebot:
    name: str
    prozent: int
    bilder: list[Path]             # bis zu drei Fotos; weniger werden nicht wiederholt
    slug: str = ""
    bis_prozent: bool = False      # Variantenartikel: Rabatt aus den niedrigsten Preisen, daher "up to"
    kennzahlen: dict | None = None  # sticksim.kennzahlen(): stiche, farben, spruenge, schnitte (aus der Stickdatei)


def _cent(wert) -> int:
    try:
        return int(str(wert))
    except (TypeError, ValueError):
        return 0


def prozent_rabatt(p: Produkt) -> int:
    """Rabatt in ganzen Prozent (abgerundet) aus Normal- und Angebotspreis der Store API; 0 = kein Angebot."""
    preise = p.roh.get("prices") or {}
    normal, angebot = _cent(preise.get("regular_price")), _cent(preise.get("sale_price"))
    if not p.roh.get("on_sale") or normal <= 0 or not 0 < angebot < normal:
        return 0
    return int((normal - angebot) * 100 / normal)


def hat_medien(slug: str, medien: Path) -> bool:
    """Gibt es in `medien/<slug>/` eine Stickdatei (stick.<endung>)? Nur dann gibt es Kennzahlen für das Video."""
    return any(f.name.startswith("stick.") and f.suffix != ".yml" for f in (medien / slug).glob("stick.*"))


def auswahl(produkte: list[Produkt], medien: Path | None = None) -> list[tuple[Produkt, int]]:
    """Die vier Artikel mit dem höchsten Rabatt (Gleichstand: nach Slug).

    Mit `medien` werden Artikel ohne Medienordner übersprungen (Clemens, 22.12.2026), der nächste rückt nach.
    Weniger als vier übrig → leere Liste, es entsteht kein Video."""
    im_angebot = [(p, prozent_rabatt(p)) for p in produkte if not p.ist_gratis()]
    im_angebot = [(p, r) for p, r in im_angebot if r > 0 and (medien is None or hat_medien(p.slug, medien))]
    if len(im_angebot) < ANZAHL:
        return []
    return sorted(im_angebot, key=lambda x: (-x[1], x[0].slug))[:ANZAHL]


def fotos_waehlen(bilder: list[Path], anzahl: int = BILDER_JE_ARTIKEL) -> list[Path]:
    """Hauptbild plus die nächsten Fotos der Store API in Reihenfolge; Datenblätter und Programmvorschauen fallen weg."""
    from .render import ist_datenblatt, ist_vorschau
    gewaehlt = []
    for pfad in bilder:
        with Image.open(pfad) as bild:
            if gewaehlt and (ist_datenblatt(bild) or ist_vorschau(bild)):
                continue
            gewaehlt.append(pfad)
        if len(gewaehlt) == anzahl:
            break
    return gewaehlt


def ist_variante(p: Produkt) -> bool:
    """Variantenartikel: Preise der Store API sind die niedrigsten, der Rabatt kann je Variante abweichen („up to“)."""
    return p.roh.get("type") == "variable"


def signatur(produkte: list[Produkt]) -> str:
    """Fingerabdruck aller Angebotsartikel mit Rabatt: ändert er sich, gibt es neue Angebote (n8n vergleicht damit)."""
    teile = sorted(f"{p.slug}:{prozent_rabatt(p)}" for p in produkte if prozent_rabatt(p) > 0 and not p.ist_gratis())
    return hashlib.sha256("|".join(teile).encode()).hexdigest()[:16]


class Schriften:
    def __init__(self, stil: dict, ordner: Path):
        s = stil.get("schrift", {})
        def pfad(*kandidaten):
            return next((str(k) for k in kandidaten if k and Path(k).exists()), s.get("ersatz"))
        self.fett = pfad(s.get("fett"))
        self.halb = pfad(s.get("halbfett"), self.fett)
        self.schreib = pfad(ordner / s.get("schreib", ""), self.fett)

    def f(self, art: str, groesse: int) -> ImageFont.FreeTypeFont:
        return ImageFont.truetype(getattr(self, art), groesse)


def kennzeilen(k: dict | None) -> list[str]:
    """Stiche, Farben und Sprungstiche als drei Zeilen (aus sticksim.kennzahlen_text); ohne Stickdatei keine."""
    if not k:
        return []
    from .sticksim import kennzahlen_text
    return kennzahlen_text(k).split(" · ")


def umbrechen(text: str, font, breite: int, max_zeilen: int = 2) -> list[str]:
    zeilen, aktuell = [], ""
    for wort in text.split():
        probe = f"{aktuell} {wort}".strip()
        if font.getlength(probe) <= breite or not aktuell:
            aktuell = probe
        else:
            zeilen.append(aktuell)
            aktuell = wort
    zeilen.append(aktuell)
    if len(zeilen) > max_zeilen or any(font.getlength(z) > breite for z in zeilen):
        raise ValueError(f"Name passt nicht auf {max_zeilen} Zeilen: {text!r}")
    return zeilen


def _mitte(d: ImageDraw.ImageDraw, text: str, font, y: int, fill, mitte_x: int = B // 2) -> None:
    d.text((mitte_x - font.getlength(text) / 2, y), text, font=font, fill=fill)


def _alpha(ebene: Image.Image, a: float) -> Image.Image:
    a = max(0.0, min(1.0, a))
    if a >= 1:
        return ebene
    r, g, b, al = ebene.split()
    return Image.merge("RGBA", (r, g, b, al.point(lambda v: int(v * a))))


class Video:
    def __init__(self, angebote: list[Angebot], stil: dict, stil_ordner: Path):
        self.an, self.stil = angebote, stil
        self.c = {k: farbe(v) for k, v in stil["farben"].items()}
        self.sf = Schriften(stil, stil_ordner)
        logo = stil_ordner / stil.get("logo", "logo.png")
        self.logo = Image.open(logo).convert("RGBA") if logo.exists() else None
        self.fotos = [[quadrat(Image.open(b).convert("RGB"), 1500) for b in a.bilder[:BILDER_JE_ARTIKEL]] for a in angebote]
        maske = Image.linear_gradient("L").resize((B, H)).point(lambda v: max(0, int((v - 70) * 1.7)))
        self.verlauf = Image.new("RGBA", (B, H), (8, 38, 36, 255))
        self.verlauf.putalpha(maske.point(lambda v: min(v, 235)))
        self.kennzeilen = [kennzeilen(a.kennzahlen) for a in angebote]
        self.namen = [umbrechen(a.name, self.sf.f("fett", 64), B - 160 - SICHER_RECHTS // 2) for a in angebote]

    def _logo(self, bild: Image.Image, breite: int, y: int) -> None:
        if self.logo is None:
            return
        h = int(self.logo.height * breite / self.logo.width)
        bild.alpha_composite(self.logo.resize((breite, h), Image.LANCZOS), ((B - breite) // 2, y))

    def intro(self, t: float) -> Image.Image:
        bild = Image.new("RGBA", (B, H), self.c["petrol"])
        e = Image.new("RGBA", (B, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(e)
        _mitte(d, "This week's", self.sf.f("schreib", 110), 760, self.c["text_hell"])
        _mitte(d, "deals", self.sf.f("schreib", 190), 890, self.c["text_hell"])
        _mitte(d, f"{ANZAHL} designs · up to -{max(a.prozent for a in self.an)} %", self.sf.f("halb", 52), 1180,
               self.c["text_hell"])
        bild.alpha_composite(_alpha(e, weich(t / 0.8)))
        l = Image.new("RGBA", (B, H), (0, 0, 0, 0))
        self._logo(l, 520, 420)
        bild.alpha_composite(_alpha(l, weich(t / 0.8)))
        return bild

    def _foto(self, i: int, t: float) -> Image.Image:
        """Bis zu drei Fotos nacheinander, weich überblendet; jedes zoomt hinein und schwenkt dabei seitlich."""
        fotos = self.fotos[i]
        n = len(fotos)
        seg = T_ARTIKEL / n
        starts = [max(0.0, j * seg - UEBERBLENDEN) if j else 0.0 for j in range(n)]
        enden = [(j + 1) * seg if j < n - 1 else T_ARTIKEL for j in range(n)]

        def bild_j(j: int) -> Image.Image:
            p = (t - starts[j]) / (enden[j] - starts[j])
            return kamera_hoch(fotos[j], max(0.0, min(1.0, p)), (B, H), BEWEGUNGEN[j % len(BEWEGUNGEN)])

        j = next((k for k in range(n) if t < enden[k] or k == n - 1), n - 1)
        if j < n - 1 and t >= starts[j + 1]:
            return Image.blend(bild_j(j), bild_j(j + 1), weich((t - starts[j + 1]) / (enden[j] - starts[j + 1])))
        return bild_j(j)

    def artikel(self, i: int, t: float) -> Image.Image:
        """Foto füllt das ganze Format; unten Name und Kennzahlen (Stiche, Farben, Sprungstiche), oben links der Rabatt."""
        a = self.an[i]
        bild = self._foto(i, t).convert("RGBA")
        bild.alpha_composite(self.verlauf)
        ebene = Image.new("RGBA", (B, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ebene)
        # Rabattmarke oben links (rechts bleibt frei, dort verdeckt die Oberfläche)
        p = weich((t - 0.4) / 0.5)
        if p > 0:
            r = int(140 * (0.6 + 0.4 * p) * (1 + 0.04 * (1 - abs(((t * 1.2) % 2) - 1))))
            mx, my = 70 + 140, SICHER_OBEN + 70 + 140
            d.ellipse((mx - r, my - r, mx + r, my + r), fill=self.c["herz"], outline=(255, 255, 255, 255), width=8)
            f = self.sf.f("fett", 88)
            text = f"-{a.prozent}%"
            if a.bis_prozent:
                kl = self.sf.f("halb", 36)
                d.text((mx - kl.getlength("up to") / 2, my - 78), "up to", font=kl, fill=(255, 255, 255, 255))
                d.text((mx - f.getlength(text) / 2, my - 38), text, font=f, fill=(255, 255, 255, 255))
            else:
                d.text((mx - f.getlength(text) / 2, my - 50), text, font=f, fill=(255, 255, 255, 255))
        # Name, höchstens zwei Zeilen, unten linksbündig
        fn = self.sf.f("fett", 64)
        n = weich((t - 0.3) / 0.6)
        zeilen = self.namen[i]
        ya = 1130 - (len(zeilen) - 1) * 80
        for k, zeile in enumerate(zeilen):
            d.text((70, ya + k * 80 + int((1 - n) * 30)), zeile, font=fn, fill=(255, 255, 255, int(255 * n)))
        # Kennzahlen aus der Stickdatei als Plaketten
        fk = self.sf.f("halb", 46)
        for k, zeile in enumerate(self.kennzeilen[i]):
            q = weich((t - 0.9 - 0.25 * k) / 0.4)
            if q <= 0:
                continue
            y = 1290 + k * 78 + int((1 - q) * 24)
            br = int(fk.getlength(zeile)) + 56
            pl = Image.new("RGBA", (B, H), (0, 0, 0, 0))
            dp = ImageDraw.Draw(pl)
            dp.rounded_rectangle((70, y, 70 + br, y + 64), 32, fill=(255, 255, 255, 235))
            dp.ellipse((90, y + 22, 110, y + 42), fill=self.c["herz"])
            dp.text((124, y + 8), zeile, font=fk, fill=self.c["petrol"])
            ebene.alpha_composite(_alpha(pl, q))
        bild.alpha_composite(ebene)
        return bild

    def _ausschnitt(self, e: float, bew: tuple) -> tuple:
        z0, z1, (x0, y0), (x1, y1) = bew
        e = weich(e)
        z = z0 + (z1 - z0) * e
        seite = 1500 / z
        frei = 1500 - seite
        cx, cy = (x0 + (x1 - x0) * e) * frei, (y0 + (y1 - y0) * e) * frei
        return (cx, cy, cx + seite, cy + seite)

    def ende(self, t: float) -> Image.Image:
        bild = Image.new("RGBA", (B, H), self.c["hintergrund_ende"])
        kante, luecke, x0, y0 = 420, 30, 50, SICHER_OBEN + 40
        for i, a in enumerate(self.an):
            sp, ze = i % 2, i // 2
            p = weich((t - 0.15 * i) / 0.5)
            kachel = self.fotos[i][0].resize((kante, kante), Image.BILINEAR)
            m = Image.new("L", (kante, kante), 0)
            ImageDraw.Draw(m).rounded_rectangle((0, 0, kante - 1, kante - 1), 28, fill=255)
            e = Image.new("RGBA", (B, H), (0, 0, 0, 0))
            x, y = x0 + sp * (kante + luecke), y0 + ze * (kante + luecke) + int((1 - p) * 40)
            e.paste(kachel, (x, y), m)
            d = ImageDraw.Draw(e)
            f = self.sf.f("fett", 46)
            text = f"-{a.prozent}%"
            br = int(f.getlength(text)) + 40
            d.rounded_rectangle((x + 14, y + 14, x + 14 + br, y + 80), 30, fill=self.c["herz"])
            d.text((x + 34, y + 20), text, font=f, fill=(255, 255, 255, 255))
            bild.alpha_composite(_alpha(e, p))
        e = Image.new("RGBA", (B, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(e)
        mitte = (B - SICHER_RECHTS // 2) // 2
        _mitte(d, "Valid until Sunday", self.sf.f("halb", 52), 1175, self.c["petrol"], mitte)
        bild.alpha_composite(_alpha(e, weich((t - 0.8) / 0.5)))
        l = Image.new("RGBA", (B, H), (0, 0, 0, 0))
        self._logo(l, 420, 1270)
        d = ImageDraw.Draw(l)
        _mitte(d, self.stil["domain"], self.sf.f("fett", 56), 1270 + int(420 * (self.logo.height / self.logo.width)) + 30
               if self.logo else 1300, self.c["petrol"])
        bild.alpha_composite(_alpha(l, weich((t - 1.2) / 0.5)))
        return bild

    def bild(self, sek: float) -> Image.Image:
        if sek < T_INTRO:
            return self.intro(sek)
        i = int((sek - T_INTRO) // T_ARTIKEL)
        if i < ANZAHL:
            neu = self.artikel(i, sek - T_INTRO - i * T_ARTIKEL)
            if i > 0 and sek - T_INTRO - i * T_ARTIKEL < 0.6:     # weiche Blende vom vorigen Artikel
                alt = self.artikel(i - 1, T_ARTIKEL)
                return Image.blend(alt, neu, weich((sek - T_INTRO - i * T_ARTIKEL) / 0.6))
            return neu
        return self.ende(sek - T_INTRO - ANZAHL * T_ARTIKEL)


def rendern(angebote: list[Angebot], ziel: Path, shop: str = "elvesideas") -> Path:
    if len(angebote) != ANZAHL:
        raise ValueError(f"genau {ANZAHL} Artikel nötig, nicht {len(angebote)}")
    stil_ordner = WURZEL / "stil" / shop
    stil = yaml.safe_load((stil_ordner / "stil.yml").read_text(encoding="utf-8"))
    v = Video(angebote, stil, stil_ordner)
    ziel.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{B}x{H}", "-r", str(FPS), "-i", "-",
           "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000", "-t", str(GESAMT),
           # Meta-Vorgaben für Reels: Closed GOP von 2 s, feste Bildrate, AAC stereo 48 kHz (hier stumm, Clemens 22.12.2026)
           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
           "-g", str(2 * FPS), "-keyint_min", str(2 * FPS), "-sc_threshold", "0", "-flags", "+cgop",
           "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2",
           "-movflags", "+faststart", "-metadata", f"title=Weekly deals – {stil.get('marke', shop)}",
           str(ziel)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for n in range(int(GESAMT * FPS)):
        p.stdin.write(v.bild(n / FPS).convert("RGB").tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise RuntimeError("ffmpeg fehlgeschlagen")
    return ziel


def main() -> int:
    ap = argparse.ArgumentParser(description="Wochenangebote-Video (Plan: docs/facebook-wochenangebote.md)")
    ap.add_argument("--shop", default="elvesideas")
    ap.add_argument("--ausgabe", default="ausgabe/wochenangebote.mp4")
    ap.add_argument("--muster", action="store_true", help="Probevideo aus den öffentlichen Testartikeln mit erfundenen Rabatten")
    a = ap.parse_args()
    if not a.muster:
        print("Ohne --muster fehlt noch die Anbindung an die Store API (Dienst/n8n).", file=sys.stderr)
        return 2
    bsp = WURZEL / "beispiele"
    # Kennzahlen erfunden (die Stickdateien liegen nie im Repo); im Betrieb aus sticksim.kennzahlen(medien/<slug>/stick.*)
    def fotos(ordner: str, *namen: str) -> list[Path]:
        return [bsp / ordner / "bilder" / n for n in namen]
    muster = [("Freshly hatched chick", 30, fotos("freshly-hatched-chick", "01-18744.jpg", "02-18746.jpg", "03-18745.jpg"),
               {"stiche": 11776, "farben": 10, "spruenge": 0, "schnitte": 0}),
              ("Bread and croissant", 25, fotos("bread-and-croissant", "01-856.jpg", "03-871.jpg", "04-869.jpg"),
               {"stiche": 49312, "farben": 13, "spruenge": 2, "schnitte": 1}),
              ("Vegetable set", 40, fotos("vegetable-set1", "01-13565.jpg", "02-13530.jpg", "03-13538.jpg"),
               {"stiche": 8420, "farben": 7, "spruenge": 0, "schnitte": 0}),
              ("Sample design with a long name", 20, fotos("bread-and-croissant", "05-873.jpg", "06-874.jpg", "07-875.jpg"),
               {"stiche": 23950, "farben": 1, "spruenge": 4, "schnitte": 0})]
    liste = [Angebot(n, r, bl, kennzahlen=k) for n, r, bl, k in sorted(muster, key=lambda m: -m[1])]
    print(rendern(liste, Path(a.ausgabe), a.shop))
    return 0


if __name__ == "__main__":
    sys.exit(main())
