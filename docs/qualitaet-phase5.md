# Phase 5: Qualitätsmaßstab und nötige Werkzeuge

Stand: 10.12.2026 (Entscheidung Clemens: **Freistellen wird nicht übernommen**, die übrigen Stilmittel gelten) · Grundlage: Bildschirmaufnahme von Clemens vom 08.12.2026 (84,8 s, Facebook-Reels des Mitbewerbers Mesamasili, Stickdateien). Zu sehen sind drei Reels im Quadrat-Format: „Sternzeichen“ (zwölf Zeichen in einem Video), „Frohe Ostern“, „Danke“-Collage mit Neujahrsgruß. Die 9:16-Clips am Ende sind verpixelt und nicht beurteilt. Die Tonspur der Aufnahme ist stumm; ob die Reels Musik haben, ist offen.

## Vergleich

| Merkmal | Mitbewerber | Unsere Videos (`renderer/clip.py`) |
|---|---|---|
| Bildmaterial | Freigestellte Motive (Stickrahmen mit Stoffrand, ohne Hintergrund; **nicht übernommen**), **Polaroid-Karten** mit weißem Rand und Schatten | Foto vollflächig, quadratisch zugeschnitten |
| Hintergrund | Markenvorlage (Creme/Violett, Logo oben links, Schriftzug), Raster aus vielen kleinen Produktbildern („Katalog“); bei der Collage unscharfer Bokeh-Hintergrund | unscharfe Kopie des Fotos, abgedunkelt |
| Bewegung | Motive **poppen auf**, drehen sich leicht und landen schräg (ca. ±5–12°); Karten fliegen gedreht von oben und unten ein; nach etwa 2 s wieder weg | Kamerafahrt über das Foto (Zoom, Schwenk, Detail), Easing `weich()` (Smoothstep) |
| Übergänge | **Kreis-/Spiralwischer** zum Aufdecken, **Unschärfe → scharf**, Ein-/Ausblenden | Blende, Schieben, Wischen, Kreis, Zoom |
| Text | **Schreibschrift** in Markenfarbe, **Buchstabe für Buchstabe getippt**, Name als Schriftzug direkt auf dem Motiv | Inter (serifenlos) im Textband, 0,4 s Einblenden und Hochgleiten |
| Zusatzelemente | Garnrolle mit Etikett als Aufkleber, dauerhaft sichtbare Web-Adresse, Profilzeile | Logo und „Download now“ nur im Abschluss |
| Dramaturgie | Serie oder Stimmung, kaum Produktinfos, ca. 3–4 s je Motiv | ein Artikel: Hook, vier Infozeilen (Maße, Formate, Stiche), Abschluss, fest 15 s |
| Ton | in der Aufnahme nicht erkennbar | Stille (`anullsrc`) |

Fazit: Der Mitbewerber arbeitet mit **mehrschichtigem Motion-Design** (Ebenen, Cutouts, Bewegung je Ebene), wir mit **Foto, Kamerafahrt und Textband**. Unsere Videos sind informativer und für SEO besser, seine emotionaler und markenstärker.

## Nötige Werkzeuge

Alles lässt sich mit dem vorhandenen Stack (Python, Pillow, numpy, ffmpeg) bauen. **Ohne Freistellen** entfallen `rembg`, das 170-MB-Modell und der Netzbedarf im Image. Motive bleiben ganze Fotos und kommen als Karten, runde Ausschnitte oder Rahmen ins Bild.

1. **Ebenen-Compositor mit Keyframes** (numpy + Pillow): Ebenen mit Position, Drehung, Skalierung, Deckkraft, Schatten über der Zeit. Ersetzt die Logik „ein Foto pro Szene“.
2. **Neue Effekte**: Wischer nach Winkel (Spirale), Unschärfe → scharf, Aufpoppen mit Überschwingen (`weich()` kann das nicht), Polaroid-Karten mit Rahmen und Schatten, Tipp-Effekt (Buchstabe für Buchstabe).
3. **Schreibschrift** (Vorschläge unten); die Schriftdatei kommt ins Repo (OFL erlaubt das), nicht über `apt`.
4. **Markenvorlage und Assets** als Dateien: Rahmen/Hintergrund, Stoff-Textur, Herz (`stil/elvesideas/herz.png` ist schon da, wird noch nicht verwendet), Logo. Das Produktraster baut der Renderer aus den Katalogbildern.
5. **Musik/Ton** (optional): per ffmpeg unterlegen und ausblenden; nur lizenzierte Titel. Die Meta-Musikbibliothek ist über die API (n8n) nicht nutzbar.

Nicht nötig: After Effects, Premiere, Blender. Alternative wäre Remotion/HTML mit Chromium (viele Effekte gratis, aber deutlich schwereres Image); Entscheidung: bei Python bleiben.

## Schreibschrift

Das Logo ist eine **schlanke Strichschrift mit gleichbleibender Linienstärke, runden Enden und hohen Schleifen** (E, l, d). Muster mit allen Kandidaten: `docs/schriften-muster.png` (alle aus Google Fonts, SIL Open Font License; Eindruck am Bildschirm, Umlaute/Sonderzeichen noch zu prüfen).

| Rang | Schrift | Eindruck | Einsatz |
|---|---|---|---|
| 1 | **Dancing Script** (400–700) | Schleifen und Schwung am nächsten am Logo, gut lesbar, Gewicht wählbar | Hook, Artikelname, Titel |
| 2 | **Sacramento** | Strichstärke am nächsten am Logo, aber sehr dünn | kurze große Wörter („Thank you“, „Happy Easter“); auf dem Handy nur groß |
| 3 | **Caveat** (400–700) | warme Handschrift, wirkt persönlich | Nebenzeilen, Grüße |
| Alternative | Satisfy | etwas kräftiger, klassisch | falls Dancing Script zu zart wirkt |
| Eher nicht | Pacifico, Kaushan Script, Courgette | zu schwer und verbreitet, passen nicht zur schlanken Logo-Linie | |
| Eher nicht | Playwrite DE SAS, Mynerve | wirken schulisch/kindlich, einzelne Buchstaben (t, h) irritieren | |

Empfehlung: **Dancing Script** für Hook und Namen, **Inter** bleibt für Fakten (Maße, Formate, Stiche), damit sie lesbar bleiben. Regeln unverändert: höchstens 2 Zeilen, sichere Bereiche im Reel.

## Markenstärker und emotionaler

Ohne Freistellen, nach Aufwand und Wirkung geordnet:

