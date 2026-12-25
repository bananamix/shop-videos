# n8n-Workflows für die Shop-Videos

Quelle ist Git (Regel 2 in `vps-ops/docs/n8n.md`): Code der Code-Knoten in `src/`, Aufbau in `bauen.py`, Ergebnis in `workflows/`.
Nach jeder Änderung `python3 n8n/bauen.py` ausführen. Die Tests (`tests/test_n8n.py`) prüfen, dass `workflows/` aktuell ist.

| Datei | Workflow | Zeitplan | tut |
|---|---|---|---|
| `workflows/video-abgleich.json` | Shop elvesideas – Video Abgleich | täglich 03:40 | Katalog aus der Store API nach `jobs/katalog/`, wartet 60 s auf `auftraege.json`, lädt die Bilder der ersten `anzahl` Aufträge nach `jobs/eingang/<slug>/` und schreibt zuletzt `bereit` |
| `workflows/video-galerie.json` | Shop elvesideas – Video Galerie | täglich 04:40 | lädt jedes fertige Video samt Poster in die Mediathek, ordnet es über den Endpunkt `produktvideo` dem Produkt zu und schreibt `hochgeladen.json`; meldet Renderfehler der letzten 26 Stunden als Fehler |

| `workflows/video-abgleich-elfenidee.json` | Shop elfenidee – Video Abgleich | täglich 00:40 | wie oben, für elfenidee (seit 15.12.2026, `docs/elfenidee.md`) |
| `workflows/video-galerie-elfenidee.json` | Shop elfenidee – Video Galerie | täglich 01:40 | wie oben, Endpunkt `elfenidee/v1/produktvideo` |
| `workflows/pinterest-posten-elfenidee.json` | Shop elfenidee – Pinterest posten | täglich 19:10 | höchstens ein freigegebener Pin je Tag (`jobs/pinterest/freigabe.txt`), Details in `docs/pinterest.md`; Credential „Pinterest elfenidee – OAuth“ (OAuth2 API, erneuert sich selbst) |
| `workflows/pinterest-posten-elvesideas.json` | Shop elvesideas – Pinterest posten | täglich 16:10 | wie elfenidee, eigenes Credential „Pinterest elvesideas – OAuth“ (OAuth2 API, Konto elvesideas); **vorbereitet, nicht importiert**, `docs/pinterest.md` „Zweites Konto elvesideas“ |
| `workflows/pinterest-test-elfenidee.json` | Shop elfenidee – Pinterest Test (Trial) | nur von Hand | legt **einen** Pin aus `jobs/pinterest/<slug>/` an (Video + `seo.json`), in der Sandbox von Pinterest; kein Zeitplan (17.12.2026, Phase 6) |
| `workflows/facebook-posten-elvesideas.json` | Shop elvesideas – Facebook posten | täglich 18:10 | höchstens ein freigegebenes Reel je Tag auf die Facebook-Seite; Credential „Facebook elvesideas – Seite“ (Header Auth); **nicht importiert**, `docs/facebook.md` |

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

## Pinterest Test (Trial), Einrichten

Alle Pinterest-Angaben stammen aus dem Gedächtnis und sind **ungeprüft**; der erste Lauf zeigt, wo etwas abweicht (Fehlermeldungen nennen die Stelle).

