# emborado.de: Regelwerk für Artikel aus dem elfenidee-Shop

Stand: 17.12.2026 · Entwurf, **nichts hochgeladen, nichts veröffentlicht** (Regel 2). Hochladen und Freigeben macht Clemens in der Oberfläche;
ein Automat nur mit schriftlicher Zusage von emborado (siehe `vps-ops` `docs/offene-punkte-details.md`, Punkt 17).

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
| Preis (€) | Preis (Taler) | **Umrechnung offen** (Frage 1). Immer den **Normalpreis**, nie den Sonderpreis des Tages. |

## Dateiregeln

1. Die Quelle ist die ZIP des Artikels (Herkunftsprobe wie `renderer/namen.py`): nie Dateien aus einem Ordner mit fremder Artikelnummer oder „ALT“ (Beispiel: Nummer 5249 doppelt vergeben).
2. Alle Formate eines Motivs hochladen, die der Shop liefert; Formatordner der ZIP („PES/“, „DST/“) gehören zum selben Motiv und nicht zu verschiedenen.
3. Zusatzdateien (Anleitung als PDF, Bilder, Garnliste) als **Zusatzdateien** in **jede** Variante des Motivs.
4. Nach dem Zuweisen muss „0 Dateien nicht zugeordnet“ stehen; jede Variante hat mindestens eine Stickdatei.
5. Die Stickdateien selbst nie in dieses Repo (bezahltes Produkt). Vorbereitung nur in einem Ordner außerhalb.

## Sonderfälle

**A. Einfacher Artikel (354).** Ein Motiv, eine Variante, Name der Variante ohne Bedeutung (Vorschlag: Rahmengröße oder „Standard“). Preis aus dem Shop.

**B. Variable nach Rahmengröße (103).** Eine Variante je Größe, Namen deutsch und englisch („13 x 18 cm“ / „13 x 18 cm“).
*Achtung:* „Nach Rahmengröße zuweisen“ legt jede Datei in die **kleinste** Größe, in die sie passt. Eine Datei für 13 x 18 cm, die auch in 10 x 10 cm passt, würde falsch landen. Deshalb **Zuordnung nach Dateiname** (Größe steht im Dateinamen) oder von Hand, danach Kontrolle der Dateizahl je Variante gegen den Shop.
Der Shop kennt manchmal weniger Größen als die ZIP enthält (nur die im Shop gelisteten anlegen).

**C. Gemischte Varianten.** Schlüsselwort im Dateinamen, je Variante deutscher und englischer Name:
- Stil × Größe (Wanderschuhe: „gefüllt 10x10“, „Kreidezeichnung 15x25“),
- Größe plus Motiv (Kamera-Kunst: 3 Größen, „Kamera einfach“, „Kamera mit Strahlenkranz“),
- Spruch × Größe (Wortblumen, 12 Varianten),
- viele Motive in einer Datei (Obst Kritzelkringel, 24 Sorten; ITH-Lichtbeutel, 5 Motive).
Bei sehr vielen Varianten (ab etwa 12) prüfen, ob getrennte Einträge klarer sind.

**D. Sets.** Das Wort „Paket“ bei emborado heißt **alle Varianten zusammen**, nicht „Set“ im Shop. Deshalb:
1. *Einfaches Set* („FSL Halloween Set – 6 Stickdateien“, 6 € bis 8,90 €): **eine Variante** mit allen Dateien, Titel nennt die Anzahl.
2. *Set mit Größen* („Stickdatei Set – Kawaii-Tiere Weihnachtskringel“, 13 x 18 und 15 x 25, **3 Ordner**): je Größe eine Variante, in jeder alle Motive des Sets; Titel und Notiz nennen „Set aus 3 Motiven“, damit niemand ein Einzelmotiv erwartet.
3. *Set und Einzelmotive:* gibt es dasselbe Motiv auch einzeln im Shop, das Set trotzdem als eigenes Motiv anlegen und Einzelmotive nicht doppelt als Dateien im Set verschweigen (Käufer sehen den Bibliotheksabgleich).
**Keinen Paket-Rabatt setzen**, solange Clemens das nicht ausdrücklich will: Er würde Varianten (Größen) verbilligen, nicht das Set.

**E. Gratis-Artikel (9, Preis 0).** emborado verlangt Preise **größer als 0**. Gratis-Artikel lassen sich nicht abbilden; **nicht** aufnehmen, bis geklärt ist, ob es einen Gratis-Weg gibt (Frage 3).

**F. Saison und Aktion.** Keine Rabattaktion, keine Shop-Aktion automatisch setzen. Nur Normalpreise.

**G. Artikel ohne SKU / mit mehreren Nummern.** Wie bei den Videos einzeln prüfen (z. B. `herzlilly-st-martin`).

## Prüfung vor jedem Upload (je Artikel, Liste für Clemens)

- Motivname eindeutig, kein HTML, nicht länger als die Felder erlauben (Grenzen beim Probe-Upload ermitteln).
- Alle Bilder vorhanden und mit Logo wie im Shop.
- Jede Variante: Name de und en, Preis ganze Zahl > 0, mindestens eine Stickdatei, Dateizahl = Shop-Angabe.
- 0 nicht zugeordnete Dateien; Zusatzdateien in jeder Variante.
- Keine Datei aus fremdem Ordner; kein Doppel im selben Eintrag.
- Gratis-Artikel und Artikel ohne ZIP: Ausschluss mit Grund.
- Erst danach „im Shop sichtbar“ (Freigabe nur durch Clemens).

## Offene Fragen an Clemens

1. **Taler:** Wie viele Taler entsprechen einem Euro, und was kostet 4,90 € im Shop bei emborado (Zielpreis, ganze Taler)? Eine Beispielzeile aus den 13 vorhandenen Motiven genügt.
2. **Kontingent:** Wie viele Motive sind im aktuellen Tarif erlaubt (13 hochgeladen)? Reichen 100 ohne Premium?
3. **Gratis-Artikel:** gibt es bei emborado einen Weg dafür, oder ausschließen?
4. **Kommerziell nutzbar** und „Rechtliches des Designers“: welcher Text und welche Einstellung gelten für alle elfenidee-Artikel?
5. **Auswahl der 100:** nach welchem Kriterium (Verkäufe, Neuheiten, Artikel mit Video, Leichtstickerei)?
6. **Vorbild:** ein oder zwei der 13 von Hand angelegten Motive (je ein einfaches, ein mit Größen, ein Set) als Screenshot von „Meine Stickmotive“ **und** der Preise-Seite des Eintrags, damit ich Namen, Texte und Varianten daran abgleiche.
7. **Nutzungsbedingungen:** Wollen wir bei emborado nach einem Sammel-Import fragen? Ohne Zusage bleibt es bei Handarbeit mit vorbereitetem Ordner (Namen, Texte, Dateilisten je Artikel).
