# shop-videos

Generieren von Produktvideos.

Erzeugt aus Produktdaten und -bildern 15-Sekunden-Clips mit Textoverlay und Call to Action:

| Datei | Format | Zweck |
|---|---|---|
| `<name>-machine-embroidery-design.mp4` | 1080×1080 | Video in der WooCommerce-Produktgalerie |
| `<name>-machine-embroidery-design-reel.mp4` | 1080×1920 | Instagram/Facebook Reels |
| `…-poster.jpg` | wie Video | Vorschaubild (Poster) |
| `seo.json` | JSON | Titel, Beschreibung, Alt-Text, Schnittplan, VideoObject-Vorlage |
| `caption.txt` | Text | Beschreibung für den Post (nur mit Reel) |

Wie die Videos aussehen sollen (Bewegung, Übergänge, Text, SEO), legt der Skill `.agents/skills/produktvideo/SKILL.md` fest.

Ablauf eines Clips: Hook (2,5 s, Zoom out) → 4 Detail-Einstellungen mit wechselnden Kamerabewegungen und Übergängen, je eine Info-Zeile (9 s) → Abschluss mit Logo und „Download now“ (3,5 s). Bewegungen und Übergänge werden reproduzierbar aus der Produkt-ID gewählt. Ton: leere Tonspur.

## Lokal ausführen

Voraussetzungen: Python ≥ 3.11, ffmpeg, Schrift Inter (Debian/Ubuntu: `fonts-inter`).

```bash
pip install -r requirements.txt
python3 -m unittest discover -s tests
python3 -m renderer.render beispiele/* --datum 2026-11-30
python3 -m renderer.render beispiele/* --formate galerie   # nur quadratisch
```

Ergebnis in `ausgabe/<slug>/` (nicht im Repo).

## Neue Vorlage

Datei `vorlagen/elvesideas/<name>.yml` anlegen (Muster: `standard.yml`, `xmas.yml`), Platzhalter siehe `renderer/daten.py` → `platzhalter()`. Danach Tests laufen lassen.

## Stand

Phase 1 (Prototyp lokal) – siehe Konzept in `bananamix/vps-ops`, `docs/shops/konzept-shop-videos.md`.
