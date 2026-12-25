# Pinterest (Phase 6): Arbeitsplan

Stand: 23.12.2026 · Grundlage: `vps-ops` `docs/shops/konzept-shop-videos.md`, Entscheidung 16 (15.12.2026) · Start **nur mit dem elfenidee-Konto**, deutsche Pin-Texte, 1 Video-Pin pro Tag nach Freigabe durch Clemens. Ein zweites Konto (elvesideas) soll später nur eine Einstellung sein.

Pinterest-API-Angaben unten sind aus dem Gedächtnis; **geprüft** sind nur die im Stand-Abschnitt genannten (Test-Workflow, Sandbox). Offen: `link` im Pin und Verhalten im Live-Konto. Vor dem Bauen in der Pinterest-Entwicklerdoku gegenlesen (Clemens oder eine Session mit Zugriff).

## Stand

| Baustein | Stand |
|---|---|
| Pin-Texte (Titel, Beschreibung, Alt-Text, Link) | ✅ `renderer.seo.pinterest` (en) und `pinterest_de` (de), Tests in `tests/test_seo_pinterest.py`; Prüfseite `renderer.pinliste` (19.12.2026); Freigabe der deutschen Texte durch Clemens offen |
| Boards | ✅ 8 Themen-Boards im Konto elfenidee angelegt (20.12.2026), Sammel-Board ist die vorhandene öffentliche Pinnwand „Stickdateien - Machine Embroidery Design“ (676 Pins); kein Board „Gratis-Stickdateien“ (Gratis-Artikel ohne Pins) |
| Auswahl | ✅ `ohne:` mit 206 Artikeln (Clemens 20.12.2026: die besten 250 Motive nach Jahresumsatz, neue immer, Gratis nicht immer, Größen-Duplikate zusammengelegt) → 259 Pins; erweitert 20.12.2026 um die nächsten 120 Motive (ab rund 5 €/Jahr, ohne Gratis und Duplikate): `ohne:` 86, 379 Pins; dazu 7 Gratis-Kostproben (Clemens 20.12.2026): `ohne:` 79, 386 Pins; ohne die Tabaktasche „Tabakfreund“ (Clemens 20.12.2026, Pinterest schränkt Tabakwerbung ein): `ohne:` 80, **385 Pins** |
| Gratis-Hinweis | ✅ `stil/elfenidee/stil.yml: pin_gratis_hinweis` |
| Reel 9:16 im Renderer | ✅ `renderer.render --formate reel` |
| Reel bildfüllend 9:16, Sticksimulation | ✅ 20.12.2026, siehe „Reel 9:16“; stumm; **von Clemens freigegeben 21.12.2026** nach der Serverprobe mit 5 Artikeln (`REEL=1 scripts/probe-shop.sh`, Image `6df998c`): Foto nach der Simulation gleich groß und mittig, jedes Bild mindestens 2 s, Bewertungskarte, Lace-Motiv richtig gedreht |
| Saison-Kalender | ✅ 20.12.2026: `saisons` in `pinterest/elfenidee.yml`, gleichmäßig verteilt in „Pin wählen“ |
| Eigene Pin-Texte | 🟡 `pinterest/texte/elfenidee.yml`: 385 von 385 (20.12.2026, Lieferung 1 bis 19 und die 7 Gratis-Kostproben; Alt-Texte seit Lieferung 2 nach dem Hauptbild), Durchsicht durch Clemens offen |
| Pinterest-Konto elfenidee | 🟡 Unternehmenskonto, Domain verifiziert; E-Mail bestätigt (17.12.2026), Boards offen |
| Pinterest-API-Zugang | 🟡 App „elfenidee.com“ (ID 1499217), Trial aktiv (Pins nur im Sandbox-Modus sichtbar, 1000 Aufrufe/Tag); **Upgrade auf Standard am 19.12.2026 beantragt** (Status „ausstehend“), mit Demo-Video aus einem erfolgreichen Sandbox-Lauf |
| Test-Workflow „Pinterest Test (Trial)“ | ✅ Testfassung für Trial (Sandbox, von Hand, ein Pin): `n8n/workflows/pinterest-test-elfenidee.json`, Einrichtung in `n8n/README.md`; Zeitplan, Freigabe, Warteschlange offen |
| Reel im Dienst | ✅ `pinterest/elfenidee.yml: aktiv: true` seit 21.12.2026 (Clemens), wirksam seit Image `86967d7` (21.12.2026), schreibt `pin.json`, Entwurf in `jobs/pinterest/entwurf/<slug>/` |
| Workflow „Pinterest posten“ | 🟡 gebaut (`n8n/workflows/pinterest-posten-elfenidee.json`, Aufbau wie der Test-Workflow, `mit_link` aus), noch nicht importiert; `api` steht auf der Sandbox |

## Zweites Konto elvesideas (vorbereitet 21.12.2026, aus)

Entscheidung 16: zuerst nur elfenidee, elvesideas „nur eine Einstellung“. Vorbereitet ist das, was ohne Konto und ohne Server geht; **nichts davon ist eingeschaltet**.

