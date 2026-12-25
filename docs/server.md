# Renderer-Dienst auf dem Server (Phase 4)

Der Renderer läuft als eigener Stack `shop-video` (`/opt/stack/shop-video`) in einem Docker-Container:
**ohne Netz** (`network_mode: none`), ohne Ports, ohne Zugangsdaten, Dateisystem schreibgeschützt bis auf `/jobs`.
Alles mit Netz und Zugangsdaten macht n8n. Beide tauschen nur Dateien im Verzeichnis `jobs/` aus. Es gehört UID 1000
(Benutzer `node` im n8n-Container und Benutzer des Renderers).

```
n8n (Netz, Zugangsdaten)                         Renderer (kein Netz)
  Store API ──► katalog/katalog.json ─────────►  Abgleich (Fingerabdruck)
               auftraege.json ◄────────────────  höchstens 30 Artikel je Lauf
  Bilder laden ──► eingang/<slug>/ + bereit ──►  rendern (Galerie 1:1)
               fertig/<slug>/ ◄─────────────────  Video, Poster, ergebnis.json
  Upload + Endpunkt ──► fertig/<slug>/hochgeladen.json ──► stand.json, Ordner weg
```

## Protokoll `jobs/`

| Datei | schreibt | Inhalt |
|---|---|---|
| `katalog/katalog.json` | n8n | alle Produkte der öffentlichen Store API als **eine Liste** (Seiten 1…n zusammengefügt, `per_page=100`) |
| `auftraege.json` | Renderer | `katalog_zeit`, `offen_gesamt`, `auftraege: [{id, slug, fingerabdruck, bilder: [{id, url, datei}]}]`, `uebersprungen`. Legt dazu `eingang/<slug>/bilder/` an (n8n kann keine Ordner anlegen); ohne `bereit` nach 12 Stunden wieder gelöscht |
| `eingang/<slug>/produkt.json` | n8n | das Produkt aus dem Katalog, unverändert |
| `eingang/<slug>/bilder/<datei>.<endung>` | n8n | jedes Bild aus `bilder`, Dateiname = `datei` (z. B. `01-95`) + beliebige Endung |
| `eingang/<slug>/bereit` | n8n | leere Datei, **zuletzt** schreiben: erst dann fängt der Renderer an |
| `fertig/<slug>/ergebnis.json` | Renderer | `status: ok`, `produkt_id`, `video`, `poster` (Dateinamen im selben Ordner), `titel`, `beschreibung`, `alt_poster` |
| `fertig/<slug>/hochgeladen.json` | n8n | nach Upload und erfolgreichem Endpunkt-Aufruf: `{"video_id": …, "poster_id": …}` |
| `fehler/<slug>/ergebnis.json` | Renderer | `status: fehler`, `fehler` (Meldung). Wird erst nach einer Änderung am Artikel erneut beauftragt, nach 14 Tagen gelöscht |
| `stand.json` | Renderer | je Produkt-ID: Fingerabdruck, Video- und Poster-ID, Zeitpunkt des Uploads; mit Pinterest auch `pin_fingerabdruck` des Reels (`docs/pinterest.md`) |

Ablauf in n8n (Workflows in `n8n/`, Einrichtung in `n8n/README.md`):

1. **Abgleich:** Katalog schreiben, etwa eine Minute warten, dann `auftraege.json` lesen. Die Datei gilt nur, wenn `katalog_zeit` zum gerade geschriebenen Katalog passt.
2. **Galerie:** Für jeden Auftrag die Bilder in `eingang/<slug>/` laden, danach `bereit` schreiben. Dann warten, bis `fertig/<slug>/ergebnis.json` oder `fehler/<slug>/ergebnis.json` da ist (etwa 15 s je Artikel).
3. Bei `fertig`: Poster und Video in die Mediathek hochladen (Titel, Alt-Text und Beschreibung aus `ergebnis.json`). Dann `POST /wp-json/elvesideas/v1/produktvideo/<produkt_id>` aufrufen, bei 200 `hochgeladen.json` schreiben.