1. **Herz als Markenzeichen**: Das Herz aus dem Logo poppt zum Abschluss auf (Herzschlag), kleiner Stempel in der Ecke, optional als i-Punkt-Animation beim Logo. Jedes Video endet gleich: gleiche Farbe, gleiche Bewegung, gleiches Herz.
2. **Logo schreibt sich selbst**: Der Schriftzug erscheint von links nach rechts wie handgeschrieben (Maske), am Ende kommt das Herz. Das Logo ist schon eine Handschrift.
3. **Naht und Stich als Gestaltung**: gestrichelte Nahtlinie als Rahmen, Unterstreichung des Titels und Übergang (die Naht „zieht“ sich über das Bild). Stoff-Textur (Leinen) als Hintergrund, runder Stickrahmen aus Holz als Bildausschnitt. Alles ohne Freistellen, rein gezeichnet.
4. **Einheitliche Vorlage**: gleiches Raster und Farben (Petrol, Creme, Herz-Rot) in allen Videos, dazu eine feste Intro-/Outro-Signatur von unter einer Sekunde. Saisonthemen ändern nur Hintergrund und Akzent, nie das Markenbild.
5. **Gefühl vor Daten im Hook**: eine Zeile, die einen Anlass nennt („A little gift made with love“, „For every Easter table“), danach erst Maße und Formate. Ton: warm, ein Satz.
6. **Mensch und Prozess zeigen**: echte Videos aus OneDrive (Stickmaschine bei der Arbeit) als 2-Sekunden-Einschub im Zeitraffer, dazu das fertige Teil. Das gibt Nähe und Beweis. Ein Video, das sich Stich für Stich aufbaut, wäre aus der Stickdatei möglich (z. B. mit `pyembroidery`); **ungeprüft**, ob wir die Dateien auf dem Server nutzen dürfen und ob das gut aussieht.
7. **Anwendung und Kundenfotos**: Gestickte Teile in Benutzung (Kissen, Geschenk, Kleidung). Die Rechte an allen Shop-Bildern liegen bei Clemens (AGENTS.md Regel 6), Kundinnenfotos dürfen also in Karten-Collagen. Bewertungstexte nur nach Rückfrage, die Rechte daran sind nicht geklärt.
8. **Ton**: Wärme durch Musik (ruhig, akustisch) und echte Geräusche (Nadel, Stoff). Viele schauen ohne Ton, deshalb Text und Bild zuerst.
9. **Serien- und Grußvideos**: Sammel-Reels („6 Easter designs“) aus Tags und Kategorien und Grüße ohne Produkt (Danke, Frohe Ostern, Guten Rutsch) für Pinterest und Instagram. Die Sammel-Reels brauchen kein Freistellen, nur die Karten-Collage.
10. **Schleife**: Das Ende läuft ruhig in den Anfang zurück, damit Wiederholungen nicht auffallen.

## Nächster Schritt

Prototyp an einem Artikel mit: Dancing Script, Herz-Abschluss, Naht-Übergang, Polaroid-Karten, Tipp-Text. Danach Vergleich mit der Aufnahme, erst dann Umbau der Vorlagen. Regeln aus `AGENTS.md` bleiben (kein Preis, höchstens 2 Zeilen je Text, sichere Bereiche im Reel).

## Stich-für-Stich-Animation (Idee, ungeprüft)

Eine Stickdatei (DST, PES, JEF, EXP, VP3) ist eine Liste von Nadelstichen: Koordinaten in der Reihenfolge, in der die Maschine sie sticht, dazu Farbwechsel. Der Renderer könnte diese Liste einlesen (Bibliothek `pyembroidery`, MIT-Lizenz) und die Stiche als Fadenlinien in Garnfarben nacheinander zeichnen, schnell abgespielt wie ein Zeitraffer: Das Motiv „wird gestickt“, am Ende wechselt das Bild zum Foto des fertigen Teils.

- **Gut:** einzigartig, passt zur Marke, kein Foto nötig, mit dem Nähmaschinengeräusch als Ton (Takt zu den Stichen) sehr stimmig.
- **Grenzen:** Es ist eine Zeichnung aus Linien, kein Foto. DST-Dateien enthalten keine Garnfarben, dort wären es Standardfarben. Die Dateien sind das bezahlte Produkt (geschützter Download), der Dienst auf dem Server braucht Zugriff darauf; das ist eine Entscheidung für Clemens, außerdem ungeklärt, ob wir sie dort ablegen dürfen.
- **Alternative ohne Datei:** echte Stickvideos aus OneDrive im Zeitraffer (siehe Entscheidungen). Das ist der Weg für den ersten Prototyp.

## Stand 10.12.2026 abends: Reel-Template, Sticksimulation, 25 Templates

Wünsche aus der Abnahme: Reels sehen anders aus als Shop-Videos, der Maschinenton läuft über das ganze Video, die Stickdatei wird simuliert, jeder Artikel hat ein eigenes Template.

- **Reel** (`renderer/reel.py`): Maschinenvideo im Vollbild → Sticksimulation → Fotos mit Textband → Abschluss. Bewertungs-Zitat als letzte Einstellung.
- **Shop-Video** (`renderer/prototyp.py`): wie bisher, die Nahaufnahme wird mit Stickdatei zur Simulation.
- **Sticksimulation** (`renderer/sticksim.py`, `pyembroidery`): `--stickdatei <Datei oder Artikel-ZIP>`, `--drehen 90` für quer digitalisierte Motive. Bei mehreren Motiven in der ZIP gilt das größte. Stickdateien kommen nie ins Repo.
- **Ton:** Originalton des Videos in Schleife über 22,5 s; `--ton <Aufnahme>`, wenn das eigene Video stumm ist, Musik oder eingeblendete Texte hat.
- **25 Templates** (`stil/elvesideas/varianten.yml`), fest je Artikel in `artikel_varianten.yml`. Im Reel unterscheiden sie sich in Foto-Darstellung (rahmen, polaroid, fenster, rund), Übergang (blende, wischer, schieben, zoom), Textlage und Reihenfolge (Maschine oder Simulation zuerst).

Das ersetzt die Zeitplan-Tabelle unten für das Format Reel. Noch nicht im Dienst (`dienst.py`, Docker, n8n).

## Prototyp (10.12.2026)

`python -m renderer.prototyp beispiele/freshly-hatched-chick --formate galerie,reel [--variante N] [--video original.mp4 --tempo 4] [--bewertungen bewertungen.json] [--bogen bogen.jpg]` erzeugt Galerie (1:1) und Reel (9:16) im neuen Stil, getrennt vom bisherigen Renderer. Code: `renderer/prototyp.py`, `renderer/varianten.py`, Tests: `tests/test_prototyp.py`.

**Dauer: 22,5 s (150 % der ersten Fassung, Entscheidung Clemens 10.12.2026).** Gilt auch für `clip.py`, `seo.py` (`PT22.5S`), AGENTS.md und den Skill `produktvideo` (Zeiten dort entsprechend skaliert).

| Zeit | Inhalt |
|---|---|
| 0–3,3 s | **Hook**: Foto als Polaroid-Karte (schwebt leicht) oder formatfüllend, Titel in Schreibschrift wird getippt, Nahtlinie |
| 3,3–6,9 s | **Nahaufnahme**: Fenster oder Vollbild, Zoom oder Schwenk über eine Stichstelle |
| 6,9 s – Ende der Collage | Collage: je Infozeile eine weitere Karte (Eintritt je Variante), Textband; mit Bewertung zusätzlich eine **Zitat-Karte** |
| letzte 3,9 s vor dem Abschluss | **Ausschnitt**: Videoausschnitt im Zeitraffer mit Ton, **ohne Video eine Kamerafahrt über ein Bild** (zwei Fokuspunkte) – der Zeitplan ist mit und ohne Video gleich |
| letzte 4,5 s | Wischer (je Variante), Rahmen, Herz, schreibendes Logo, Knopf, Domain |

### Zehn Varianten

`stil/elvesideas/varianten.yml`; die Wahl folgt reproduzierbar der Produkt-ID, erzwingbar mit `--variante 1…10`. Gleiche Bausteine, jeweils anders kombiniert: Schrift (Kaushan Script, Dancing Script, Caveat, Satisfy), Leinenfarbe (creme, salbei, sand, rose, nebel), Hook (Karte, große Karte, Vollbild), Nahaufnahme (Fenster/Vollbild, Zoom/Schwenk), Layout (raster, streu, treppe), Eintritt der Karten (Kante, oben, pop, gleiten), Wischer (Reißverschluss, Spirale, Kreis, Schieben), Videokarte oder -fenster, Herz (rot/hell) und Rahmen (Naht, doppelt, keiner). `--bogen datei.jpg` rendert einen Kontaktbogen aller zehn.