| Baustein | Stand |
|---|---|
| `pinterest/elvesideas.yml` | `aktiv: false`; Boards als **Vorschlag** (12 englische Boards aus Tags und Kategorien, Vorrang = Reihenfolge, Probe an der Store API vom 21.12.2026: 107 Artikel, alle bekommen ein Board), Saison-Fenster nach Pinterest Trends (USA, 21.12.2026: Weihnachten 01.09.–20.12., Ostern `ostern-84` bis `ostern-5`, Herbst 15.07.–31.10.), `ohne: []` (107 Artikel = 107 Pins) |
| `boards_aus_tags: true` | elvesideas hat nur 3 Kategorien (our embroidery designs, FSL, free embroidery), die Themen stehen in den Tags. Mit dieser Einstellung gelten die Schlüssel in `boards` auch für Tags (`dienst.board_waehlen(..., tags)`). Ohne sie zählen nur Kategorien: elfenidee ist unverändert, kein Reel wird neu gerendert |
| Workflow | `n8n/workflows/pinterest-posten-elvesideas.json` (gleicher Aufbau wie elfenidee, `python3 n8n/bauen.py`), täglich **16:10 MEZ** (Vorschlag, englische Zielgruppe; Bestätigung offen), Credential **„Pinterest elvesideas – OAuth“**, Ordner `jobs/pinterest/`, `api` auf der Sandbox, `mit_link` aus. Noch nicht importiert |
| Pin-Texte | ✅ `pinterest/texte/elvesideas.yml`: alle 107 Artikel (21.12.2026, englisch; Alt-Texte nach dem Hauptbild, Angaben nur aus Name, Tags, Größen und Kurzbeschreibung; Prüfseite `renderer.pinliste --shop elvesideas`, 0 verletzte Grenzen). **Durchsicht durch Clemens offen**, Suchbegriffe nicht mit Pinterest Trends geprüft |
| Test | `tests/test_n8n.py` (`TestPinterestElvesideas`), `tests/test_dienst.py` |

**Zugang (Pinterest-Entwicklerdoku gelesen am 21.12.2026: „Connect app“, „Understanding our access tiers“, „Set up authentication and authorization“, „Share business access“):**
- **Keine zweite App und kein zweiter Antrag nötig.** App-ID und Secret gehören der App `elfenidee.com`; ein **Zugriffstoken gehört einem Konto**: Es entsteht, wenn sich dieses Konto über die OAuth-Seite der App anmeldet und sie freigibt (Weiterleitung auf eine bei der App eingetragene Redirect-URI, Code gegen Token tauschen). Für elvesideas also **ein zweites Token derselben App**: als Konto elvesideas bei Pinterest angemeldet die OAuth-Freigabe durchlaufen. Das Token aus dem Portal gehört dem Konto, das dort angemeldet ist (elfenidee).
- Die Doku sagt zu Standard: „If you want to offer Pinterest capabilities to your users“ und verlangt im Antrag das OAuth-Video auch bei nur einem Nutzer. Dass sich nach Standard weitere Konten anmelden dürfen, ist der vorgesehene Weg; **ausdrücklich bestätigt** ist es für Trial nicht: Trial-Pins sind nur für den Ersteller sichtbar (Sandbox), also vermutlich nur für das Konto des App-Besitzers. Für elvesideas erst nach der Freigabe prüfen.
- Der Antrag vom 19.12.2026 nennt Zweck und Zielgruppe „eigenes Unternehmen“; elvesideas gehört demselben Unternehmen. Fragt Pinterest nach, beide Marken nennen.
- **Partnerzugriff** („Share business access“) teilt Werbekonten und Assets (Typen AD_ACCOUNT, PROFILE, ASSET_GROUP, CATALOG), Berechtigung „Publisher“ gilt für das Geschäftsprofil. Ob die API damit Pins im Profil eines anderen Kontos anlegt, steht dort nicht: **offen**, deshalb nicht darauf bauen.
- Apps, die ab 14.09.2026 angelegt wurden (unsere ab 17.12.2026), können bei Boards und Pins **privater (nicht-geschäftlicher) Konten** HTTP 403 `PINNER_DATA_ACCESS_DENIED` bekommen. Unsere beiden Konten sind Unternehmenskonten; bei Fehlern daran denken.
- **Token-Laufzeit (gilt auch für elfenidee):** Ein Zugriffstoken gilt **30 Tage**, der Refresh-Token 60 Tage und verlängert sich bei jeder Erneuerung. Ein von Hand eingetragenes Token liefert nach 30 Tagen **401**. Deshalb nutzt „Pinterest posten“ seit 21.12.2026 ein **OAuth2-Credential** („Pinterest <shop> – OAuth“), das n8n selbst erneuert; Einrichtung in `n8n/README.md`. Ungeprüft: ob Pinterest die Redirect-URI des Editors über den SSH-Tunnel (`localhost`) annimmt und ob n8n den neuen Refresh-Token übernimmt. Fällt das aus, bleibt ein kleiner Erneuerungs-Schritt im Workflow. Das Test-Token aus dem Portal (Trial) läuft nach 24 Stunden ab.
- Das Token liegt nur als Credential in n8n (Regel 1), je Konto eines (`Pinterest elfenidee – OAuth`, `Pinterest elvesideas – OAuth`).