n8n kann keine Dateien löschen. Das Aufräumen macht deshalb der Renderer: `eingang` nach dem Rendern (ohne `bereit` nach 12 Stunden), `fertig` nach `hochgeladen.json`, `fehler` nach 14 Tagen.

## Wann wird neu gerendert?

Der **Fingerabdruck** eines Artikels umfasst: Name, Slug, Link, Beschreibung, Kurzbeschreibung, Tags, Kategorien, Attribute, Bild-IDs und Bildreihenfolge, `auftraege/<shop>/<slug>.yml`, alle Dateien in `vorlagen/<shop>/` und `stil/<shop>/` sowie `RENDER_STAND` in `renderer/dienst.py`.
Preise, Bestand und Bewertungen gehören nicht dazu.

Ein Artikel wird beauftragt, wenn sein Fingerabdruck nicht dem in `stand.json` entspricht. Er wird übersprungen, wenn er gerade in `eingang/` oder `fertig/` liegt.
Eine neue Vorlage oder ein neuer Stil beauftragt also nach dem nächsten Image-Build **alle** Artikel neu, verteilt auf Stapel zu je 30.
Soll sich das Aussehen ändern, ohne dass sich Vorlagen ändern (z. B. Schnitt in `clip.py`), `RENDER_STAND` erhöhen.

Einstellungen je Artikel (z. B. `video: false`, `ohne_bilder`) stehen in `auftraege/<shop>/<slug>.yml`, siehe die README dort.

## Image und Test

`Dockerfile` (Ubuntu 24.04: ffmpeg 6.1, Inter, Pillow und PyYAML aus den Paketen) und `docker-compose.yml` liegen im Repo.
Das Image heißt `shop-video-renderer:<commit>`. Auf dem Server wird es aus dem Merge-Commit gebaut, die Befehlsblöcke dafür kommen aus der Session.

Lokal (Docker):

```bash
docker build -t shop-video-renderer:lokal .
mkdir -p /tmp/sv/jobs/eingang && cp -r beispiele/vegetable-set1 /tmp/sv/jobs/eingang/ && touch /tmp/sv/jobs/eingang/vegetable-set1/bereit
sudo chown -R 1000:1000 /tmp/sv/jobs
docker run --rm --network none -u 1000:1000 -v /tmp/sv/jobs:/jobs shop-video-renderer:lokal python3 -m renderer.dienst /jobs --einmal
```

Ohne Docker: `python3 -m renderer.dienst <jobs-ordner> --einmal`.

## Betrieb auf dem Server (Stand 21.12.2026)

