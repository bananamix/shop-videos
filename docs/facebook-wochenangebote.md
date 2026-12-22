# Facebook: Wochenangebote elvesideas als Video (Plan)

Stand: 21.12.2026 · Entscheidungen Clemens, Umsetzung noch nicht begonnen.

## Ziel
Einmal pro Woche ein Video (45 s) auf der Facebook-Seite von elvesideas, das die aktuellen Sonderangebote bewirbt. Geplant sind jede Woche 4 Artikel im Angebot. Das Video wird automatisch erstellt und gepostet.

## Entschieden (Clemens, 21.12.2026)
- **Nur Prozent-Rabatt im Video**, kein Preis. Damit bleibt die Vorlagenregel „Kein Preis im Video“ unberührt (Währungsumschaltung spielt keine Rolle).
- **Quelle automatisch:** die Artikel im Angebot aus der Store API (`on_sale`).
- **Angebotswoche Montag bis Sonntag.** Ein Video entsteht nur, wenn es neue Angebote gibt. Gibt es keine, wird **kein Video erzeugt** und nichts gepostet.
- Länge 45 s.
- **Nur Video, wenn mindestens 4 Artikel im Angebot sind** (Clemens, 21.12.2026); sind es mehr, kommen die vier mit dem höchsten Rabatt. Posten: Montag, Uhrzeit Vorschlag 20:00 MEZ (bestätigt „ok“).
- Meta-Token-Berechtigung für Seiten-Videos wird vor dem Workflow geprüft (offen).

## Vorschlag zum Aufbau (45 s, 9:16), noch zu besprechen
- Intro 4 s: „This week's deals“, Logo.
- 4 Artikel zu je 9 s: **drei Fotos je Artikel**, weich überblendet (0,9 s), **Foto füllt das ganze Format**, jedes Foto zoomt hinein und schwenkt dabei seitlich, unten Name und drei Kennzahlen aus der Stickdatei (**Stiche, Farben, Sprungstiche**, Wortlaut wie `sticksim.kennzahlen_text`), oben links die Marke „-NN %“ (Clemens, 22.12.2026).
- Abschluss 5 s: Übersicht der vier Artikel, Shopadresse, Gültigkeit („until Sunday“).
- Texte englisch, höchstens 2 Zeilen, außerhalb der Sicherheitsabstände von Facebook/Instagram; **Kein hörbarer Ton** (Clemens, 22.12.2026); die Datei hat eine stumme AAC-Spur (Meta-Vorgabe AAC/Stereo/48 kHz) und eine Closed GOP von 2 s. Sprache Englisch (elvesideas).

## Ablauf (Vorschlag)
1. n8n holt montags früh die Artikel im Angebot aus der Store API und vergleicht mit der zuletzt geposteten Woche (Zustand in `jobs/`). Unverändert oder leer: Ende, kein Video.
2. Der Dienst rendert das Video (neue Vorlage, Standard-Auswahl der vier Artikel).
3. Freigabe durch Clemens (Datei zur Ansicht, danach `freigabe`-Datei wie beim Pinterest-Workflow).
4. Vor dem Posten Gegenprobe: sind die Artikel noch im Angebot? Sonst Abbruch.
5. n8n veröffentlicht das Video auf der Facebook-Seite. Der Meta-Token liegt nur in n8n; ob er Seiten-Videos darf, ist ungeprüft.

## Offen
- **Format:** Empfehlung nur 9:16 (Facebook-Reel); 4:5 für den Seiten-Feed bei Bedarf später.
- **Posttag und Uhrzeit** (Vorschlag: Montag, Angebotsbeginn).
- **Anzahl ungleich 4:** Wenn es mehr sind, die vier mit dem höchsten Rabatt? Wenn weniger, nur diese (Videolänge bleibt 45 s) oder Abbruch?
- **Was zählt als „neu“:** Veränderung der Menge der Angebotsartikel (Vorschlag), da die Store API kein Enddatum liefert.
- Berechtigung des Meta-Tokens für Seiten-Videos, Reel-Schnittstelle der Seite.
- Videovorlage (Aufbau) und Probevideo aus Testartikeln.

## Stand der Umsetzung (21.12.2026)
- `renderer/angebote.py`: Auswahl (`auswahl`, `signatur`), Rabatt in Prozent aus `prices` der Store API (abgerundet), Videovorlage; `python3 -m renderer.angebote --muster` rendert ein Probevideo aus den öffentlichen Testartikeln mit erfundenen Rabatten (rund 85 s Rechenzeit). Tests: `tests/test_angebote.py`.
- Kennzahlen kommen im Betrieb aus `sticksim.kennzahlen(medien/<slug>/stick.*)`; im Muster sind sie erfunden. **Artikel ohne Medienordner werden übersprungen** (Entscheidung Clemens, 22.12.2026; `auswahl(produkte, medien)`), der nächste mit dem höchsten Rabatt rückt nach; bleiben weniger als vier, gibt es kein Video.
- **Fotos:** Hauptbild plus die nächsten zwei Fotos der Store API (`fotos_waehlen`: Datenblätter und Programmvorschauen fallen weg). Variantenartikel (`ist_variante`) zeigen „up to“.
- **Probelauf 22.12.2026** mit den echten Angeboten der Store API (6 im Angebot; Auswahl: Autumn Leaves 39 %, Butterfly Set 33 %, Hippy Sewing Machine 27 %, Doodled Hiking Boots up to 16 %; Hippy Frog 14 % und Lace Hearts 16 % kamen nicht in die Auswahl). Lokal ohne Kennzahlen, weil die Stickdateien nur auf dem Server liegen.
- **Noch nicht gebaut:** Anbindung an Dienst/n8n (Abruf der Angebote, Zustand der letzten Woche, Freigabe, Posten), Probevideo mit echten Daten, Prüfung des Meta-Tokens.
- **Bekannte Lücke:** Bei Variantenartikeln stammen Normal- und Angebotspreis der Store API aus den niedrigsten Preisen; der Rabatt kann je Variante abweichen. `Angebot.bis_prozent` zeigt dann „up to“, wird aber noch nicht aus den Daten gesetzt.

## Meta-Zugang (geprüft 22.12.2026)
- Meta-App „elvesideas.com“ (Entwicklungsmodus, Clemens Administrator); Anwendungsfall „Seiten verwalten“ mit `pages_show_list`, `pages_read_engagement`, `pages_manage_posts` (Status „Bereit zum Testen“). Standard Access genügt, solange nur Rollen der App posten (Meta-Doku, Access Levels).
- Reels auf Seiten: `POST /{page-id}/video_reels` (start), Upload über `rupload.facebook.com`, Abschluss mit `upload_phase=finish&video_state=PUBLISHED&description=…`; Grenze 30 Beiträge je 24 h; Video 9:16, 1080×1920, 24–60 fps, 3–90 s, H.264 4:2:0, Closed GOP 2–5 s, AAC.
- Offen: Seiten-Token (nur in n8n), Seiten-ID, Workflow, Gegenprobe vor dem Posten.