**Vor dem Einschalten:** Standard-Zugang da, elfenidee wirkt (Messung nach 8 Wochen), Boards im Konto elvesideas angelegt (Namen genau wie in der YAML), Pin-Texte freigegeben, `aktiv: true`, neues Image (rendert bei elvesideas die Reels für 107 Artikel in rund 4 Nächten zu je 30), Workflow importieren, Credential anlegen, an einem Pin von Hand testen, dann Zeitplan an.

## Pinterest Trends elvesideas (geprüft von Clemens, 21.12.2026)

Region USA, vergangenes Jahr, Interesse je Woche (0–100); die Daten sind aus Screenshots der Kurven abgelesen (ungefähr, ±1 Woche).

| Suchwort | Ergebnis | Folge |
|---|---|---|
| christmas embroidery ideas | Anstieg ab Anfang September, Höhepunkt Mitte November, am 21.12. noch rund 70, Prognose: steiler Abfall | Fenster Weihnachten 01.09.–20.12. |
| easter embroidery | 25 ab Anfang Dezember, Höhepunkte Mitte Februar und Mitte März, Abfall in der Woche vor Ostern | Fenster `ostern-84` bis `ostern-5` |
| autumn decor | Anstieg ab Mitte Juli, Höhepunkt Mitte September, Mitte Oktober 40, Ende Oktober 25, ab Dezember 0 | Fenster Herbst 15.07.–31.10., Board „Autumn Decor & Halloween Embroidery Designs“ |
| machine embroidery designs | ganzjährig, von rund 80–100 im Winter auf rund 20 im Dezember 2026 fallend | Sammel-Board bleibt ganzjährig |
| embroidery design (Einzahl) | stabil rund 40 das ganze Jahr, Dezember 2026 stärker als „machine embroidery designs“ | alle Titel enthalten „Embroidery Design(s)“, das passt |
| free embroidery designs | Winter (Dezember/Januar) bis 100, Frühjahr/Sommer 10–30, Ende 2026 wieder leicht steigend | Gratis-Artikel bleiben bei ihren Themen, kein eigenes Board |
| gnome | ganzjährig 25–45, Dezember am höchsten | Gnome-Board ganzjährig |
| free standing lace | Pinterest Trends findet nichts | Board „Free Standing Lace Designs“ bleibt, aber ohne Beleg; „lace embroidery“ oder „freestanding lace“ nachprüfen |

Offen (optional): flower embroidery, embroidery ideas, lace embroidery.

## Plan: elfenidee-Artikel auch für elvesideas (Entscheidung Clemens, 21.12.2026)

Clemens will zahlreiche Artikel von elfenidee zusätzlich in elvesideas anlegen. Das soll weitgehend automatisiert laufen. Die bisherige Pinterest-Planung (107 vorhandene elvesideas-Artikel) muss dafür erweitert werden; bis die Themen der neuen Artikel feststehen, bleiben die Boardnamen im Konto elvesideas offen (nicht anlegen).

Offene Punkte, in dieser Reihenfolge zu klären:
1. **Auswahl:** welche elfenidee-Artikel kommen nach elvesideas (Liste oder Regel, z. B. nach Kategorie/Tag)?
2. **Übersetzung:** Name, Kurzbeschreibung und Tags ins Englische. Elfenidee-Texte sind deutsch; als Daten behandeln, Übersetzung nur als Vorschlag zur Durchsicht.
3. **Tags statt Kategorien:** elvesideas ordnet über Product Tags (`boards_aus_tags`). Beim Anlegen müssen die Tags aus dem bestehenden Satz gewählt werden (animals, autumn, birds, Botany, cartoons, dwarves and gnomes, Easter time, food, hearts, Holidays, in the hoop, Lilly the little girl, ornaments, plants, Xmas), sonst landen Artikel im Sammel-Board.
4. **Boards:** Themen der neuen Artikel gegen die 12 Boards prüfen; neue Boards in `pinterest/elvesideas.yml` ergänzen, erst danach im Konto anlegen.
5. **Pin-Texte:** `pinterest/texte/elvesideas.yml` für die neuen Artikel erzeugen (Entwurf automatisch, Durchsicht durch Clemens); Skript dafür vorsehen, damit nicht von Hand je Artikel.
6. **Saison:** Fenster und `saison_artikel` für neue Weihnachts-/Oster-/Herbstartikel prüfen.
7. **Bilder und Rechte:** Clemens hat die Rechte an allen Shop-Bildern; Bildquelle der kopierten Artikel klären (elfenidee-Fotos oder neue).
8. **Beide Shops, ein Artikel:** gleiches Motiv in beiden Shops ergibt zwei sehr ähnliche Pins in zwei Konten; Pinterest wertet doppelte Inhalte schwächer. Eigene Bilder/Texte je Konto (Messung nach 8/12 Wochen).

