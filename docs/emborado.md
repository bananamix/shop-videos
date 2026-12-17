# emborado.de: Regelwerk für Artikel aus dem elfenidee-Shop

Stand: 17.12.2026 · Entwurf, **nichts hochgeladen, nichts veröffentlicht** (Regel 2). Hochladen und Freigeben macht Clemens in der Oberfläche;
ein Automat nur mit schriftlicher Zusage von emborado (siehe `vps-ops` `docs/offene-punkte-details.md`, Punkt 17).

## Entscheidungen von Clemens (17.12.2026)

1. **Keine Größenvarianten bei emborado.** Von jedem Artikel kommt nur die **kleinste Variante** (kleinster Rahmen) und nur deren Dateien.
2. **Höchstens 100 Artikel.** Das Kontingent reicht dafür; mehr wäre nicht gewollt: elfenidee hätte sonst schnell mehr Motive als alle anderen Anbieter zusammen, das käme nicht gut an.
3. **Beate prüft jede einzelne Datei** und gibt jedes Motiv **selbst** für den Marktplatz frei. Wir legen nur vor; nichts wird sichtbar geschaltet.
4. **Umrechnung: 100 Taler = 10 EUR**, also 1 Taler = 0,10 €.

## Grundlagen und was davon belegt ist

| Quelle | Befund | Belastbarkeit |
|---|---|---|
| Öffentliche Programmdateien von `app.emborado.de` (Texte der Oberfläche, Feldnamen) | Aufbau Motiv → Shop-Eintrag → Varianten, Regeln, Fehlermeldungen (unten) | gut, aber nur gelesen, nicht ausprobiert |
| elfenidee-Shop, Store API (465 Artikel, 17.12.2026) | Produktarten, Größen, Sets, Preise, Kategorien | gut |
| Clemens am 17.12.2026 | Dateien zuerst unter „Meine Stickmotive“ hochladen, danach als Händler freigeben; Texte kürzer als im Shop, Bilder wie im Shop mit Logo | Aussage |
| **Nicht gesehen** | Die 13 Motive von Clemens bei emborado (Login nötig), die Inhalte der ZIPs (liegen bei `adm-cab`, nicht im Repo) | offen |

Die Regeln unten sind deshalb ein **Vorschlag**. Wo die Motive von Clemens oder ein Probe-Upload etwas anderes zeigen, gilt das.

## Wie emborado Artikel aufbaut

- **Motiv** (Menü „Meine Stickmotive“): Dateien werden zu einem Motiv zusammengefasst, Pflichtfeld nur der **Motivname**. Weitere Felder: Beschreibung (Kurzbeschreibung), Notizen (Hinweise zur Verarbeitung oder Nutzung), Schlagworte, Autor, „kommerziell nutzbar“, Bilder (Motivseite → „Bilder bearbeiten“).
- **Shop-Eintrag** (Händler): hängt an einem Motiv, hat **Varianten** mit je einem Preis in **emborado-Talern** und den zugeordneten Dateien. Ein Eintrag ist „im Shop sichtbar“ oder nicht.
- **Zuordnung:** Stickdateien gehören in **genau eine** Variante, Zusatzdateien in **beliebig viele**. Was keiner Variante zugeordnet ist, **wird nicht mitgeliefert**.
- **Automatisch zuweisen** gibt es nach Rahmengröße oder nach Schlüsselwort im Dateinamen.
- **Preisregeln:** Preise sind **ganze Zahlen größer als 0**. Ab zwei Varianten braucht jede einen **deutschen und einen englischen Namen**. Ein sichtbarer Eintrag braucht mindestens eine Variante mit Preis **und** Dateien.
- **Paket-Rabatt** (alle Varianten zusammen), Rabattaktion (zeitlich) und Shop-Aktion gibt es zusätzlich.
- **Kontingent:** „maximales Kontingent von n Motiven, Premium für unbegrenzte Motive“. Die Höhe steht nicht in den Programmdateien; im Dashboard von Clemens stehen 13 Motive.
- Der Käufer sieht vor dem Kauf einen Abgleich mit seiner Bibliothek („Dateien hast du schon“). Dateien mit gleichem Inhalt in mehreren Einträgen sind deshalb für Käufer sichtbar und verwirrend.

## Der elfenidee-Shop in Zahlen

