# shop-videos

Generieren von Produktvideos.

Erzeugt aus Produktdaten und -bildern 22,5-Sekunden-Clips mit Textoverlay und Call to Action:

| Datei | Format | Zweck |
|---|---|---|
| `<sku>-<name>-machine-embroidery-design.mp4` | 1080×1080 | Video in der WooCommerce-Produktgalerie |
| `<sku>-<name>-machine-embroidery-design-reel.mp4` | 1080×1920 | Instagram/Facebook Reels |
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

Auf dem Server läuft der Renderer als Dienst ohne Netz im Docker-Container und tauscht Aufträge mit n8n über das Verzeichnis `jobs/` aus: `docs/server.md`.

## Vorlagen

Datei `vorlagen/elvesideas/<name>.yml` anlegen (Muster: `standard.yml`, `xmas.yml`). Danach Tests und Stichprobe laufen lassen.

- **Auswahl:** `auftrag.yml` erzwingt eine Vorlage, sonst gilt die höchste `prioritaet` unter den passenden (`verwendung`, `passt_wenn: tags / kategorien / monate`). Saisonvorlagen (`xmas`, `ostern`, `herbst`) nur für Reels.
- **Alternativen:** `text: ["{name_satz}", "{name_haupt}"]` – die erste nicht leere Fassung, die auf 2 Zeilen passt.
- **Info-Zeilen:** in der Reihenfolge des Vorrangs; leere fallen weg, die ersten 4 kommen ins Video (`max_info_zeilen`).
- **Caption:** höchstens 2200 Zeichen und 30 Hashtags; `ohne_hashtags` lässt Tags anderer Saisons weg.

| Platzhalter | Quelle | Beispiel |
|---|---|---|
| `name_satz` | Name ohne „Machine embroidery …“ und „– freebie“ | Angel with candle in the realm of dreams |
| `name_haupt` | Teil vor dem Gedankenstrich | Wild crocus |
| `art` | Kategorie FSL, Tag „in the hoop“ oder „ITH“ im Namen | Free standing lace (FSL) |
| `varianten` | Attribut size / type | 3 sizes: small · medium · large · 23 motifs to choose from |
| `masse` | Kurzbeschreibung, nur eindeutige Maße ohne Größenauswahl; Zoll aus cm berechnet | Size: 9.7 × 16.6 cm (3.8 × 6.5 in) |
| `stiche` | Kurzbeschreibung, nur eindeutige Zahlen | 11 colours · 22500 stitches |
| `gratis`, `download` | Kategorie „free embroidery“ | Free download / sonst leer bzw. Instant download |
| `formate`, `domain` | `stil.yml` | |
| `beschreibung_kurz`, `link`, `tag_hashtags` | Beschreibung, Permalink, Tags + Art | |

## Stichprobe

Prüft alle Vorlagen gegen echte Artikel, ohne zu rendern (höchstens 20 je Vorlage, `--anzahl`). Eingabe sind gespeicherte Antworten der öffentlichen Store API:

```bash
curl -s "https://elvesideas.com/wp-json/wc/store/v1/products?per_page=100&page=1" > /tmp/p1.json
curl -s "https://elvesideas.com/wp-json/wc/store/v1/products?per_page=100&page=2" > /tmp/p2.json
python3 -m renderer.pruefen /tmp/p1.json /tmp/p2.json > /tmp/stichprobe.md
```

Letzter Lauf: `berichte/stichprobe-2026-12-06.md`.

## Stand

Maßgeblich ist das Konzept in `bananamix/vps-ops`, `docs/shops/konzept-shop-videos.md`, Abschnitt 6 „Phasen“. Kurzfassung (Stand 08.12.2026):