## Plan: zweiter Pin für gut verkaufte Artikel, Formate gemischt (Clemens, 23.12.2026)

**Entschieden (Clemens, 23.12.2026):** Gut verkaufte Artikel bekommen einen zweiten Pin, und zwar die **100 umsatzstärksten** gepinnten Motive; **2 Pins am Tag**; Bild-, Video- und Collage-Pins werden gemischt. Alles Weitere in diesem Abschnitt ist **Vorschlag**. Noch nichts gebaut.

| Punkt | Vorschlag |
|---|---|
| Welche Artikel | die 100 umsatzstärksten gepinnten Motive (Umsatzdatei bleibt außerhalb des Repos, hier nur Slugs) |
| Erster Pin | wie bisher Video (Reel 9:16) |
| Zweiter Pin | abwechselnd Bild-Pin und Collage-Pin |
| Takt | 2 Pins am Tag: ein Erst-Pin (Video) und ein Zweit-Pin, zu verschiedenen Uhrzeiten. Ergibt 100 Tage lang 50 % Video, 25 % Bild, 25 % Collage |
| Abstand | mindestens 6 Wochen nach dem ersten Pin desselben Artikels (ungeprüfter Erfahrungswert) |
| Saison | Zweit-Pin nur im Saisonfenster des Artikels; passt der Abstand nicht mehr hinein, wartet er bis zum nächsten Jahr |
| Inhalt | anderes Bild, anderer Titel, andere Beschreibung und anderer Alt-Text als beim ersten Pin; gleiches Board und gleicher Link |

**Die zwei neuen Formate** (beide 1000×1500, 2:3):
- **Bild-Pin:** ein Shopfoto mit kurzer Überschrift.
- **Collage-Pin:** 3 bis 4 Fotos des Artikels (Shopfotos, Zusatzfotos aus `medien/<slug>/`) in **einem** selbst zusammengesetzten Bild. Das Pinterest-eigene Collage-Format lässt sich nach heutiger Kenntnis nur in der App anlegen (Websuche 23.12.2026, ungeprüft gegen die Entwicklerdoku). Alternative wäre ein Karussell mit 2 bis 5 Bildern (ebenfalls ungeprüft).

**Zu bauen:**
1. Renderer: Bild und Collage je Artikel, mit Tests (Format, sicherer Bereich, kein Preis).
2. Dienst: zweiten Entwurf mit eigener `pin.json` ablegen; die Reels werden dafür nicht neu gerendert.
3. Texte: zweiter Textsatz für die 100 Artikel in `pinterest/texte/<shop>.yml`, Durchsicht durch Clemens.
4. n8n: Zweit-Pin als Bild posten (ohne Medien-Upload), eigene Freigabe je Zweit-Pin, `gepostet/` getrennt vom Erst-Pin, „höchstens ein Pin am Tag“ je Sorte, Abstandsregel.
5. Prüfseite: Erst- und Zweit-Pin nebeneinander.

**Reihenfolge:** erst, wenn die Erst-Pins live laufen und `mit_link` geprüft ist.

**Offen:** Uhrzeit des zweiten Pins.

## Reihenfolge

1. **Clemens, ohne Code (jetzt):**
   - ~~E-Mail-Adresse bestätigen~~ erledigt (17.12.2026).
   - Boards festlegen (Vorschlag: ein Board je Motivgruppe wie Tiere, Weihnachten, Ostern, Blumen, Gratis-Stickdateien; je Artikel genau ein Board, Zuordnung über Kategorie oder Tag).
   - Deutsche Pin-Texte an 5 bis 10 Artikeln ansehen und freigeben (Liste kommt aus Schritt 3).
2. **Clemens, Pinterest-Entwicklerportal:** App anlegen **im Konto elfenidee** (Entscheidung 17.12.2026, nicht im Business „Elvesideas“), Zugriff beantragen. Vermutlich gilt zuerst „Trial“ (Pins nur im Sandbox-Modus sichtbar), echte Pins brauchen „Standard“ nach Prüfung durch Pinterest (meist mit Demo-Video). Das kann Tage dauern, deshalb früh beantragen. Token und App-Schlüssel nur in n8n eintragen, nirgends sonst (Regel 1).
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

## Prüfen der Texte und Boards

`renderer.render` schreibt je Artikel eine `seo.json` mit dem Block `pinterest`. Zum Ansehen vieler Artikel auf einmal:

```
python3 -m renderer.pinliste prod1.json prod2.json … --shop elfenidee --anzahl 12 --ziel pinliste.html
```

Eingabe sind Seiten der Store API (`https://elfenidee.com/wp-json/wc/store/v1/products?per_page=100&page=N`, öffentliche Daten). Die Seite zeigt je Board die Zahl der Artikel mit Beispielen und für `--anzahl` Artikel (reihum aus allen Boards) Titel, Beschreibung, Alt-Text und Link mit Zeichenzahl, so wie sie in `pin.json` stünden. Artikel, deren Texte die Grenzen reißen, stehen am Ende (Stand 19.12.2026: keiner von 465).

