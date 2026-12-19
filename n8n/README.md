# n8n-Workflows für die Shop-Videos

Quelle ist Git (Regel 2 in `vps-ops/docs/n8n.md`): Code der Code-Knoten in `src/`, Aufbau in `bauen.py`, Ergebnis in `workflows/`.
Nach jeder Änderung `python3 n8n/bauen.py` ausführen. Die Tests (`tests/test_n8n.py`) prüfen, dass `workflows/` aktuell ist.

| Datei | Workflow | Zeitplan | tut |
|---|---|---|---|
| `workflows/video-abgleich.json` | Shop elvesideas – Video Abgleich | täglich 03:40 | Katalog aus der Store API nach `jobs/katalog/`, wartet 60 s auf `auftraege.json`, lädt die Bilder der ersten `anzahl` Aufträge nach `jobs/eingang/<slug>/` und schreibt zuletzt `bereit` |
| `workflows/video-galerie.json` | Shop elvesideas – Video Galerie | täglich 04:40 | lädt jedes fertige Video samt Poster in die Mediathek, ordnet es über den Endpunkt `produktvideo` dem Produkt zu und schreibt `hochgeladen.json`; meldet Renderfehler der letzten 26 Stunden als Fehler |

| `workflows/video-abgleich-elfenidee.json` | Shop elfenidee – Video Abgleich | täglich 00:40 | wie oben, für elfenidee (seit 15.12.2026, `docs/elfenidee.md`) |
| `workflows/video-galerie-elfenidee.json` | Shop elfenidee – Video Galerie | täglich 01:40 | wie oben, Endpunkt `elfenidee/v1/produktvideo` |
| `workflows/pinterest-posten-elfenidee.json` | Shop elfenidee – Pinterest posten | täglich 19:10 | höchstens ein freigegebener Pin je Tag (`jobs/pinterest/freigabe.txt`), Details in `docs/pinterest.md`; Credential „Pinterest elfenidee – Zugang“ (Header Auth) |

Was sich je Shop unterscheidet (URL, `jobs`, Zeiten, Zugangsdaten), steht in `SHOPS` in `bauen.py`. Für elfenidee liegt `jobs/` unter `/home/node/.n8n-files/shop-video/elfenidee`.

Protokoll zwischen n8n und Renderer: `docs/server.md`. In n8n liegt `jobs/` unter `/home/node/.n8n-files/shop-video`.
Einstellungen stehen im ersten Knoten „Einstellungen“: `shop`, `jobs` und `anzahl` (höchstens so viele Artikel je Lauf; Abgleich erst 10, später 30).

## Einrichten (einmalig)

1. **Anwendungspasswort:** WordPress elvesideas → Benutzer → `medien-bot` → Anwendungspasswörter, Name `n8n`. Das Passwort nur in Schritt 2 eintragen, nirgends sonst.
2. **Zugangsdaten in n8n:** Credentials → Add → „Basic Auth“, Name `Shop elvesideas – medien-bot`, User `medien-bot`, Password = Anwendungspasswort.
3. **Importieren:** Beide Dateien aus `workflows/` importieren (⋯ → Import from File; die Datei vom Merge-Commit).
4. Im Galerie-Workflow in den drei Knoten „Poster hochladen“, „Video hochladen“ und „Video zuordnen“ die Zugangsdaten aus Schritt 2 wählen.
5. In beiden Workflows: ⋯ → Settings → Error workflow → „VPS – Fehlermeldung“. Tag `shop-videos`.

## Erster Lauf

1. **Abgleich von Hand starten** (Execute workflow). Er schreibt nur in `jobs/`, im Shop ändert sich nichts. Nach etwa 3 Minuten liegen 10 Videos in `/opt/stack/shop-video/jobs/fertig/`.
2. **Ansehen:** die Videos auf den PC holen (Befehl aus der Session) und durchsehen. Gefällt eins nicht, `auftraege/elvesideas/<slug>.yml` anlegen (z. B. `ohne_bilder`), bevor hochgeladen wird.
3. **Galerie von Hand starten.** Erst damit wird im Shop etwas geändert: 10 Videos in der Mediathek, je ein Galerie-Video an 10 Produkten. Danach die Produktseiten ansehen.
4. Erst dann beide Workflows veröffentlichen (Zeitpläne an) und `anzahl` im Abgleich auf 30 setzen. 107 Artikel sind damit nach vier Nächten durch.

**Zurücknehmen:** `DELETE /wp-json/elvesideas/v1/produktvideo/<id>` (siehe `wordpress/README.md`) entfernt das Video vom Produkt. Die Dateien bleiben in der Mediathek.

## Stand auf dem Server (08.12.2026)

Beide Workflows sind in n8n veröffentlicht (Zeitplan an, Error-Workflow „VPS – Fehlermeldung“). Der Probelauf mit 10 Artikeln und der Massenlauf über alle 107 Artikel liefen ohne Fehler, Ablauf und Fehlerbilder stehen in `docs/server.md`. Zwei Stolperstellen bei der Einrichtung:

- Im Credential bei „Allowed Domains“ genau `elvesideas.com` eintragen (ein Tippfehler lässt die Zugangsdaten stillschweigend weg und endet in *Authorization failed*).
- Das Anwendungspasswort von `medien-bot` lässt sich auf dem Server mit WP-CLI anlegen (Befehl in `docs/server.md`). Es steht dann nur im n8n-Credential. Vorher mit der Passwortliste prüfen, ob schon eins existiert.

## Lokal getestet (06.12.2026)

- Getestet mit dem Image `n8nio/n8n:2.49.8` wie auf dem Server, dem Renderer-Image und einer WordPress-Attrappe statt des Shops.
- **Abgleich:** 107 Artikel aus der echten Store API, 3 Artikel geladen und gerendert.
- **Galerie:** 3 × Poster und Video mit Titel und Alt-Text hochgeladen, Endpunkt mit den richtigen IDs aufgerufen, Stand gespeichert.
- **Zweiter Abgleich:** nur noch 104 offen.
- Ein Renderfehler wird als Fehler gemeldet.
- **Nicht getestet:** Upload in den echten Shop (Rechte von `medien-bot`, Upload-Grenze) und die Fehler-Mail. Das zeigt der erste Lauf.
