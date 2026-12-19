# emborado.de: Regelwerk für Artikel aus dem elfenidee-Shop

Stand: 17.12.2026 · Entwurf, **nichts hochgeladen, nichts veröffentlicht** (Regel 2). Hochladen und Freigeben macht Beate beziehungsweise Clemens in der Oberfläche;
ein Automat nur mit schriftlicher Zusage von emborado (siehe `vps-ops` `docs/offene-punkte-details.md`, Punkt 17).
**Zusage vom 18.12.2026** (Mail von Max, emborado, auf die Anfrage von Clemens): Eine API oder ein Sammel-Import gibt es noch nicht, emborado will sie einführen und fragt nach der Wunschlösung. Die automatisierte Bedienung der Anwendung ist für emborado „grundsätzlich kein Problem“; Max würde die Browser-Steuerung von Claude nehmen, mit der **dringenden Bitte, das Ergebnis am Ende auf Fehler zu kontrollieren**. Mitgeschickt: das Onboarding „Designer:innen“ (PDF, Stand Dezember 2026) und ein Prompt-Vorschlag.

## Entscheidungen von Clemens (17.12.2026)

1. **Keine Größenvarianten bei emborado.** Von jedem Artikel kommt nur die **kleinste Variante** (kleinster Rahmen) und nur deren Dateien, als **einzige Variante** des Motivs.
2. **Höchstens 100 Artikel.** Mehr wäre nicht gewollt: elfenidee hätte sonst mehr Motive als alle anderen Anbieter zusammen.
3. **13 Motive hat Beate schon von Hand angelegt, sie bleiben** (auch mit zwei Größen und Paket-Rabatt, siehe unten). Sie zählen mit: **87 neue**.
4. **Beate prüft jede einzelne Datei** und gibt jedes Motiv **selbst** frei. Wir legen nur vor; nichts wird sichtbar geschaltet.
5. **Preis in Talern = Shop-Preis in Euro × 100** (4,90 € → 490 Taler). Laut emborado-Onboarding ist **1 Taler = 1 Cent** (290 Taler = 2,90 €); der Preis bei emborado ist damit gleich dem Shop-Preis. (Die frühere Aussage „100 Taler = 10 €“ war falsch.) Die Preisseite des Motivs „Elfenkritzeleien Christbäumchen“ zeigt 490 Taler für 10×10.
6. **Auswahl der 100:** nach dem **mittleren Jahresumsatz** auf elfenidee. Das Veröffentlichungsjahr zählt (Jahre vor 2026 voll, 2026 anteilig; Artikel von 2026 nur, wenn der Jahresumsatz reicht). Größen-Duplikate (dasselbe Motiv als eigener Artikel je Größe) werden zusammengelegt, es bleibt die kleinste. Große Sets bleiben, wenn der Umsatz hoch ist. **Die Umsatzzahlen stehen nicht im Repo.**
7. **Noch offen (später):** Motivvarianten (zum Beispiel Obst mit 24 Sorten), „kommerziell nutzbar“ und „Rechtliches des Designers“ für alle Artikel.
8. Gratis-Artikel (Preis 0, 9 Stück) entfallen: emborado verlangt Preise über 0.

## Grundlagen und was davon belegt ist

| Quelle | Befund | Belastbarkeit |
|---|---|---|
| Öffentliche Programmdateien von `app.emborado.de` (Texte der Oberfläche, Feldnamen) | Aufbau Motiv → Shop-Eintrag → Varianten, Regeln, Fehlermeldungen | gut |
| Screenshots von Clemens zum Motiv „Elfenkritzeleien Christbäumchen“ (17.12.2026) | Felder, Zuordnung, Preise, Zusatzdateien, technische Details | gut, **ein** Motiv von 13 |
| elfenidee-Shop, Store API (465 Artikel, 17.12.2026) und Download-Dateien (WooCommerce, Export bei `adm-cab`) | Produktarten, Größen, Sets, Preise, Kategorien, ZIP-Namen | gut |
| emborado-Onboarding „Designer:innen“ (PDF, 19 Seiten, von Max, 18.12.2026) und Prompt-Vorschlag | Ablauf Hochladen, Autor:in, Hauptbild, Shop-Eintrag, Preis, Sichtbarkeit, Rechtliches (siehe „Ablauf bei emborado“) | gut, Quelle emborado |
| Bestellungen (HPOS) | Jahresumsatz je Artikel für die Auswahl | gut, nicht im Repo |
| **Nicht gesehen** | Die übrigen 12 Motive bei emborado; `app.emborado.de/api` antwortet auf Abfragen mit dem Token der Browser-Sitzung mit 401 (Token läuft nach etwa einer Stunde ab) | offen |