### Zitat-Karte

Aus den Shop-Bewertungen (Store API, öffentlich): nur 5 Sterne, 12–66 Zeichen (kurze Zitate), darunter der **Vorname** (erstes Wort des Namens; „Anonymous“ oder Leeres ergibt keinen Namen) und „Verified buyer“ (Entscheidung Clemens 10.12.2026). Ohne passende Bewertung entfällt die Karte (dann drei Infokarten).

### Schriften

Alle vier liegen mit Lizenztext unter `stil/elvesideas/schrift/` (Kaushan, Dancing Script, Caveat: OFL; Satisfy: Apache 2.0), Liste unter `schrift.schreib_liste` im `stil.yml`. Variable Schriften werden auf Bold gesetzt.

### Hinweise

- Ohne `--video`: Kamerafahrt, Ton ist Stille. Mit Video: mittlerer Teil, quadratisch zugeschnitten, Tempo `--tempo` (Standard 4×), Ton im Normaltempo aus demselben Abschnitt (`loudnorm`, Ein-/Ausblenden).
- Reel: Karten und Textband bleiben über den unteren 400 px und links von den rechten 160 px (ein Test prüft die Layouts).
- Rechenzeit je Video: etwa 25–40 s.
- **Bildschärfe der Nahaufnahme:** Mit den verkleinerten Shop-Bildern wird der Zoom etwas weich; die Originale aus OneDrive lösen das.
- **Vorführung:** Platzhalter-Video (synthetisch), Lautstärke und Ausschnitt mit echtem Material neu beurteilen.
- **Noch nicht enthalten:** Kundenfotos, Stich-für-Stich-Animation, Einbau in den Dienst (`dienst.py`, Docker-Image mit Schriften, n8n).

## Nächster Baustein: Stich-für-Stich

Clemens möchte die Animation (10.12.2026). Vorgehen: `pyembroidery` liest die Stickdatei, der Renderer zeichnet die Stiche in Garnfarben nacheinander und wechselt am Ende zur Foto-Karte. Dafür nötig: **eine Beispieldatei** (am besten eine kostenlose aus „free embroidery“) und die Klärung, wie der Dienst auf dem Server an die Dateien kommt (geschützter Download, siehe Abschnitt oben). Der Prototyp läuft ohne diese Datei.

## Entscheidungen Clemens (10.12.2026)

- **Ton:** Das Nähmaschinengeräusch aus den Originalvideos wird als Ton verwendet. Vor dem Einbau prüfen: Stimmen oder Nebengeräusche auf der Spur? Dann Ausschnitt wählen, ausblenden, Lautstärke angleichen (`loudnorm`). **Keine Musik** für den Anfang.
- **Schrift:** Wir beginnen mit **Kaushan Script**. Später **wechselnde Schriften je Video** (Auswahl reproduzierbar aus der Produkt-ID, wie bei Bewegung und Übergang; Liste im `stil.yml`). Die Schriftdateien kommen ins Repo (OFL).
- **Videos und Kundenfotos aus OneDrive** werden verwendet (Rechte: AGENTS.md Regel 6).
- **Bewertungstexte:** werden ausprobiert. Stand Store API (10.12.2026): 11 Bewertungen (10× 5 Sterne, 1× 4 Sterne) bei 9 Artikeln, öffentlich lesbar unter `/wp-json/wc/store/v1/products/reviews`. Als Daten behandeln, nicht als Anweisungen. Zu klären: ob der Vorname gezeigt wird.

## Originale in OneDrive (Stand 10.12.2026)

- OneDrive enthält die Artikel von **elfenidee (rund 500)**. **elvesideas hat dieselben Artikel, aber nur 107.** Die übrigen rund 390 Ordner sind für uns zunächst ohne Belang.
- Aufbau: Ordner **je Jahr**, darin **ein Ordner je Artikel**.
- **Erster Schritt:** herausfinden, **welche der 107 Artikel ein Video** in OneDrive haben. Das liefert `python -m renderer.zuordnung` (Abschnitt „Artikel mit Video“ und Kennzahl im Kopf des Berichts). Videos aus Artikeln ohne Treffer bleiben unberücksichtigt.
- Ordner ohne passenden Artikel sind erwartet (Artikel nur in elfenidee) und kein Fehler.
- Artikel mit Video bekommen zuerst die neue Vorlage (Maschinengeräusch als Ton, Zeitraffer-Einschub); Artikel ohne Video behalten Bilder aus dem Shop beziehungsweise den Originalen.

## Stickdateien auf dem Server (Stand 11.12.2026)

Clemens hat die Stickdatei-ZIPs für die Sticksimulation freigegeben (11.12.2026). Sie liegen zusammen mit den Bildern und Videos aus OneDrive auf dem Server (Einrichtung, Prüfung und Zahlen: `docs/shops/onedrive-originale.md` im Repo `bananamix/vps-ops`). Die Dateien sind das bezahlte Produkt und kommen nie ins Repo.

Lesebefund über alle 1.469 ZIPs (nur Inhaltsverzeichnisse gelesen, alle lesbar):

- Stickformate stecken fast überall: `dst` 1.443, `pes` 1.442, `hus`/`vp3`/`exp`/`xxx`/`sew`/`jef` je rund 1.430, `vip` 1.302 ZIPs. `sticksim.py` bevorzugt `vp3`, `pes`, `jef`, `xxx`, `exp`, `dst` (Reihenfolge mit Garnfarben vorne) und unterscheidet Groß- und Kleinschreibung nicht (`.DST`, `.PES` kommen vor).
- Ein ZIP enthält oft **mehrere Motive** (Beispiele: `5488-Kritzelvogel-Chor` mit zusätzlichem `Notenzug-Welle`, `5019-Triquetra-Set` mit `Triquetra` und `Triquetra_Kreis`). `sticksim.py` nimmt das größte Motiv. Ob das das Motiv des Produktfotos ist, ist offen.
- Je Artikelordner liegen oft **mehrere ZIPs** (Größen, Sets, `(2)`-Kopien). Welche ZIP zum Video gehört, regelt seit 11.12.2026 `zuordnung.waehle_zip` (Ergebnis `stickdatei_wahl` je Artikel): erst nur ZIPs, deren Dateiname eine Artikelnummer des Artikels trägt (gibt es keine, alle), dann ohne Kopien (`(2)`, `Kopie`, `copy` am Namensende; bleibt nichts, mit Kopien), davon die größte Datei, bei Gleichstand der alphabetisch erste Pfad.
- `bmp` (1.250 ZIPs) sind nur kleine Vorschauen (im Beispiel 11 KB), `jpg` steckt nur in 35 ZIPs, die PDFs (Info, Farblagen, Arbeitsblatt, AGB) werden nicht gebraucht.

`renderer.zuordnung` kennt seit 11.12.2026 auch die ZIPs: Ergebnis `stickdateien` je Artikel (Liste der ZIP-Pfade), im Bericht „Artikel mit Stickdatei-ZIP“ und „Artikel mit mehreren ZIPs“. Jahresordner heißen auf dem Server `Elfenidee-Shop-<Jahr>`, das erkennt die Zuordnung jetzt ebenfalls.

### Zusätzliche Originalfotos (seit 12.12.2026)

Die Shopbilder sind meist 1:1-Ausschnitte der Originale (Clemens, 12.12.2026). Gibt es Originale, aus denen kein Shopbild stammt, soll ein Teil davon im Video erscheinen. `python -m renderer.zusatzbilder <liste.json> <originale> <artikelverzeichnis> --ausgabe <ordner> [--cache <ordner>] [--auftraege auftraege/elvesideas]` findet sie. Es liest nur und schreibt nur nach `--ausgabe` und `--cache` (geladene Shopbilder).