- **Image:** `shop-video-renderer:c7d08c0` seit 25.12.2026, 10:03 UTC, in beiden Diensten (Merge von PR 120; dazu PR 118: Name der Stickdatei auf Bewertungs- und Abschlusskarte; `RENDER_STAND` 2026-12-25, alle Videos beider Shops werden neu gerendert, je 30 pro Nacht). Sicherung `docker-compose.yml.bak-20261225` (enthält `86967d7`).
- **Vorheriges Image:** `86967d7` seit 21.12.2026 vormittags bis 25.12.2026 in beiden Diensten (Merge von PR 108: Pinterest-Reel für elfenidee eingeschaltet; dazu alle Änderungen seit 15.12., u. a. neun Formate und „ca.“ vom 17.12., eigener Reel-Fingerabdruck). Vorher `5d45093` (seit 15.12.2026). Die Sicherung `docker-compose.yml.bak-20261221` enthält wegen eines doppelten Laufs schon den neuen Tag; Rückweg: Tag von Hand auf `5d45093` setzen. Tag in `/opt/stack/shop-video/docker-compose.yml`. Gebaut aus dem Checkout `~/zusatzbilder-lauf/repo` bei `adm-cab` (auf dem Merge-Commit); `/opt/stack/shop-video/src` ist seit 06.12.2026 nicht mehr aktuell und wird nicht mehr benutzt.
- **Neuaufbau ab 21.12.2026:** Das neue Image ändert den Galerie-Fingerabdruck, alle Artikel beider Shops werden neu beauftragt, je 30 pro Nacht (elfenidee rund 16 Nächte, elvesideas rund 4). Bei elfenidee entsteht im selben Durchgang das Reel als Pinterest-Entwurf in `jobs/elfenidee/pinterest/entwurf/<slug>/`; gepostet wird nichts ohne `freigabe.txt`. `--stapel 70` ist aus `renderer-elfenidee` entfernt; beide Abgleiche sind seit 21.12.2026 wieder veröffentlicht (`anzahl` 30).
- **Speicherlimit elfenidee 2 GB** (seit 23.12.2026, Sicherung `docker-compose.yml.bak-20261223`): Mit 1 GB wurde `renderer-elfenidee` beim Artikel `goldfisch-spiralstich` immer wieder beendet (Neustart etwa alle 100 s, im Log nur „gestartet“; Nachweis: `journalctl -k`, „Memory cgroup out of memory“). Der Abgleich meldet dann „auftraege.json passt nicht zum gerade geschriebenen Katalog“. Ein 3-Stunden-Takt nur im Abgleich staut außerdem `fertig/` auf (die Galerie lädt höchstens `anzahl` Videos je Lauf; 23.12.: 247).
- **Zwei Dienste** (seit 15.12.2026): `renderer` (elvesideas, `jobs/`, `medien/`) und `renderer-elfenidee` (`--shop elfenidee`, `jobs/elfenidee/`, `medien-elfenidee/` mit 444 Medienordnern, 605 MB). Die Compose-Datei auf dem Server weicht von der im Repo ab (Kopfkommentar, kein `build:`); der elfenidee-Dienst wurde deshalb angehängt, nicht ersetzt.
- **Neuaufbau 16.12.2026:** Durch `galerie_grundform` und `galerie_ton` in `stil/<shop>/stil.yml` sind alle Videos veraltet. elvesideas: 30 Artikel in der Nacht zum 16.12., die übrigen 77 am 16.12. von Hand in **einem** Stapel (Dienst kurz mit `--stapel 120`, Sicherung `docker-compose.yml.bak-20261216`; `anzahl` 120 im Editor gespeichert, nicht veröffentlicht; Abgleich 06:15, Galerie 07:27 MEZ in 4 min 40 s, 606 MB in n8n, 77 hochgeladen, 0 Fehler; danach Stapel und `anzahl` zurück auf 30). Damit alle 107 in Grundform E. elfenidee: erster Lauf von Hand mit 10 Artikeln am 16.12. (rund 50 s je Video in Grundform E); Workflows noch nicht veröffentlicht.
- **Lange Läufe von Hand in tmux** (`medien-shop.sh`, `probe-shop.sh`): Am 15.12.2026 riss zweimal die SSH-Verbindung ab, danach scheiterten alle `sudo docker`-Schritte mit „A terminal is required“ (die sudo-Freigabe hängt am Terminal). Die Skripte brechen seitdem an dieser Stelle mit einer klaren Meldung ab; `NUR_NEU=1` holt bei `medien-shop.sh` eine fehlende Motivwahl nach.
- **Image aktualisieren:** Geänderte Dateien nach `src/` übernehmen (bei wenigen Zeilen als Patch mit Prüfsumme vorher und nachher), `docker build -t shop-video-renderer:<commit> src`, Tag in der Compose-Datei ändern, `docker compose up -d`. Ein Neustart verändert `jobs/` nicht und beauftragt nichts neu, solange sich Vorlagen, Stil und `RENDER_STAND` nicht ändern.
- **Zeitpläne:** Abgleich täglich 03:40, Galerie täglich 04:40 (Europe/Berlin), `anzahl` 30. Dazwischen liegt eine Stunde zum Rendern (in Grundform E rund 50 s je Artikel, höchstens 30 je Abgleich: rund 25 Minuten). elfenidee: Abgleich 00:40, Galerie 01:40. Im Normalbetrieb sind es nur wenige Artikel pro Nacht.
- **Zeiten lesen:** n8n zeigt Ortszeit (UTC+1), Renderer-Log und Serverbefehle UTC.

### Sticksimulation und Zusatzfotos im Dienst (neu, 12.12.2026)

Der Dienst kann Galerie-Videos im neuen Stil (`renderer.prototyp`) mit Sticksimulation und Zusatzfotos erzeugen. Er bekommt dafür
schreibgeschützt `./medien` als `/medien` (Compose) und startet mit `--medien /medien --nur-medien`:

