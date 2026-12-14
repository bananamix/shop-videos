"""Stickdatei-ZIP aus den Download-Dateien des Shops (Clemens, 14.12.2026).

In den Artikeleigenschaften (WooCommerce, „Herunterladbare Dateien“) steht die richtige ZIP; bei Variantenartikeln
steht sie bei den Varianten. Für die Sticksimulation und die Stichzahl gilt immer die **kleinste** Variante
(kleinste Rahmengröße: „10 x 10 cm“ vor „13 x 18 cm“, „small“ vor „medium“), in beiden Shops.

Export (nur Dateinamen, keine Links; bei adm-cab, lesend):  siehe docs/server.md, Abschnitt „Download-Dateien“
Prüfung:  python3 -I renderer/downloads.py <downloads.json> <originale> [--liste liste.json] [--wahl wahl.json]

Ordnet jedem Artikel die ZIP der kleinsten Variante (bzw. die Download-Datei eines einfachen Artikels) zu und sucht
sie per Dateiname (ohne Groß-/Kleinschreibung) in den Originalen. Gibt es den Namen mehrfach, gilt die Kopie, die
die Zuordnung (liste.json, `stickdateien`) schon beim Artikel führt; sonst ist er mehrdeutig. Mit --wahl entsteht
{slug: relativer Pfad}, das renderer.zuordnung.gewaehlte_zip vor der bisherigen Regel nimmt.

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
    if len(dateien) > 1:                   # mehrere Downloads: die kleinste erkennbare Größe, sonst die erste
        dateien = sorted(dateien, key=lambda d: (flaeche([d]) is None, flaeche([d]) or 0))
    return dateien[0], "Artikel"


def zuordnen(export: list[dict], originale: Path, liste: dict | None = None) -> dict:
    nach_name: dict[str, list[str]] = defaultdict(list)
    for z in originale.rglob("*"):
        if z.is_file() and z.suffix.lower() == ".zip":
            nach_name[z.name.lower()].append(z.relative_to(originale).as_posix())
    bekannt = (liste or {}).get("stickdateien", {})
    erg = {"wahl": {}, "nicht_gefunden": [], "mehrdeutig": [], "ohne_datei": [], "anders_als_regel": []}
    for e in export:
        slug = e["slug"]
        name, herkunft = datei_waehlen(e)
        if name is None:
            erg["ohne_datei"].append(slug)
            continue
        treffer = sorted(nach_name.get(name.lower(), []))
        if len(treffer) > 1:
            beim_artikel = [t for t in treffer if t in bekannt.get(slug, [])]
            treffer = beim_artikel if len(beim_artikel) == 1 else treffer
        if not treffer:
            erg["nicht_gefunden"].append(f"{slug}: {name} ({herkunft})")
        elif len(treffer) > 1:
            erg["mehrdeutig"].append(f"{slug}: {name} – {len(treffer)}× ({', '.join(treffer[:3])})")
        else:
            erg["wahl"][slug] = treffer[0]
            regel = (liste or {}).get("stickdatei_wahl", {}).get(slug)
            if regel and regel != treffer[0]:
                erg["anders_als_regel"].append(f"{slug}: {treffer[0]} (bisher {regel})")
    return erg


def bericht(erg: dict, n: int) -> str:
    z = [f"Artikel im Export: {n}, ZIP zugeordnet: {len(erg['wahl'])}",
         f"nicht in den Originalen gefunden: {len(erg['nicht_gefunden'])}, mehrdeutig: {len(erg['mehrdeutig'])}, "
         f"ohne Download-Datei: {len(erg['ohne_datei'])}, anders als die bisherige Regel: {len(erg['anders_als_regel'])}"]
    for titel, schluessel in (("Nicht gefunden", "nicht_gefunden"), ("Mehrdeutig", "mehrdeutig"),
                              ("Ohne Download-Datei", "ohne_datei"), ("Anders als bisher", "anders_als_regel")):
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