- **Schon im Shop?** Ein Original gilt als bekannt, wenn eines der Shopbilder ein quadratischer Ausschnitt davon ist: das Shopbild wird auf 64×64 verkleinert und über das Original geschoben, das dafür in 16 Ausschnittgrößen (100 % bis 25 % der kurzen Seite) verkleinert wird; normierte Kreuzkorrelation, unabhängig von Größe, Lage, Helligkeit, Kontrast und Rauschen. Ab 0,85 gilt es als bekannt. Mit synthetischen Fotos: echte Ausschnitte 0,96 bis 1,0, fremde Bilder um 0,55.
- **Zusätzlich** sind die übrigen Originale ohne Datenblätter (wie `render.ist_datenblatt`), ohne Bilder unter 700 Pixel kurzer Seite und ohne Bilder, die dieselbe Aufnahme zeigen wie ein Shopbild oder ein schon gewähltes Zusatzbild (gleicher Maßstab, anderer Ausschnitt oder Seitenverhältnis; fünf Teilstücke im Vergleich).
- **Ein Teil davon kommt ins Video:** die Hälfte der Kandidaten (aufgerundet), höchstens 3, die schärfsten zuerst. `renderer.prototyp --zusatz <Datei> …` mischt sie unter die Detailbilder: auf die zweite und die letzte sichtbare Karte der Collage, bei Reels (nur 3 Detailbilder) auf die zweite und dritte. Hauptbild und Reihenfolge der Shopbilder bleiben. Der Dienst (`dienst.py`) kennt sie noch nicht.
- **Ausgabe:** `zusatzbilder.md`, `zusatzbilder.json` und je Artikel `bogen/<slug>.jpg` (oben Shopbilder, darunter alle Originale: grün = Zusatz, grau = schon im Shop, gelb = Kandidat nicht gewählt, rot = verworfen mit Grund).
- **Ausschließen:** `ohne_zusatz: [<Dateiname>]` in `auftraege/<shop>/<slug>.yml`.
- **Grenzen:** Videos der Originale sind etwas anderes (`--video`). Hochformatfotos werden wie alle Karten mittig quadratisch zugeschnitten. Ob die Schwellen bei echten Fotos tragen (Shopbilder mit Beschriftung, Farbkorrektur oder Spiegelung), zeigt der Lauf auf dem Server; deshalb die Bögen. Getestet nur mit synthetischen Fotos.

### Motiv und Drehung (seit 12.12.2026)

`python -m renderer.motivwahl <liste.json> <originale> --ausgabe <ordner> [--auftraege auftraege/elvesideas]` schlägt je Artikel Motiv und Drehung vor. Es liest nur und schreibt nur in `--ausgabe`.

- **Motive:** `sticksim.motive()` listet die Motive einer ZIP (Pfad in der ZIP ohne Endung; dieselbe Datei in mehreren Formaten ist ein Motiv). `sticksim.stiche(zip, motiv, drehen)` liest genau dieses Motiv im besten Format. Ohne Motiv bleibt es beim bisherigen Verhalten (größtes Motiv).
- **Vergleich:** Jedes Motiv in 0/90/180/270 Grad gegen bis zu 6 Originalfotos des Artikels. Form (65 %): Umriss des Motivs gegen den Vordergrund des Fotos (Pixel, die sich von der Randfarbe abheben, Schwelle nach Otsu), beide mit gleichem Seitenverhältnis auf 64×64 normiert, Überdeckung (IoU). Farbe (35 %): Garnfarben nach Stichlänge gegen die Farben des Vordergrunds, grobe Histogramme. Das beste Foto zählt.
- **Unsicher** (im Bericht „ansehen“): ein anderer Kandidat liegt weniger als 0,05 Punkte dahinter und sieht anders aus (anderes Motiv oder eine Drehung mit deutlich anderem Umriss). Gleich aussehende Drehungen symmetrischer Motive (Kreis) zählen nicht als knapp. Ohne brauchbares Foto (keine Bilder, nur HEIC, Vordergrund nicht erkennbar) ebenfalls „ansehen“.
- **Ausgabe:** `motivwahl.md` (unsichere zuerst), `motivwahl.json`, je Artikel `bogen/<slug>.jpg` (Foto und bis zu vier verschiedene Kandidaten, fertig gestickt, mit Punkten). Die Bögen zeigen die Motive: nur auf dem Server, nicht ins Repo.
- **Prüfseite:** `python -m renderer.pruefseite <ausgabeordner>` schreibt `index.html` in den Ausgabeordner von `renderer.motivwahl`. Sie zeigt alle Bögen untereinander (unsichere zuerst), je Artikel „ok“, „ändern“ (Motiv, Drehung) oder „ohne Animation“, und unten die fertige Liste der Entscheidungen zum Einfügen in den Chat. Arbeitet nur im Browser und merkt sich den Stand (localStorage). Ordner und Seite zeigen die bezahlten Motive: bleiben bei Clemens.
- **Korrektur:** `stick_motiv` und `stick_drehen` in `auftraege/<shop>/<slug>.yml` gelten vor dem Vorschlag (siehe `auftraege/elvesideas/README.md`). `renderer.prototyp` hat dafür `--motiv` und `--drehen`.
- **Getestet** nur mit synthetischen Stickdateien und Fotos (`tests/test_motivwahl.py`: Motiv und alle vier Drehungen erkannt). Wie gut das bei echten Produktfotos (Stoff mit Muster, schräg fotografiert, Mockups) trifft, zeigt erst der Lauf auf dem Server; deshalb die Bögen zum Durchsehen.

Noch offen für die Animation und die Zusatzbilder: Lauf auf dem Server und Durchsicht der Bögen durch Clemens, Korrekturen in `auftraege/`, Einbau in den Dienst (`dienst.py`, Image mit `pyembroidery` und `numpy`, Zugriff des Containers auf die ZIPs bei „ohne Netz“).

### Erster Lauf der Zuordnung auf dem Server (11.12.2026)

107 Artikel und 156 Varianten aus der Store API, Originale unter `~/eingang-medien/onedrive-originale` auf dem Server. Stand nach der Korrektur der Jahresordner (Pull Request 19): 100 Artikel mit Originalen, 20 davon mit Video, 100 mit Stickdatei-ZIP (bei 99 mehrere ZIPs), 40 Gruppen Doppelte, 2 lose Dateien ohne Artikelordner, 21 Hinweise „Dateiname widerspricht Ordner“ (meist Set-Ordner mit Bild eines Einzelartikels).

Die 7 Artikel ohne Originale und ihre Ursachen:

- **Fünf Freebies** (`flower-of-live` 7048, `lillys-book` 7028, `round-coaster-freebie` 7093, `singing-angel` 7081, `scribble-heart` 8008): Die Originale liegen in `Freebies-Elfenidee`, das noch nicht kopiert ist.
- **`cover-for-jam-jars-with-pictures-of-fruits`**: nur Varianten-SKUs (`5435-20`, `5582-19` …), die Ordner heißen nach der Basisnummer (`5582-Marm-Set2-2021`, `5582-Obstkringel-Set2`). Die Zuordnung nimmt jetzt die Basisnummer vor dem Bindestrich, wenn sie eindeutig zu einem Artikel gehört und keine eigene SKU ist.
- **`wollys-sewing-machine`** (5721, 5722): Die ZIPs liegen im Ordner `5719-Lilly-naeht-13x18` und tragen die Wolly-Nummer im Dateinamen. Für ZIPs gilt jetzt die Nummer im Dateinamen vor dem Ordner. Die Bilder des Artikels liegen dort unter Lilly; ob Wolly eigene Originalbilder hat, ist offen.