- **Medienordner je Artikel** (`medien/<slug>/stick.<endung>`, `stick.yml`, `zusatz/NN.jpg`) bereitet `python -m renderer.medien` bei `adm-cab`
  aus den Originalen vor: nur die Stickdatei des gewählten Motivs (nicht die ganze ZIP) und höchstens 1600 Pixel große Zusatzfotos.
  Motiv, Drehung und Zusatzfotos kommen aus `renderer.motivwahl` und `renderer.zusatzbilder` (nach Durchsicht der Bögen durch Clemens, Korrekturen in `auftraege/`).
- **Videoausschnitt** (`medien/<slug>/video.mp4`): `renderer.medien` wählt ein Originalvideo des Artikels (keine Fassungen mit Musik oder Werbung im Dateinamen wie `Reggae`, `Latin`, `Musik`, `Werbung`, `Teaser`, `Gif`; mit Tonspur vor stumm; dann das größte; fest mit `video_datei` in `auftraege/`, abschalten mit `video_ausschnitt: false`, dafür `--auftraege auftraege/elvesideas`) und schneidet den bewegten Abschnitt ohne Intro und Abspann (`renderer/videoabschnitt.py`, höchstens 30 s, 1080 Pixel, mit Ton) heraus; ohne klaren Abschnitt die Mitte; im Video läuft er im Zeitraffer. Ohne Video (oder mit `--ohne-video`) zeigt der Renderer an dieser Stelle eine Kamerafahrt über ein Foto.
- **Nähmaschinenton ohne eigenes Video** (`medien/<slug>/ton.m4a`, seit 12.12.2026): `renderer.medien --ton <Aufnahme>` legt für Artikel ohne Originalvideo oder mit stummem Video die Tonspur einer anderen Aufnahme ab (Mitte, höchstens 30 s). Die Kamerafahrt läuft dann mit Nähmaschinenton statt Stille (`loudnorm`, Ein-/Ausblenden, Schleife wie beim Videoausschnitt). Die Aufnahme wählt Clemens aus den Originalvideos: nur Maschine, keine Stimmen oder Musik. Artikel mit eigenem Video behalten ihren eigenen Ton. Eine Aufnahme ohne Tonspur ist ein Fehler (kein stilles Video).
- **Kundenbewertung als Zitat-Karte** (`medien/<slug>/bewertung.yml`): `renderer.medien --bewertungen reviews.json --artikel <ordner>` wählt eine 5-Sterne-Bewertung mit 12–66 Zeichen (Vorname, „Verified buyer“). Die Liste lädt `adm-cab` vorher öffentlich aus der Store API (`/wp-json/wc/store/v1/products/reviews`), der Dienst selbst hat kein Netz. Ohne passende Bewertung keine Karte (dann vier Bildkarten).
- **Nur diese Artikel** werden beauftragt und im neuen Stil gerendert (`--nur-medien`). Alle übrigen Artikel bleiben unverändert, auch wenn sich
  `vorlagen/` oder `stil/` seit ihrem Video geändert haben (das ist seit Phase 5 der Fall: ein neues Image würde sonst alle 107 neu beauftragen).
  Ohne `--nur-medien` (nach Freigabe der neuen Optik) rendern alle Artikel neu; Artikel ohne Medienordner im bisherigen Schnitt.
- **Fingerabdruck:** der Medienordner geht ein (`medien_hash`), aber nur wenn er existiert; für alle anderen Artikel bleibt der Fingerabdruck wie bisher.
  Neue Motivwahl oder neue Zusatzfotos beauftragen den Artikel also neu.
- **Image:** `numpy` (Paket) und `pyembroidery==1.5.1` (pip beim Bauen) sind neu im `Dockerfile`; das Bauen braucht Netz, der Container nicht.
  *Das Bauen des Images ist nicht getestet* (kein Docker in der Entwicklungsumgebung); der Dienst selbst lief als Python-Prozess mit Testdaten:
  32 s je Video, 411 MB Spitzenspeicher (Limit 1 GB).