| Phase | Inhalt | Stand |
|---|---|---|
| 0 Bestandsaufnahme | Artikel, Attribute, Videofelder, Upload-Grenze; Anzeige über WooCommerce-Galerie-Video (Weg B) | ✅ erledigt |
| 1 Prototyp lokal | Renderer, Vorlagen `standard` + `xmas`, Skill `produktvideo`, SEO-Angaben, Tests | 🟡 gemergt; Abnahme: 3 Clips gefallen, 15 s, Text im sicheren Bereich. Reels (9:16) noch erste Fassung |
| 2 Vorlagen ausbauen | Zuordnung Attribute → Platzhalter, automatische Auswahl, Caption-Vorlage, Stichprobe 20 Artikel je Vorlage | ✅ 06.12.2026 (PR 3): Platzhalter, Vorlagen `ostern`/`herbst`, Stichprobe 107/107 ok, Texte abgenommen |
| 3 Galerie-Anzeige | Endpunkt `produktvideo` (MU-Plugin), erst an einem Artikel | ✅ 06.12.2026: Endpunkt auf dem Server, Galerie-Video an „Freshly Hatched Chick“, WooCommerce-Galerie in Flatsome an (`wordpress/README.md`) |
| 4 Renderer auf dem VPS + Massenlauf | Stack `shop-video`, n8n-Workflows, Stapel über mehrere Nächte | ✅ 08.12.2026: Image `073fc0e`, beide Workflows in n8n veröffentlicht (Abgleich 03:40, Galerie 04:40), alle 107 Artikel haben ein Galerie-Video (fünf Läufe an einem Vormittag, 0 Fehler). Ablauf und Prüfbefehle: `docs/server.md` |
| 5 Qualität + Originalmedien (neu 08.12.2026) | OneDrive-Originale (Ordner je Jahr/Artikelnummer, Doppelte, Namen ohne Nummer), Zuordnungsliste, Renderer mit Originalen, Vorlagen/Schnitt/Bewegung überarbeiten, alle 107 neu rendern | 🟡 gestartet 10.12.2026: `renderer/zuordnung.py` (Zuordnungsliste, getestet mit Testdaten), `renderer/motivwahl.py` (Motiv und Drehung der Sticksimulation aus dem Vergleich mit den Fotos, 12.12.2026), `renderer/zusatzbilder.py` (zusätzliche Originalfotos neben den Shopbildern, 12.12.2026), `renderer/prototyp.py` + `renderer/varianten.py` (neuer Stil, 10 Varianten, 22,5 s, Zitat-Karte, Kamerafahrt statt Video; noch nicht im Dienst). Maßstab und Werkzeuge: `docs/qualitaet-phase5.md`. Offen: Zugang zu den Originalen, Abnahme der Qualitätskriterien durch Clemens |
| 6 Pinterest (neu) | Reel-Renderer 9:16, Pin-Texte mit Link, Pinterest-API, Workflow mit Freigabe | 🟡 Pin-Texte seit 13.12.2026 (`renderer.seo.pinterest`, PR 59), deutsch für elfenidee seit 15.12.2026 (`pinterest_de`). **Start nur mit dem elfenidee-Konto** (Clemens, 15.12.2026; `vps-ops`, Konzept Entscheidung 16); Pinterest-API und Workflow offen |
| 7 Instagram/Facebook (früher 5) | Meta-App, Workflow „Posten“, 1 Reel/Tag | offen. **Nicht vergessen (Clemens, 13.12.2026): Facebook-Caption/-Texte** (eigene Caption ohne Hashtag-Block, Link in den Shop) in `renderer/seo.py` anlegen, wie `pinterest()`; machen wir später |
| 8 Ausbau (früher 6) | A/B-Vorlagen, Kennzahlen | offen |
| elfenidee (vorgezogen 13.12.2026) | gleiche Grundformen und Ordner wie elvesideas, Texte deutsch; zuerst fehlende Originalordner nachladen, dann Struktur, Proben, später Dienst | 🟡 Plan und Shopdaten: `docs/elfenidee.md`; `scripts/shop_luecken.py` |

Phasen 1 und 2 brauchen weder Server noch Zugangsdaten. Den Stand bitte im Konzept pflegen und diese Tabelle danach nachziehen.