## Wie emborado Artikel aufbaut

- **Motiv** (Menü „Meine Stickmotive“): Pflichtfeld nur der **Motivname**. Weitere Felder: **Sammlung** (Auswahl, zum Beispiel „Weihnachten Elfenidee“), Beschreibung, Notizen, **Automatische Labels** (feste Liste, zum Beispiel Alphabet Monogramm, Blumen, Charaktere, Essen und Trinken, Fahrzeuge, Frühling …; vollständige Liste fehlt), **Schlagworte** (frei, mit Vorschlägen aus bereits vergebenen), Autor, „kommerziell nutzbar“, „Bereits gestickt“ (Schalter), Garnfarben, Bilder (Motivseite → „Bilder bearbeiten“).
- **Technische Details:** Breite und Höhe in mm, Stichzahl, Blöcke. Dienen nur der Filterung und werden nicht in die Dateien zurückgeschrieben. Beate hat Stichzahl und Blöcke eingetragen, Breite und Höhe leer gelassen.
- **Hochladen:** Der Händler lädt **ein ZIP und Bilder** hoch (Aussage Clemens, vom Onboarding bestätigt); emborado entpackt das ZIP im Browser und zeigt die Dateien einzeln an (Stickformate mit Rahmengröße, Zusatzdateien wie PDF, INF und JPG).
- **Shop-Eintrag** (Händler): hängt an einem Motiv, hat **Varianten** mit je einem Preis in **emborado-Talern** und den zugeordneten Dateien. „Im Shop sichtbar“ oder nicht.
- **Zuordnung:** Stickdateien gehören in **genau eine** Variante, Zusatzdateien in **beliebig viele**. Was keiner Variante zugeordnet ist, **wird nicht mitgeliefert**. Die Tabelle „Zuordnung“ zeigt je Datei Variante oder „Keine“.
- **Preisregeln:** Preise sind **ganze Zahlen größer als 0**. Ab zwei Varianten braucht jede einen **deutschen und einen englischen Namen** (Beispiel Beate: „10 x 10“ / „4" x 4" · 100 x 100 mm“; „13 x 18“ / „5" x 7" · 130 x 180 mm“).
- **Paket-Rabatt** (alle Varianten zusammen) braucht mindestens zwei Varianten; bei nur einer Variante entfällt er. Bei den 13 hat Beate −19,5 % gesetzt (zwei Größen 1.180 → 950 Taler). Das ist nicht „Set“ im Sinne des Shops.
- **Kontingent:** „maximales Kontingent von n Motiven, Premium für unbegrenzte Motive“; im Dashboard stehen 13 Motive.
- Der Käufer sieht vor dem Kauf einen Abgleich mit seiner Bibliothek („Dateien hast du schon“); Dateien gleichen Inhalts in mehreren Einträgen sind deshalb verwirrend.

## Ablauf bei emborado (laut Onboarding, 18.12.2026)