1. **Zugriff:** Pinterest-Entwicklerportal → Meine Apps → App `elfenidee.com` → Verwalten → Zugriffstoken erzeugen (Rechte: Boards lesen und schreiben, Pins lesen und schreiben). Trial-Zugriff arbeitet nur in der **Sandbox** (`api-sandbox.pinterest.com`), die Pins sieht nur das eigene Konto.
2. **n8n (SSH-Tunnel zum Editor nötig):** Credentials → Add → „Header Auth“, Name `Pinterest elfenidee – Zugang`, Name des Headers `Authorization`, Wert `Bearer ` und dahinter das Zugriffstoken. Allowed Domains: `api-sandbox.pinterest.com`. Das Zugriffstoken nirgends sonst eintragen.
3. **Importieren:** `workflows/pinterest-test-elfenidee.json` (Datei vom Merge-Commit). In den Knoten „Boards laden“, „Testboard anlegen“, „Medien anmelden“, „Status abfragen“ und „Pin anlegen“ die Zugangsdaten aus Schritt 2 wählen. „Video hochladen“ bekommt keine.
4. **Artikel bereitlegen:** Ordner `/opt/stack/shop-video/jobs/elfenidee/pinterest/<slug>/` mit dem Galerie-Video und der `seo.json` desselben Rendervorgangs (beides erzeugt `renderer.render`).
5. **Starten:** im Knoten „Einstellungen“ `slug` eintragen (optional `board`), „Execute workflow“. Fehlt in der Sandbox ein Board, legt der Workflow ein geheimes Testboard an (nur dort).
6. **Ergebnis:** `gepostet.json` im Artikelordner. Ein zweiter Lauf mit demselben `slug` bricht ab, bis die Datei gelöscht ist.

Nach dem Upgrade auf Standard: `api` in „Einstellungen“ auf `https://api.pinterest.com/v5` setzen und das Zugriffstoken im Credential ersetzen (Allowed Domains `api.pinterest.com`). Dann sucht der Workflow ein vorhandenes Board und legt keins mehr an. Außerdem `mit_link` auf `true` setzen: In der Sandbox lehnt Pinterest Pins mit Link ab (Test 17.12.2026, HTTP 400 „This site doesn't allow you to save Pins“), nach dem Upgrade ist der Link nötig und muss erneut geprüft werden. Zeitplan, Freigabe und Warteschlange folgen (`docs/pinterest.md`).

## Pinterest posten, Credential OAuth2 (je Konto eines)

Ein Zugriffstoken gilt 30 Tage (Pinterest-Entwicklerdoku, 21.12.2026). Deshalb nutzt „Pinterest posten“ ein **OAuth2-Credential**: n8n tauscht beim Ablauf den Refresh-Token selbst ein (60 Tage, bei jeder Erneuerung wieder verlängert). Ein von Hand eingetragenes Token reicht nicht. Der Test-Workflow bleibt bei Header Auth (Sandbox-Token). **Ungeprüft**, bis der erste Lauf mit Standard-Zugang gelungen ist.

1. **Redirect-URI festlegen (SSH-Tunnel zum Editor nötig):** Credentials → Add → „OAuth2 API“. n8n zeigt unten die „OAuth Redirect URL“ (bei Aufruf über den Tunnel etwa `http://localhost:5678/rest/oauth2-credential/callback`). Diese Adresse im Pinterest-Portal unter Meine Apps → `elfenidee.com` → Verwalten → Konfigurieren → Redirect URIs eintragen, **genau** so.
2. **Felder (ohne Geheimnisse):** Name `Pinterest elfenidee – OAuth` bzw. `Pinterest elvesideas – OAuth`; Grant Type „Authorization Code“; Authorization URL `https://www.pinterest.com/oauth/`; Access Token URL `https://api.pinterest.com/v5/oauth/token`; Scope `boards:read boards:write pins:read pins:write`; Authentication „Header“ (Pinterest verlangt Basic-Anmeldung mit App-ID und Secret am Token-Endpunkt); Auth URI Query Parameters leer; Allowed HTTP Request Domains `api.pinterest.com`. App-ID und Secret nur hier eintragen.
3. **Verbinden:** „Connect my account“ klicken, **im Browser beim jeweiligen Pinterest-Konto angemeldet sein** (elfenidee bzw. elvesideas), Zugriff erlauben. Danach in den HTTP-Knoten des Workflows dieses Credential wählen.
4. **Live schalten:** im Knoten „Einstellungen“ `api` auf `https://api.pinterest.com/v5` (das OAuth2-Credential zeigt auf die Produktion, nicht auf die Sandbox).
5. **Kontrolle:** `GET /user_account` mit dem Credential, sonst im Pinterest-Portal das Token prüfen. Läuft der Refresh-Token ab (länger als 60 Tage kein Lauf), muss „Connect my account“ wiederholt werden; der Workflow meldet das als 401 an den Error-Workflow.