- **Hochladen** wie bisher durch n8n; der neue Stil ändert das Protokoll nicht.

### Großer Stapel von Hand (16.12.2026)

Wenn viele Artikel auf einmal neu sollen (z. B. nach einer Stiländerung), statt vieler Nächte:

1. Im Dienst `--stapel <n>` an den `command` hängen (nur dieser Dienst, Compose-Datei vorher sichern), `docker compose up -d <dienst>`.
   Ohne die Option nimmt der Dienst höchstens 30 Aufträge je Abgleich an.
2. In n8n `anzahl` = n in Abgleich und Galerie, **nur speichern, nicht veröffentlichen**: ein Start von Hand nimmt den Stand im Editor,
   die Nachtläufe die veröffentlichte Fassung (gelber Punkt an „Publish“ = Editor weicht ab).
3. Abgleich von Hand, warten bis `fertig` = „beauftragt“ (ABGLEICH-Zeile im Log), Galerie einmal von Hand, warten bis `fertig` = 0.
4. Zurück: Option entfernen, Dienst neu starten, `anzahl` 30 speichern (bei gelbem Punkt veröffentlichen).

Grenze ist der Speicher von n8n: Die Galerie hält alle Videos eines Laufs (77 Videos: 606 MB, 4 min 40 s). Höchstens etwa 100 je Stapel.
Nach `docker compose up -d` beginnt das Log des Containers neu: `HOCH`-Zeilen davor zählt `docker logs` nicht mehr.

### Massenlauf von Hand (08.12.2026)

Fünf Läufe (10, 30, 30, 30 und 9 Artikel, der erste zur Probe) an einem Vormittag, 107 Artikel, 0 Fehler. Je Lauf:

1. Abgleich von Hand starten (grün abwarten), der Renderer legt die Ordner an und schreibt `auftraege.json`.
2. Rendern abwarten: `ls fertig | wc -l` zählt bis zur Stapelgröße.
3. **Erst bei voller Zahl** Galerie starten. Der Galerie-Workflow überspringt nichts: Er nimmt alles, was in `fertig/` liegt, und lädt es hoch. Läuft er zu früh, lädt er nur den Teilstand hoch (harmlos, der Rest bleibt liegen); ein zweiter Lauf, bevor der Renderer verbucht hat (`HOCH` im Log), würde Videos doppelt in die Mediathek laden.
4. Prüfen: `fertig` leer und `stand.json` um die hochgeladenen Artikel gewachsen (`python3 -c "import json; print(len(json.load(open('jobs/stand.json'))))"`).

Wird ein bereits verbuchter Artikel erneut beauftragt (Fingerabdruck geändert, z. B. Artikel im Shop bearbeitet), wächst der Stand um einen weniger als hochgeladen wurde. Das Plugin löscht beim Zuordnen des neuen Videos das vorige Video des Bots samt Poster (`elvesideas-produktvideo.php`); geprüft am 14.12.2026: nach dem Rollout hat `medien-bot` genau 2 Anhänge je Artikel (214 bei 107 Artikeln), keine ID aus der Sicherung vor dem Rollout existiert noch. Im Abgleich steht dann eine offene Zahl, die um eins höher ist als erwartet.

### Fehler, die beim ersten Lauf auftraten

| Meldung | Ursache | Lösung |
|---|---|---|
| „Bild schreiben“: *The file or directory does not exist* | Das erste Image `52a78d2` legte `eingang/<slug>/bilder/` nicht an | Image `073fc0e` (Schritt 3 des Repos) |
| „Poster hochladen“: *Authorization failed*, `curl` gegen `/wp-json/wp/v2/users/me` liefert 401 (`rest_not_logged_in`) | Für `medien-bot` existierte kein Anwendungspasswort | Als adm-cab `wp-elves user application-password create medien-bot n8n --porcelain`, Passwort einmal in das n8n-Credential kopieren (nicht in Chat oder Logs), Terminal leeren. Vorher Liste prüfen: `wp-elves user application-password list medien-bot` |
| 401 trotz Passwort | Credential-Feld „Allowed Domains“ mit Tippfehler (`elveideas.com`): n8n sendet dann keine Zugangsdaten | `elvesideas.com` eintragen |
| Abgleich meldet jede Nacht `1 offen, 1 beauftragt`, immer derselbe Artikel (`halloween-hippy-bat`), `HOCH` jede Nacht | Die Beschreibung enthält Editor-HTML (UX Builder) mit Zufalls-IDs (`id="banner-725760437"`, `#text-box-963850955`), die bei jedem Abruf wechseln. Der Fingerabdruck war nie stabil, der Stand passte nie | `renderer/dienst.py` ersetzt solche IDs vor dem Hashen durch `-#` (Test `test_zufalls_ids_im_editor_html_aendern_nichts`). Nach dem Einspielen wird der Artikel noch einmal gerendert, dann ist der Abgleich `0 offen` |

