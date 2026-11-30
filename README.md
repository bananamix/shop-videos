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

Maßgeblich ist das Konzept in `bananamix/vps-ops`, `docs/shops/konzept-shop-videos.md`, Abschnitt 6 „Phasen“. Kurzfassung (Stand 30.11.2026):

| Phase | Inhalt | Stand |
|---|---|---|
| 0 Bestandsaufnahme | Artikel, Attribute, Videofelder, Upload-Grenze; Anzeige über WooCommerce-Galerie-Video (Weg B) | ✅ erledigt |
| 1 Prototyp lokal | Renderer, Vorlagen `standard` + `xmas`, Skill `produktvideo`, SEO-Angaben, Tests | 🟡 gemergt; Abnahme: 3 Clips gefallen, 15 s, Text im sicheren Bereich. Reels (9:16) noch erste Fassung |
| 2 Vorlagen ausbauen | Zuordnung Attribute → Platzhalter, automatische Auswahl, Caption-Vorlage, Stichprobe 20 Artikel je Vorlage | offen |
| 3 Galerie-Anzeige | Endpunkt `produktvideo` (MU-Plugin), erst an einem Artikel | offen, Server nötig |
| 4 Renderer auf dem VPS + Massenlauf | Stack `shop-video`, n8n-Workflows, Stapel über mehrere Nächte | offen, Server nötig |
| 5 Posten | Meta-App, Workflow „Posten“, 1 Reel/Tag | offen, Server nötig |
| 6 Ausbau | eigene Medien, A/B-Vorlagen, Kennzahlen, danach elfenidee | offen |

Phasen 1 und 2 brauchen weder Server noch Zugangsdaten. Den Stand bitte im Konzept pflegen und diese Tabelle danach nachziehen.