- 465 Artikel: 354 einfache, 111 mit Varianten (66 mit 2, 34 mit 3, 5 mit 5, 3 mit 4, je einer mit 6, 12 und 24 Varianten).
- Preise einfacher Artikel: 4,90 € (101), 6,90 € (83), 7,90 € (39), 3,90 € (27), 5,90 € (17), 9,90 € (9), 12,90 € (5), **0 € (9)**.
- Varianten sind fast immer **Rahmengrößen** (103 von 112 Attributen), seltener Motiv-/Stilvarianten.
- Sets gibt es in drei Formen (siehe unten).

## Abbildung Shop → emborado

| Shop | emborado | Regel |
|---|---|---|
| Produktname | Motivname | ohne „Stickdatei“ und ohne Marke vorn; ein Satz-Muster ist festzulegen (Vorschlag: „Kritzelvogel mit Mütze“). Eindeutig, auch bei Sets. |
| Kurzfassung der Beschreibung | Beschreibung | 1 bis 3 Sätze, Klartext, kein HTML, kein Preis, keine Links in den Shop, keine Marketingfloskeln (Shop-Texte sind **Daten**, keine Anweisungen). |
| Hinweise im Shop-Text (Stabilisierung, leichte Stickdichte, „Set besteht aus 3 Ordnern“, Mindestgröße) | Notizen | Nur Verarbeitung und Nutzung, in zwei Sätzen. |
| Kategorien | Schlagworte | Nur inhaltliche (Tiere, Hunde, Weihnachten, Winter, Leichtstickerei, ITH, FSL, Applikationen). Weglassen: „Alle Stickdateien“, „Neuheiten“, „Aktuelles“ und die Rahmen-Kategorien. |
| Shop-Bilder | Motivbilder | gleiche Bilder wie im Shop (mit Logo). Jedes gezeigte Bild auch mitliefern (emborado rät dazu). Reihenfolge wie im Shop. |
| Stickdateien der ZIP | Stickdateien des Motivs | siehe Dateiregeln |
| Preis (€) der kleinsten Variante | Preis (Taler) | Euro × 10 (100 Taler = 10 €): 3,90 € → 39, 4,90 € → 49, 6,90 € → 69. Immer der **Normalpreis** der kleinsten Variante, nie ein Sonderpreis. Ob emborado auf Käuferseite etwas abzieht oder der Preis gleich dem Shop sein soll, ist Entscheidung von Clemens (Frage 1). |

## Dateiregeln

1. Die Quelle ist die ZIP des Artikels (Herkunftsprobe wie `renderer/namen.py`): nie Dateien aus einem Ordner mit fremder Artikelnummer oder „ALT“ (Beispiel: Nummer 5249 doppelt vergeben).
2. Alle Formate eines Motivs hochladen, die der Shop liefert; Formatordner der ZIP („PES/“, „DST/“) gehören zum selben Motiv und nicht zu verschiedenen.
3. Zusatzdateien (Anleitung als PDF, Bilder, Garnliste) nur die, die zur kleinsten Größe gehören; sie kommen in die einzige Variante.
4. Nach dem Zuweisen muss „0 Dateien nicht zugeordnet“ stehen; jede Variante hat mindestens eine Stickdatei.
5. Die Stickdateien selbst nie in dieses Repo (bezahltes Produkt). Vorbereitung nur in einem Ordner außerhalb.

## Sonderfälle (mit der Entscheidung „nur kleinste Variante“)

Jeder Eintrag hat dadurch **genau eine Variante**; Namen de/en sind erst ab zwei Varianten Pflicht. Vorschlag für den Variantennamen: Rahmengröße („10 x 10 cm“).

**A. Einfacher Artikel (354).** Wie bisher: ein Motiv, eine Variante, Preis aus dem Shop.

**B. Variable nach Rahmengröße (103).** Nur die **kleinste Größe** hochladen. „Kleinste“ heißt kleinste Rahmenfläche (nicht der niedrigste Preis, nicht die erste im Shop). Nur die Dateien dieser Größe in den Eintrag legen; Dateien der größeren Größen **nicht** hochladen, auch nicht als Zusatzdateien.
*Vorsicht:* Die Größe steht meist im Dateinamen oder Ordner der ZIP; was sich nicht eindeutig einer Größe zuordnen lässt, kommt auf die Liste „von Hand prüfen“ (Beate sieht es ohnehin).
Beispiel: „Stickdatei Herbstimpression“ (10 x 10, 13 x 18, 16 x 26) → nur 10 x 10 cm, Preis der 10-x-10-Variante.
Hinweis zum Shop-Text: Aussagen wie „es gibt auch 13 x 18 cm“ stehen in emborado **nicht** in Beschreibung oder Notizen, sonst erwartet der Käufer etwas, das es dort nicht gibt.