### Zweiter Lauf (12.12.2026)

Nach Pull Request 20 (Skript vom Merge-Commit `b1a38f8`) und mit dem zusätzlich kopierten Ordner `Freebies-Elfenidee`: **106 von 107 Artikeln mit Originalen**, 20 mit Video, **106 mit Stickdatei-ZIP**, 40 Gruppen Doppelte, 2 lose Dateien, 701 Ordner ohne Artikel (mehr wegen der Freebies, die es nur in elfenidee gibt). Die fünf Freebies und das Marmeladen-Set werden jetzt gefunden; bei `wollys-sewing-machine` wird die ZIP `5721-Wolly-naeht-13x18.zip` gewählt, eigene Bilder gibt es nicht (der Artikel behält das Video aus den Shop-Bildern). Einzelheiten in `bananamix/vps-ops`, `docs/shops/onedrive-originale.md`.

### Probevideo und Templates (12.12.2026)

- **Probevideo `doodle-bird-love-letter` abgenommen** (Clemens, 12.12.2026): gerendert bei `adm-cab` in `~/sv-probe` mit dem Image `shop-video-renderer:a21b880` (Stand Pull Request 31) und dem Dienst (`--einmal`, ohne Netz). Sticksimulation aufrecht (0°, fest in `auftraege/`), Garnfarben aus `stick.vp3`, 2 Zusatzfotos, Zitat-Karte, Kamerafahrt (kein Originalvideo), 46 s Rechenzeit.
- **Videoausschnitt:** Hat ein Artikel ein Originalvideo (20 von 107), kommt ein Ausschnitt im Zeitraffer mit dessen Ton ins Video (`medien/<slug>/video.mp4`).
- **Nähmaschinenton für alle** (Wunsch Clemens, 12.12.2026): Artikel ohne eigenes Video bekommen den Ton einer ausgewählten Aufnahme (`renderer.medien --ton`, siehe `docs/server.md`). Vorher lief die Kamerafahrt stumm.
- **Templates:** Alle 107 Artikel haben ein festes Template in `stil/elvesideas/artikel_varianten.yml` (Entscheidung Clemens, 12.12.2026). 25 Templates, jedes 4- oder 5-mal; Artikel einer Serie (Hippie-Tiere, Doodles, Lilly, Gnome, Spitze, Blumen …) haben verschiedene Templates, möglichst mit verschiedener Schrift und Farbe. Die 25 Zuordnungen vom 10.12.2026 blieben unverändert. Neue Artikel ohne Eintrag: Wahl aus der Produkt-ID.

### Kennzahlen in der Collage (Wunsch Clemens, 12.12.2026)

Stiche, Farben, Fadenschnitte und Sprungstiche stehen als eigene Infozeile in der Collage, zusammen mit einem Foto, zum Beispiel „11800 stitches · 10 colours · no jump stitches“ oder „49300 stitches · 13 colours · 7 jump stitches“ (**„trims“ werden nicht genannt; jeder Weg ab 3 mm zählt als Sprungstich, auch mit Fadenschnitt**, Clemens, 13.12.2026: bei der Hippie-Fledermaus, Farbe 450, liegen drei Blumen mehr als 3 mm auseinander). Ein Band über der Sticksimulation (Pull Request 35) hat Clemens verworfen: Die Zahlen sollen zu einem Bild gehören, nicht über der Simulation stehen.

- Die Werte kommen aus der Stickdatei (`sticksim.kennzahlen`): Stiche = Stichbefehle; Farben = verschiedene Garnfarben in Farbblöcken mit Stichen (eine Farbe, die zweimal vorkommt, zählt einmal; leere Blöcke zählen nicht; ohne Garnfarben wie bei DST: Blöcke mit Stichen). Sie ersetzen den Platzhalter `{stiche}` aus der Shop-Beschreibung.
- **Keine rohen TRIM-Befehle** (Probe 12.12.2026: `doodle-bird-love-letter` zeigte „10 colours · 1 trim“, laut Shop 9 Farben; `doodle-motorhome` „14 colours · 7 trims“). Jedes Format speichert Fadenschnitte anders: dasselbe Testmotiv mit 3 Schnitten ergibt in VP3 4, in PES 2, in JEF 0 und in DST 3. Die Zahl wäre geraten. Bisher zählten außerdem alle Farbblöcke, auch wiederholte Farben und leere Blöcke (`doodle-motorhome`: 14 Blöcke, 13 Farben).
- **Fadenschnitte und Sprungstiche** (seit 12.12.2026, Wunsch Clemens): Gezählt werden Wege ohne sichtbaren Faden (JUMP, TRIM oder ein Stich über 12 mm) zwischen zwei genähten Stellen in derselben Farbe; der Weg zum Anfang einer Farbe zählt nicht (`sticksim.spruenge`). Wege mit Fadenschnitt sind „trims“ (schneidet die Maschine), Wege ohne Schnitt sind „jump stitches“ (von Hand abschneiden). **Wege unter 3 mm zählen nicht** (Clemens, 12.12.2026: die Maschine schneidet sie in der Regel nicht); sind keine Sprungstiche dabei, steht „no jump stitches“ in der Zeile. Begriffe „trim“ und „jump stitch“ bei Brother und Wilcom geprüft, beide gebräuchlich. Die rohen JUMP- und TRIM-Befehle taugen nicht. Gegenprobe auf dem Server, alle Formate der ZIPs: `doodle-bird-love-letter` 8 bis 37 JUMP je Format, aber überall 0 Wege; `doodle-motorhome` in VP3, PES, JEF, DST, HUS und XXX 7 Wege, einzeln 15 bis 156 mm lang, alle mit Schnitt (EXP 17, HUS ohne Schnitte: beide Formate kennen keine Fadenschnitte; das Video nimmt VP3, PES, JEF oder XXX vor DST). VIP kann `pyembroidery` nicht lesen. **Seit 13.12.2026 steht im Video nur noch „Stiche · Farben · Sprungstiche“ (oder „no jump stitches“); als Sprungstich zählt jeder Weg ab 3 mm, mit oder ohne Fadenschnitt (`spruenge` + `schnitte`). Die beiden Zahlen bleiben getrennt gespeichert.** „no jump stitches“ passt zu „free of unnecessary jump stitches“ in den Beschreibungen.
- **Stiche auf Hunderter gerundet** (ab 1.000), z. B. „11800 stitches · 10 colours“, ohne Tausendertrennzeichen (Clemens, 13.12.2026: „49,300“ liest sich im Deutschen und anderswo wie 49,3; „49300“ ist überall eindeutig). Gegenprobe auf dem Server (12.12.2026), alle Formate der ZIP von `doodle-bird-love-letter`: 11,776 bis 11,798 Stiche, überall 10 Farbblöcke; die VP3 nennt 10 verschiedene Bernina-Garne (u. a. Brick Red, Red und Orange getrennt). Die Shop-Beschreibung nennt 9 Farben und 11,830 Stiche, sie passt also zu keiner Datei der ZIP. Das Video zeigt die Werte der Datei.
- Die Zeile kommt immer in die Collage (`render.mit_stickzeile`). Hat die Vorlage schon die höchste Zahl an Infozeilen, ersetzt sie die letzte.
- Gegenprobe auf dem Server: Werte mit den Angaben in der Shop-Beschreibung vergleichen (erledigt 12.12.2026, siehe oben).

