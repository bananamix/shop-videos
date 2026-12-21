# Videos für elfenidee (Plan, Stand 13.12.2026)

Entscheidung Clemens, 13.12.2026: Die Videos gibt es auch für den Shop **elfenidee** (elfenidee.com). Bisher gilt „elvesideas zuerst, elfenidee später“ (Konzept in `bananamix/vps-ops`, `docs/shops/konzept-shop-videos.md`, Abschnitt 0 Punkt 1); das ist damit vorgezogen.

## Vorgaben

- **Alles zuerst gleich wie bei elvesideas:** dieselben Grundformen (`karten`, `rahmen`, `kamerafahrt`), derselbe Look, derselbe Aufbau (Galerie-Video 1:1, Reels 9:16), derselbe Dateiaufbau.
- **Texte in Video und Caption auf Deutsch** (elfenidee ist der deutsche Shop). Die Regel „Texte englisch“ in `AGENTS.md` gilt nur für elvesideas.
- **Dieselben Originale** (OneDrive, Ordner je Jahr und Artikelnummer, Stickdatei-ZIPs). Es werden nur **fehlende, zu elfenidee-Artikeln passende** Ordner nachgeladen, nicht alles.
- Die Harten Regeln bleiben: nichts veröffentlichen, auf dem Server nichts ändern (Befehlsblöcke für `adm-cab`), Rechte an allen Shopbildern bei Clemens (`AGENTS.md`).

## Stand der Shopdaten (öffentliche Store API, 13.12.2026)

- 465 Produkte, 313 Varianten, 666 verschiedene SKUs; ein Artikel ohne SKU: `herzlilly-st-martin`.
- Kategorien: fast alles Stickdateien (10 × 10 cm und 13 × 18 cm Rahmen, Jahreszeiten, Doodles).
- Zugriff: Die Umgebung `vps-ops` erlaubt `elfenidee.com` und `www.elfenidee.com` seit 13.12.2026 nur lesend (öffentliche Store API).

## Schritte

1. **Fehlende Ordner ermitteln und nachladen.** `scripts/shop_luecken.py` holt Produkte und Varianten von elfenidee, vergleicht die SKUs mit den lokalen Ordnern in `~/eingang-medien/onedrive-originale` und sucht die fehlenden im OneDrive (`~/zuordnung-elfenidee/fehlend.txt`). Nachladen nur mit `rclone copy` (nie `sync`) und nur für diese Ordner, danach `rclone check` (0 Unterschiede), wie bei elvesideas. Läuft auf `adm-cab`.
2. **Zuordnung** für elfenidee (`renderer.zuordnung` mit den elfenidee-Produkten und -Varianten), Ergebnis neben `~/zuordnung-lauf3/`.
3. **Struktur im Repo** anlegen: `stil/elfenidee/` (zunächst Kopie von elvesideas, Domain und Logo anpassen), `vorlagen/elfenidee/` (deutsche Fassung von `standard`, keine Saisonvorlagen (Entscheidung 14.12.2026)), `auftraege/elfenidee/`, `artikel_grundformen.yml` und `artikel_varianten.yml` je Shop.
4. **Proben** (ein Dutzend Artikel, Galerie-Video und Reel) in `~/sv-probe`, noch ohne Dienst und ohne Upload; Clemens prüft Bögen und Videos.
5. **Dienst und n8n** für elfenidee (eigene Schleife, Workflows „Shop elfenidee – Video Abgleich/Galerie“, MU-Plugin `produktvideo` im Shop elfenidee): erst nach den Proben, nur über Befehlsblöcke für `adm-cab`.

## Stand Schritt 3 (14.12.2026)

