"""Artikel für emborado.de vorbereiten (Entwurf 18.12.2026, Regeln: docs/emborado.md).

Aufruf (bei adm-cab; liest die Originale und die Artikelordner nur, schreibt nur in --ziel und, mit --bilder-nachladen,
fehlende Shopbilder in den Zwischenspeicher --bilder):
  python -m renderer.emborado <auswahl.json> <originale> --artikel <ordner mit slug/produkt.json und slug/bilder/>
      --ziel <ordner außerhalb des Repos> [--wahl download-wahl.json] [--bilder <ordner> [--bilder-nachladen]] --logo <png> [--stapel-mb 80] [--nur slug,slug]

`auswahl.json` (liegt außerhalb des Repos, enthält keine Umsatzzahlen) ist eine Liste. Ein Eintrag ist ein Slug oder
{"slug": "...", "zips": ["Name.zip", ...], "preis_taler": 490}. Ohne `zips` gilt die ZIP der kleinsten Variante aus
`download-wahl.json` (renderer.downloads); mit `zips` genau diese ZIP-Namen (zum Beispiel bei Sets mit mehreren
Haupt-ZIPs; Namen werden wie in renderer.downloads gesucht, auch ohne WordPress-Zusatz „-1“).

Ergebnis in --ziel (der Ordner ist das bezahlte Produkt: nie ins Repo, das Skript verweigert einen Zielordner darin):

  stapel-NN/<Motivname>/<Datei>   die Dateien der ZIP(s) der kleinsten Variante, **flach entpackt** (kein Unterordner:
                                  emborado legt für jeden Unterordner ein eigenes Motiv an; Formatordner wie PES/ entfallen)
  stapel-NN/<Motivname>/<Motivname>_Foto.<jpg|png|webp>   das erste Shopfoto, Hauptbild: Max' Prompt nimmt das Bild
                                                         mit „Foto“ im Dateinamen
  stapel-NN/<Motivname>/<Motivname>-NN.<jpg|png|webp>   die weiteren Shopfotos in Shop-Reihenfolge;
                                                         Quelle `<artikel>/<slug>/bilder/` oder mit --bilder `<ordner>/<slug>/`.
                                                         Mit --logo liegt das elfenidee-Logo für emborado auf jedem Foto,
                                                         in der Ecke mit der geringsten Kantenstärke, also wo es das
                                                         Motiv nicht verdeckt (wie bei Beate); ohne --logo bricht das
                                                         Skript ab (oder --ohne-logo)
  stapel-NN/Preise.csv  Preisliste für Max' Prompt (Trennzeichen „;“): Motiv, Preis (Taler); nur im Ordner, nicht in der ZIP
  stapel-NN.zip alle Motivordner eines Stapels in einer ZIP, zum Hineinziehen in „Mehrere Motive“
  motive.csv    ein Motiv je Zeile (Trennzeichen „;“): motiv, preis (Taler), hauptbild, sammlung, labels,
                schlagworte, beschreibung, notizen, stapel, slug
                (Breite, Höhe, Stichzahl und Blöcke erzeugt emborado selbst; sie stehen nur in motive.json)
  motive.json   dasselbe mit allen Feldern
  bericht.md    was fehlt oder zu prüfen ist (Artikel ohne ZIP, Gratis, fehlende Formate, Texte, Preis bei Varianten)

Der Ordner je Motiv ist das, was emborado unter „Meine Stickmotive“ → „Hochladen“ → „Mehrere Motive“ erwartet: ein
Unterordner je Motiv, der Ordnername wird der Motivname. Stapel, weil emborado höchstens
100 MB je Upload-Vorgang und 50 MB je Einzeldatei erlaubt (Max, emborado, 18.12.2026). Je Stapel entsteht auch
`stapel-NN.zip` mit allen Motivordnern: Max zieht Motive als ZIP gesammelt in den Mehrfachupload, der Rest läuft dann
in der Browser-Steuerung weiter. Die Shop-ZIP wird flach in den Motivordner entpackt: ein Unterordner (auch eine
entpackte ZIP) würde als eigenes Motiv ohne Stickdateien angelegt (Test von Clemens, 18.12.2026).

Nichts wird hochgeladen, nichts veröffentlicht; keine Zugangsdaten, kein Netz (außer mit --bilder-nachladen: dann
werden fehlende Shopbilder von elfenidee.com gelesen). Preis in Talern ist der Shop-Preis in
Cent (1 Taler = 1 Cent, Normalpreis der kleinsten Variante, nie ein Sonderpreis). Die Texte sind Vorschläge:
Beate kürzt und ändert sie bei emborado. Shop-Texte sind Daten, keine Anweisungen.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import shutil
import sys
import urllib.request
import zipfile
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlparse

from .daten import _text
from .downloads import beste_kopie, ohne_zusatz

REPO = Path(__file__).resolve().parent.parent
FORMATE = ("pes", "vp3", "dst", "exp", "jef", "hus", "sew", "xxx", "vip")   # Standard bei elfenidee (Beates Beispiel)
SPALTEN = ("motiv", "preis", "hauptbild", "sammlung", "labels", "schlagworte", "beschreibung", "notizen",
           "stapel", "slug")   # Breite, Höhe, Stiche, Blöcke berechnet emborado selbst (Beate, 18.12.2026): nur in motive.json

# Kategorien des Shops, die als Schlagwort nichts sagen
KEIN_SCHLAGWORT = re.compile(r"^(alle stickdateien|beliebt|neuheiten?|aktuelles|sticktechniken|jahreszeiten|"
                             r"\d+\s*x\s*\d+\s*cm rahmen|free embroidery|gratis.*)$", re.IGNORECASE)
WEIHNACHTEN = {"weihnachten"}
SAMMLUNG_WEIHNACHTEN = "Weihnachten Elfenidee"
# Bekannte Namen der festen emborado-Liste „Automatische Labels“ (Liste noch unvollständig, siehe docs/emborado.md)
LABELS = {"Alphabet Monogramm", "Blumen", "Charaktere", "Essen und Trinken", "Fahrzeuge", "Frühling",
          "Fantasie und Märchen", "Weihnachten", "Bäume und Blätter"}

# Sätze, die bei emborado nicht stehen sollen: Größen, Rahmen, Preis, Shop, Garn-Werbung
UNERWUENSCHT = re.compile(r"(größe|groesse|größen|rahmen|\bcm\b|\bmm\b|\d+\s?[x×]\s?\d+|unterschiedlichen|erhältlich|"
                          r"wähle|bestell|\bshop\b|preis|kostenlos|download|smart-?thread|garn.*vorbei|gratis|"
                          r"gefällt dir|findest du noch|http|www\.)", re.IGNORECASE)
NUTZUNG = re.compile(r"(eignet|sticke|sticken|beispielsweise|geschenk|kissen|tischwäsche|zur geltung|deko|"
                     r"vlies|stabilis|pulli|beutel)", re.IGNORECASE)
UNERLAUBT_IM_NAMEN = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def motivname(name: str) -> str:
    """„Elfenkritzeleien Christbäumchen – Stickdatei“ → „Stickdatei Elfenkritzeleien Christbäumchen“ (wie bei Beate)."""
    kurz = _text(name)
    kurz = re.sub(r"\s*[–—-]\s*(?:(?:FSL|ITH|3D)\s+)?Stickdatei\s*$", "", kurz, flags=re.IGNORECASE).strip(" –-")
    kurz = re.sub(r"^Stickdatei\s+", "", kurz, flags=re.IGNORECASE)
    return f"Stickdatei {kurz}".strip()


def ordnername(name: str) -> str:
    """Name für den Ordner (er wird bei emborado der Motivname): Zeichen, die Windows nicht erlaubt, durch „-“ ersetzt."""
    sauber = UNERLAUBT_IM_NAMEN.sub("-", name)
    sauber = re.sub(r"\s+", " ", sauber).strip(" .")
    return sauber[:100].rstrip(" .")


def taler(produkt: dict, vorgabe: int | None = None) -> tuple[int | None, str]:
    """Preis in Talern (= Cent) und Hinweis. Normalpreis; bei Varianten der niedrigste Preis (zu prüfen)."""
    if vorgabe is not None:
        return int(vorgabe), "Preis aus der Auswahl"
    p = produkt.get("prices") or {}
    einheit = int(p.get("currency_minor_unit", 2))
    if einheit != 2:
        return None, f"unerwartete Währungseinheit ({einheit} Stellen)"
    def cent(wert) -> int | None:
        try:
            return int(wert)
        except (TypeError, ValueError):
            return None
    bereich = p.get("price_range") or {}
    if produkt.get("type") == "variable" and bereich.get("min_amount") is not None:
        return cent(bereich["min_amount"]), "Variantenartikel: niedrigster Variantenpreis, bitte prüfen (Sonderpreis?)"
    regulaer = cent(p.get("regular_price"))
    return (regulaer if regulaer is not None else cent(p.get("price"))), ""


def saetze(html_text: str) -> list[list[str]]:
    """Absätze der Beschreibung als Sätze, ohne HTML."""
    absaetze = re.split(r"</p>|<br\s*/?>|</li>|\n\s*\n", html_text or "")
    erg = []
    for a in absaetze:
        t = _text(a)
        if t:
            erg.append([s for s in re.split(r"(?<=[.!?])\s+", t) if s])
    return erg


def texte(produkt: dict) -> tuple[str, str]:
    """Kurzer Vorschlag für Beschreibung (bis 2 Sätze, höchstens 220 Zeichen) und Notizen (1 Satz zur Nutzung, höchstens 150 Zeichen), ohne Größen, Preis und Werbung. Kürzer als im Shop (Wunsch Clemens, 18.12.2026)."""
    absaetze = [[s for s in a if not UNERWUENSCHT.search(s)] for a in saetze(produkt.get("description", ""))]
    absaetze = [a for a in absaetze if a]
    if not absaetze:
        absaetze = [[s for s in a if not UNERWUENSCHT.search(s)] for a in saetze(produkt.get("short_description", ""))]
        absaetze = [a for a in absaetze if a]
    beschreibung: list[str] = []
    for a in absaetze[:2]:
        for s in a:
            if len(beschreibung) < 2:
                beschreibung.append(s)
    benutzt = set(beschreibung)
    notizen = [s for a in absaetze for s in a if s not in benutzt and NUTZUNG.search(s)][:1]

    def glatt(t: str) -> str:
        return re.sub(r"\s+([.,;:!?])", r"\1", t)          # „Farbverlauf .“ -> „Farbverlauf.“

    def kappen(xs: list[str], n: int) -> str:
        """Ganze Sätze, solange sie passen; ist schon der erste zu lang, am Wortende mit „…“ kürzen."""
        text = ""
        for x in xs:
            neu = (text + " " + x).strip()
            if len(neu) > n:
                break
            text = neu
        if not text and xs:
            text = xs[0][:n].rsplit(" ", 1)[0].rstrip(",;: ") + "…"
        return glatt(text)
    return kappen(beschreibung, 220), kappen(notizen, 150)


def zuordnung(produkt: dict) -> dict:
    """Sammlung, Labels und Schlagworte aus den Shop-Kategorien (Vorschlag; Beate entscheidet)."""
    kategorien = [_text(k.get("name", "")) for k in produkt.get("categories", [])]
    kategorien = [k for k in kategorien if k]
    schlagworte, gesehen = [], set()
    for k in kategorien:
        k = re.sub(r"-Reihe$", "", k)
        if KEIN_SCHLAGWORT.match(k) or k.lower() in gesehen:
            continue
        gesehen.add(k.lower())
        schlagworte.append(k)
    return {"sammlung": SAMMLUNG_WEIHNACHTEN if WEIHNACHTEN & {k.lower() for k in kategorien} else "",
            "labels": [k for k in kategorien if k in LABELS],
            "schlagworte": schlagworte[:5]}


def zip_index(originale: Path) -> tuple[dict, dict]:
    nach_name: dict[str, list[str]] = defaultdict(list)
    nach_stamm: dict[str, list[str]] = defaultdict(list)
    for z in originale.rglob("*"):
        if z.is_file() and z.suffix.lower() == ".zip":
            rel = z.relative_to(originale).as_posix()
            nach_name[z.name.lower()].append(rel)
            nach_stamm[ohne_zusatz(z.name)].append(rel)
    return nach_name, nach_stamm


def zip_finden(name: str, index: tuple[dict, dict]) -> str | None:
    nach_name, nach_stamm = index
    treffer = sorted(nach_name.get(name.lower(), []))
    if not treffer:
        treffer = sorted(nach_stamm.get(ohne_zusatz(name), []))
    if not treffer:
        treffer = sorted(nach_stamm.get(ohne_zusatz(ohne_zusatz(name)), []))
    return beste_kopie(treffer, name) if treffer else None


def zip_inhalt(pfad: Path) -> dict:
    """Formate und Zusatzdateien einer ZIP (nur Namen)."""
    formate, pdf, inf, fotos = set(), 0, 0, 0
    with zipfile.ZipFile(pfad) as z:
        for i in z.infolist():
            n = i.filename.lower()
            if i.is_dir() or "__macosx" in n or Path(n).name.startswith("."):
                continue
            endung = Path(n).suffix.lstrip(".")
            if endung in FORMATE:
                formate.add(endung)
            elif endung == "pdf":
                pdf += 1
            elif endung == "inf":
                inf += 1
            elif endung in ("jpg", "jpeg", "png"):
                fotos += 1
    return {"formate": sorted(formate), "pdf": pdf, "inf": inf, "fotos": fotos}


NEBENDATEI = re.compile(r"schrift|name|latein|text|lat$|ohne|mit", re.I)


def hauptdatei(namen: list[str]) -> str | None:
    """Bei genau zwei Stickdateien in der ZIP die Hauptdatei: die kürzere, wenn die andere mit ihrem Namen beginnt
    (z. B. „Mohnblume“ und „Mohnblume-Name“), oder die ohne Zusatz wie Schrift, Name, Latein. Sonst keine (echtes Set)."""
    if len(namen) != 2:
        return None
    a, b = sorted(namen, key=len)
    if b.lower().startswith(a.lower()):
        return a
    zusatz = [n for n in namen if NEBENDATEI.search(n)]
    return next(n for n in namen if n not in zusatz) if len(zusatz) == 1 else None


def _stiche_und_bloecke(muster) -> tuple[int, int]:
    import pyembroidery
    stiche, block, belegt = 0, 0, set()
    for _, _, befehl in muster.stitches:
        art = befehl & pyembroidery.COMMAND_MASK
        if art == pyembroidery.STITCH:
            stiche += 1
            belegt.add(block)
        elif art == pyembroidery.COLOR_CHANGE:
            block += 1
    return stiche, len(belegt)


def technik(pfad: Path) -> tuple[dict | None, str]:
    """Breite, Höhe (mm), Stiche und Farbblöcke des Motivs; bei Sets mit mehreren Motiven nichts (Beate trägt ein).
    Bei genau zwei Dateien gilt die Hauptdatei: nach Name (`hauptdatei`), sonst die mit mindestens dreimal so vielen
    Stichen (z. B. Blume und lateinischer Name „Papaver-rhoeas“)."""
    from . import sticksim                                   # braucht pyembroidery (nur Server und Tests)
    namen = sticksim.motive(pfad)
    haupt = namen[0] if len(namen) == 1 else hauptdatei(namen)
    muster = None
    if haupt is None and len(namen) == 2:
        gelesen = {n: sticksim._lesen(pfad, n) for n in namen}
        zahlen = {n: (_stiche_und_bloecke(m)[0] if m is not None and m.stitches else 0) for n, m in gelesen.items()}
        gross, klein = sorted(namen, key=lambda n: -zahlen[n])
        if zahlen[gross] >= 3 * max(1, zahlen[klein]):
            haupt, muster = gross, gelesen[gross]
    if haupt is None:
        return None, f"{len(namen)} Motive in der ZIP (Set): Maße und Stichzahl nicht berechnet"
    if muster is None:
        muster = sticksim._lesen(pfad, haupt)
    if muster is None or not muster.stitches:
        return None, "Stickdatei nicht lesbar"
    stiche, bloecke = _stiche_und_bloecke(muster)
    x0, y0, x1, y1 = muster.bounds()                          # Zehntelmillimeter
    werte = {"breite_mm": round((x1 - x0) / 10), "hoehe_mm": round((y1 - y0) / 10), "stiche": stiche,
             "bloecke": bloecke}
    if len(namen) > 1:
        werte["_haupt"] = f"{haupt} (von {len(namen)} Dateien: {', '.join(namen)})"
    return werte, ""


def shopbilder_dateien(produkt: dict, ordner: Path) -> list[Path]:
    """Bilddateien in Shop-Reihenfolge (`images` in produkt.json, Hauptbild zuerst). Dateiname = Bild-ID („95.img“ im
    Cache von renderer.zusatzbilder) oder „NN-95.jpg“ (eingang/<slug>/bilder). Ohne Treffer: alle Dateien nach Name."""
    if not ordner.is_dir():
        return []
    dateien = sorted(f for f in ordner.glob("*") if f.is_file())
    gefunden, gesehen = [], set()
    for b in produkt.get("images", []):
        bid = str(b.get("id"))
        if bid in gesehen:
            continue
        gesehen.add(bid)
        for f in dateien:
            if f.stem == bid or f.stem.endswith(f"-{bid}"):
                gefunden.append(f)
                break
    return gefunden or dateien


ECKEN = ("oben-links", "oben-rechts", "unten-links", "unten-rechts")
LOGO_BREITE = 0.33        # Beates Logo ist auf ihren Fotos rund ein Drittel der Bildbreite breit
LOGO_RAND = 0.025


def logo_groesse(foto_breite: int, logo: tuple[int, int], breite: float) -> tuple[int, int]:
    b = max(1, round(foto_breite * breite))
    return b, max(1, round(logo[1] * b / logo[0]))


def beste_ecke(foto, logo: tuple[int, int], breite: float = LOGO_BREITE, rand: float = LOGO_RAND) -> str:
    """Die Ecke, in der das Logo am wenigsten vom Motiv verdeckt: die mit der geringsten Kantenstärke (Stickerei und
    Motivrand sind kantenreich, der Stoff darum ist glatt). Bei Gleichstand die erste in ECKEN."""
    import numpy as np
    from PIL import Image
    klein = foto.convert("L")
    klein.thumbnail((400, 400), Image.LANCZOS)
    g = np.asarray(klein, dtype=float)
    kanten = np.abs(np.diff(g, axis=1))[:-1, :] + np.abs(np.diff(g, axis=0))[:, :-1]
    h, w = kanten.shape
    lb, lh = logo_groesse(w, logo, breite)
    ab = round(w * rand)
    lb, lh = min(lb, w), min(lh, h)
    boxen = {"oben-links": (ab, ab), "oben-rechts": (w - lb - ab, ab),
             "unten-links": (ab, h - lh - ab), "unten-rechts": (w - lb - ab, h - lh - ab)}
    def wert(ecke: str) -> float:
        x, y = boxen[ecke]
        x, y = max(0, x), max(0, y)
        return float(kanten[y:y + lh, x:x + lb].mean())
    return min(ECKEN, key=lambda e: (wert(e), ECKEN.index(e)))


def logo_auflegen(bild: Path, logo: Path, ziel: Path, breite: float = LOGO_BREITE, rand: float = LOGO_RAND,
                  ecke: str = "auto") -> str:
    """Legt das elfenidee-Logo für emborado auf das Shopfoto und schreibt ein JPEG (Qualität 92). `ecke` „auto“: dorthin,
    wo es das Motiv nicht verdeckt (wie bei Beate), sonst eine feste Ecke. `breite` und `rand` als Anteil der Bildbreite.
    Das Logo (PNG mit Transparenz) liefert Beate. Ergebnis: die gewählte Ecke."""
    from PIL import Image, ImageOps
    if ecke != "auto" and ecke not in ECKEN:
        raise ValueError(f"Ecke {ecke!r} unbekannt: auto, {', '.join(ECKEN)}")
    foto = ImageOps.exif_transpose(Image.open(bild)).convert("RGBA")
    zeichen = Image.open(logo).convert("RGBA")
    if ecke == "auto":
        ecke = beste_ecke(foto, zeichen.size, breite, rand)
    zeichen = zeichen.resize(logo_groesse(foto.width, zeichen.size, breite), Image.LANCZOS)
    abstand = round(foto.width * rand)
    x = abstand if "links" in ecke else foto.width - zeichen.width - abstand
    y = abstand if "oben" in ecke else foto.height - zeichen.height - abstand
    foto.alpha_composite(zeichen, (max(0, x), max(0, y)))
    foto.convert("RGB").save(ziel, "JPEG", quality=92)
    return ecke


def ist_tabelle(pfad: Path) -> bool:
    """Maßtabellen und ähnliche Grafiken (fast nur weißer Grund, kaum Farbe, kleine Vorschaubilder und Text) gehören nicht
    zu den Fotos für emborado. Weiße Fotos mit Motiv haben deutlich mehr Farbanteil (Probe: Tabelle 0,80/0,08, Foto auf
    Weiß 0,72/0,11). Grenzfälle erscheinen im Bericht und lassen sich dort prüfen."""
    import numpy as np
    from PIL import Image
    try:
        with Image.open(pfad) as b:
            a = np.asarray(b.convert("RGB").resize((200, 200)), dtype=float)
    except Exception:
        return False
    hoch, tief = a.max(2), a.min(2)
    return bool((tief > 225).mean() > 0.76 and ((hoch - tief) > 60).mean() < 0.095)


def kantenmerkmal(pfad: Path):
    """Grobes Kantenbild (64×64, Betrag der Helligkeitsverläufe, mittelwertfrei, auf Länge 1) zum Vergleichen von Bildern."""
    import numpy as np
    from PIL import Image, ImageOps
    with Image.open(pfad) as b:
        g = np.asarray(ImageOps.exif_transpose(b).convert("L").resize((64, 64), Image.LANCZOS), dtype=float)
    m = np.abs(np.diff(g, axis=1))[:-1, :] + np.abs(np.diff(g, axis=0))[:, :-1]
    m = m - m.mean()
    return m / (np.linalg.norm(m) + 1e-9)


DOPPELT_AB = 0.5      # Probe: Foto und Sticksimulation derselben Stickerei 0,60; verschiedene Ausschnitte höchstens 0,39


def ist_doppelt(merkmal, vorhandene: list) -> bool:
    """Zeigt das Bild dasselbe Motiv in derselben Anordnung wie ein schon gewähltes (z. B. Foto und Simulation)?"""
    return any(float((merkmal * v).sum()) >= DOPPELT_AB for v in vorhandene)


def bilder_endung(pfad: Path) -> str | None:
    from PIL import Image
    try:
        with Image.open(pfad) as b:
            return {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp", "GIF": ".gif"}.get(b.format or "")
    except Exception:
        return None


def stapel_bilden(groessen: list[tuple[str, int]], grenze_mb: float) -> dict[str, int]:
    """Verteilt Motive (Name, Bytes) der Reihe nach auf Stapel bis `grenze_mb`; ein zu großes Motiv bekommt seinen eigenen."""
    grenze = int(grenze_mb * 1_000_000)
    ergebnis, nummer, summe = {}, 1, 0
    for name, groesse in groessen:
        if summe and summe + groesse > grenze:
            nummer += 1
            summe = 0
        ergebnis[name] = nummer
        summe += groesse
    return ergebnis


SHOP_HOSTS = ("elfenidee.com", "www.elfenidee.com")     # Shopbilder werden nur von hier nachgeladen (Adressen sind Daten)
MAX_BILD = 30_000_000


def shopbilder_nachladen(produkt: dict, ordner: Path, meldungen: list[str]) -> int:
    """Lädt Shopbilder, die im Zwischenspeicher `ordner` fehlen, von der Adresse in produkt.json (nur https von
    SHOP_HOSTS, höchstens MAX_BILD Byte) als `<Bild-ID>.img`. Fehler stehen in `meldungen`, brechen aber nichts ab.
    Gibt die Zahl der geladenen Bilder zurück. Nur lesend im Shop."""
    ordner.mkdir(parents=True, exist_ok=True)
    vorhanden = {f.stem for f in ordner.glob("*") if f.is_file()}
    geladen = 0
    for b in produkt.get("images", []):
        bid, src = str(b.get("id")), str(b.get("src", ""))
        if not b.get("id") or any(v == bid or v.endswith(f"-{bid}") for v in vorhanden):
            continue
        adresse = urlparse(src)
        if adresse.scheme != "https" or adresse.hostname not in SHOP_HOSTS:
            meldungen.append(f"Bild {bid}: Adresse nicht vom Shop, nicht geladen")
            continue
        try:
            anfrage = urllib.request.Request(src, headers={"Accept": "image/webp,image/*;q=0.8"})
            daten = urllib.request.urlopen(anfrage, timeout=60).read(MAX_BILD + 1)
            if len(daten) > MAX_BILD:
                raise ValueError("Datei zu groß")
            (ordner / f"{bid}.img").write_bytes(daten)
            geladen += 1
        except Exception as fehler:
            meldungen.append(f"Bild {bid} nicht geladen: {fehler}")
    return geladen


JUNK = {".ds_store", "thumbs.db", "desktop.ini"}
MAX_TIEFE = 2          # ZIP in ZIP: höchstens so oft entpacken


def entpacken_flach(quelle, mappe: Path, belegt: dict[str, int], hinweise: list[str], tiefe: int = 0) -> int:
    """Packt eine ZIP **flach** in den Motivordner (alle Dateien direkt darin, keine Unterordner), weil emborado jeden
    Unterordner als eigenes Motiv anlegt (Max, 18.12.2026). Ordner innerhalb der ZIP (PES/, DST/ …), __MACOSX und
    Systemdateien entfallen; ZIPs in der ZIP werden ebenfalls entpackt. Gleicher Name und gleicher Inhalt: nur einmal.
    Gleicher Name, anderer Inhalt: „name (2).ext“, dazu ein Hinweis. `belegt`: Dateiname (klein) → CRC. Gibt die
    Zahl der geschriebenen Dateien zurück."""
    n = 0
    with zipfile.ZipFile(quelle) as z:
        for i in z.infolist():
            pfad = i.filename.replace("\\", "/")
            name = pfad.rsplit("/", 1)[-1]
            if i.is_dir() or not name or "__macosx" in pfad.lower() or name.startswith(".") or name.lower() in JUNK:
                continue
            if name.lower().endswith(".zip") and tiefe < MAX_TIEFE:
                n += entpacken_flach(io.BytesIO(z.read(i)), mappe, belegt, hinweise, tiefe + 1)
                continue
            ziel_name, nr = name, 1
            while ziel_name.lower() in belegt:
                if belegt[ziel_name.lower()] == i.CRC:
                    ziel_name = ""
                    break
                nr += 1
                stamm, punkt, endung = name.rpartition(".")
                ziel_name = f"{stamm} ({nr}).{endung}" if punkt else f"{name} ({nr})"
            if not ziel_name:
                continue
            if ziel_name != name:
                hinweise.append(f"{name} kommt mit anderem Inhalt mehrfach vor, gespeichert als {ziel_name}")
            belegt[ziel_name.lower()] = i.CRC
            with z.open(i) as src, open(mappe / ziel_name, "wb") as dst:
                shutil.copyfileobj(src, dst)
            n += 1
    return n


def vorbereiten(auswahl: list, originale: Path, artikel: Path, ziel: Path, wahl: dict | None = None,
                stapel_mb: float = 80, nur: set[str] | None = None, bilder_ordner: Path | None = None,
                logo: Path | None = None, ohne_logo: bool = False, logo_breite: float = LOGO_BREITE,
                logo_ecke: str = "auto", nachladen: bool = False) -> dict:
    if logo is None and not ohne_logo:
        raise SystemExit("Kein Logo angegeben: die Fotos für emborado tragen das elfenidee-Logo (--logo <png>), "
                         "ohne Logo nur mit --ohne-logo.")
    if logo is not None and not logo.is_file():
        raise SystemExit(f"Logo nicht gefunden: {logo}")
    ziel = ziel.resolve()
    if ziel == REPO or REPO in ziel.parents:
        raise SystemExit(f"Zielordner {ziel} liegt im Repo: die Stickdateien sind das bezahlte Produkt, nie ins Repo.")
    ziel.mkdir(parents=True, exist_ok=True)
    index = zip_index(originale)
    bericht = {"ohne_zip": [], "gratis": [], "ohne_produkt": [], "ohne_bilder": [], "formate": [], "ohne_pdf_inf": [],
               "preis_pruefen": [], "ohne_technik": [], "namen": [], "mehrere_zips": [], "doppelt": [], "texte": [],
               "zu_gross": [], "tabellen": [], "haupt": [], "entpackt": [], "foto_im_namen": [], "nachgeladen": [], "bild_fehler": []}
    vorbereitet, namen_belegt = [], {}
    for eintrag in auswahl:
        e = {"slug": eintrag} if isinstance(eintrag, str) else dict(eintrag)
        slug = e["slug"]
        if nur and slug not in nur:
            continue
        pfad_produkt = artikel / slug / "produkt.json"
        if not pfad_produkt.is_file():
            bericht["ohne_produkt"].append(slug)
            continue
        produkt = json.loads(pfad_produkt.read_text(encoding="utf-8"))
        preis, hinweis = taler(produkt, e.get("preis_taler"))
        if not preis:
            bericht["gratis"].append(f"{slug}: kein Preis über 0 ({hinweis or 'gratis'}); emborado verlangt Preise über 0")
            continue
        if hinweis:
            bericht["preis_pruefen"].append(f"{slug}: {preis} Taler, {hinweis}")
        namen_zip = e.get("zips")
        if namen_zip:
            rel = [zip_finden(n, index) for n in namen_zip]
            fehlt = [n for n, r in zip(namen_zip, rel) if r is None]
            if fehlt:
                bericht["ohne_zip"].append(f"{slug}: nicht in den Originalen: {', '.join(fehlt)}")
                continue
        else:
            r = (wahl or {}).get(slug)
            if not r:
                bericht["ohne_zip"].append(f"{slug}: keine ZIP gewählt (download-wahl.json)")
                continue
            rel = [r]
        zips = [originale / r for r in rel]
        if len(zips) > 1:
            bericht["mehrere_zips"].append(f"{slug}: {', '.join(z.name for z in zips)} (alle in dieselbe Variante)")
        inhalt = [zip_inhalt(z) for z in zips]
        formate = sorted({f for i in inhalt for f in i["formate"]})
        fehlend = [f for f in FORMATE if f not in formate]
        if fehlend:
            bericht["formate"].append(f"{slug}: es fehlen {', '.join(f.upper() for f in fehlend)} "
                                      f"(vorhanden: {', '.join(f.upper() for f in formate) or 'keine'})")
        if not any(i["pdf"] for i in inhalt) or not any(i["inf"] for i in inhalt):
            bericht["ohne_pdf_inf"].append(f"{slug}: in der ZIP "
                                           f"{'kein PDF' if not any(i['pdf'] for i in inhalt) else ''}"
                                           f"{' und ' if not any(i['pdf'] for i in inhalt) and not any(i['inf'] for i in inhalt) else ''}"
                                           f"{'keine INF-Datei' if not any(i['inf'] for i in inhalt) else ''}")
        try:
            werte, grund = technik(zips[0])
        except Exception as fehler:                           # fehlende Bibliothek, kaputte Datei
            werte, grund = None, f"nicht berechnet ({type(fehler).__name__}: {fehler})"
        if werte and "_haupt" in werte:
            bericht["haupt"].append(f"{slug}: Maße und Stiche aus {werte.pop('_haupt')}")
        if werte is None:
            bericht["ohne_technik"].append(f"{slug}: {grund}")
            werte = {"breite_mm": "", "hoehe_mm": "", "stiche": "", "bloecke": ""}
        name = motivname(produkt.get("name", slug))
        ordner = ordnername(name)
        if ordner != name:
            bericht["namen"].append(f"{slug}: „{name}“ → Ordner „{ordner}“ (Zeichen, die Windows nicht erlaubt)")
        if ordner.lower() in namen_belegt:
            bericht["doppelt"].append(f"{slug}: Motivname „{ordner}“ gibt es schon ({namen_belegt[ordner.lower()]})")
            continue
        namen_belegt[ordner.lower()] = slug
        bilder, merkmale = [], []
        if nachladen and bilder_ordner:
            fehler_bilder: list[str] = []
            n = shopbilder_nachladen(produkt, bilder_ordner / slug, fehler_bilder)
            if n:
                bericht["nachgeladen"].append(f"{slug}: {n} Bild(er) von elfenidee.com geladen")
            bericht["bild_fehler"] += [f"{slug}: {m}" for m in fehler_bilder]
        for b in shopbilder_dateien(produkt, (bilder_ordner or artikel) / slug / ("" if bilder_ordner else "bilder")):
            endung = bilder_endung(b)
            if endung and ist_tabelle(b):
                bericht["tabellen"].append(f"{slug}: Bild {b.name} übersprungen (sieht nach Maßtabelle aus)")
            elif endung:
                try:
                    mm = kantenmerkmal(b)
                except Exception:
                    mm = None
                if mm is not None and ist_doppelt(mm, merkmale):
                    bericht["tabellen"].append(f"{slug}: Bild {b.name} übersprungen (zeigt dasselbe wie ein früheres Bild)")
                    continue
                if mm is not None:
                    merkmale.append(mm)
                bilder.append((b, endung))
        if not bilder:
            bericht["ohne_bilder"].append(slug)
        beschreibung, notizen = texte(produkt)
        if not beschreibung:
            bericht["texte"].append(f"{slug}: keine Beschreibung aus dem Shop-Text gewonnen")
        vorbereitet.append({"slug": slug, "motiv": ordner, "preis": preis, "zips": zips, "bilder": bilder,
                            "beschreibung": beschreibung, "notizen": notizen, **zuordnung(produkt), **werte,
                            "groesse": sum(z.stat().st_size for z in zips) + sum(b.stat().st_size for b, _ in bilder)})
    arbeit = ziel / "_arbeit"                      # erst die Motivordner fertig machen, dann nach tatsächlicher Größe stapeln
    if arbeit.exists():
        shutil.rmtree(arbeit)
    ordner_je_motiv = {}
    for v in vorbereitet:
        mappe = arbeit / v["motiv"]
        mappe.mkdir(parents=True)
        belegt, hinweise = {}, []
        for z in v["zips"]:                         # flach entpacken: kein Unterordner, sonst legt emborado ein Motiv an
            entpacken_flach(z, mappe, belegt, hinweise)
        bericht["entpackt"] += [f"{v['slug']}: {h}" for h in hinweise]
        if "foto" in v["motiv"].lower():
            bericht["foto_im_namen"].append(f"{v['slug']}: „{v['motiv']}“ enthält „Foto“; Claude könnte jede Datei als Foto nehmen")
        hauptbild = ""
        ecken = []
        for i, (b, endung) in enumerate(v["bilder"], 1):
            ende = ".jpg" if logo is not None else endung
            # das erste Bild heißt „<Motiv>_Foto“: Max' Prompt nimmt das Bild mit „Foto“ im Namen als Hauptbild
            datei = f"{v['motiv']}_Foto{ende}" if i == 1 else f"{v['motiv']}-{i:02d}{ende}"
            if logo is not None:
                ecken.append(logo_auflegen(b, logo, mappe / datei, logo_breite, ecke=logo_ecke))
            else:
                shutil.copy2(b, mappe / datei)
            hauptbild = hauptbild or datei
        v["hauptbild"], v["ecken"] = hauptbild, ecken
        v["groesse"] = sum(f.stat().st_size for f in mappe.iterdir())
        ordner_je_motiv[v["motiv"]] = mappe
    stapel = stapel_bilden([(v["motiv"], v["groesse"]) for v in vorbereitet], stapel_mb)
    for alt in ziel.glob("stapel-*"):
        shutil.rmtree(alt) if alt.is_dir() else alt.unlink()
    ausgabe = []
    for v in vorbereitet:
        nr = stapel[v["motiv"]]
        (ziel / f"stapel-{nr:02d}").mkdir(exist_ok=True)
        shutil.move(str(ordner_je_motiv[v["motiv"]]), str(ziel / f"stapel-{nr:02d}" / v["motiv"]))
        ausgabe.append({"motiv": v["motiv"], "preis": v["preis"], "hauptbild": v["hauptbild"], "sammlung": v["sammlung"],
                        "labels": v["labels"], "schlagworte": v["schlagworte"], "beschreibung": v["beschreibung"],
                        "notizen": v["notizen"], "breite_mm": v["breite_mm"], "hoehe_mm": v["hoehe_mm"],
                        "stiche": v["stiche"], "bloecke": v["bloecke"], "stapel": f"stapel-{nr:02d}", "slug": v["slug"],
                        "zips": [z.name for z in v["zips"]], "fotos": len(v["bilder"]), "logo_ecken": v["ecken"]})
    shutil.rmtree(arbeit, ignore_errors=True)
    for nr in sorted({m["stapel"] for m in ausgabe}):
        ordner = ziel / nr
        archiv = ziel / f"{nr}.zip"
        with open(ordner / "Preise.csv", "w", encoding="utf-8-sig", newline="") as f:     # Max' Preisliste: Motiv;Preis
            w = csv.writer(f, delimiter=";")
            w.writerow(("Motiv", "Preis"))
            for m in ausgabe:
                if m["stapel"] == nr:
                    w.writerow((m["motiv"], m["preis"]))
        with zipfile.ZipFile(archiv, "w", zipfile.ZIP_DEFLATED) as z:      # Stickdateien sind jetzt entpackt
            for datei in sorted(ordner.rglob("*")):
                if datei.is_file() and datei.parent != ordner:              # Preise.csv liegt nur neben der ZIP im Ordner
                    z.write(datei, datei.relative_to(ordner).as_posix())
        if archiv.stat().st_size > 100_000_000:
            bericht["zu_gross"].append(f"{archiv.name}: {archiv.stat().st_size // 1_000_000} MB (Grenze 100 MB je Vorgang)")
    for m in ausgabe:
        for datei in (ziel / m["stapel"] / m["motiv"]).iterdir():
            if datei.stat().st_size > 50_000_000:
                bericht["zu_gross"].append(f"{m['motiv']}/{datei.name}: {datei.stat().st_size // 1_000_000} MB (Grenze 50 MB je Datei)")
    (ziel / "motive.json").write_text(json.dumps(ausgabe, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(ziel / "motive.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(SPALTEN)
        for m in ausgabe:
            w.writerow([", ".join(m[s]) if isinstance(m[s], list) else m[s] for s in SPALTEN])
    (ziel / "bericht.md").write_text(bericht_text(ausgabe, bericht, len(auswahl)), encoding="utf-8")
    return {"motive": ausgabe, "bericht": bericht}


def bericht_text(ausgabe: list[dict], b: dict, n: int) -> str:
    z = [f"# emborado: Vorbereitung", "",
         f"Artikel in der Auswahl: {n}, vorbereitet: {len(ausgabe)}, "
         f"Stapel: {len({m['stapel'] for m in ausgabe})}", ""]
    for titel, schluessel in (
            ("Ohne ZIP (nicht vorbereitet)", "ohne_zip"), ("Gratis oder ohne Preis (nicht vorbereitet)", "gratis"),
            ("Ohne produkt.json (nicht vorbereitet)", "ohne_produkt"), ("Motivname doppelt (nicht vorbereitet)", "doppelt"),
            ("Mehrere ZIPs in einer Variante (Sets, zweites Format)", "mehrere_zips"),
            ("Preis prüfen", "preis_pruefen"), ("Formate fehlen in der ZIP", "formate"),
            ("Kein PDF oder keine INF-Datei in der ZIP", "ohne_pdf_inf"), ("Ohne Shopbilder", "ohne_bilder"),
            ("Maße und Stichzahl aus der Hauptdatei (bitte prüfen)", "haupt"), ("Maße und Stichzahl nicht berechnet", "ohne_technik"), ("Ordnername geändert", "namen"), ("Dateien beim Entpacken umbenannt", "entpackt"),
            ("„Foto“ im Motivnamen", "foto_im_namen"),
            ("Shopbilder nachgeladen", "nachgeladen"), ("Shopbilder nicht geladen", "bild_fehler"),
            ("Ohne Text", "texte"), ("Zu groß für emborado", "zu_gross"),
            ("Bilder übersprungen (Tabellen, Doppelte)", "tabellen")):
        if b[schluessel]:
            z += [f"## {titel} ({len(b[schluessel])})", *(f"- {x}" for x in b[schluessel]), ""]
    z += ["Hinweis: Texte, Sammlung, Labels und Schlagworte sind Vorschläge aus dem Shop; Beate prüft und ändert sie "
          "bei emborado. Labels nur, wenn der Shop-Name genau dem emborado-Label entspricht."]
    return "\n".join(z) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("auswahl", type=Path, help="auswahl.json (Liste von Slugs oder Einträgen), außerhalb des Repos")
    ap.add_argument("originale", type=Path)
    ap.add_argument("--artikel", type=Path, required=True, help="Ordner mit <slug>/produkt.json und <slug>/bilder/")
    ap.add_argument("--ziel", type=Path, required=True)
    ap.add_argument("--wahl", type=Path, help="download-wahl.json (renderer.downloads --wahl)")
    ap.add_argument("--bilder", type=Path, help="Ordner mit <slug>/<bild-id>.img statt <artikel>/<slug>/bilder/ "
                                                "(Cache von renderer.zusatzbilder: ~/sv-medien-elfenidee/shopbilder)")
    ap.add_argument("--bilder-nachladen", action="store_true",
                    help="fehlende Shopbilder im Zwischenspeicher (--bilder) von elfenidee.com laden (nur lesend, braucht Netz)")
    ap.add_argument("--logo", type=Path, help="elfenidee-Logo für emborado (PNG mit Transparenz), wird in jedes Foto gelegt")
    ap.add_argument("--ohne-logo", action="store_true", help="Fotos ohne Logo kopieren (nur zum Ausprobieren)")
    ap.add_argument("--logo-breite", type=float, default=LOGO_BREITE, help="Logobreite als Anteil der Bildbreite (0,33)")
    ap.add_argument("--logo-ecke", choices=("auto",) + ECKEN, default="auto",
                    help="auto: dorthin, wo das Logo das Motiv nicht verdeckt (Standard)")
    ap.add_argument("--stapel-mb", type=float, default=80,
                    help="Größe je Stapel in MB (emborado: 100 MB je Upload-Vorgang, 50 MB je Einzeldatei)")
    ap.add_argument("--nur", help="Slugs, durch Komma getrennt (Probelauf mit wenigen Artikeln)")
    a = ap.parse_args(argv)
    auswahl = json.loads(a.auswahl.read_text(encoding="utf-8"))
    wahl = json.loads(a.wahl.read_text(encoding="utf-8")) if a.wahl else None
    nur = set(a.nur.split(",")) if a.nur else None
    erg = vorbereiten(auswahl, a.originale, a.artikel, a.ziel, wahl, a.stapel_mb, nur, a.bilder,
                      a.logo, a.ohne_logo, a.logo_breite, a.logo_ecke, a.bilder_nachladen)
    print((a.ziel / "bericht.md").read_text(encoding="utf-8"), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