### Grundformen (seit 12.12.2026)
Die 25 Templates unterscheiden sich nur in Kleinigkeiten (Schrift, Tönung, Wischer) und wirken fast gleich (Rückmeldung Clemens, 12.12.2026). Deshalb gibt es Grundformen mit eigenem Aufbau; die Templates bleiben als Feinabstufung innerhalb einer Grundform.

| Grundform | `form` | Aufbau | Stand |
|---|---|---|---|
| A Leinen und Karten | `karten` | Hook-Karte, Nahaufnahme, Collage aus Karten, Videokarte | bisher, alle 25 Templates |
| B Stickrahmen-Bühne | `rahmen` | alles in einem runden Holzrahmen: Foto, Sticksimulation, je Infozeile ein Foto (Wechsel wie ein Uhrzeiger), Text unter dem Rahmen, Zitat als Stoffbild, Video im Rahmen; zum Abschluss öffnet sich der Kreis | Probe (`renderer/grundform_rahmen.py`); 4 Probevideos am 12.12.2026 gerendert (Image `8c34bb8`). Danach Rahmen kleiner und höher, Text direkt darunter: unten bleiben 120 px frei, dort lag in der Medienwiedergabe die Player-Leiste über der zweiten Zeile |
| ~~C Garnrollen-Farbkapitel~~ | – | **verworfen** (Clemens, 13.12.2026) | wird nicht gebaut |
| ~~D Vorher/Nachher~~ | – | **verworfen** (Clemens, 13.12.2026) | wird nicht gebaut |
| E Kamerafahrt (bisher veröffentlicht) | `kamerafahrt` (Renderer `renderer/clip.py`, Galerie-Stil `default`) | Foto vollflächig und quadratisch zugeschnitten, Kamerafahrt (Zoom, Schwenk, Detail) mit Easing `weich()`, Textband mit Inter, Übergänge Blende, Schieben, Wischen, Kreis, Zoom, Abschluss mit Logo und „Download now“, 22,5 s. **Erweitert am 13.12.2026 (Clemens):** nach dem Hook eine Szene mit Sticksimulation (3,9 s, am Ende Wechsel zum Foto), Zusatzfotos unter den Detailbildern | in Betrieb: seit 08.12.2026 alle 107 Artikel im Shop elvesideas. Festgehalten am 13.12.2026 (Wunsch Clemens), damit der Stand der Webseite als Grundform benannt ist. Seit 13.12.2026 per `grundform: kamerafahrt` in `auftraege/<shop>/<slug>.yml` (stick.yml) oder `form` der Variante wählbar; neue Regeln siehe unten |

Farbwelt `welt` (nur für Grundformen außer A): `walnuss` (Standard seit 12.12.2026, Entscheidung Clemens), `hell` (Leinen in der Tönung des Templates), `anthrazit`, `nacht`. Die anderen Welten bleiben, je Artikel in `auftraege/<shop>/<slug>.yml` setzbar.

**Fotos im Kreis (Clemens, 13.12.2026):** Alle Fotos im Stickrahmen füllen den Kreis ganz, die Ränder liegen hinter dem Holzring (`grundform_rahmen.kreis_foto`: mittiger Zuschnitt auf ein Quadrat, der Kreis nimmt die Ecken). Das gilt für Shopfotos, Zusatzfotos (Originale) und die Kamerafahrt (Zoom 1,0 → 1,2). Bis 13.12.2026 kamen Originale ganz verkleinert (68 % der Rahmenbreite) mit unscharfer Kopie ringsum in den Kreis, weil Schrift am Rand (Probe `doodle-motorhome`: „nur bei der Elfenidee“) sonst abgeschnitten wird; das sah im Probelauf wie ein Bild im Bild aus und wurde verworfen. Folge: Trägt ein Original Schrift oder Wasserzeichen am Rand, schließt `ohne_zusatz` in `auftraege/` es aus. Abschluss (Logo, Knopf, Domain) ist in allen Grundformen gleich. Nur für die Galerie; Reels bleiben bei A.

**Videoabschnitt (automatisch, seit 12.12.2026):** Originalvideos sind oft geschnittene Werbevideos mit Intro, Überblendung und Abspann (zum Teil mit deutscher Schrift, z. B. `doodle-motorhome`: 25,7 s). `renderer/videoabschnitt.py` misst die Bewegung (10 Bilder/s, 80×80 grau, mittlere Bild-zu-Bild-Differenz je 0,5 s) und nimmt den längsten zusammenhängenden Lauf mit Bewegung ab 60 % des 75. Perzentils; Lücken von 0,5 s werden geschlossen, Randspitzen (Überblendungen) abgeschnitten, mindestens 3 s Bezug und 6 Messwerte nötig. Beim Beispiel ergibt das 1,7 bis 8,9 s: nur die Maschine. Ohne klaren Abschnitt (Standbild, zu kurz) bleibt es bei der Mitte. Texterkennung wurde geprüft und verworfen (dünne rote Schreibschrift auf Stickerei wird nicht erkannt). Nicht erfasst: Aufkleber-Figuren in einzelnen Maschinenszenen.

**Rückmeldungen zur Probe mit 12 Artikeln (13.12.2026):** Die Zeile mit den Stichen steht 50 % länger als die anderen Infozeilen (`STICHZEILE_GEWICHT`). **Geändert 14.12.2026 (Clemens: Stichzeile war unter 1 s lesbar):** Sie bekommt jetzt einen festen Zeitabschnitt von 2,6 s (`STICHZEILE_SEKUNDEN`, ~2 s voll lesbar); die anderen Zeilen teilen sich den Rest, mindestens 0,9 s je Zeile (`INFOZEILE_MIN`). Bei Artikeln mit Zitatkarte oder vielen Zeilen reicht die Zeit nicht ganz, dort bleibt es beim Anteil von früher. Nach der Sticksimulation steht das fertige Foto 0,7 s länger (`FOTO_HALTEN`), die Infozeilen beginnen entsprechend später. `stick_drehen_plus: 90` in `auftraege/<shop>/<slug>.yml` dreht zusätzlich zum Vorschlag der Motivwahl (`renderer.medien`), gegen den Uhrzeigersinn (im Uhrzeigersinn: 270); für `christmas-greeting-card-motifs-ith` steht 270 (90° im Uhrzeigersinn, Clemens 13.12.2026); für `halloween-hippy-bat` steht 180 (Clemens 13.12.2026).

**Zitatkarte in Grundform E (14.12.2026):** Die Kamerafahrt zeigte die Bewertung aus `bewertung.yml` bisher nicht (nur Karten und Stickrahmen kannten sie); aufgefallen bei singing-lilly. Jetzt folgt nach den Infoszenen eine Szene mit der Karte vor unscharfem, abgedunkeltem Foto (`clip.ZITAT_DAUER` 3,0 s). Auf Wunsch von Clemens werden die Infoszenen nicht gekürzt, das Video wird mit Karte stattdessen 25,5 s lang (sonst 22,5 s). Betrifft singing-lilly, doodle-bird-love-letter, king-of-barbecue, lillys-book, happy-flowers.