- `stil/elfenidee/` (Kopie von elvesideas mit `sprache: de`, Domain elfenidee.com; Logo mit ® und Herz von Clemens, 14.12.2026; Formate dst, exp, hus, jef, pes, sew, vip, vp3, xxx), `vorlagen/elfenidee/` (nur `standard`: **keine Saisonvorlagen**, Entscheidung Clemens 14.12.2026, die Videos handeln nur vom Artikel), `auftraege/elfenidee/` (leer).
- `renderer/daten.py`: bei `sprache: de` liefert `platzhalter_de()` deutsche Texte aus der **Langbeschreibung** (Motivgröße, Farben, Stiche nur bei eindeutigen Werten), Rahmengrößen aus dem Attribut „Stickrahmengröße“, Gratis über die Kategorie „Kostenlose Stickdateien - Kostproben“, Hashtags aus Kategorien.
- Prüfung gegen alle 465 Artikel (`renderer.pruefen --shop elfenidee`): 1 Fehler, `ith-gotteslob-einband_blanko` (Name zu lang, Auftrag nötig). `artikel_grundformen.yml`/`artikel_varianten.yml` fehlen noch; ohne Eintrag wählt der Renderer aus der Produkt-ID bzw. Variante.
- Abschlussknopf erst „Jetzt herunterladen“, nach der Probe „Zum Shop“ (Clemens, 14.12.2026); „Gratis-Download“ und die übrigen deutschen Texte sind Entwurf, Freigabe Clemens offen.

## Rückmeldung zur Probe (14.12.2026)

Zwölf Probeartikel (Galerie, drei Grundformen) bei adm-cab gerendert. Rückmeldungen von Clemens und Umsetzung:

- Abschluss: Knopf „Zum Shop“ statt „Jetzt herunterladen“; unter dem Logo der Spruch „Maschinensticken mit Genuss“ (`slogan` in `stil/elfenidee/stil.yml`, `Zeichner.abschluss_ebenen`).
- Stiche und Farben deutsch („11.800 Stiche · 10 Farben · keine Sprungstiche“), Zitat-Karte „Verifizierter Kauf“.
- Jeder Text (Titel, Infozeilen, Bewertung, Abschluss) steht **mindestens 3 Sekunden voll sichtbar** (`text_min_sek: 3`); die Videos werden dafür länger: Karten etwa 34 s, Rahmen 36 bis 39 s, Kamerafahrt etwa 28 s. Gilt seit 14.12.2026 auch für elvesideas (Clemens); erst nach dem Merge, neuem Image und neuem Rendern. `seo.json` nennt die echte Länge.
- Drehungen: Vogelturm und Regenwurm 270°, Christbaumkugel und Buch offen 180° (`stick_drehen_plus`).
- Falsche Animation und Fotos bei „Buch offen“: Nummer 5249 doppelt vergeben (Bitcoin-Set). Allgemein abgesichert mit der **Herkunftsprobe** (`renderer/namen.py`): Pfade aus einem Ordner mit fremder Artikelnummer, deren Name auch nicht zum Slug passt (6044-SA-Bitcoin1010), und als „ALT“ markierte Ordner fallen weg (ZIP, Fotos, Videos, Motivwahl). Für elfenidee bricht `renderer.medien --namen-streng` ab, wenn die ZIP aus so einem Ordner kommt und kein `stick_zip` im Auftrag steht. Ein abweichender ZIP-Name ist nur ein Hinweis: Die erste Fassung (nach dem Namen) hätte bei 32 Artikeln kein Video erzeugt und bei 14 eigene Fotos weggelassen („Happy-WoWa“, „catset“, „meinTee“). Übersicht für alle Artikel: `python3 -m renderer.namen <liste.json> <originale>`.
- Zweite Runde Entscheidungen (14.12.2026): Formate wie elvesideas (dst · exp · hus · jef · pes · vp3); Nähmaschinenton `ton/probe-02.mp3` für Artikel ohne eigenes Video wie elvesideas (`scripts/probe-shop.sh`); SEO-Texte „… machine embroidery design von Elfenidee“ (`marke`, `von` in `stil.yml`); feste Hashtags `#stickdatei #stickmaschine` in der Caption (doppelte fallen weg); feste Stilvariante je Artikel für alle 465 Artikel (`stil/elfenidee/artikel_varianten.yml`, erzeugt mit `scripts/varianten_verteilen.py`, jede der 25 Varianten 18- bis 19-mal, Serien verschieden). Für beide Shops: keine Saisonvorlagen mehr (die elvesideas-Vorlagen liegen nur noch als Testdaten in `tests/vorlagen-saison/`); elvesideas bekommt den Spruch „the pure pleasure“.
- Private Artikel: Die Store API liefert sie nicht, sie kommen deshalb nicht in den Eingang (Rückfrage an Clemens, welcher Artikel gemeint war).
- Bewertungen: nur bei Artikeln mit passender 5-Sterne-Bewertung und nicht in der Grundform Kamerafahrt.

