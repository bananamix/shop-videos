# Pinterest (Phase 6): Arbeitsplan

Stand: 17.12.2026 · Grundlage: `vps-ops` `docs/shops/konzept-shop-videos.md`, Entscheidung 16 (15.12.2026) · Start **nur mit dem elfenidee-Konto**, deutsche Pin-Texte, 1 Video-Pin pro Tag nach Freigabe durch Clemens. Ein zweites Konto (elvesideas) soll später nur eine Einstellung sein.

Pinterest-API-Angaben unten sind aus dem Gedächtnis; **geprüft** sind nur die im Stand-Abschnitt genannten (Test-Workflow, Sandbox). Offen: `link` im Pin und Verhalten im Live-Konto. Vor dem Bauen in der Pinterest-Entwicklerdoku gegenlesen (Clemens oder eine Session mit Zugriff).

## Stand

| Baustein | Stand |
|---|---|
| Pin-Texte (Titel, Beschreibung, Alt-Text, Link) | ✅ `renderer.seo.pinterest` (en) und `pinterest_de` (de), Tests in `tests/test_seo_pinterest.py`; Freigabe der deutschen Texte durch Clemens offen |
| Gratis-Hinweis | ✅ `stil/elfenidee/stil.yml: pin_gratis_hinweis` |
| Reel 9:16 im Renderer | ✅ `renderer.render --formate reel` |
| Reel im **Dienst** (Server) | ❌ `renderer/dienst.py`: `FORMATE = ("galerie",)`, liefert nur das Galerie-Video |
| Pinterest-Konto elfenidee | 🟡 Unternehmenskonto, Domain verifiziert; **E-Mail unbestätigt**, Boards offen |
| Pinterest-API-Zugang | 🟡 App mit Trial-Zugang, Token als n8n-Credential „Pinterest elfenidee – Zugang“ (Header Auth); Pins nur in der Sandbox `api-sandbox.pinterest.com`. Standard-Zugang offen |
| Test-Workflow „Pinterest Test (Trial)“ (nur n8n, von Clemens) | ✅ Lauf am 18.12.2026 erfolgreich: Board, Medium anmelden, Upload, Status, Pin in der Sandbox. Damit geprüft: S3-Upload-Felder, Status `succeeded`/`failed`, `cover_image_key_frame_time` in Sekunden |
| Reel im Dienst | ✅ `pinterest/elfenidee.yml: aktiv` (steht auf `false`), schreibt `pin.json`, Entwurf in `jobs/pinterest/entwurf/<slug>/` |
| Workflow „Pinterest posten“ | 🟡 gebaut (`n8n/workflows/pinterest-posten-elfenidee.json`, Aufbau nach dem Test-Workflow), noch nicht importiert; `api` steht auf der Sandbox |

## Reihenfolge

1. **Clemens, ohne Code (jetzt):**
   - E-Mail-Adresse des elfenidee-Kontos bestätigen.
   - Boards festlegen (Vorschlag: ein Board je Motivgruppe wie Tiere, Weihnachten, Ostern, Blumen, Gratis-Stickdateien; je Artikel genau ein Board, Zuordnung über Kategorie oder Tag).
   - Deutsche Pin-Texte an 5 bis 10 Artikeln ansehen und freigeben (Liste kommt aus Schritt 3).
2. **Clemens, Pinterest-Entwicklerportal:** App anlegen (Konto elfenidee), Zugriff beantragen. Vermutlich gilt zuerst „Trial“ (Pins nur im Sandbox-Modus sichtbar), echte Pins brauchen „Standard“ nach Prüfung durch Pinterest (meist mit Demo-Video). Das kann Tage dauern, deshalb früh beantragen. Token und App-Schlüssel nur in n8n eintragen, nirgends sonst (Regel 1).
3. **Renderer/Dienst (Claude, ohne Server):**
   - Dienst rendert für Artikel mit Pinterest-Freigabe zusätzlich das Reel (`FORMATE` per Einstellung je Shop, Standard wie bisher nur Galerie) und legt `pin.json` neben `seo.json` ab (Titel, Beschreibung, Alt-Text, Link, Board, Dateiname des Reels, Poster als Titelbild).
   - Tests: Pin-Texte innerhalb der Grenzen, Reel 9:16 mit sicherem Bereich, `pin.json` vollständig.
