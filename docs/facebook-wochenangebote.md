# Facebook: Wochenangebote elvesideas als Video (Plan)

Stand: 21.12.2026 · Entscheidungen Clemens, Umsetzung noch nicht begonnen.

## Ziel
Einmal pro Woche ein Video (45 s) auf der Facebook-Seite von elvesideas, das die aktuellen Sonderangebote bewirbt. Geplant sind jede Woche 4 Artikel im Angebot. Das Video wird automatisch erstellt und gepostet.

## Entschieden (Clemens, 21.12.2026)
- **Nur Prozent-Rabatt im Video**, kein Preis. Damit bleibt die Vorlagenregel „Kein Preis im Video“ unberührt (Währungsumschaltung spielt keine Rolle).
- **Quelle automatisch:** die Artikel im Angebot aus der Store API (`on_sale`).
- **Angebotswoche Montag bis Sonntag.** Ein Video entsteht nur, wenn es neue Angebote gibt. Gibt es keine, wird **kein Video erzeugt** und nichts gepostet.
- Länge 45 s.

## Vorschlag zum Aufbau (45 s, 9:16), noch zu besprechen
- Intro 4 s: „This week's deals“, Logo.
- 4 Artikel zu je 9 s: Produktbild mit leichter Bewegung, Name, Marke „-NN %“.
- Abschluss 5 s: Übersicht der vier Artikel, Shopadresse, Gültigkeit („until Sunday“).
- Texte englisch, höchstens 2 Zeilen, außerhalb der Sicherheitsabstände von Facebook/Instagram; Ton: Nähmaschinenton (`ton/probe-02.mp3`).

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