## Schritt 5: Dienst und n8n (15./16.12.2026, Hochladen aller Videos läuft)

Probe von Clemens freigegeben (PR 71, Ton 15 %, alle Drehungen fest). Reihenfolge, jeder Teil als Befehlsblock für `adm-cab`:

1. **Medienordner** für alle 444 öffentlichen Artikel mit Originalen: `scripts/medien-shop.sh elfenidee` nach `~/sv-medien-elfenidee`
   (Zusatzbilder, Motivwahl, Bewertungen, Medienordner, Bericht `bericht.txt`; kein Rendern). Gestartet 15.12.2026 16:39 MEZ;
   nach abgerissener SSH-Verbindung Motivwahl und Medienordner in tmux nachgeholt, fertig 23:38 MEZ: 444 Medienordner,
   alle mit Stickdatei, 38 mit Video, 304 mit Bewertung, keine Fehler. Am 16.12. nach `/opt/stack/shop-video/medien-elfenidee` kopiert.
2. **Dienst:** zweiter Dienst `renderer-elfenidee` im Stack `shop-video` (`docker-compose.yml`): `--shop elfenidee`,
   `jobs/` als Unterordner `/opt/stack/shop-video/jobs/elfenidee` (n8n sieht ihn ohne neuen Mount unter
   `/home/node/.n8n-files/shop-video/elfenidee`), Medienordner `/opt/stack/shop-video/medien-elfenidee`.
3. **MU-Plugin** `wordpress/mu-plugins/elfenidee-produktvideo.php`, erzeugt aus dem elvesideas-Plugin mit `wordpress/bauen.py`
   (Namensraum `elfenidee/v1`, Fähigkeit `elfenidee_produktvideo`). Im Shop: Rolle `medien_upload`, Benutzer `medien-bot`,
   „Produktgalerie-Videos“ an, Flatsome „WooCommerce product gallery“ an (geprüft: Flatsome-Child 2.5, WooCommerce 11.3.2).
4. **n8n:** „Shop elfenidee – Video Abgleich“ (00:40) und „… Galerie“ (01:40), vor dem Backup (02:30) und ohne
   Überschneidung mit elvesideas (03:40/04:40). Zugangsdaten „Shop elfenidee – medien-bot“, Allowed Domains `elfenidee.com`.
5. **Erster Lauf** von Hand mit 10 Artikeln wie bei elvesideas (`n8n/README.md`), dann 30 je Nacht: rund 15 Nächte.

**Stand 16.12.2026:** Dienst (Image `5d45093`), Plugin, `medien-bot` und beide Workflows eingerichtet (Error-Workflow „VPS – Fehlermeldung“).
Galerie in Grundform E und ohne Ton (Entscheidung Clemens 15.12.2026, siehe `docs/qualitaet-phase5.md`), geprüft mit Probe 8.
Erster Abgleich von Hand 05:32 MEZ: 10 Videos ohne Fehler, von Clemens angesehen und freigegeben. Galerie von Hand 05:58 MEZ (Succeeded, 10 Videos
in der Mediathek und an den Produkten) als erster Produktivtest; die Workflows bleiben **unveröffentlicht** und `anzahl` auf 10.
Die übrigen 434 Artikel folgen erst nach der **Freigabe durch Beate von elfenidee** (Clemens, 16.12.2026).

**Freigabe 16.12.2026:** Beate hat die 10 Videos freigegeben; alle übrigen Videos werden hochgeladen (Clemens).
Vorgehen wie beim elvesideas-Neuaufbau (`docs/server.md`, „Großer Stapel von Hand“), aber in Stapeln zu **100**:

| Stapel | Artikel | Rendern (≈ 50 s je Video) | Galerie in n8n |
|---|---|---|---|
| 1–4 | je 100 | ≈ 85 min | ≈ 6 min, ≈ 800 MB |
| 5 | 34 | ≈ 30 min | ≈ 2 min |

1. Dienst `renderer-elfenidee` einmalig mit `--stapel 100` (Sicherung `docker-compose.yml.bak-20261216b`).
2. Je Stapel: Abgleich mit `anzahl` 100 von Hand (im Editor gespeichert, nicht veröffentlicht), warten bis `fertig` die Zahl
   „beauftragt“ erreicht, ohne Einträge in `fehler/`; dann Galerie mit `anzahl` 100 **einmal** von Hand; nach „Succeeded“ warten,
   bis `fertig` wieder 0 ist (Renderer hat verbucht), erst dann der nächste Stapel.