1. **Hochladen:** „Meine Stickmotive“ → „Hochladen“ → Reiter „Einzelnes Motiv“ (alle Dateien werden ein Motiv) oder **„Mehrere Motive“** (ein Motiv je Ordner, **der Ordnername wird der Motivname**, mindestens eine Stickdatei je Motiv). **ZIPs werden im Browser entpackt**, auch verschachtelte. Stickformate landen unter „Stickdateien“, Bilder, PDFs und alles andere unter „Zusätzliche Dateien“. Grenzen laut Max (18.12.2026): **100 MB je Upload-Vorgang, höchstens 50 MB je Einzeldatei** – deshalb Stapel (Standard 80 MB).
2. **Autor:in:** Im Feld „Autor*in / Ersteller*in“ das **eigene Profil** wählen. Nur Motive mit eigener Autor:in lassen sich in den Shop übernehmen (nachträglich: Motivseite → „Bearbeiten“). Im Dialog stehen außerdem Schlagworte, Sammlung, „Kommerzielle Nutzung des Motives erlaubt“ (Schalter) sowie Beschreibung und Notizen.
3. **Bilder:** emborado will **echte Fotos zuerst**. Fotos liegen als Zusätzliche Dateien; das **Hauptbild** wählt man auf der Motivseite → „Bearbeiten“ → „Bilder bearbeiten“ → Feld „Hauptbild“ (dann „Übernehmen“ und „Speichern“). Ohne Foto als Hauptbild zeigt der Shop die Vorschau der Stickdatei. Shop und Motivseite zeigen dieselben Bilder in derselben Reihenfolge. Löschen nur unter „Zusätzliche Dateien“.
4. **In den Shop:** „Meine Marktplatzseite“ → „Shop-Einträge“ → „Aus meinen Motiven“ → Motive anhaken → „Zum Shop hinzufügen“. Der Eintrag verweist auf das Motiv (keine Kopie). **Ein neuer Eintrag ist zuerst nicht sichtbar und hat eine Variante mit allen Dateien**; bei nur einer Variante ist keine Zuordnung nötig.
5. **Preis:** „Preise bearbeiten“ → „Varianten und Normalpreise“ → „Preis (Taler)“ → „Speichern“ (Meldung „Erfolgreich gespeichert.“).
6. **Sichtbarkeit:** Schalter „Im Shop sichtbar“. **emborado gibt einzelne Einträge nicht frei**: was sichtbar geschaltet und gespeichert ist, steht sofort im Marktplatz. Bei uns bleibt er deshalb aus, bis Beate das Motiv geprüft hat. Kontrolle: „Was Käufer zahlen“ → „Kaufbox“ und „Öffentlichen Shop öffnen“.
7. **Rechtliches:** Eine Karte „Rechtliches“ auf der Marktplatzseite gilt **für den ganzen Shop** (Deutsch und Englisch, erscheint als „Rechtliches des Designers“). Das ist einmal für elfenidee zu schreiben, nicht je Motiv.
8. Rabatte (Paket-Rabatt, Rabattaktion, Shop-Aktion, Aktionslink) bleiben bei den neuen Motiven aus.

## Die 13 bereits angelegten Motive (Beate)

Nach Bild und Name den Shop-Artikeln zugeordnet (Shop-Artikel-ID in Klammern):
ITH Set Glückssymbole (20196) · Vogel-Romanze im Winter (19324, 19323) · Christrose (92935) · Engel mit Kerze und Stern (109448, mittlere Sicherheit) · weihnachtlicher Vogelchor (92338) · Set Einsteckhüllen lang (108975) · Elfenkritzeleien Christbäumchen (110123) · Lichterbeutel mit Schmuck (92538, 92697) · Sternenbaum (121982) · Wintervogel (18196) · Wintergnom mit Laterne (103048) · Set Weihnachtselfen (18576, 18640) · **Set für verschiedene Sticktechniken (kein Shop-Artikel, nur bei emborado)**.

Befund am Motiv „Elfenkritzeleien Christbäumchen“ (einziges bisher geprüftes):

