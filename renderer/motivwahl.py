"""Motiv und Drehung für die Sticksimulation: Vorschlag aus dem Vergleich mit den Produktfotos (Phase 5).

Aufruf (auf dem Server, liest nur, schreibt nur in --ausgabe):
  python -m renderer.motivwahl <liste.json> <originale> --ausgabe <ordner> [--auftraege auftraege/elvesideas]

<liste.json>: Ergebnis von renderer.zuordnung (`stickdatei_wahl` und `artikel[slug].bilder`).
<originale>: Wurzel der Originale (wie bei renderer.zuordnung).

Je Artikel mit Stickdatei-ZIP werden alle Motive der gewählten ZIP in 0/90/180/270 Grad mit bis zu MAX_FOTOS
Originalfotos verglichen:
- Form: Umriss des Motivs gegen den Vordergrund des Fotos (Pixel, die sich deutlich von der Randfarbe abheben),
  beide auf ein Quadrat normiert, Überdeckung (IoU).
- Farbe: Garnfarben (nach Stichlänge gewichtet) gegen die Farben des Vordergrunds, grobe Histogramme.
Der beste Wert über alle Fotos zählt. Ergebnis: motivwahl.md, motivwahl.json und je Artikel ein Kontaktbogen
(bogen/<slug>.jpg: Foto und die besten Kandidaten) zum Nachsehen. Die Bögen zeigen die Stickmotive (bezahltes
Produkt): sie bleiben auf dem Server und kommen nicht ins Repo.

Ein fester Eintrag in auftraege/<shop>/<slug>.yml (`stick_motiv`, `stick_drehen`) gilt vor dem Vorschlag.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass, field
from functools import lru_cache
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFont

from .sticksim import Sticksimulation, motive, stiche

N = 64                     # Kantenlänge der normierten Masken
DREHUNGEN = (0, 90, 180, 270)
MAX_FOTOS = 6
GEWICHT_FORM = 0.65        # Rest: Farbe
UNSICHER_ABSTAND = 0.05    # so knapp hinter dem Besten ist ein anderer Kandidat ernst zu nehmen
GLEICHE_FORM = 0.8         # IoU, ab der zwei Kandidaten praktisch gleich aussehen (symmetrische Motive)


@dataclass
class Kandidat:
    motiv: str
    drehen: int
    form: float
    farbe: float
    gesamt: float
    foto: str = ""


@dataclass
class Vorschlag:
    motiv: str
    drehen: int
    gesamt: float
    sicher: bool
    fest: bool = False
    grund: str = ""
    kandidaten: list[Kandidat] = field(default_factory=list)


# ---------------------------------------------------------------- Masken und Farben

def _normiert(maske: np.ndarray) -> np.ndarray:
    """Schneidet auf den Inhalt zu und setzt ihn mit gleichem Seitenverhältnis mittig in ein N×N-Quadrat."""
    zeilen, spalten = np.where(maske)
    if not len(zeilen):
        return np.zeros((N, N), bool)
    teil = maske[zeilen.min():zeilen.max() + 1, spalten.min():spalten.max() + 1]
    h, b = teil.shape
    s = N / max(h, b)
    nh, nb = max(1, round(h * s)), max(1, round(b * s))
    klein = np.asarray(Image.fromarray(teil.astype(np.uint8) * 255).resize((nb, nh), Image.BILINEAR)) > 96
    ergebnis = np.zeros((N, N), bool)
    y, x = (N - nh) // 2, (N - nb) // 2
    ergebnis[y:y + nh, x:x + nb] = klein
    return ergebnis


def _dehnen(m: np.ndarray) -> np.ndarray:
    """3×3-Dilatation: kleine Verschiebungen sollen die Überdeckung nicht zerstören."""
    p = np.pad(m, 1)
    return np.max([p[dy:dy + m.shape[0], dx:dx + m.shape[1]] for dy in range(3) for dx in range(3)], axis=0)


def _iou(a: np.ndarray, b: np.ndarray) -> float:
    a, b = _dehnen(a), _dehnen(b)
    vereinigt = np.logical_or(a, b).sum()
    return float(np.logical_and(a, b).sum() / vereinigt) if vereinigt else 0.0


def _histogramm(farben: np.ndarray, gewichte: np.ndarray | None = None) -> np.ndarray:
    """Grobes RGB-Histogramm (4 Stufen je Kanal), Summe 1."""
    idx = (farben[:, 0] // 64) * 16 + (farben[:, 1] // 64) * 4 + farben[:, 2] // 64
    h = np.bincount(idx.astype(int), weights=gewichte, minlength=64).astype(float)
    return h / h.sum() if h.sum() else h


def motiv_merkmale(st: list) -> tuple[np.ndarray, np.ndarray]:
    """Maske (N×N) und Farbhistogramm eines Motivs aus seinen Stichen."""
    xs = [p[0] for s in st for p in s[:2]]
    ys = [p[1] for s in st for p in s[:2]]
    gross = 4 * N
    faktor = (gross - 4) / max(max(xs) - min(xs), max(ys) - min(ys), 1)
    x0, y0 = min(xs), min(ys)
    bild = Image.new("L", (gross, gross))
    d = ImageDraw.Draw(bild)
    breite = max(2, int(3.6 * faktor) + 1)
    for a, b, _ in st:
        d.line([(2 + (a[0] - x0) * faktor, 2 + (a[1] - y0) * faktor),
                (2 + (b[0] - x0) * faktor, 2 + (b[1] - y0) * faktor)], fill=255, width=breite)
    maske = _normiert(np.asarray(bild) > 0)
    farben = np.array([f for _, _, f in st], dtype=int)
    laengen = np.array([((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5 + 1 for a, b, _ in st])
    return maske, _histogramm(farben, laengen)


def _otsu(werte: np.ndarray) -> float:
    h, kanten = np.histogram(werte, bins=64)
    mitte = (kanten[:-1] + kanten[1:]) / 2
    w0 = np.cumsum(h)
    w1 = w0[-1] - w0
    m0 = np.cumsum(h * mitte) / np.maximum(w0, 1)
    m1 = (np.sum(h * mitte) - np.cumsum(h * mitte)) / np.maximum(w1, 1)
    return float(mitte[np.argmax(w0 * w1 * (m0 - m1) ** 2)])


def foto_merkmale(bild: Image.Image) -> tuple[np.ndarray, np.ndarray]:
    """Maske (N×N) und Farbhistogramm des Vordergrunds eines Produktfotos.

    Vordergrund = Pixel, die deutlich von der Randfarbe (Median des Bildrands) abweichen; die Schwelle wählt Otsu,
    mindestens 40. Vereinzelte Ausreißer am Rand schneidet der Zuschnitt auf 1. bis 99. Perzentil ab."""
    bild = bild.convert("RGB")
    bild.thumbnail((192, 192))
    a = np.asarray(bild).astype(int)
    rand = np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)])
    hg = np.median(rand, axis=0)
    abstand = np.sqrt(((a - hg) ** 2).sum(axis=2))
    maske = abstand > max(40.0, _otsu(abstand))
    zeilen, spalten = np.where(maske)
    if len(zeilen) < 20:
        return np.zeros((N, N), bool), np.zeros(64)
    y0, y1 = np.percentile(zeilen, [1, 99]).astype(int)
    x0, x1 = np.percentile(spalten, [1, 99]).astype(int)
    zugeschnitten = np.zeros_like(maske)
    zugeschnitten[y0:y1 + 1, x0:x1 + 1] = maske[y0:y1 + 1, x0:x1 + 1]
    return _normiert(zugeschnitten), _histogramm(a[zugeschnitten])


# ---------------------------------------------------------------- Bewertung

def _foto_laden(pfad: Path) -> Image.Image | None:
    try:
        bild = Image.open(pfad)
        bild.draft("RGB", (384, 384))            # JPEG verkleinert lesen: schnell auch bei 20 MP
        return bild.convert("RGB")
    except Exception:                            # HEIC, beschädigt: dieses Foto überspringen
        return None


def bewerten(zip_pfad: Path, fotos: list[Path]) -> list[Kandidat]:
    """Alle (Motiv, Drehung) gegen alle Fotos, bester Wert je Kandidat, absteigend sortiert."""
    merkmale = []
    for f in fotos:
        bild = _foto_laden(f)
        if bild is not None:
            m, h = foto_merkmale(bild)
            if m.any():
                merkmale.append((f, m, h))
    kandidaten = []
    for motiv in motive(zip_pfad):
        try:
            st0 = stiche(zip_pfad, motiv)
        except Exception:                        # Motiv nicht lesbar: nicht anbieten
            continue
        for drehen in DREHUNGEN:
            st = [((a[0], a[1]), (b[0], b[1]), f) for a, b, f in st0]
            for _ in range(drehen // 90):
                st = [((a[1], -a[0]), (b[1], -b[0]), f) for a, b, f in st]
            m_maske, m_hist = motiv_merkmale(st)
            bester = Kandidat(motiv, drehen, 0.0, 0.0, 0.0)
            for f, f_maske, f_hist in merkmale:
                form = _iou(m_maske, f_maske)
                farbe = float(np.minimum(m_hist, f_hist).sum())
                gesamt = GEWICHT_FORM * form + (1 - GEWICHT_FORM) * farbe
                if gesamt > bester.gesamt:
                    bester = Kandidat(motiv, drehen, round(form, 3), round(farbe, 3), round(gesamt, 3), f.name)
            kandidaten.append(bester)
    kandidaten.sort(key=lambda k: (-k.gesamt, k.motiv, k.drehen))
    return kandidaten


@lru_cache(maxsize=64)
def _maske(zip_pfad: Path, motiv: str, drehen: int) -> np.ndarray:
    return motiv_merkmale(stiche(zip_pfad, motiv, drehen))[0]


def _gleich_aussehend(zip_pfad: Path, a: Kandidat, b: Kandidat) -> bool:
    if a.motiv != b.motiv:
        return False
    return _iou(_maske(zip_pfad, a.motiv, a.drehen), _maske(zip_pfad, b.motiv, b.drehen)) >= GLEICHE_FORM


def vorschlagen(zip_pfad: Path, fotos: list[Path], fest: dict | None = None) -> Vorschlag:
    kandidaten = bewerten(zip_pfad, fotos)
    if fest and (fest.get("stick_motiv") or fest.get("stick_drehen") is not None):
        motiv = fest.get("stick_motiv") or (kandidaten[0].motiv if kandidaten else motive(zip_pfad)[0])
        return Vorschlag(motiv, int(fest.get("stick_drehen") or 0), 0.0, True, fest=True,
                         grund="fest in auftraege", kandidaten=kandidaten[:4])
    if not kandidaten:
        raise ValueError(f"kein lesbares Motiv in {zip_pfad.name}")
    bester = kandidaten[0]
    if not any(k.gesamt > 0 for k in kandidaten):
        return Vorschlag(bester.motiv, 0, 0.0, False, grund="kein brauchbares Foto", kandidaten=kandidaten[:4])
    knapp = [k for k in kandidaten[1:] if bester.gesamt - k.gesamt < UNSICHER_ABSTAND
             and not _gleich_aussehend(zip_pfad, bester, k)]
    verschieden: list[Kandidat] = []        # für den Bogen: gleich aussehende Drehungen nur einmal
    for k in kandidaten:
        if len(verschieden) == 4:
            break
        if not any(_gleich_aussehend(zip_pfad, j, k) for j in verschieden):
            verschieden.append(k)
    grund = ""
    if knapp:
        grund = "knapp: " + ", ".join(f"{k.motiv} {k.drehen}° ({k.gesamt:.2f})" for k in knapp[:3])
    return Vorschlag(bester.motiv, bester.drehen, bester.gesamt, not knapp, grund=grund, kandidaten=verschieden)


# ---------------------------------------------------------------- Kontaktbogen und Aufruf

def bogen(zip_pfad: Path, foto: Path | None, vorschlag: Vorschlag, ziel: Path, kante: int = 300) -> None:
    """Foto links, daneben die besten Kandidaten (fertig gestickt), darunter Motiv, Drehung und Punkte."""
    schrift = ImageFont.load_default(size=15)
    kandidaten = vorschlag.kandidaten or [Kandidat(vorschlag.motiv, vorschlag.drehen, 0, 0, 0)]
    if vorschlag.fest and not any(k.motiv == vorschlag.motiv and k.drehen == vorschlag.drehen for k in kandidaten):
        kandidaten = [Kandidat(vorschlag.motiv, vorschlag.drehen, 0, 0, 0)] + kandidaten[:3]
    bogen_bild = Image.new("RGB", ((len(kandidaten) + 1) * (kante + 10) + 10, kante + 70), "white")
    d = ImageDraw.Draw(bogen_bild)
    bild = _foto_laden(foto) if foto else None
    if bild is not None:
        bild.thumbnail((kante, kante))
        bogen_bild.paste(bild, (10, 10))
        d.text((10, kante + 18), f"Foto: {foto.name}"[:40], fill="black", font=schrift)
    for i, k in enumerate(kandidaten, 1):
        try:
            sim = Sticksimulation(zip_pfad, Image.new("RGB", (8, 8), (250, 248, 242)), kante=kante, rand=0.05,
                                  drehen=k.drehen, motiv=k.motiv)
            bogen_bild.paste(sim.bild(1.0, nadel=False), (10 + i * (kante + 10), 10))
        except Exception as fehler:              # Kandidat nicht darstellbar: Hinweis statt Bild
            d.text((10 + i * (kante + 10), 20), f"nicht lesbar: {fehler}"[:40], fill="red", font=schrift)
        gewaehlt = k.motiv == vorschlag.motiv and k.drehen == vorschlag.drehen
        farbe = (0, 110, 60) if gewaehlt else (60, 60, 60)
        x = 10 + i * (kante + 10)
        d.text((x, kante + 18), Path(k.motiv).name[:36], fill=farbe, font=schrift)
        d.text((x, kante + 40), f"{k.drehen}°  Punkte {k.gesamt:.2f}" + ("  = Vorschlag" if gewaehlt else ""),
               fill=farbe, font=schrift)
    ziel.parent.mkdir(parents=True, exist_ok=True)
    bogen_bild.save(ziel, quality=85)


KEINE_FOTOS = ("facebook", "etsy", "pinterest", "weiss")   # Werbegrafiken und Freisteller, keine Produktfotos


def fotos_waehlen(bilder: list[str], n: int = MAX_FOTOS) -> list[str]:
    """Bis zu n Fotos des Artikels für den Vergleich: aus dem obersten Ordner, gleichmäßig über die Liste verteilt.

    Die Liste ist nach Pfad sortiert; die ersten n wären oft Detailfotos aus Unterordnern (bei Sets Fotos eines
    einzelnen Motivs) und fänden nie die Gesamtaufnahmen. Unterordner und Werbegrafiken kommen nur zum Zug,
    wenn der oberste Ordner zu wenig hergibt."""
    def gut(b: str) -> bool:
        return not any(k in Path(b).stem.lower() for k in KEINE_FOTOS)
    flach = [b for b in bilder if gut(b)]
    if not flach:
        return bilder[:n]
    oben = min(len(Path(b).parts) for b in flach)
    erste = [b for b in flach if len(Path(b).parts) == oben]
    rest = [b for b in flach if len(Path(b).parts) != oben]
    wahl = erste if len(erste) >= n else erste + rest
    if len(wahl) <= n:
        return wahl
    return [wahl[int(i * len(wahl) / n)] for i in range(n)]


def _fest(auftraege: Path | None, slug: str) -> dict:
    if auftraege is None:
        return {}
    datei = auftraege / f"{slug}.yml"
    return (yaml.safe_load(datei.read_text(encoding="utf-8")) or {}) if datei.is_file() else {}


def bericht(ergebnis: dict[str, dict]) -> str:
    unsicher = [s for s, v in ergebnis.items() if not v.get("sicher")]
    mehrere = [s for s, v in ergebnis.items() if v.get("motive", 1) > 1]
    gedreht = [s for s, v in ergebnis.items() if v.get("drehen")]
    z = ["# Motivwahl für die Sticksimulation", "",
         f"- Artikel: {len(ergebnis)}, davon mit mehreren Motiven in der ZIP: {len(mehrere)}, "
         f"gedreht: {len(gedreht)}, bitte ansehen: {len(unsicher)}", "",
         "| Artikel | Motiv | Drehung | Punkte | Motive in der ZIP | Hinweis |", "|---|---|---|---|---|---|"]
    for slug, v in sorted(ergebnis.items(), key=lambda e: (e[1].get("sicher", False), e[0])):
        hinweis = v.get("fehler") or v.get("grund") or ""
        if v.get("fest"):
            hinweis = "fest"
        elif not v.get("sicher"):
            hinweis = "**ansehen** " + hinweis
        z.append(f"| {slug} | {Path(v.get('motiv', '')).name} | {v.get('drehen', '')} | {v.get('gesamt', '')} | "
                 f"{v.get('motive', '')} | {hinweis} |")
    z += ["", "Korrektur je Artikel in `auftraege/<shop>/<slug>.yml`: `stick_motiv: <Motiv>` und/oder `stick_drehen: 90`."]
    return "\n".join(z) + "\n"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("liste", type=Path, help="JSON von renderer.zuordnung")
    p.add_argument("originale", type=Path)
    p.add_argument("--ausgabe", type=Path, required=True)
    p.add_argument("--auftraege", type=Path, help="Ordner mit <slug>.yml (stick_motiv, stick_drehen)")
    p.add_argument("--nur", help="nur diese Artikel (Slugs, mit Komma getrennt)")
    p.add_argument("--ohne-bogen", action="store_true")
    a = p.parse_args(argv)
    from .zuordnung import liste_laden
    liste = liste_laden(a.liste)
    nur = set(a.nur.split(",")) if a.nur else None
    ergebnis: dict[str, dict] = {}
    from .zuordnung import gewaehlte_zip
    auswahl = [s for s in sorted(set(liste.get("stickdatei_wahl", {})) | set(liste.get("stickdateien", {}))
                                     | set(liste.get("download_wahl", {})))
               if not nur or s in nur]
    for nr, slug in enumerate(auswahl, 1):
        print(f"[{nr}/{len(auswahl)}] {slug} …", file=sys.stderr, flush=True)
        fest = _fest(a.auftraege, slug)
        zip_rel = gewaehlte_zip(liste, slug, a.originale, fest.get("stick_zip"))
        if not zip_rel:                                          # kein_video oder keine ZIP: nichts zu wählen
            continue
        zip_pfad = a.originale / zip_rel
        ohne = set(fest.get("ohne_zusatz") or [])                # Ordner oder Dateien, die nicht zum Artikel gehören
        bilder = [b for b in liste.get("artikel", {}).get(slug, {}).get("bilder", []) if not ohne & set(Path(b).parts)]
        from .namen import eigene_pfade                          # Fotos aus Ordnern mit fremder Nummer oder ALT fallen weg
        bilder = eigene_pfade(bilder, liste.get("artikel", {}).get(slug, {}).get("nummern", []), slug)
        fotos = [a.originale / b for b in fotos_waehlen(bilder)]
        try:
            v = vorschlagen(zip_pfad, fotos, fest)
        except Exception as fehler:
            ergebnis[slug] = {"zip": zip_rel, "sicher": False, "fehler": f"Fehler: {fehler}"}
            print(f"FEHLER {slug}: {fehler}", file=sys.stderr)
            continue
        eintrag = asdict(v) | {"zip": zip_rel, "motive": len(motive(zip_pfad))}
        ergebnis[slug] = eintrag
        if not a.ohne_bogen:
            bestes_foto = next((f for f in fotos if v.kandidaten and f.name == v.kandidaten[0].foto),
                               fotos[0] if fotos else None)
            bogen(zip_pfad, bestes_foto, v, a.ausgabe / "bogen" / f"{slug}.jpg")
        print(f"{'OK   ' if v.sicher else 'PRÜFEN'} {slug}: {Path(v.motiv).name} {v.drehen}° ({v.gesamt:.2f})", flush=True)
    a.ausgabe.mkdir(parents=True, exist_ok=True)
    (a.ausgabe / "motivwahl.json").write_text(json.dumps(ergebnis, indent=1, ensure_ascii=False), encoding="utf-8")
    (a.ausgabe / "motivwahl.md").write_text(bericht(ergebnis), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