**Boards prüfen:** `python3 -m renderer.boardseite prod1.json … --shop elfenidee --ziel boards.html` erzeugt eine Seite mit allen Artikeln nach Board (Vorschaubild, Name, Themenkategorien). Im Browser lassen sich Boards umbenennen, Artikel einzeln verschieben und neue Boards anlegen; unten steht der fertige Block für `pinterest/<shop>.yml` zum Kopieren. Der Stand bleibt im Browser (localStorage), die Seite sendet nichts.

**Schwach verkaufte Artikel ausschließen** (Wunsch Clemens, 19.12.2026): `--umsatz umsatz-elfenidee.tsv --stand <Exportdatum>` (Export wie bei emborado aus `wp_wc_order_product_lookup`, abgeschlossene und laufende Bestellungen, netto; die Datei bleibt außerhalb des Repos). Maß ist der mittlere Jahresumsatz seit der Veröffentlichung (Teiljahre anteilig, mindestens ein halbes Jahr). Auf der Seite:
- Grenze „die besten N“ (Voreinstellung 180) oder „ab X € im Jahr“; Gratis-Artikel und Artikel unter 6 Monaten wahlweise immer dabei.
- Größen-Duplikate (gleicher Name ohne Größenangabe, 34 Motive am 19.12.2026) zählen zusammen; den Pin bekommt der umsatzstärkste Artikel der Gruppe.
- Jede Karte hat ein Häkchen „Pin“ für Ausnahmen von Hand.
- Ergebnis ist die Liste `ohne:` (nur Slugs) in `pinterest/<shop>.yml`. Für diese Artikel rendert der Dienst kein Reel und legt keine `pin.json` an. Neue Artikel stehen nicht in der Liste und bekommen also einen Pin.
- Stand 17.12.2026: Median 23 €/Jahr, Rang 180 bei 34 €/Jahr, Rang 250 bei 21 €/Jahr. „Die besten 180“ ergibt mit Gratis- und neuen Artikeln 196 Pins (bei einem Pin am Tag rund 7 Monate).
- Die Seite zeigt Umsätze: sie bleibt bei Clemens, nie ins Repo oder ins Netz.

**Fingerabdruck (getrennt, seit 21.12.2026):** Die Galerie behält ihren Fingerabdruck; Pinterest ein- oder ausschalten rendert kein Galerie-Video neu (Clemens: die Galerie-Videos sind schon im Shop). Das Reel hat einen eigenen (`pin_fingerabdruck` in `stand.json`): Galerie-Fingerabdruck, der eigene Teil der Pinterest-Einstellung (Board) und `REEL_STAND` in `renderer/dienst.py`. Ist die Galerie aktuell im Shop und nur das Reel fehlt oder ist veraltet, rendert der Dienst **nur das Reel** und legt es direkt als Entwurf in `jobs/pinterest/entwurf/<slug>/` ab, ohne `fertig/` und ohne Upload (Log: `REEL`). Ändert sich der Artikel selbst, entstehen Galerie und Reel wie bisher in einem Durchgang. Ein Ausschluss oder ein anderes Board für andere Artikel rendert diesen Artikel nicht neu; neue Reels für alle: `REEL_STAND` ändern.

**Einzelne Artikel:** `artikel:` in `pinterest/<shop>.yml` (Slug: Boardname) geht vor den Kategorie-Regeln. Er zählt nur zum Fingerabdruck des Reels, nicht zu dem der Galerie.

**Board-Zuordnung:** `pinterest/<shop>.yml: boards` bildet Shop-Kategorien auf Boardnamen ab; die **Reihenfolge ist der Vorrang** (seit 19.12.2026; vorher entschied die zufällige Reihenfolge der Kategorien am Artikel). Gedankenstrich und Bindestrich gelten als gleich (Store API liefert „-“). Anlässe wie Muttertag stehen zuletzt, weil der Shop viele Blumen und Tiere auch dort einordnet.

Vorschlag 19.12.2026 (465 Artikel): Weihnachten 87, Baby & Kinder 74, Herbst & Halloween 67, Tiere 51, Ostern 49, Stickdateien (Rest) 45, Blumen & Pflanzen 41, Kelten & Ornamente 26, Feste & Anlässe 16, Gratis-Stickdateien 9.

## Reel 9:16 (seit 20.12.2026)