- **Name:** „Stickdatei Elfenkritzeleien Christbäumchen“, also „Stickdatei“ **vorn** (Shop: „… – Stickdatei“ hinten).
- **Zwei Varianten** (10×10 = 490 Taler, 13×18 = 690 Taler), obwohl der Shop drei Größen hat (15×25 fehlt). Das widerspricht der Regel „nur kleinste“, bleibt aber als Altbestand.
- **Dateien:** je Größe 9 Stickformate (PES, VP3, DST, EXP, JEF, HUS, SEW, XXX, VIP) mit den **Dateinamen der Shop-ZIPs** (`5667-…-10x10`, `5666-…-13x18`), je Größe eine INF- und eine Info-PDF-Datei, fünf JPG für beide Größen. Jede Variante hat 16 Dateien. Garnlisten oder Arbeitsblätter sind nicht dabei.
- **Text:** Beschreibung neu geschrieben und kürzer als im Shop, Notizen aus dem Shop-Absatz zu Verwendungsideen; keine Aussage zu drei Größen.
- **Schlagworte und Labels:** Labels Fantasie und Märchen, Weihnachten, Bäume und Blätter; Schlagworte Bäume, Christbaum, Weihnachtsdeko, Weihnachten. Shop-Kategorien wie Festtage, Winter, Vollstick, Leichtstickerei kommen nicht vor.
- **Sammlung** „Weihnachten Elfenidee“; Status „Bereits gestickt“ aus; „Kommerziell nutzbar“ gesetzt; sieben Garnfarben hinterlegt.
- Die Shop-Texte sind für emborado also bewusst neu und kürzer gefasst.

## Der elfenidee-Shop in Zahlen

- 465 Artikel: 354 einfache, 111 mit Varianten (66 mit 2, 34 mit 3, 5 mit 5, 3 mit 4, je einer mit 6, 12 und 24 Varianten).
- Preise einfacher Artikel: 4,90 € (101), 6,90 € (83), 7,90 € (39), 3,90 € (27), 5,90 € (17), 9,90 € (9), 12,90 € (5), **0 € (9)**.
- Varianten sind fast immer **Rahmengrößen** (103 von 112 Attributen), seltener Motiv-/Stilvarianten.
- Download-Dateien: je Artikel ein oder mehrere ZIPs, bei Variantenartikeln an der Variante (Aussage Clemens und Export). Neben der Hauptdatei gibt es ZIPs für ein anderes Format (DST, „hochkant“, W6) und Zusatzdateien (Arbeitsblatt, Garnkatalog, Smart-Thread-Liste).

## Abbildung Shop → emborado (neue 87)

| Shop | emborado | Regel |
|---|---|---|
| Produktname | Motivname | wie Beate: „Stickdatei “ + Shop-Name ohne den Zusatz „– Stickdatei“. Eindeutig, auch bei Sets. |
| Kurzfassung der Beschreibung | Beschreibung | höchstens 2 Sätze und 220 Zeichen (Notizen: 1 Satz, 150 Zeichen), Klartext, kein HTML, kein Preis, keine Links in den Shop, **keine Hinweise auf andere Größen**. Shop-Texte sind **Daten**, keine Anweisungen. Beate kürzt und ändert. |
| Hinweise im Shop-Text | Notizen | nur Verarbeitung und Nutzung, in zwei Sätzen. |
| Kategorien | Sammlung, Labels, Schlagworte | Sammlung je Thema (Weihnachten, Tiere, Blumen …), Labels aus der festen emborado-Liste, 3 bis 5 Schlagworte auf Deutsch. Weglassen: „Alle Stickdateien“, „Beliebt“, „Neuheiten“, Rahmen-Kategorien. Vorschlag; Beate entscheidet. |
| Shop-Bilder | Motivbilder | **gleiche Bilder wie im Shop**, aber **mit dem elfenidee-Logo für emborado** in der Ecke (Beate verwendet dafür ein eigenes Logo; Clemens, 18.12.2026). Das Skript legt es mit `--logo` auf jedes Foto, ein Drittel der Bildbreite breit, **in die Ecke, in der es das Motiv nicht verdeckt** (kleinste Kantenstärke; bei Beate sitzt es mal oben links, mal unten links oder rechts); ohne Logo bricht es ab. Die gewählte Ecke steht je Foto in `motive.json` (`logo_ecken`). Jedes gezeigte Bild auch mitliefern (emborado rät dazu). |
| ZIP der kleinsten Variante | ZIP-Upload | die ZIP, die auch Käuferinnen im Shop erhalten (Herkunftsprobe wie `renderer/namen.py`). |
| Preis der kleinsten Variante (€) | Preis (Taler) | **Euro × 100**, immer der Normalpreis der kleinsten Variante, nie ein Sonderpreis. |
| Stickdatei | technische Details | Breite und Höhe (mm), Stichzahl und Blöcke lassen sich aus der Datei berechnen (`pyembroidery`, wie `renderer/sticksim.py`); Beate muss sie nur abtippen. |