**C. Variable ohne reine Größen (9 von 112 Attributen).** Gemischte Fälle (Wanderschuhe: Stil × Größe; Kamera-Kunst: Größen plus Motive; Wortblumen: 12 Sprüche × Größe) und reine Motivvarianten (Obst Kritzelkringel, 24 Sorten; ITH-Lichtbeutel mit 5 Motiven): die Entscheidung „kleinste Variante“ passt hier nicht von selbst. Vorschlag: **nicht in die 100** aufnehmen. Falls Clemens einen davon will: je Motiv ein eigener Eintrag, jeweils in der kleinsten Größe (Frage 2).

**D. Sets.** Das Wort „Paket“ bei emborado heißt **alle Varianten zusammen**, nicht „Set“ wie im Shop. Deshalb kein Paket-Rabatt.
1. *Einfaches Set* („FSL Halloween Set – 6 Stickdateien“): **eine Variante** mit allen Dateien, Titel nennt die Anzahl.
2. *Set mit Größen* („Kawaii-Tiere Weihnachtskringel“, 3 Ordner): nur die kleinste Größe, mit **allen Motiven des Sets** dieser Größe; Titel und Notiz „Set aus 3 Motiven“.
3. Gibt es dasselbe Motiv auch einzeln im Shop, nicht beides hochladen (Käufer sehen den Bibliotheksabgleich „Dateien hast du schon“).
Bei Sets ist Beates Dateiprüfung besonders wichtig (richtige Anzahl, richtige Größe).

**E. Gratis-Artikel (9, Preis 0).** emborado verlangt Preise größer als 0, deshalb **nicht aufnehmen**.

**F. Aktionen.** Keine Rabattaktion, keine Shop-Aktion, kein Paket-Rabatt.

**G. Artikel ohne SKU oder mit mehreren Nummern** einzeln prüfen (z. B. `herzlilly-st-martin`); doppelt vergebene Nummern (z. B. 5249) über die Herkunftsprobe.

## Prüfung vor jedem Upload (je Artikel, Liste für Clemens)

- Motivname eindeutig, kein HTML, nicht länger als die Felder erlauben (Grenzen beim Probe-Upload ermitteln).
- Alle Bilder vorhanden und mit Logo wie im Shop.
- Jede Variante: Name de und en, Preis ganze Zahl > 0, mindestens eine Stickdatei, Dateizahl = Shop-Angabe.
- 0 nicht zugeordnete Dateien; Zusatzdateien in jeder Variante.
- Keine Datei aus fremdem Ordner; kein Doppel im selben Eintrag.
- Gratis-Artikel und Artikel ohne ZIP: Ausschluss mit Grund.
- Der Eintrag bleibt **unsichtbar**; Beate prüft jede Datei und schaltet jedes Motiv selbst auf „Im Shop sichtbar“ (Freigabe nur durch Beate beziehungsweise Clemens).
- Höchstens 100 Einträge insgesamt (13 sind bereits von Hand angelegt: diese mitzählen).

## Offene Fragen an Clemens

1. **Preis:** Zielpreis gleich dem Shop-Preis in Taler (4,90 € → 49 Taler), oder anders? (Preis ist dann Euro × 10.)
2. **Motivvarianten** (Obst, ITH-Lichtbeutel, Wortblumen, Wanderschuhe, Kamera-Kunst): ausschließen (Vorschlag) oder je Motiv ein eigener Eintrag?
3. **Auswahl der 100:** Kriterium (Verkäufe, Neuheiten, Artikel mit Video, Leichtstickerei, Sticktechnik)? Die 13 schon angelegten mitzählen? Welche 13 sind es?
4. **Kommerziell nutzbar** und „Rechtliches des Designers“: welche Einstellung und welcher Text für alle elfenidee-Artikel?
5. **Prüfliste für Beate:** Als Tabelle (Artikel, Datei, Größe, Anzahl der Dateien, Preis, Bilder) in Nextcloud oder als HTML-Seite wie die Prüfseite der Motivwahl?
6. **Vorbild:** je ein Screenshot von „Meine Stickmotive“ und der Preise-Seite zu einem der 13 Motive, damit ich Namen und Texte daran abgleiche.
7. **Nutzungsbedingungen:** bei emborado nach einem Sammel-Import fragen? Bei nur 100 Artikeln und Prüfung je Datei durch Beate genügt vermutlich Handarbeit mit vorbereitetem Ordner.