4. **Warteschlange und Freigabe (Claude baut, Clemens gibt frei):**
   - Fertige Pins landen in `jobs/pinterest/entwurf/<slug>/`; Clemens bekommt eine Liste (Mail wie beim Bericht oder Nextcloud-Ordner) und verschiebt oder markiert Freigaben (`freigabe.json`).
   - Nur freigegebene Pins werden gepostet, höchstens 1 pro Tag (Regel 2: nichts ohne Freigabe).
5. **n8n-Workflow „Shop elfenidee – Pinterest posten“** (`n8n/src/`, `bauen.py`, `SHOPS` um `pinterest` ergänzen):
   - Täglich ein freigegebener Pin: Video bei Pinterest anmelden, hochladen, auf Verarbeitung warten, Pin mit Titelbild, Link, Board und Alt-Text anlegen; Ergebnis nach `jobs/pinterest/gepostet/`.
   - Fehler (401, Limit, Verarbeitung gescheitert) gehen an den Error-Workflow „VPS – Fehlermeldung“; kein stilles Wiederholen.
   - Der Dienst bleibt ohne Netz; nur n8n spricht mit Pinterest.
6. **Server (Befehlsblöcke für `adm-cab`, Clemens führt aus):** neues Image des Dienstes, Workflow importieren, Credential anlegen. Erst von Hand an 1 Pin testen, dann den Zeitplan an.
7. **Messung:** Ausgangswert 254 ausgehende Klicks (15.11.–15.12.2026); Vergleich nach 8 und 12 Wochen, Erwartung eher nach 3 bis 6 Monaten.

## Pinterest-API (ungeprüft, v5)

Video-Pin in vier Schritten: Medien-Upload anmelden (`POST /v5/media`, Typ video), Datei an die zurückgegebene Upload-URL schicken, Status abfragen bis fertig, dann `POST /v5/pins` mit `media_source` (`source_type: video_id`, `cover_image_url` oder Titelbild, `media_id`), `board_id`, `title`, `description`, `link`, `alt_text`. Titel höchstens 100, Beschreibung höchstens 800 Zeichen (die Grenzen sind in `seo.py` schon eingehalten). Die Videodatei muss für den Upload nicht öffentlich erreichbar sein. Werte vor dem Bauen gegen die Entwicklerdoku prüfen.

## Prüfen der Texte

`renderer.render` schreibt je Artikel eine `seo.json` mit dem Block `pinterest`. Ein eigenes Werkzeug, das die Pin-Texte vieler Artikel als Liste zum Ansehen ausgibt (wie `renderer.pruefen` für die Videotexte), gibt es noch nicht; es ist der erste kleine Bauschritt in Schritt 3, damit Clemens die deutschen Texte freigeben kann.

## Offene Entscheidungen für Clemens

- Boards und Zuordnung Artikel → Board.
- Freigabe über Mail oder Nextcloud-Ordner.
- Uhrzeit des Pins (Vorschlag abends, in MEZ nennen).
- Reel für Pinterest: dieselbe Grundform wie Galerie (Kamerafahrt, ohne Ton) oder eine für Social Media (mit Nähmaschinenton `ton/probe-02.mp3`)? Die Galerie-Regel (ruhig, ohne Ton) gilt ausdrücklich nur für den Shop.

## Workflow „Pinterest posten“ (Betrieb)

- Freigabe: Slug des Artikels in `jobs/pinterest/freigabe.txt` eintragen (eine Zeile je Artikel, `#` = Kommentar). Der Dienst legt die Datei an, sobald `aktiv: true` gilt.
- Höchstens ein Pin je Tag (MEZ), nie zweimal derselbe Artikel (`jobs/pinterest/gepostet/<slug>.json`).
- Board: Name aus `pinterest/elfenidee.yml`; im Live-Konto muss es das Board geben, sonst Fehler. Nur in der Sandbox wird ein Testboard angelegt.
- Umstellen auf Live: im Knoten „Einstellungen“ `api` auf `https://api.pinterest.com/v5` setzen, sobald der Standard-Zugang da ist.