- Fotos füllen das Hochformat: Ausschnitt aus dem quadratischen Shopfoto mit langsamer seitlicher Kamerafahrt (`clip.kamera_hoch`), kein Quadrat mehr auf unscharfem Hintergrund. Titel und Band unten über dem freien Rand (`REEL_UNTEN_FREI`), damit sie das Motiv nicht verdecken.
- Hat der Artikel einen Medienordner mit Stickdatei (`renderer.medien`, wie beim Galerie-Video), zeigt auch das Reel die Sticksimulation: das Motiv entsteht Stich für Stich auf Leinen und blendet am Ende ins Foto über. Ohne Medienordner nur Fotos.
- Name der Stickdatei (Titel vom Anfang) steht noch einmal unter der Bewertungskarte und auf der Abschlusskarte (Clemens 23.12.2026), ebenso im Galerie-Video (`RENDER_STAND` 2026-12-23: alle Videos beider Shops werden neu gerendert).
- Im Galerie-Video steht der Name außerdem oben auf den Fotos mit den Infozeilen (Clemens 25.12.2026, `RENDER_STAND` 2026-12-25: alle Videos beider Shops werden neu gerendert). Im Reel nicht.
- Ton: das Reel bleibt stumm (Clemens 20.12.2026), auch wenn der Artikel ein Nähvideo oder den Nähmaschinenton hat. `stil.yml: reel_ton: true` schaltet den Ton fürs Reel ein (für Instagram später).
- Nach der Sticksimulation steht das Foto quadratisch und mittig auf dem Leinen, gleich groß wie die Animation, und bleibt mindestens 2 s voll sichtbar (`clip.STICK_FOTO_REEL`, Clemens 20.12.2026: jedes Bild mindestens 2 s, die Gesamtlänge darf wachsen); erst danach folgen die bildfüllenden Kamerafahrten. Nur im Reel, die Galerie bleibt unverändert.
- Kundenbewertung: Hat der Artikel eine passende 5-Sterne-Bewertung (`medien/<slug>/bewertung.yml`, wie im Galerie-Video), zeigt auch das Reel die Zitat-Karte vor dem Abschluss; das Reel wird dadurch länger (Probe: 43 statt 32 s). Artikel ohne Bewertung (z. B. Hippie-Erdmännchen) haben keine Karte. 277 der 385 gepinnten Artikel haben eine passende Bewertung (Stand 20.12.2026).
- **Probe auf dem Server** mit echten Stickdateien und Bewertungen: `REEL=1 bash scripts/probe-shop.sh elfenidee <slugs>` rendert Galerie-Video und Reel in einen Prüfordner, Pinterest ist dabei nur für diesen Lauf aktiv, nichts wird gepostet.
- Geprüft an einem Testartikel mit erfundener Stickdatei (1080×1920, stumm); am echten Motiv sieht Clemens es erst im ersten Entwurf.

## Pin-Texte (seit 20.12.2026)

Die automatischen Texte wiederholten den Artikeltext und Angaben wie „Stickdatei für die Stickmaschine“ und die Formatliste (Clemens, 20.12.2026). Deshalb:

- **Eigene Texte** in `pinterest/texte/<shop>.yml` (Slug → `titel`, `beschreibung`, `alt_text`). Sie gehen feldweise vor die automatischen. Regeln stehen oben in der Datei: Suchbegriff vorn im Titel (≤ 100 Zeichen, die ersten ~40 sieht man), 2–3 Sätze mit Verwendungsideen, nichts doppelt, keine Formatliste, höchstens 4 Hashtags, Alt-Text beschreibt das Bild. Nur Angaben aus dem Artikel; die Suchbegriffe sind nicht mit Pinterest Trends geprüft.
- Texte werden in Lieferungen von Claude geschrieben (zuerst die umsatzstärksten gepinnten Artikel), Clemens prüft sie auf der Prüfseite (`renderer.pinliste` zeigt eigene Texte zuerst, mit Vorschaubild und dem automatischen Text zum Vergleich) und korrigiert direkt in der YAML-Datei.
- **Kein neues Video nötig:** Die Texte zählen nicht zum Fingerabdruck. Der Dienst schreibt sie beim Rendern in `pin.json` und frischt in jeder Runde die wartenden Entwürfe in `jobs/pinterest/entwurf/` auf (`dienst.entwuerfe_auffrischen`). Auf dem Server reicht ein neues Image.
- **Rückfall** für Artikel ohne eigenen Text (`seo.pinterest_de`): Titel „Motiv – Stickdatei/FSL Stickdatei/ITH Stickdatei für die Stickmaschine“ ohne doppelte Wörter aus dem Namen, Beschreibung = erster Satz des Artikels, Rahmengrößen, „Sofort-Download von Elfenidee – elfenidee.com“, Hashtags `#stickdatei #maschinensticken` plus Themen.
- Das Docker-Image enthält jetzt `pinterest/` (vorher fehlte der Ordner im Image: `aktiv: true` wäre auf dem Server nie angekommen).

## Saison-Kalender für die Pin-Reihenfolge (seit 20.12.2026)

Wunsch Clemens (20.12.2026): Saisonmotive dann pinnen, wenn auf Pinterest danach gesucht wird. Die Nutzer planen früh, deshalb beginnen die Fenster Wochen vor dem Fest (Zeiträume ungeprüft, nach Erfahrungswerten).

