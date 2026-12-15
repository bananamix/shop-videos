"""Zusätzliche Originalfotos: Bilder, die im Shop fehlen, für das Video finden (Phase 5).

Aufruf (liest nur, schreibt nur in --ausgabe und --cache):
  python -m renderer.zusatzbilder <liste.json> <originale> <artikelverzeichnis> --ausgabe <ordner> [--cache <ordner>]

<liste.json>: Ergebnis von renderer.zuordnung (`artikel[slug].bilder`).
<artikelverzeichnis>: je Artikel `<slug>/produkt.json`; die Shopbilder liegen in `<slug>/bilder/` (wie beispiele/)
oder werden aus den Adressen in produkt.json nach --cache geladen.

Die Shopbilder sind meist 1:1-Ausschnitte der Originale (Clemens, 12.12.2026). Ein Original gilt deshalb als schon
im Shop, wenn eines der Shopbilder ein quadratischer Ausschnitt davon ist (normierte Kreuzkorrelation, unabhängig von
Größe, Lage, Helligkeit und Kontrast). Zusätzlich sind die übrigen Originale, ohne
- Datenblätter (viel reinweißer Hintergrund, wie in renderer.render),
- zu kleine Bilder (kurze Seite unter MIN_KANTE),
- Bilder, die einem anderen Zusatzbild oder dem Shop zu sehr gleichen (gleiche Aufnahme, anderer Ausschnitt).
Davon kommt nur ein Teil ins Video (`anzahl_zusatz`): höchstens MAX_ZUSATZ, bei wenigen Kandidaten die Hälfte, die
schärfsten und möglichst verschiedenen zuerst.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import urllib.request
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

S = 64                       # Kante der Vorlage beim Vergleich (Pixel)
ANTEILE = tuple(round(1.0 - 0.05 * i, 2) for i in range(16))     # Ausschnittgröße als Anteil der kurzen Seite: 1,0 … 0,25
BEKANNT = 0.85               # ab dieser Korrelation ist das Shopbild ein Ausschnitt des Originals
GLEICH = 0.90                # ab dieser Korrelation (ganzes Bild, klein) zeigen zwei Bilder dieselbe Aufnahme
MIN_KANTE = 700
MAX_ZUSATZ = 3
WERBUNG = ("facebook", "etsy", "pinterest", "insta")   # Werbegrafiken (Text, Rahmen), keine Produktfotos
AEHNLICH = 0.65             # Zusatzbild, das einem Shopbild oder einem gewählten Zusatzbild so ähnelt, entfällt (cheerful-kites 13.12.2026: gleiches Motiv anderer Winkel 0,68, verschiedene Fotos 0,33 bis 0,54)
UEBERLAPP = 0.5              # Original und anderes Bild: gleiche Szene, wenn ein Ausschnitt dieser Größe passt


def _grau(bild: Image.Image) -> np.ndarray:
    return np.asarray(ImageOps.exif_transpose(bild).convert("L"), dtype=np.float64)


def _klein(bild: Image.Image, laenge: int) -> np.ndarray:
    """Graustufen, längste Seite auf `laenge` Pixel."""
    b = ImageOps.exif_transpose(bild).convert("L")
    b.thumbnail((laenge, laenge), Image.LANCZOS)
    return np.asarray(b, dtype=np.float64)


def _ncc_max(bild: np.ndarray, vorlage: np.ndarray) -> float:
    """Größte normierte Kreuzkorrelation der Vorlage über allen Lagen im Bild (FFT)."""
    h, w = vorlage.shape
    hh, bb = bild.shape
    if hh < h or bb < w:
        return 0.0
    t = vorlage - vorlage.mean()
    tn = math.sqrt(float((t ** 2).sum()))
    if tn < 1e-6:
        return 0.0
    n = h * w
    # Fenstersummen über Integralbilder
    def fenster(a: np.ndarray) -> np.ndarray:
        c = np.pad(a.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        return c[h:, w:] - c[:-h, w:] - c[h:, :-w] + c[:-h, :-w]
    s = fenster(bild)
    s2 = fenster(bild ** 2)
    var = np.maximum(s2 - s * s / n, 0.0)
    form = (hh + h, bb + w)
    kreuz = np.fft.irfft2(np.fft.rfft2(bild, form) * np.conj(np.fft.rfft2(t, form)), form)[:hh - h + 1, :bb - w + 1]
    nenner = np.sqrt(var) * tn
    ok = var > 25.0 * n                                    # Fenster ohne Struktur (Standardabweichung < 5) zählen nicht
    ncc = np.where(ok, kreuz / np.maximum(nenner, 1e-9), 0.0)
    return float(ncc.max())


def ausschnitt_wert(shop: Image.Image, original: Image.Image) -> float:
    """Wie gut ist `shop` ein quadratischer Ausschnitt von `original`? 0…1, ab BEKANNT ja.

    Das Original wird so verkleinert, dass ein Ausschnitt der Größe a·(kurze Seite) genau S Pixel misst, und das
    Shopbild (mittiger Quadratzuschnitt, auf S×S) darübergeschoben. Der beste Wert über alle Größen a zählt."""
    sg = ImageOps.exif_transpose(shop).convert("L")
    m = min(sg.size)
    sg = sg.crop(((sg.width - m) // 2, (sg.height - m) // 2, (sg.width - m) // 2 + m, (sg.height - m) // 2 + m))
    vorlage = np.asarray(sg.resize((S, S), Image.LANCZOS), dtype=np.float64)
    og = ImageOps.exif_transpose(original).convert("L")
    kurz = min(og.size)
    beste = 0.0
    for a in ANTEILE:
        faktor = S / (a * kurz)
        b = og.resize((max(S, round(og.width * faktor)), max(S, round(og.height * faktor))), Image.BILINEAR)
        beste = max(beste, _ncc_max(np.asarray(b, dtype=np.float64), vorlage))
        if beste >= 0.97:
            break
    return round(beste, 3)


def gleiche_aufnahme(a: Image.Image, b: Image.Image) -> float:
    """Zeigen beide Bilder dieselbe Aufnahme (gleicher Maßstab, auch anderer Ausschnitt oder Seitenverhältnis)?

    Fünf Teilstücke (Ecken und Mitte, je 40 % der Kantenlänge) des kleineren Bildes werden im größeren gesucht;
    der beste Wert zählt. Überlappen sich die Bilder zur Hälfte, liegt mindestens ein Teilstück im gemeinsamen Teil.
    Andere Aufnahmen derselben Stickerei (anderer Winkel, anderer Abstand) passen nicht."""
    k1, k2 = _klein(a, 96), _klein(b, 96)
    if k1.size > k2.size:
        k1, k2 = k2, k1
    h, w = k1.shape
    ha, wa = max(8, int(h * 0.4)), max(8, int(w * 0.4))
    beste = 0.0
    for fy, fx in ((0.0, 0.0), (0.6, 0.0), (0.0, 0.6), (0.6, 0.6), (0.3, 0.3)):
        y, x = int(h * fy), int(w * fx)
        beste = max(beste, _ncc_max(k2, k1[y:y + ha, x:x + wa]))
    return round(beste, 3)


def schaerfe(bild: Image.Image) -> float:
    """Streuung der Kantenstärke (Laplace) auf 400 Pixel: höher = schärfer und detailreicher."""
    g = ImageOps.exif_transpose(bild).convert("L")
    g.thumbnail((400, 400), Image.LANCZOS)
    k = np.asarray(g.filter(ImageFilter.FIND_EDGES), dtype=np.float64)
    return float(k.var())


def anzahl_zusatz(n_kandidaten: int) -> int:
    """Ein Teil der zusätzlichen Bilder: die Hälfte (aufgerundet), höchstens MAX_ZUSATZ."""
    return min(MAX_ZUSATZ, (n_kandidaten + 1) // 2)


def auswerten(shop: list[tuple[str, Image.Image]], originale: list[tuple[str, Image.Image]],
              ausschliessen: frozenset[str] = frozenset()) -> dict:
    """Teilt die Originale in schon im Shop / zusätzlich / verworfen und wählt die Zusatzbilder fürs Video.

    shop, originale: Listen aus (Name, Bild). Ergebnis (nur Namen und Zahlen, keine Bilder):
      bekannt:   {original: {"shop": Shopbild, "wert": …}}
      verworfen: {original: Grund}
      zusatz:    gewählte Originale in der Reihenfolge der Verwendung
      kandidaten: alle zusätzlichen Originale (vor der Auswahl)"""
    from .render import ist_datenblatt, ist_vorschau                       # verzögert: render zieht yaml und die Vorlagen nach
    bekannt: dict[str, dict] = {}
    verworfen: dict[str, str] = {}
    kandidaten: list[tuple[str, Image.Image]] = []
    for name, bild in originale:
        if ausschliessen & set(Path(name).parts):                # Dateiname oder Ordnername
            verworfen[name] = "ausgeschlossen (ohne_zusatz)"
            continue
        if any(k in Path(name).stem.lower() for k in WERBUNG):
            verworfen[name] = "Werbegrafik"
            continue
        beste = ("", 0.0)
        for sname, sbild in shop:
            w = ausschnitt_wert(sbild, bild)
            if w > beste[1]:
                beste = (sname, w)
        if beste[1] >= BEKANNT:
            bekannt[name] = {"shop": beste[0], "wert": beste[1]}
        elif min(bild.size) < MIN_KANTE:
            verworfen[name] = f"zu klein ({bild.width}×{bild.height})"
        elif ist_datenblatt(bild):
            verworfen[name] = "Datenblatt"
        elif ist_vorschau(bild):
            verworfen[name] = "Vorschaubild der Stickprogramm-Software"
        else:
            kandidaten.append((name, bild))
    # dieselbe Aufnahme wie ein Shopbild (anderer Ausschnitt, nicht quadratisch) oder wie ein schon gewähltes Zusatzbild
    reihe = sorted(kandidaten, key=lambda k: -schaerfe(k[1]))
    behalten: list[tuple[str, Image.Image]] = []
    for name, bild in reihe:
        if any(Path(bn).parent == Path(name).parent and Path(bn).stem == Path(name).stem for bn, _ in behalten):
            verworfen[name] = "gleiche Aufnahme wie dieselbe Datei in anderem Format"
            continue
        gleich = next((sn for sn, sb in shop if gleiche_aufnahme(bild, sb) >= GLEICH), None)
        if gleich:
            verworfen[name] = f"gleiche Aufnahme wie Shopbild {gleich}"
            continue
        gleich = next((bn for bn, bb in behalten if gleiche_aufnahme(bild, bb) >= GLEICH), None)
        if gleich:
            verworfen[name] = f"gleiche Aufnahme wie {gleich}"
            continue
        behalten.append((name, bild))
    n = anzahl_zusatz(len(behalten))
    return {"bekannt": bekannt, "verworfen": verworfen, "kandidaten": [k[0] for k in behalten],
            "zusatz": _neuestes(behalten, shop, n)}


def _neuestes(behalten: list[tuple[str, Image.Image]], shop: list[tuple[str, Image.Image]], n: int) -> list[str]:
    """Wählt n Bilder, die den Shopbildern (und einander) am wenigsten ähneln: neue Motive, Umgebung, Anwendung
    statt noch eines Nahbilds der Stickerei. Unscharfe Bilder (weniger als 40 % der mittleren Schärfe) scheiden aus.
    Die Ähnlichkeit ist `gleiche_aufnahme`; gleicher Wert wie bei der Gleichheitsprüfung, nur hier als Rangfolge."""
    if n <= 0 or not behalten:
        return []
    scharf = sorted(schaerfe(b) for _, b in behalten)
    grenze = 0.4 * scharf[len(scharf) // 2]
    pool = [(nm, b) for nm, b in behalten if schaerfe(b) >= grenze] or list(behalten)
    aehnlich = {nm: max([gleiche_aufnahme(b, sb) for _, sb in shop] or [0.0]) for nm, b in pool}
    pool = [k for k in pool if aehnlich[k[0]] < AEHNLICH]       # keine Fotos, die einem Shopbild gleichen
    gewaehlt: list[tuple[str, Image.Image]] = []
    while pool and len(gewaehlt) < n:
        def wert(k):
            nm, b = k
            return max([aehnlich[nm]] + [gleiche_aufnahme(b, gb) for _, gb in gewaehlt])
        beste = min(pool, key=lambda k: (wert(k), k[0]))
        if wert(beste) >= AEHNLICH:                     # alle übrigen gleichen einem Gewählten: lieber weniger Bilder
            break
        gewaehlt.append(beste)
        pool.remove(beste)
    return [nm for nm, _ in gewaehlt]


# ---------------------------------------------------------------- Aufruf

def _laden(pfad: Path) -> Image.Image | None:
    try:
        bild = Image.open(pfad)
        bild.draft("RGB", (1600, 1600))                      # JPEG verkleinert lesen
        return bild.convert("RGB")
    except Exception:                                        # HEIC, beschädigt
        return None


def shopbilder(artikel: Path, cache: Path | None) -> list[tuple[str, Image.Image]]:
    """Shopbilder eines Artikels: aus <artikel>/bilder/, sonst nach `cache` geladen (Adressen aus produkt.json)."""
    ordner = artikel / "bilder"
    if not ordner.is_dir() and cache is not None:
        daten = json.loads((artikel / "produkt.json").read_text(encoding="utf-8"))
        ordner = cache / artikel.name
        ordner.mkdir(parents=True, exist_ok=True)
        for b in daten.get("images", []):
            ziel = ordner / f"{b['id']}.img"
            if not ziel.exists() and b.get("src", "").startswith("https://"):
                try:
                    anfrage = urllib.request.Request(b["src"], headers={"Accept": "image/webp,image/*;q=0.8"})
                    ziel.write_bytes(urllib.request.urlopen(anfrage, timeout=60).read())
                except Exception as fehler:
                    print(f"  Shopbild {b['id']} nicht geladen: {fehler}", file=sys.stderr)
    bilder = []
    for f in sorted(ordner.glob("*")) if ordner.is_dir() else []:
        b = _laden(f)
        if b is not None:
            bilder.append((f.name, b))
    return bilder


def bogen(shop: list[tuple[str, Image.Image]], originale: dict[str, Image.Image], erg: dict, ziel: Path,
          kante: int = 180) -> None:
    """Kontaktbogen: oben die Shopbilder, darunter die Originale (grün = Zusatz, grau = schon im Shop, rot = verworfen)."""
    schrift = ImageFont.load_default(size=13)
    zeilen = [[(n, b, (60, 60, 60), "Shop") for n, b in shop]]
    zeile = []
    for name, bild in originale.items():
        if name in erg["zusatz"]:
            zeile.append((name, bild, (0, 130, 70), "ZUSATZ"))
        elif name in erg["bekannt"]:
            zeile.append((name, bild, (130, 130, 130), f"im Shop ({erg['bekannt'][name]['wert']:.2f})"))
        elif name in erg["kandidaten"]:
            zeile.append((name, bild, (200, 140, 0), "Kandidat, nicht gewählt"))
        else:
            zeile.append((name, bild, (190, 40, 40), erg["verworfen"].get(name, "")[:26]))
    zeilen.append(zeile)
    spalten = max(len(z) for z in zeilen) or 1
    sp = min(spalten, 8)
    reihen = sum(math.ceil(len(z) / sp) for z in zeilen if z)
    blatt = Image.new("RGB", (sp * (kante + 8) + 8, reihen * (kante + 44) + 8), "white")
    d = ImageDraw.Draw(blatt)
    y = 8
    for z in zeilen:
        for i, (name, bild, farbe, text) in enumerate(z):
            if i and i % sp == 0:
                y += kante + 44
            x = 8 + (i % sp) * (kante + 8)
            vorschau = ImageOps.exif_transpose(bild).convert("RGB")
            vorschau.thumbnail((kante, kante))
            blatt.paste(vorschau, (x, y))
            d.rectangle([x, y, x + kante - 1, y + kante - 1], outline=farbe, width=3)
            d.text((x, y + kante + 4), Path(name).name[:24], fill="black", font=schrift)
            d.text((x, y + kante + 22), text, fill=farbe, font=schrift)
        if z:
            y += kante + 44
    ziel.parent.mkdir(parents=True, exist_ok=True)
    blatt.save(ziel, quality=85)


def bericht(ergebnis: dict[str, dict]) -> str:
    mit = [s for s, v in ergebnis.items() if v.get("zusatz")]
    z = ["# Zusätzliche Originalfotos", "",
         f"- Artikel: {len(ergebnis)}, davon mit Zusatzbildern fürs Video: {len(mit)}, "
         f"Zusatzbilder gesamt: {sum(len(v.get('zusatz', [])) for v in ergebnis.values())}", "",
         "| Artikel | Originale | schon im Shop | Kandidaten | im Video | verworfen |", "|---|---|---|---|---|---|"]
    for slug, v in sorted(ergebnis.items()):
        if v.get("fehler"):
            z.append(f"| {slug} | | | | | {v['fehler']} |")
            continue
        z.append(f"| {slug} | {v['originale']} | {len(v['bekannt'])} | {len(v['kandidaten'])} | "
                 f"{len(v['zusatz'])} | {len(v['verworfen'])} |")
    z += ["", "Der Bogen `bogen/<slug>.jpg` zeigt je Artikel die Shopbilder und alle Originale mit Einordnung. "
          "Ausschließen: `ohne_zusatz: [<Dateiname>]` in `auftraege/<shop>/<slug>.yml`."]
    return "\n".join(z) + "\n"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("liste", type=Path)
    p.add_argument("originale", type=Path)
    p.add_argument("artikel", type=Path)
    p.add_argument("--ausgabe", type=Path, required=True)
    p.add_argument("--cache", type=Path, help="Ordner für geladene Shopbilder (wenn <slug>/bilder fehlt)")
    p.add_argument("--auftraege", type=Path, help="Ordner mit <slug>.yml (ohne_zusatz: [Dateinamen])")
    p.add_argument("--nur", help="nur diese Artikel (Slugs, mit Komma getrennt)")
    p.add_argument("--ohne-bogen", action="store_true")
    a = p.parse_args(argv)
    from .zuordnung import liste_laden
    liste = liste_laden(a.liste)
    nur = set(a.nur.split(",")) if a.nur else None
    ergebnis: dict[str, dict] = {}
    auswahl = [(s, i) for s, i in sorted(liste.get("artikel", {}).items()) if not nur or s in nur]
    for nr, (slug, info) in enumerate(auswahl, 1):
        print(f"[{nr}/{len(auswahl)}] {slug} …", file=sys.stderr, flush=True)
        try:
            shop = shopbilder(a.artikel / slug, a.cache)
            if not shop:
                raise ValueError("keine Shopbilder")
            originale = {}
            from .namen import eigene_pfade      # Fotos aus Ordnern mit fremder Nummer oder ALT fallen weg
            for rel in eigene_pfade(info.get("bilder", []), info.get("nummern", []), slug):
                b = _laden(a.originale / rel)
                if b is not None:
                    originale[rel] = b
            fest = {}
            if a.auftraege and (a.auftraege / f"{slug}.yml").is_file():
                fest = yaml.safe_load((a.auftraege / f"{slug}.yml").read_text(encoding="utf-8")) or {}
            erg = auswerten(shop, list(originale.items()), frozenset(fest.get("ohne_zusatz", []))) | {"originale": len(originale)}
        except Exception as fehler:
            ergebnis[slug] = {"fehler": f"Fehler: {fehler}"}
            print(f"FEHLER {slug}: {fehler}", file=sys.stderr)
            continue
        ergebnis[slug] = erg
        if not a.ohne_bogen:
            bogen(shop, originale, erg, a.ausgabe / "bogen" / f"{slug}.jpg")
        print(f"{slug}: {len(originale)} Originale, {len(erg['bekannt'])} im Shop, "
              f"{len(erg['kandidaten'])} Kandidaten, {len(erg['zusatz'])} im Video", flush=True)
    a.ausgabe.mkdir(parents=True, exist_ok=True)
    (a.ausgabe / "zusatzbilder.json").write_text(json.dumps(ergebnis, indent=1, ensure_ascii=False), encoding="utf-8")
    (a.ausgabe / "zusatzbilder.md").write_text(bericht(ergebnis), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