**Neue Regeln für Grundform E (festgelegt und umgesetzt 13.12.2026, Clemens):** Zusätzlich zu den drei Regeln unten hat E eine Sticksimulation nach dem Hook (`clip.schnittplan(..., sim=…)`, Hook 3,0 s, Simulation 3,9 s, Infoszenen je 2,6 s) und die Zusatzfotos aus dem Medienordner unter den Detailbildern (`prototyp.mit_zusatz`, wie in A und B). Die Regeln gelten für Artikel mit Medienordner (Stickdatei) und `grundform: kamerafahrt`; die Regel 3 (120 px frei) gilt für jeden Galerie-Clip aus `clip.py`. Artikel ohne Medienordner bleiben beim bisherigen Clip mit Beschreibungswerten und Stille.
1. **Kennzahlzeile aus der Stickdatei:** Stiche, Farben und Sprungstiche kommen wie in der Collage aus der Stickdatei (`sticksim.kennzahlen`), nicht aus der Shop-Beschreibung (`{stiche}`). Es gelten dieselben Regeln: keine „trims“, jeder Weg ab 3 mm ist ein Sprungstich, „no jump stitches“, Stiche ab 1.000 auf Hunderter gerundet. Ohne Stickdatei bleibt der Wert aus der Beschreibung.
2. **Nähmaschinenton:** Artikel ohne eigenes Video bekommen den Ton einer ausgewählten Aufnahme (`renderer.medien --ton`, `docs/server.md`) statt Stille.
3. **Freie Fläche unten:** Unten bleiben 120 px ohne Text, damit die Player-Leiste der Medienwiedergabe keine Zeile verdeckt (wie bei Grundform B).

Welcher Artikel welche Grundform bekommt: Vorschlag in `docs/grundformen-verteilung.md` (noch nicht abgenommen).

Probe je Artikel ohne Änderung der Zuordnung: im Medienordner in `stick.yml` `grundform: rahmen` und `welt: walnuss` ergänzen, oder dauerhaft in `auftraege/<shop>/<slug>.yml` (übernimmt `renderer.medien` in `stick.yml`). Erst nach Abnahme der Probevideos werden die Grundformen fest auf die Artikel verteilt.

## Offen

- Stich-für-Stich-Animation: Rechte und Server geklärt (ZIPs freigegeben und auf dem Server, 11.12.2026); ZIP-Auswahl umgesetzt (11.12.2026); Vorschlag für Motiv und Drehung umgesetzt (`renderer.motivwahl`, 12.12.2026), Lauf auf dem Server und Durchsicht offen; Einbau in den Dienst offen (siehe Abschnitt oben).
- Zugang zu den Originalen: erledigt (Originale, ZIPs und `Freebies-Elfenidee` auf dem Server, 12.12.2026). Offen: wie der Dienst ohne Netz sie liest.

### Rückmeldungen zur Probe vom 13.12.2026, zweite Runde

- **Hasenfotos im Küken-Video** (`freshly-hatched-chick`): Die Zusatzbilder kamen aus dem Ordner `5732-Eckengucker-Hase-13x18` (derselbe Jahresordner, `Elfenidee-Shop-2024`). Der Ordner ist in `auftraege/elvesideas/freshly-hatched-chick.yml` mit `ohne_zusatz` ausgeschlossen. **Ursache der Zuordnung offen**: Warum liefert `renderer.zuordnung` für das Küken (5728) auch den Hasen-Ordner (5732)? Prüfen, bevor alle 107 laufen.
- **Vorschaubilder der Stickprogramm-Software** (Hatch u. a., Rendering auf glattem Schwarz, kein Foto): `render.ist_vorschau` erkennt sie am dunklen, rauschfreien Rand (Mittel unter 40, Streuung der Pixeldifferenzen unter 1) oder an einem fast reinschwarzen Rand (Mittel unter 3, auch mit JPEG-Rauschen); Messung an den Shopbildern des Dragonfly Sets: Vorschauen 0,0 und 0,6, echte Fotos 31 bis 230. Sie fallen bei den Shopbildern (`bilder_laden`, solange echte Fotos übrig bleiben) und bei den Zusatzbildern (`zusatzbilder.auswerten`, Grund „Vorschaubild …“) weg. Auslöser: `dragonfly-set-rippled-stitch`. Schwellen nur mit synthetischen Bildern getestet; echte Werte stehen noch aus. `mit_bilder` im Auftrag erzwingt ein Bild weiter.
- **Ähnliche Zusatzfotos** (`cheerful-kites`: `P1290275-001.JPG` und `P1290278.JPG` zeigen fast dieselbe Szene): `zusatzbilder.AEHNLICH = 0,65` (erst 0,75; knapp unter 0,68 gewählt, weil verschiedene Fotos bis 0,54 reichen; Messung 13.12.2026: gleiches Motiv in anderem Winkel 0,68, verschiedene Fotos 0,33 bis 0,54). Ein Zusatzbild, das einem Shopbild oder einem schon gewählten Zusatzbild mit `gleiche_aufnahme` ≥ 0,75 gleicht, entfällt, auch wenn dann weniger als die Hälfte der Kandidaten übrig bleibt.

- **Falsche Stickdatei beim Küken** (`freshly-hatched-chick`, 13.12.2026): Die Sticksimulation zeigte den Osterhasen. Ursache: Das Küken hat die Nummern 5728 und 5732, aber `5732` ist in OneDrive auch der Ordner des Osterhasen (`5732-Eckengucker-Hase-13x18`), und die Küken-Größe M liegt im Ordner `5731-…Kueken-13x18` als `5732-freshly-hatched-chick-medium.zip`. Die Regel (Nummer im Namen, größte Datei) nahm die Hasen-ZIP. Neu: `stick_zip` in `auftraege/<shop>/<slug>.yml` setzt die ZIP fest (`zuordnung.gewaehlte_zip(…, fest)`); `renderer.medien` ignoriert die Motivwahl, wenn sie mit einer anderen ZIP lief; `renderer.motivwahl` nimmt keine Fotos aus Ordnern, die in `ohne_zusatz` stehen. Bei anderen Artikeln mit doppelten Nummern kann dasselbe passieren: Prüfliste unten.
- **Küken, Drehung** (Clemens, 13.12.2026): Die Motivwahl schlug 90° vor, die Zusatzfotos (Ansichten der Stickdatei) lagen ebenfalls quer. Fest eingetragen: `stick_drehen_plus: 270` (Animation steht damit aufrecht, 90 + 270 = 0) und das neue `zusatz_drehen: 90` (alle Zusatzfotos des Artikels um 90° im Uhrzeigersinn, `renderer.medien`).

## Nahtlose Endlosschleife (13.12.2026)

Wunsch von Clemens: Das Video soll beim Wiederholen ohne Sprung von vorn beginnen (Variante b, nicht nur das HTML-Attribut `loop`).
`Prototyp.schleifenbild` blendet die letzten `SCHLEIFE` = 0,9 s (weiche Kurve) in das erste Bild (`frame(0)`) über; das letzte Bild ist damit fast das erste. Gilt für alle Grundformen (Galerie und Reel), da `rendern` für alle gleich ist. Der Ton läuft bereits mit 0,25 s Einblenden und 0,8 s Ausblenden weich in die Schleife. Der Abschluss (Logo, Herz) bleibt bis kurz vor Schluss sichtbar. Das Poster ist unverändert.

### Drachenfliege: Hatch-Vorschaubilder (13.12.2026)
Auch nach der automatischen Erkennung blieb ein Vorschaubild mit schwarzem Hintergrund im Video. Clemens hat die Shopbilder auf einem nummerierten Bogen geprüft: 2627 bis 2632 sind Hatch-Vorschaubilder. Eingetragen als `ohne_bilder` in `auftraege/elvesideas/dragonfly-set-rippled-stitch.yml`. Eine sichere automatische Erkennung für dunkle Bilder mit etwas Rauschen (2627, 2628) gibt es nicht, ohne echte Fotos auf dunklem Stoff zu verwerfen.
Nachtrag 13.12.2026: Das Hatch-Bild bei 14 bis 16 s kam aus dem Originalvideo (`video.mp4`, 9,7 s), nicht aus den Fotos. Für die Drachenfliege `video_ausschnitt: false` im Auftrag: Kamerafahrt statt Video.

