"""Stickdatei-ZIP aus den Download-Dateien des Shops (Clemens, 14.12.2026).

In den Artikeleigenschaften (WooCommerce, „Herunterladbare Dateien“) steht die richtige ZIP; bei Variantenartikeln
steht sie bei den Varianten. Für die Sticksimulation und die Stichzahl gilt immer die **kleinste** Variante
(kleinste Rahmengröße: „10 x 10 cm“ vor „13 x 18 cm“, „small“ vor „medium“), in beiden Shops.

Export (nur Dateinamen, keine Links; bei adm-cab, lesend):  siehe docs/server.md, Abschnitt „Download-Dateien“
Prüfung:  python3 -I renderer/downloads.py <downloads.json> <originale> [--liste liste.json] [--wahl wahl.json]

Ordnet jedem Artikel die ZIP der kleinsten Variante (bzw. die Download-Datei eines einfachen Artikels) zu und sucht
sie per Dateiname (ohne Groß-/Kleinschreibung) in den Originalen. WordPress hängt beim Hochladen oft „-1“ oder eine
Zufallsfolge („-jzwpdj“) an: Findet sich der Name nicht, wird er ohne diesen Zusatz gesucht. Gibt es den Namen
mehrfach, gilt die Kopie, die die Zuordnung (liste.json, `stickdateien`) schon beim Artikel führt, sonst die Kopie
außerhalb von ALT-/alt-Ordnern, im Ordner mit der Nummer der Datei, am wenigsten tief (gleicher Name, gleiche Datei).
Mit --wahl entsteht {slug: relativer Pfad, oder null, wenn der Download keine ZIP ist: kein Video} (`download-wahl.json` neben liste.json), das
renderer.zuordnung.gewaehlte_zip vor der bisherigen Regel nimmt.

Nur Standardbibliothek: läuft auch ohne Image direkt auf dem Server.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

GROESSE = re.compile(r"(\d{2,3})\s*[x×]\s*(\d{2,3})", re.IGNORECASE)
NAME_GROESSE = re.compile(r"(?<!\d)(10|13|15|16|18|20|24)(10|18|25|26|30|36)(?!\d)")   # 1010, 1318, 2030 im Dateinamen
WORTE = {"mini": 0, "extra small": 1, "small": 2, "klein": 2, "medium": 3, "mittel": 3, "large": 4, "gross": 4,
         "groß": 4, "extra large": 5, "xl": 5}


def flaeche(texte: list[str]) -> float | None:
    """Rahmengröße aus Attributwerten oder Dateinamen als Fläche (cm²) bzw. Rang; None, wenn nichts erkennbar."""
    for t in texte:
        m = GROESSE.search(t)
        if m:
            return int(m.group(1)) * int(m.group(2))
    for t in texte:
        low = t.lower()
        for wort in sorted(WORTE, key=len, reverse=True):
            if re.search(rf"(?<![a-z]){re.escape(wort)}(?![a-z])", low):
                return float(WORTE[wort])          # Rang < jede echte Fläche; nur untereinander verglichen
    for t in texte:
        m = NAME_GROESSE.search(t)
        if m:
            return int(m.group(1)) * int(m.group(2))
    return None


def kleinste_variante(varianten: list[dict]) -> dict | None:
    """Variante mit Download-Datei und kleinster Größe; ohne erkennbare Größe die erste mit Datei."""
    mit_datei = [v for v in varianten if v.get("dateien")]
    if not mit_datei:
        return None
    def schluessel(v):
        werte = [str(x) for x in (v.get("attribute") or {}).values()] + list(v["dateien"])
        f = flaeche(werte)
        return (f is None, f if f is not None else 0)
    return min(mit_datei, key=schluessel)


def datei_waehlen(eintrag: dict) -> tuple[str | None, str]:
    """(Dateiname, Herkunft) für einen exportierten Artikel."""
    if eintrag.get("varianten"):
        v = kleinste_variante(eintrag["varianten"])
        if v is not None:
            dateien = [d for d in v["dateien"] if d.lower().endswith(".zip")] or v["dateien"]
            return dateien[0], f"Variante {v.get('sku') or v.get('id')}"
    dateien = [d for d in eintrag.get("dateien", []) if d.lower().endswith(".zip")] or eintrag.get("dateien", [])
    if not dateien:
        return None, "keine Download-Datei"
    if len(dateien) > 1:
        # mehrere Downloads: eine Zugabe ohne Artikelnummer im Namen („Urlaubsmotive-Mini.zip“ bei den
        # Lago-Artikeln) ist nicht das Produkt, wenn andere Dateien eine Nummer tragen. Dann die kleinste
        # erkennbare Größe (Kritzelvogel-Fußball: 5305-…1010 vor 5306-…1318, auch wenn die SKU 5306 lautet).
        mit_nummer = [d for d in dateien if re.search(r"(?<!\d)\d{4}(?!\d)", d)]
        dateien = sorted(mit_nummer or dateien, key=lambda d: (flaeche([d]) is None, flaeche([d]) or 0))
    return dateien[0], "Artikel"


ZUSATZ = re.compile(r"-(?:\d{1,2}|(?=[a-z0-9]*[a-z])[a-z0-9]{6})$")   # WordPress: „-1“, „-2“, „-jzwpdj“
UNWICHTIG = re.compile(r"(?:^|/)[^/]*(?:\balt\b|nicht ?ver[öo]ffentlicht)[^/]*/", re.IGNORECASE)
NUMMER = re.compile(r"^(\d{4})")


def ohne_zusatz(name: str) -> str:
    """„5222-Lace-3D-ElfensternSet1010-jzwpdj.zip“ → „5222-lace-3d-elfensternset1010.zip“ (klein)."""
    stamm, _, endung = name.lower().rpartition(".")
    return f"{ZUSATZ.sub('', stamm)}.{endung}"


def beste_kopie(treffer: list[str], name: str) -> str:
    """Bei gleichem Dateinamen an mehreren Orten: nicht aus ALT-/alt-Ordnern, im Ordner mit der Nummer der Datei,
    unter Elfenidee-Shop-…/Freebies statt in Sammelordnern wie ZIP/, am wenigsten tief."""
    m = NUMMER.match(name)
    def rang(p: str):
        ordner = p.rsplit("/", 1)[0] if "/" in p else ""
        return (bool(UNWICHTIG.search(ordner + "/")),
                not (m and any(t.startswith(m.group(1)) for t in ordner.split("/"))),
                not p.lower().startswith(("elfenidee-shop-", "freebies")),
                p.count("/"), p)
    return min(treffer, key=rang)


def zuordnen(export: list[dict], originale: Path, liste: dict | None = None) -> dict:
    nach_name: dict[str, list[str]] = defaultdict(list)
    nach_stamm: dict[str, list[str]] = defaultdict(list)
    for z in originale.rglob("*"):
        if z.is_file() and z.suffix.lower() == ".zip":
            rel = z.relative_to(originale).as_posix()
            nach_name[z.name.lower()].append(rel)
            nach_stamm[ohne_zusatz(z.name)].append(rel)
    bekannt = (liste or {}).get("stickdateien", {})
    erg = {"wahl": {}, "nicht_gefunden": [], "mehrdeutig": [], "ohne_datei": [], "anders_als_regel": [],
           "ohne_zusatz": [], "keine_zip": []}
    for e in export:
        slug = e["slug"]
        name, herkunft = datei_waehlen(e)
        if name is None:
            erg["ohne_datei"].append(slug)
            continue
        if not name.lower().endswith(".zip"):
            erg["keine_zip"].append(f"{slug}: {name} – kein Video")
            erg["wahl"][slug] = None           # renderer.zuordnung.kein_video
            continue
        treffer = sorted(nach_name.get(name.lower(), []))
        if not treffer:                    # ohne WordPress-Zusatz, notfalls zweimal („-02-jpptbh“, „-01-5thqr3“)
            treffer = sorted(nach_stamm.get(ohne_zusatz(name), []))
            if not treffer:
                treffer = sorted(nach_stamm.get(ohne_zusatz(ohne_zusatz(name)), []))
            if treffer:
                erg["ohne_zusatz"].append(f"{slug}: {name} → {treffer[0].rsplit('/', 1)[-1]}")
        if len(treffer) > 1:
            beim_artikel = [t for t in treffer if t in bekannt.get(slug, [])]
            gewaehlt = beim_artikel[0] if len(beim_artikel) == 1 else beste_kopie(treffer, name)
            erg["mehrdeutig"].append(f"{slug}: {len(treffer)}× {name}, gewählt {gewaehlt}")
            treffer = [gewaehlt]
        if not treffer:
            regel = (liste or {}).get("stickdatei_wahl", {}).get(slug)
            erg["nicht_gefunden"].append(f"{slug}: {name} ({herkunft}); "
                                         + (f"bisherige Regel: {regel}" if regel else "keine ZIP in der Ablage"))
        else:
            erg["wahl"][slug] = treffer[0]
            regel = (liste or {}).get("stickdatei_wahl", {}).get(slug)
            if regel and regel != treffer[0]:
                erg["anders_als_regel"].append(f"{slug}: {treffer[0]} (bisher {regel})")
    return erg


def bericht(erg: dict, n: int) -> str:
    z = [f"Artikel im Export: {n}, ZIP zugeordnet: {sum(1 for v in erg['wahl'].values() if v)}",
         f"nicht in den Originalen gefunden: {len(erg['nicht_gefunden'])}, mehrdeutig: {len(erg['mehrdeutig'])}, "
         f"ohne Download-Datei: {len(erg['ohne_datei'])}, Download keine ZIP: {len(erg['keine_zip'])}, "
         f"anders als die bisherige Regel: {len(erg['anders_als_regel'])}",
         f"davon gefunden ohne WordPress-Zusatz: {len(erg['ohne_zusatz'])}, mehrfach vorhanden (Kopie gewählt): "
         f"{len(erg['mehrdeutig'])}"]
    for titel, schluessel in (("Nicht gefunden", "nicht_gefunden"), ("Download keine ZIP", "keine_zip"),
                              ("Ohne Download-Datei", "ohne_datei"), ("Mehrfach vorhanden, Kopie gewählt", "mehrdeutig"),
                              ("Gefunden ohne WordPress-Zusatz", "ohne_zusatz"), ("Anders als bisher", "anders_als_regel")):
        if erg[schluessel]:
            z += ["", f"## {titel} ({len(erg[schluessel])})", *(f"- {x}" for x in erg[schluessel])]
    return "\n".join(z) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("export", type=Path, help="JSON aus dem WP-CLI-Export (nur Dateinamen)")
    ap.add_argument("originale", type=Path)
    ap.add_argument("--liste", type=Path, help="liste.json von renderer.zuordnung (für mehrfach vorhandene Namen)")
    ap.add_argument("--wahl", type=Path, help="Ergebnis {slug: ZIP} hierhin schreiben")
    a = ap.parse_args(argv)
    roh = a.export.read_text(encoding="utf-8", errors="replace")
    export = json.loads(roh[roh.index("["):])          # Meldungen von docker compose vor dem JSON überspringen
    liste = json.loads(a.liste.read_text(encoding="utf-8")) if a.liste else None
    erg = zuordnen(export, a.originale, liste)
    if a.wahl:
        a.wahl.write_text(json.dumps(erg["wahl"], ensure_ascii=False, indent=1), encoding="utf-8")
    print(bericht(erg, len(export)), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