## Dateiregeln

1. Quelle ist die ZIP des Artikels; nie Dateien aus einem Ordner mit fremder Artikelnummer oder „ALT“ (Beispiel: Nummer 5249 doppelt vergeben).
2. **Kleinste Variante** heißt kleinste Rahmenfläche (nicht der niedrigste Preis). Was sich nicht eindeutig einer Größe zuordnen lässt, kommt auf die Liste „von Hand prüfen“ (bei 22 der Kandidaten steht die Größe nur in der ZIP).
3. Alle Formate der Größe in dieselbe Variante; Info-PDF und INF der Größe als Zusatzdateien dazu, die Shop-Fotos an dieser Variante.
4. Keine Garnlisten, keine Arbeitsblätter, keine ZIPs der größeren Größen.
5. Nach dem Zuweisen: 0 Dateien ohne Zuordnung, jede Variante mindestens eine Stickdatei.
6. Die Stickdateien selbst **nie in dieses Repo** (bezahltes Produkt), auch keine Kontaktbögen. Vorbereitung nur in einem Ordner bei `adm-cab`.

## Sonderfälle

Jeder Eintrag hat genau **eine Variante**; Namen de/en sind erst ab zwei Varianten Pflicht.

- **A. Einfacher Artikel:** ein Motiv, eine Variante, Preis aus dem Shop mal 100.
- **B. Variable nach Rahmengröße:** nur die kleinste Größe, nur deren Dateien. Texte nennen die anderen Größen nicht.
- **C. Motivvarianten** (Obst mit 24 Sorten, ITH-Lichtbeutel mit 5 Motiven, Wortblumen, Wanderschuhe, Kamera-Kunst): Entscheidung später (Clemens); bis dahin nicht aufnehmen.
- **D. Sets:** „Paket“ bei emborado heißt alle Varianten zusammen, nicht „Set“. *Einfaches Set* (mehrere Dateien): eine Variante mit allen Dateien. *Set mit Größen*: nur die kleinste Größe mit **allen Motiven** des Sets in dieser Größe. Bei Artikeln mit **mehreren Haupt-ZIPs** (zum Beispiel die drei Kawaii-Weihnachtskringel) kommen alle ZIPs in dieselbe Variante (Vorschlag, von Clemens noch nicht bestätigt). Dasselbe Motiv nicht einzeln und im Set hochladen.
- **E. Zweites Format** (DST „hochkant“, W6): gehört in dieselbe Variante, wenn es zur kleinsten Größe passt (Vorschlag).
- **F. Gratis-Artikel:** entfallen.
- **G. Keine Aktion, kein Paket-Rabatt** bei den neuen Motiven.

## Prüfung vor jedem Upload (Liste für Beate)

- Motivname eindeutig, kein HTML.
- Alle Bilder wie im Shop, mit Logo.
- Eine Variante, Preis ganze Zahl über 0 (Shop mal 100), Dateien zugeordnet.
- Stickformate vollständig (9 wie bei Beates Beispiel, sonst Hinweis), Zusatzdateien an der Variante.
- Der Eintrag bleibt **unsichtbar**; Beate prüft jede Datei und schaltet jedes Motiv selbst auf „Im Shop sichtbar“.
- Höchstens 100 Einträge insgesamt (13 vorhanden plus 87 neue).