- `pinterest/<shop>.yml: saisons` ordnet Boards ein Zeitfenster zu: Herbst & Halloween 15.07.–10.10., Weihnachten 15.09.–15.12. (beide nach Pinterest Trends, siehe unten), Ostern 8 Wochen bis 3 Tage vor Ostersonntag (beweglich: `ostern-56` bis `ostern-3`). Alle anderen Boards sind ganzjährig.
- `saison_artikel` (Slug → `{name, von, bis}`) geht vor das Board: Hippie-Schweinchen als Glücksschwein zu Silvester (25.11.–31.12.), Schneeflocken-Kostprobe im Winter (01.11.–31.01.).
- Der Dienst schreibt das Fenster als `saison` in `pin.json` und frischt es in jeder Runde in den Entwürfen auf (`dienst.entwuerfe_auffrischen`): Änderungen am Kalender brauchen kein neues Video.
- n8n „Pin wählen“ (`n8n/src/pinterest_waehlen.js`):
  - Artikel außerhalb ihres Fensters warten (kein Weihnachtsmotiv im Mai).
  - Die Artikel einer laufenden Saison werden **gleichmäßig** über das Fenster verteilt: heute ist die Saison dran, wenn sie hinter dem Plan liegt (übrige Artikel / übrige Tage ≥ alle / alle Tage). Gezählt werden dafür die im laufenden Fenster schon geposteten (`gepostet/<slug>.json: saison`). Bei zwei Saisons zugleich (Oktober) zuerst die früher endende.
  - Sonst ein ganzjähriger Artikel; gibt es keinen mehr, doch ein Saisonartikel (kein leerer Tag).
  - Innerhalb einer Gruppe gilt die **Reihenfolge in `freigabe.txt`** (vorher alphabetisch). Ein Vorschlag nach Umsatz liegt bei Clemens (`freigabe-vorschlag.txt`, nur Slugs, nicht im Repo).
- Simulation mit dem echten Code (259 Pins, alle freigegeben, Start 15.01.2027): Ostern 28 Pins über Februar und März verteilt, dazwischen ganzjährige; ganzjährige sind Ende Juni aufgebraucht; Herbst 15.08.–30.09., Weihnachten 01.10.–02.12. täglich. **Lücken ohne Pin:** Juli bis Mitte August und ab Dezember (zusammen rund 100 Tage). Grund: 259 Pins reichen bei einem Pin am Tag nicht für ein Jahr. Deshalb (Clemens 20.12.2026) die nächsten 120 Motive aus `ohne:` dazugenommen: mit 379 Pins bleiben im selben Zeitraum 2 Tage ohne Pin (Januar 2028), 16 Saisonmotive warten aufs nächste Jahr. Jeder Monat hat 30–31 Pins; Oktober 23 Herbst und 8 Weihnachten, November nur Weihnachten.
- Workflow neu bauen (`python3 n8n/bauen.py`) und in n8n importieren; „Pinterest posten“ ist ohnehin noch nicht importiert.

## Pinterest Trends (geprüft von Clemens, 20.12.2026)

Region Deutschsprachiger Raum (DE, AT, CH), Dezember 2025 bis Dezember 2026, Interesse je Woche (0–100):

| Suchwort | Ergebnis | Folge |
|---|---|---|
| stickdatei | Vorschläge nur „stickdatei kostenlos“, „stickdatei free“, „stickdatei freebie kostenlos“ | Gratis-Kostproben doch pinnen, Titel „Stickdatei kostenlos: …“ |
| stickdatei kostenlos | ganzjährig, stark schwankend | – |
| sticken | ganzjährig hoch (65–100) | Hashtag `#sticken` statt `#maschinensticken` |
| maschinensticken, bollenhut | keine Daten (zu selten gesucht) | aus Hashtags und Titeln genommen |
| herbstdeko | Anstieg ab Juli, Höhepunkt Anfang September, Ende Oktober vorbei | Fenster Herbst 15.07.–10.10. |
| christbaumschmuck, wichtel, weihnachtsdeko | Anstieg ab September, Höhepunkt Ende November | Fenster Weihnachten 15.09.–15.12. |
| glücksschwein | Höhepunkt um Neujahr | `saison_artikel` Silvester |
| brotbeutel nähen | ganzjährig | Titel „Brotbeutel nähen und besticken …“ |

Gratis-Kostproben (Clemens 20.12.2026): 7 von 9 mit Pin; „Heftrahmen“ (Datenblatt als Bild) und „Herz-Schnittmuster“ (PDF) nicht. Kein eigenes Gratis-Board: die Kostproben folgen ihren Themen, weihnachtliche kommen also in der Weihnachtssaison. Simulation (386 Pins, Gratis zuerst freigegeben, Start 15.01.2027): kein Tag ohne Pin, 21 Saisonmotive warten aufs nächste Jahr.

## Offene Entscheidungen für Clemens