3. Zum Schluss: Stapel im Dienst zurück (ohne `--stapel`), `anzahl` 30 in beiden Workflows, beide **veröffentlichen**
   (00:40/01:40 MEZ, danach nur noch geänderte Artikel).

Größere Stapel nicht: Die Galerie hält alle Videos eines Laufs im Speicher von n8n (77 Videos: 606 MB).
Alternative ohne Aufsicht: Workflows mit `anzahl` 30 veröffentlichen, rund 15 Nächte.

**Stand 18.12.2026:** Rollout durch: 442 von 444 Artikeln hochgeladen (`stand.json`), `fertig/` leer. Zwei Artikel stehen in `fehler/`:
- `heftrahmen-stickdateien-4-stueck`: „VorlagenFehler: keine verwendbaren Bilder“. Seit PR 85 `video: false` (kein Video, Clemens 18.12.2026); wirksam erst mit neuem Image.
- `ith-gotteslob-einband_blanko`: Name zu lang für 2 Zeilen. `name_video` (PR 78) steht im Repo, fehlt aber im laufenden Image `5d45093`; der Artikel wird erst mit dem nächsten Image gerendert.

Der Zeitplan der Workflows wurde für den Erst-Upload vorübergehend auf einen **3-Stunden-Takt** gestellt (nur in n8n, nicht im Repo) und am 18.12.2026 zurückgesetzt: Abgleich 00:40, Galerie 01:40, `anzahl` 30. Der 3-Stunden-Takt gilt **nur für den Erst-Upload**. Jede Galerie meldet Renderfehler der letzten 26 Stunden (`n8n/src/fehler_pruefen.js`); bei häufigeren Läufen kommt dieselbe Fehlermail bei jedem Lauf, und jede Ausführung legt ihre Dateianhänge unter `n8n/data/storage` ab (rund 2,5 GB am Tag, seit 18.12.2026 nicht mehr im Backup).

Beide Abgleich-Workflows waren vom 18. bis 21.12.2026 bewusst **deaktiviert**, bis das neue Image eingespielt war.

**Stand 21.12.2026:** Image `86967d7` (Merge von PR 108) läuft in beiden Diensten, `--stapel 70` ist entfernt, beide Abgleiche sind mit `anzahl` 30 wieder veröffentlicht. Das Image kennt die Änderungen vom 17.12. (alle neun Formate, „ca.“ bei der Stichzahl), deshalb werden **alle Artikel beider Shops neu** beauftragt, je 30 pro Nacht (elfenidee rund 16 Nächte). Im selben Durchgang entsteht je Artikel das Pinterest-Reel als Entwurf (`docs/pinterest.md`). `heftrahmen-stickdateien-4-stueck` (`video: false`) und `ith-gotteslob-einband_blanko` (`name_video`) werden damit erstmals richtig behandelt.

## Offen

- Farben und Schriften für elfenidee (zunächst unverändert von elvesideas; Logo-Petrol ist dasselbe).
- Deutsche Texte je Vorlage (Entwurf von Claude, Freigabe durch Clemens), auch für „Free download“ bei Gratisartikeln (deutsche Fassung?).
- Pinterest (Phase 6, zuerst nur das elfenidee-Konto, 15.12.2026): deutsche Pin-Texte in `seo.json` (`renderer.seo.pinterest_de`), Entwurf, Freigabe durch Clemens offen. Gratis-Artikel brauchen kein Konto: Gastbestellung in beiden Shops an (elvesideas seit 15.12.2026, dazu Benutzername und Passwort automatisch, Anrede aus; Gast-Download von Clemens geprüft), deshalb `pin_gratis_hinweis: "Gratis-Download, ohne Kundenkonto."` in `stil/elfenidee/stil.yml`. Die Kasse verlangt weiter die volle Adresse (WooCommerce-Standard, ohne Einstellung abschaltbar; kleines MU-Plugin nur auf Entscheidung von Clemens). Offen: Boards, API-Zugang, Workflow.
- Der Artikel ohne SKU und Artikel mit mehreren Nummern (Sets) wie bei elvesideas einzeln prüfen.
- Reihenfolge zum Rollout für elvesideas: erst Nachlauf und Abnahme, dann elfenidee.