**Zählbefehl `fertig ohne Upload`:** Ist `fertig/` leer, bleibt `fertig/*/` ohne `shopt -s nullglob` als Text stehen und zählt als 1. Deshalb mit `nullglob` zählen. Ein Abgleich darf erst starten, wenn der Dienst leer ist und der Galerie-Lauf des vorigen Stapels durch ist; sonst bricht „Aufträge prüfen“ ab (`auftraege.json passt nicht zum gerade geschriebenen Katalog`), ohne etwas zu beauftragen.

## Download-Dateien (Stickdatei-ZIP aus dem Shop, 14.12.2026)

Die richtige ZIP je Artikel steht in WooCommerce unter „Herunterladbare Dateien“, bei Variantenartikeln bei den
Varianten. Für Sticksimulation und Stichzahl gilt die kleinste Variante (Clemens, 14.12.2026, beide Shops).
Export nur der Dateinamen (keine Links), nur veröffentlichte Artikel und Varianten, lesend über WP-CLI bei adm-cab
(`wp-elves` für elvesideas):

```bash
wp-elfen eval '$out=[]; foreach (wc_get_products(["limit"=>-1,"status"=>"publish"]) as $p) { $e=["id"=>$p->get_id(),"slug"=>$p->get_slug(),"sku"=>$p->get_sku(),"typ"=>$p->get_type(),"dateien"=>[],"varianten"=>[]]; foreach ($p->get_downloads() as $d) { $e["dateien"][]=basename((string) parse_url($d->get_file(), PHP_URL_PATH)); } if ($p->is_type("variable")) { foreach ($p->get_children() as $vid) { $v=wc_get_product($vid); if (!$v || $v->get_status()!=="publish") continue; $f=[]; foreach ($v->get_downloads() as $d) { $f[]=basename((string) parse_url($d->get_file(), PHP_URL_PATH)); } $e["varianten"][]=["id"=>$vid,"sku"=>$v->get_sku(),"attribute"=>$v->get_attributes(),"dateien"=>$f]; } } $out[]=$e; } echo json_encode($out, JSON_UNESCAPED_UNICODE|JSON_UNESCAPED_SLASHES), PHP_EOL;' > ~/downloads-elfenidee.json
```

Zuordnung zu den Originalen und Bericht: `python3 -I renderer/downloads.py <export> <originale> --liste <liste.json>
--wahl <download-wahl.json>` (nur Standardbibliothek, läuft auch ohne Image).
Liegt `download-wahl.json` neben `liste.json` (`~/zuordnung-<shop>-neu/`), nehmen Motivwahl, Medien und Namensprobe
diese ZIP vor der bisherigen Regel (Reihenfolge: `stick_zip` im Auftrag → Download-Datei → Regel). Eine ZIP aus den
Download-Dateien gilt in der Herkunftsprobe als richtig. Namen mit WordPress-Zusatz („-1“, „-jzwpdj“) werden ohne
diesen Zusatz gesucht; liegt dieselbe Datei an mehreren Orten, gilt die Kopie außerhalb von ALT-/alt-Ordnern im
Ordner mit der Nummer der Datei.
Ist der Download keine ZIP (`herz-schnittmuster`: PDF), steht der Artikel mit `null` in `download-wahl.json` und
bekommt kein Video (Clemens, 14.12.2026); `renderer.medien` meldet ihn als „AUSGELASSEN“.