- ~~Boards und Zuordnung~~ übernommen und im Konto angelegt (20.12.2026).
- ~~Freigabe über Mail oder Nextcloud-Ordner~~ gelöst über `jobs/pinterest/freigabe.txt` (siehe „Workflow Pinterest posten“).
- Uhrzeit des Pins: im Workflow 19:10 MEZ (`n8n/bauen.py: PIN_SHOPS`), Bestätigung durch Clemens offen.
- ~~Reel für Pinterest~~ entschieden (Clemens, 20.12.2026): **ruhig, ohne Ton, bildfüllend 9:16, Sticksimulation wo möglich**. Siehe „Reel 9:16“.
- Eigene Pin-Texte: erste 20 in `pinterest/texte/elfenidee.yml` (20.12.2026), Durchsicht durch Clemens offen; danach die nächsten Lieferungen.

## Upgrade auf Standard (Formular, 17.12.2026)

Das Formular verlangt ein **Demo-Video**: wie die App Pinterest-Nutzer anmeldet, die Hauptfunktionen, optional Sprachausgabe. Außerdem Name, Unternehmen, Website, Datenschutz-Link, Zweck, Anwendungsfälle und Zielgruppe. Ehrlich ausfüllen: Anwendungsfälle nur **Erstellung und Planung von Pins** (und ggf. Berichte), nicht Anzeigenkampagnen oder Nutzer-App; Zielgruppe nur das eigene Unternehmen, nicht „Werbetreibende“ oder „Content-Creators“. Zweck sinngemäß: „Automatisches Veröffentlichen eigener Produkt-Video-Pins im eigenen Konto, nach manueller Freigabe, höchstens ein Pin pro Tag.“ Demo-Video: Anmeldung/Token erzeugen, Workflow starten, Pin im Konto zeigen.

## Antrag vom 19.12.2026

- Demo-Video (2:12, ohne Ton): App-Seite mit Trial-Zugriff und Sandbox, Credential-Liste in n8n, Workflow „Pinterest Test (Trial)“ bis „Pin anlegen“, englische Einblendungen nach `docs/pinterest-demo-skript.md`. Das Video liegt nicht im Repo.
- Aufnahme mit der Xbox Game Bar (Win+Alt+R) nimmt das **gerade aktive Fenster** auf: vorher in die Titelleiste von Brave klicken, sonst landet das Chatfenster im Video.
- Vor jedem Probelauf `gepostet.json` im Ordner des Testartikels löschen (Befehl: `sudo find /opt/stack/shop-video/jobs/elfenidee/pinterest/<slug> -name gepostet.json -print -delete`), sonst bricht „Doppelt verhindern“ ab; jeder erfolgreiche Lauf schreibt sie neu.
- Nach der Freigabe: `api` auf `https://api.pinterest.com/v5`, Token für „Produktion“ neu erzeugen (das Sandbox-Token gilt dort nicht, *ungeprüft*) und im Credential ersetzen, Domain im Credential anpassen, `mit_link: true` testen.

## Ergebnis des Trial-Tests (17./18.12.2026)

Von Hand in n8n, Sandbox, Artikel `3d-drachentriquetra`: Anmeldung mit dem Sandbox-Zugriffstoken (Header `Authorization: Bearer …`, in n8n als Credential), Board gefunden oder angelegt, Medien anmelden, Upload in den Speicher von Pinterest, Verarbeitung (Status `succeeded` nach 20 Abfragen à 10 s, rund 3,5 Minuten bei 5,6 MB), **Pin angelegt** (`is_standard: true`).

- **Mit `link` lehnt Pinterest den Pin in der Sandbox ab:** HTTP 400, Code 1, „Sorry! This site doesn't allow you to save Pins.“ Die Produktseite ist erreichbar (200, auch für den Pinterest-Bot), `robots.txt` sperrt nichts, kein `nopin`. Ohne `link` klappt es. Ob es an der Sandbox liegt oder an der Domain, ist offen: nach dem Upgrade auf Standard mit `mit_link: true` erneut prüfen. Geht es auch dann nicht, Domain und Seitenmarkup (Pinterest-Tags, Sicherheits-Plugins) prüfen.
- Der Workflow hat dafür die Einstellung `mit_link` (Standard `false`).
- Fehler `Authorization failed` bei „Boards laden“ kam vom Wert des Credentials: `Bearer ` (mit Leerzeichen) plus Token.

## Workflow „Pinterest posten“ (Betrieb)

- Freigabe: Slug des Artikels in `jobs/pinterest/freigabe.txt` eintragen (eine Zeile je Artikel, `#` = Kommentar). Der Dienst legt die Datei an, sobald `aktiv: true` gilt.
- Höchstens ein Pin je Tag (MEZ), nie zweimal derselbe Artikel (`jobs/pinterest/gepostet/<slug>.json`).
- Board: Name aus `pinterest/elfenidee.yml`; im Live-Konto muss es das Board geben, sonst Fehler. Nur in der Sandbox wird ein Testboard angelegt.
- Umstellen auf Live: im Knoten „Einstellungen“ `api` auf `https://api.pinterest.com/v5` setzen, sobald der Standard-Zugang da ist.
