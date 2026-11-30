# shop-videos

Generieren von Produktvideos.

Erzeugt aus Produktdaten und -bildern 15-Sekunden-Clips mit Textoverlay und Call to Action:

| Datei | Format | Zweck |
|---|---|---|
| `galerie_1x1.mp4` | 1080×1080 | Video in der WooCommerce-Produktgalerie |
| `reel_9x16.mp4` | 1080×1920 | Instagram/Facebook Reels |
| `*_cover.jpg` | wie Video | Vorschaubild (Poster) |
| `caption.txt` | Text | Beschreibung für den Post |

Ablauf eines Clips: Hook (3 s) → Detailbilder mit je einer Info-Zeile (8 s) → Abschluss mit Logo und „Download now“ (4 s). Ton: leere Tonspur.

## Lokal ausführen

Voraussetzungen: Python ≥ 3.11, ffmpeg, Schrift Inter (Debian/Ubuntu: `fonts-inter`).

```bash
pip install -r requirements.txt
python3 -m unittest discover -s tests
python3 -m renderer.render beispiele/* --datum 2026-11-30
```

Ergebnis in `ausgabe/<slug>/` (nicht im Repo).

## Neue Vorlage

Datei `vorlagen/elvesideas/<name>.yml` anlegen (Muster: `standard.yml`, `xmas.yml`), Platzhalter siehe `renderer/daten.py` → `platzhalter()`. Danach Tests laufen lassen.

## Stand

Phase 1 (Prototyp lokal) – siehe Konzept in `bananamix/vps-ops`, `docs/shops/konzept-shop-videos.md`.
