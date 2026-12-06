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
| `stand.json` | Renderer | je Produkt-ID: Fingerabdruck, Video- und Poster-ID, Zeitpunkt des Uploads |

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