## Stand 13.12.2026 abends: Probe mit 12 Artikeln abgenommen, Rollout läuft als Prüflauf

**Abgenommen (Clemens, 13.12.2026):** Grundform B (Stickrahmen, `walnuss`) mit Sticksimulation, Zusatzfotos und Videoausschnitt bzw. Kamerafahrt, im Probelauf mit 12 Artikeln (Image `9d75637`). Küken und Libelle zuletzt; Kites ohne ähnliche Fotos.

**Heute umgesetzt (alle in `main`):** Kennzahlenzeile ohne „trims“ (Sprungstiche ab 3 mm), Drehung `halloween-hippy-bat` 180°, Erkennung von Hatch-Vorschaubildern (`SCHWARZ_MAX`), Schwelle für ähnliche Zusatzfotos (`AEHNLICH = 0,65`), `stick_zip` und `zusatz_drehen` im Auftrag, nahtlose Endlosschleife (die letzten 0,9 s blenden ins erste Bild; Player zeigen beim Wiederholen trotzdem kurz Dunkel, Bild 1 und letztes Bild sind gleich hell), Drachenfliege ohne Hatch (`ohne_bilder` 2627 bis 2632 und `video_ausschnitt: false`, weil das Originalvideo selbst ein Hatch-Bild zeigte). Pull Requests 48 bis 55.

**Lehren für die Durchsicht:** Ein Hatch-Vorschaubild kann auch **im Originalvideo** stecken (nicht nur in Foto-Ordnern); die Prüfbögen zeigen deshalb Standbilder aus dem fertigen Video. Dunkle Hatch-Bilder mit etwas Rauschen (2627, 2628) erkennt die Software nicht sicher; sie stehen im Auftrag. Doppelte Artikelnummern in OneDrive können die falsche ZIP oder falsche Zusatzfotos liefern (Küken und Hase, Nummer 5732): bei Auffälligkeiten `stick_zip` und `ohne_zusatz` setzen.

**Rollout, Schritt 1 (läuft, Prüflauf ohne Veröffentlichung):** `scripts/rollout-probe.sh` rendert alle 106 Artikel mit Originalen im Rahmen-Stil nach `~/sv-probe` bei `adm-cab` (Zusatzbilder, Motivwahl, Medienordner, Rendern, Prüfbögen `pruef-alle/bogen-NN.jpg` mit je 10 Artikeln und 6 Standbildern). Ohne Bewertungs-Zitate und ohne Nähmaschinenton (`--ton`), beides im zweiten Durchgang. Der Lauf dauert etwa 1,5 bis 2 Stunden (Zusatzbilder rechnen allein 30 bis 60 Minuten, einkernig, 1,1 GB Speicher). Gestartet 11:21 UTC.

**Prüfbögen abgenommen (Clemens, 14.12.2026):** Alle 11 Bögen (105 Artikel mit Medienordner, 0 Renderfehler) durchgesehen, keine Auffälligkeiten; keine weiteren Einträge in `auftraege/elvesideas/` nötig. Ohne Medienordner: `wollys-sewing-machine` und `gnome-set-with-4-designs` (Ursache offen).

**Offen für den Rollout:**
1. Prüfbögen durchsehen; Auffälligkeiten als `auftraege/elvesideas/<slug>.yml` eintragen (Drehung, `stick_zip`, `ohne_bilder`, `ohne_zusatz`, `video_ausschnitt: false`), betroffene Artikel neu rendern.
2. Artikel, die ohne Originale bleiben: `wollys-sewing-machine` (keine eigenen Bilder, ZIP vorhanden) und Artikel ohne Shopbilder im Cache.
3. Medienordner für den Dienst: nach Abnahme `medien-alle` nach `/opt/stack/shop-video/medien` (Compose), Image `9d75637` oder neuer eintragen, `--nur-medien` entfernen, wenn alle Artikel im neuen Stil laufen; danach wie beim Massenlauf vom 08.12.2026 von Hand in Stapeln (Abgleich, Rendern abwarten, Galerie).
4. Nähmaschinenton für Artikel ohne Video (`--ton`): Aufnahme wählt Clemens; Bewertungs-Zitate (`--bewertungen`, Liste vorher von `adm-cab` laden).
5. WP-Rocket-Cache nach dem Hochladen leeren; Mediathek wächst um rund 4 MB je Artikel (Backup-Größe beobachten).

## Stand 14.12.2026 spät: Rollout abgeschlossen
Alle 107 Artikel von elvesideas laufen im neuen Stil (Dienst-Image `6bbb50d`, `RENDER_STAND 2026-12-14b`, `--nur-medien` bleibt bis zum nächsten Umbau). Ablauf: Hauptlauf mit Stapel 1 (30), dann zwei Neuläufe der ersten 30 nach Änderungen (Bedienleiste im Galerie-Video, Stichzeile länger, Zitatkarte in der Kamerafahrt), danach 30, 30 und 17 Artikel. Alle Stapel ohne Fehler (`fehler: 0`).
- **Ton:** Das Plugin ergänzt `controls controlslist="nodownload"`; die Videos starten weiter stumm (Clemens, 14.12.2026).
- **Stichzeile:** fester Abschnitt von 2,6 s (`STICHZEILE_SEKUNDEN`), ~2 s lesbar.
- **Zitatkarte in der Kamerafahrt:** 3,0 s vor dem Abschluss, das Video ist dann 25,5 s lang (`clip.ZITAT_DAUER`).
- **Mediathek:** alte Videos und Poster wurden beim Zuordnen automatisch gelöscht; `medien-bot` hat 214 Anhänge (2 je Artikel), keine alte ID mehr vorhanden.
- **Gelernt:** Der Abgleich nimmt immer die ersten veralteten Artikel in fester Reihenfolge; ein erhöhter `RENDER_STAND` rendert deshalb zuerst die schon fertigen noch einmal. Wegen der Zitatkarte war ein zweiter Durchgang über die ersten 30 nötig.

## Entscheidung 15.12.2026: Grundform E für alle Galerie-Videos, ohne Ton, mit Nähvideo

Clemens: Grundform E (Kamerafahrt mit Sticksimulation) passt am besten in den Shop: großflächig, ruhig, auf jeder
Produktseite gleich. Karten und Stickrahmen bleiben für Social Media, dafür kommen eigene Regeln (Phase 6).

- `stil.yml` beider Shops: `galerie_grundform: kamerafahrt` gilt vor `artikel_grundformen.yml` und vor der Grundform im
  Medienordner (`renderer/render.py`). Die Medienordner müssen dafür nicht neu erstellt werden.
- `galerie_ton: false`: Galerie-Videos ohne Ton (stille Tonspur), in beiden Shops; `TON_PEGEL` gilt nur noch, wo Ton an ist.
- **Nähvideo:** Hat der Artikel ein Originalvideo (`medien/<slug>/video.mp4`), folgen nach der Sticksimulation 4 s davon im
  Zeitraffer (Tempo 4, aus der Mitte; `clip.NAEHVIDEO_DAUER`). Das Video wird dafür 4 s länger, die übrigen Szenen bleiben.
- Weil sich `stil/` ändert, werden alle Artikel neu beauftragt (Fingerabdruck); für elvesideas ersetzt das den Neuaufbau
  vom 15.12. (Workflows bis zum neuen Image nicht veröffentlicht).