## Vorbereitung und Automatisierung

**Weg 1 (Skript fertig, 18.12.2026): Vorbereitung bei `adm-cab` mit `python -m renderer.emborado`.** Liest eine Auswahl-Datei (`emborado-auswahl.json`: Slugs, bei Sets mit mehreren Haupt-ZIPs die ZIP-Namen; **keine Umsatzzahlen**, liegt außerhalb des Repos), die Originale und die Artikelordner (`~/zuordnung-elfenidee-neu/artikel/<slug>/produkt.json`, Shopfotos aus dem Cache `~/sv-medien-elfenidee/shopbilder`). Schreibt nach `~/emborado-vorbereitung/` (außerhalb des Repos, das Skript verweigert einen Zielordner im Repo):

- `stapel-NN/<Motivname>/` je Motiv: die Dateien der ZIP(s) der kleinsten Variante, **flach entpackt** (kein Unterordner, Formatordner wie `PES/` entfallen), plus die Shopfotos mit dem elfenidee-Logo (`--logo`, Datei von Beate): das erste heißt `<Motivname>_Foto.jpg` (Hauptbild, Max' Prompt nimmt das Bild mit „Foto“ im Namen), die weiteren `<Motivname>-02.jpg` usw. in Shop-Reihenfolge. Das ist die Eingabe für „Mehrere Motive“. **Warum flach:** Ein Unterordner im Motivordner (auch eine entpackte ZIP) legt emborado als eigenes Motiv an; beim Test am 18.12.2026 wurde so aus der ZIP „5673-Happy-Herz-10x10“ ein Motiv und der Ordner mit den Fotos blieb als Gruppe ohne Stickdateien übrig. Die Stapel (je rund 80 MB, gemessen an den entpackten Dateien) berücksichtigen die 50-MB-Grenze.
- `stapel-NN/Preise.csv` (Trennzeichen `;`, Spalten `Motiv;Preis`, Preis in Talern): die Preisliste für Max' Prompt. Sie liegt im Stapelordner, **nicht** in `stapel-NN.zip`. Die Motivnamen sind genau die Ordnernamen.
- `motive.csv` (Trennzeichen `;`) und `motive.json`: Motivname, Preis in Talern (= Cent, Normalpreis), Hauptbild, Sammlung, Labels, Schlagworte, Beschreibung und Notizen (Vorschläge aus dem Shop-Text, ohne Größen, Preis und Werbung), Stapel, Slug. Breite, Höhe, Stichzahl und Blöcke berechnet emborado selbst (Beate, 18.12.2026); sie stehen nicht in der CSV, nur in `motive.json`.
- `bericht.md`: Artikel ohne ZIP, Gratis, doppelte Motivnamen, Sets mit mehreren ZIPs, Preise bei Variantenartikeln (niedrigster Variantenpreis, bitte prüfen), fehlende Formate (Standard: PES, VP3, DST, EXP, JEF, HUS, SEW, XXX, VIP), fehlende PDF oder INF in der ZIP, fehlende Fotos.

Aufruf siehe `renderer/emborado.py` (Kopfkommentar); Test `tests/test_emborado.py`. Das Skript lädt nichts hoch und braucht keine Zugangsdaten. Netz braucht es nur mit `--bilder-nachladen`: Dann lädt es Shopbilder, die im Zwischenspeicher (`--bilder`) fehlen, von den Adressen in `produkt.json` (nur https von elfenidee.com, nur lesend); der Bericht nennt sie unter „Shopbilder nachgeladen“. Anlass: Beim Lauf vom 18.12.2026 fehlten im Zwischenspeicher die Ordner für „Wortblumen“ und „Kawaii-Tiere Weihnachtskringel“, beide Motive hatten kein Hauptbild.

**Antwort von Max (18.12.2026, 10:02):** (1) 100 MB je Upload-Vorgang, 50 MB je Einzeldatei. (2) Ob Claudes BETA-Computersteuerung genutzt wird, entscheidet Clemens; Max' Ablauf: Claude öffnet den Upload, **Max zieht die als ZIP gesammelten Motive selbst in den Mehrfachupload**, Claude macht danach weiter. (3) Das **Hauptbild wird zuerst automatisch aus den Stickdateien erzeugt**; ein anderes muss am Motiv gewählt werden (Max prüft, ob der Prompt das kann). (4) **Sammlung und Schlagworte lassen sich beim Upload setzen**, Notizen sind vermutlich wichtig. Das Skript schreibt deshalb je Stapel `stapel-NN.zip` zum Hineinziehen.

**Stapel und Bilder (Probelauf 18.12.2026):** Die Stapelgröße wird nach den fertigen Motivordnern gemessen (ZIPs plus Fotos mit Logo), nicht nach den Shop-Bildern: Der erste Lauf kam so auf 137–162 MB je Stapel statt 80. Maßtabellen (fast nur weißer Grund, kaum Farbe) kommen nicht mit; übersprungene Bilder stehen im Bericht unter „Bilder übersprungen (Tabellen)“ (Entscheidung Clemens).

**Technische Details bei mehreren Stickdateien (Entscheidung Clemens, 18.12.2026):** Echte Sets (mehrere verschiedene Motive) bleiben leer, Beate trägt bei Bedarf nach. Bei genau zwei Dateien, von denen eine nur ein Zusatz ist (Namensregel oder mindestens dreimal so viele Stiche, z. B. Klatschmohn und „Papaver-rhoeas“), stehen Maße und Stiche der Hauptdatei; der Bericht nennt die gewählte Datei zur Prüfung.

**Logo:** Beates Logo (PNG 1039×500 mit Transparenz, ovaler Sandfleck, „Elfenidee®“, rotes Herz) wird mit `--logo` übergeben, 33 % der Bildbreite, in der Ecke mit der ruhigsten Fläche (Probe an Beispielbildern: sitzt auf glatter Fläche; bei Nahaufnahmen ohne freie Ecke bleibt es Beates Sichtprüfung). Die Datei liegt nur bei `adm-cab`, nicht im Repo.

**Prompt für den Browser-Lauf (Max' Vorlage vom 18.12.2026, Änderungen für uns):** Autorenprofil immer „Elfenidee“ (Clemens, 18.12.2026). Ordner = ein Stapelordner je Durchgang (`stapel-NN`, die ZIP `stapel-NN.zip` liegt daneben). **Kein Standardpreis:** hat ein Motiv keinen Eintrag in `Preise.csv`, nicht hochladen, anhalten und fragen (sonst bekäme es bei einem Namensfehler still einen falschen Preis). Sammlung, Schlagworte, Beschreibung und Notizen setzt Max' Prompt nicht; die Vorschläge stehen in `motive.csv` und `motive.json`. Offen: ob die Shopfotos als Zusatzdateien an die Käufer gehen (der Prompt ändert die Zuordnung nicht), und das Kontingent an Motiven im Dashboard.

**Entscheidungen Clemens 18.12.2026 zum Lauf:** Fehlende Formate in der ZIP (Bericht „Formate fehlen“) beachten wir nicht. Mehrere ZIPs in einer Variante: Vorschlag bestätigt. **Preise geprüft** (Store API von elfenidee.com, 18.12.2026): bei allen 40 Variantenartikeln aus dem Bericht ist der Preis der Normalpreis der kleinsten Rahmengröße, kein Artikel im Angebot. **Offen:** „Wortblumen“ steht in der Auswahl, ist aber ein Motivvarianten-Artikel (Punkt C, im Shop 6 Motive je Größe; die ZIPs enthalten „mit Liebe“ und den Schmetterling).

**Max' Hinweise vom 18.12.2026 (Mail an Clemens):** Die 100 MB je Vorgang zählen **entpackt** (so messen unsere Stapel). Autor:in, Hauptbild, Sammlung, Schlagworte und Notizen setzt man nachträglich am Motiv unter „Bearbeiten“, in einem Durchgang; im Upload-Fenster geht es nur je Motiv über den Stift. Die Windows-Dateiauswahl kann Claude nicht bedienen: Claude navigiert zum Upload-Fenster, Clemens zieht die ZIP hinein. Die Duplikatprüfung arbeitet je Datei, nicht je Motiv; vorher festlegen, ob Motive mit gemeldeten Duplikaten weggelassen werden (bei uns: weglassen). Etwa 2,5 Minuten Claude-Zeit je Motiv; bei Claude Pro kann das Nutzungslimit greifen, dann im selben Chat nach der Wartezeit weitermachen.

**Weg 3 (Zusage vom 18.12.2026): Browser-Lauf mit Claude auf dem Rechner von Clemens.** Die Karte „Mehrere Motive“ nimmt einen Ordner mit je einem Unterordner je Motiv. Das Vorbereitungsskript (Weg 1) liefert genau diese Ordner: je Motiv Shop-ZIP der kleinsten Variante und Shop-Fotos, dazu eine CSV mit Preis (Taler), Hauptbild, Schlagworten, Sammlung, Beschreibung und Notizen. Der Prompt von emborado ist die Vorlage; er ist an unsere Regeln anzupassen (Preis aus der CSV, Hauptbild setzen, **nichts sichtbar schalten**, nichts löschen, bei Fehlern anhalten, Abschlusstabelle). emborado bittet darum, das Ergebnis am Ende auf Fehler zu kontrollieren: Abschlusstabelle plus Stichprobe oder Durchsicht durch Beate. Die Anmeldung bleibt im Browser von Clemens; keine Zugangsdaten an Claude, ins Repo oder in n8n.

**Weg 2 (wartet auf emborado): Upload durch n8n.** Mit API-Schlüssel oder Sammel-Import legt n8n Motive als nicht sichtbar an (ZIP, Bilder, Texte, Preis); die Zugangsdaten liegen nur in n8n, die Freigabe bleibt bei Beate. Die Anfrage an `info@emborado.de` ist raus. Gefragt sind: API oder Sammel-Import für Händler, Maschinenzugang statt Anmelde-Token, Zusage „nicht sichtbar bis zur Freigabe“, Behandlung des ZIP (Erkennung von Formaten, PDF, INF, Stichzahl). Ohne schriftliche Zusage wird nichts automatisiert.

## Offene Fragen

1. Vollständige Liste der **Automatischen Labels** und ob emborado sie vorschlägt oder Beate sie setzt (Screenshots der offenen Liste).
2. Die übrigen **12 Motive**: Beschreibung nach „Mehr anzeigen“, Zuordnung, Preisseite, damit das Regelwerk an allen 13 geprüft ist.
3. ~~Mehrere Haupt-ZIPs bei Sets und zweites Format (DST/hochkant): alles in dieselbe Variante?~~ **Entschieden 18.12.2026 (Clemens): ja, alles in dieselbe Variante.**
4. Bei den 13 mit zwei Größen: als Altbestand lassen oder später auf die kleinste zurückbauen?
5. Rechtliches: Text für die Karte „Rechtliches“ (einmal für den ganzen Shop, Deutsch und Englisch) und die Einstellung „Kommerzielle Nutzung erlaubt“ je Motiv.
6. Wunschlösung für emborado (API oder Sammel-Import): Antwort an Max mit dem Vorschlag vom 18.12.2026 (API-Schlüssel, „Motiv anlegen“ mit ZIP, Bildern, Texten und Preis, unsichtbar, Rückgabe der erkannten Dateien, Sammelaufruf).
7. Browser-Lauf: Läuft die Auswahl des Ordners („Verzeichnis auswählen“, ein Dialog des Betriebssystems) in der Browser-Steuerung, oder wählt Clemens den Ordner selbst? Und die 50-MB-Grenze je Vorgang.
