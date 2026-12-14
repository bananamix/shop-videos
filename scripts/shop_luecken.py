"""Welche Artikelordner eines Shops fehlen lokal? (nur lesend: Store API, rclone lsf, Dateiliste)

Aufruf (auf adm-cab): python3 scripts/shop_luecken.py <shop-domain> <lokale-originale> <rclone-wurzel> <ausgabeordner>
Beispiel:             python3 scripts/shop_luecken.py elfenidee.com ~/eingang-medien/onedrive-originale onedrive:elfenidee-shop/Aktuell-Veroeffentlicht ~/zuordnung-elfenidee

Schreibt in <ausgabeordner>: produkte.json, varianten.json (Store API, öffentlich), fehlend.txt (SKU -> Ordner im OneDrive).
Der Ordner- oder Dateiname beginnt mit der Artikelnummer (SKU); Unterordner und Dateien zählen mit (Sets mit Einzelartikeln, Größenpaare).
"""
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path


def seiten(domain: str, art: str) -> list[dict]:
    alle, n = [], 1
    while True:
        url = f"https://{domain}/wp-json/wc/store/v1/products?per_page=100&page={n}" + ("&type=variation" if art == "variation" else "")
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "shop-luecken"}), timeout=60) as r:
            teil = json.load(r)
        if not teil:
            return alle
        alle += teil
        n += 1


def skus(produkte: list[dict], varianten: list[dict]) -> dict[str, str]:
    """{sku: slug oder Produkt-ID des Elternartikels}"""
    slug = {p["id"]: p["slug"] for p in produkte}
    erg = {}
    for p in produkte:
        if str(p.get("sku") or "").strip():
            erg[str(p["sku"]).strip()] = p["slug"]
    for v in varianten:
        s = str(v.get("sku") or "").strip()
        if s:
            erg.setdefault(s, slug.get(int(v.get("parent") or 0), f"Produkt {v.get('parent')}"))
    return erg


def nummern_von_namen(namen: list[str]) -> set[str]:
    """Führende Artikelnummer jedes Ordner- oder Dateinamens (z. B. '5346-Heissluftballon' -> '5346').

    Auch mit Unternummer ('5250-01-Kritzelvogel' -> '5250-01' und '5250'). Dateinamen zählen mit: Bei Größenpaaren
    liegen die Dateien beider Artikel oft im Ordner der anderen Größe ('5786-Sternenbaum-13x18/5785-Sternenbaum-10x10.zip').
    """
    erg: set[str] = set()
    for n in namen:
        m = re.match(r"^(\d{3,5})(-\d{1,2})?[-_ ]", n.rstrip("/").split("/")[-1].strip())
        if m:
            erg.add(m.group(1))
            if m.group(2):
                erg.add(m.group(1) + m.group(2))
    return erg


def main() -> None:
    domain, lokal, wurzel, aus = sys.argv[1], Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
    aus.mkdir(parents=True, exist_ok=True)
    produkte, varianten = seiten(domain, "alle"), seiten(domain, "variation")
    (aus / "produkte.json").write_text(json.dumps(produkte, ensure_ascii=False), encoding="utf-8")
    (aus / "varianten.json").write_text(json.dumps(varianten, ensure_ascii=False), encoding="utf-8")
    shop = skus(produkte, varianten)
    hier = nummern_von_namen([p.name for p in lokal.rglob("*")])      # Ordner und Dateien
    fehlt = {s: a for s, a in shop.items() if s not in hier}
    ls = subprocess.run(["rclone", "lsf", "-R", "--dirs-only", "--max-depth", "5", wurzel], capture_output=True, text=True, check=True)
    remote = [z.rstrip("/") for z in ls.stdout.splitlines() if z.strip()]
    zeilen, ohne, unter = [], [], []
    for s, a in sorted(fehlt.items()):
        treffer = [p for p in remote if re.match(rf"^{re.escape(s)}[-_ ]", p.split("/")[-1])]
        basis = s.split("-")[0] if "-" in s else (s[:4] if re.fullmatch(r"\d{6}", s) else "")
        if treffer:
            zeilen.append((s, a, treffer))
        elif basis and basis in hier:      # Unternummer (Variante/Einzelmotiv): Dateien liegen im Ordner der Basisnummer
            unter.append((s, a, [basis]))
        else:
            ohne.append((s, a, treffer))
    text = [f"Artikel im Shop: {len(set(shop.values()))}, SKUs: {len(shop)}, ohne eigenen Ordner lokal: {len(fehlt)}",
            f"davon im OneDrive zu laden: {len(zeilen)}, Unternummer mit Basisordner lokal: {len(unter)}, nirgends gefunden: {len(ohne)}",
            "", "== im OneDrive vorhanden (zu laden) =="]
    text += [f"{s}\t{a}\t" + " | ".join(t) for s, a, t in zeilen]
    text += ["", "== Unternummer, Basisordner lokal vorhanden =="] + [f"{s}\t{a}\tBasis {t[0]}" for s, a, t in unter]
    text += ["", "== nicht im OneDrive gefunden =="] + [f"{s}\t{a}" for s, a, _ in ohne]
    (aus / "fehlend.txt").write_text("\n".join(text) + "\n", encoding="utf-8")
    print("\n".join(text[:2]))
    print(f"Listen in {aus}")


if __name__ == "__main__":
    main()
