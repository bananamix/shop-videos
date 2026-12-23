---
name: produktvideo
description: Regeln für professionelle, SEO-optimierte Produktvideos (22,5 s, Galerie 1:1 und Reels 9:16) aus Produktbildern – Kamerabewegung, Schnitt, Übergänge, Text, Abschluss, Dateinamen, Metadaten und Prüfung. Anwenden, wenn Videos gerendert, Vorlagen geändert oder der Renderer angepasst wird.
---
# Produktvideos erstellen

Gilt für den Renderer in `renderer/` und alle Vorlagen in `vorlagen/`. Ziel: ein Video, das in den ersten Sekunden das Produkt zeigt, ruhig, aber nie stehend wirkt, in 22,5 s die wichtigsten Fakten nennt und für Suchmaschinen sauber beschrieben ist.

## 1. Dramaturgie (22,5 s, seit 10.12.2026; vorher 15 s)
| Abschnitt | Dauer | Inhalt |
|---|---|---|
| Hook | 0–3,75 s | **Hauptbild sofort**, kein Schwarzbild, kein Logo zuerst. Bewegung *heraus* (Zoom out), damit das ganze Motiv sichtbar wird. Name als Text ab 0,3 s |
| Details | 3,75–17,25 s | 3–4 Einstellungen à 3–3,4 s, Detailfotos (Stiche, Struktur). Je Einstellung **eine** Textzeile |
| Abschluss | 17,25–22,5 s | Logo, Call to Action („Download now“), Domain. Hintergrund bewegt sich weiter |

- Schnittlänge 2,7–3,4 s. Unter 2 s wirkt hektisch, über 3,5 s langweilig.
- **Mindestzeit für Text** (`text_min_sek` in `stil/<shop>/stil.yml`, elfenidee und elvesideas 3 s seit 14.12.2026): Jeder Text steht so lange voll sichtbar (Ein- und Ausblenden zählt nicht); Hook, Einstellungen und Abschluss werden dafür länger, das Video auch (28–39 s). Ohne Angabe gilt der Zeitplan oben.
- **Nur Bilder und Stickdateien des Artikels**: Artikelnummern sind in der Ablage teils doppelt vergeben. Die Herkunftsprobe (`renderer/namen.py`) lässt Pfade aus Ordnern mit fremder Artikelnummer (und unpassendem Namen) sowie als ALT markierte Ordner weg; ein abweichender ZIP-Name ist nur ein Hinweis. Im Zweifel `stick_zip` im Auftrag festlegen.
- Wenige Bilder: dasselbe Bild mit **anderem Ausschnitt und anderer Bewegung** wiederverwenden, nie zweimal gleich.
- **Keine Datenblätter** (Tabellen mit Stichzahl, Maßen, Datum): Sie sind im Shop nützlich, im Video Fremdkörper. Der Renderer erkennt sie am hohen Anteil reinweißen Hintergrunds (> 50 %) und lässt sie weg; `auftrag.yml: mit_bilder` erzwingt ein Bild trotzdem.

## 2. Kamerabewegung (Ken Burns)
- **Jede Einstellung bewegt sich.** Kein Standbild, auch nicht im Abschluss.
- Bewegungen abwechseln, **nie zweimal dieselbe hintereinander**: Zoom in, Zoom out, Schwenk links/rechts, Schwenk hoch/runter, Diagonale, Zoom auf einen Bildbereich (Detail).
- Stärke: Zoom 1,0 → 1,15–1,3; Schwenk über 15–30 % der Bildbreite. Mehr wirkt unruhig, weniger fällt nicht auf.
- Weich beschleunigen und abbremsen (Easing), nie ruckartig.
- Auswahl ist zufällig, aber **reproduzierbar** (Startwert = Produkt-ID + Format), damit dasselbe Produkt beim erneuten Rendern dasselbe Video ergibt.

## 3. Übergänge
- 0,4–0,6 s, mit Easing.
- Zur Auswahl: Blende, Schieben (links/rechts/hoch), Wischen mit weicher Kante, Kreisöffnung, Zoom-Blende.
- **Abwechseln**, nie zweimal derselbe Übergang hintereinander. Höchstens 4 verschiedene Arten pro Video, sonst wirkt es verspielt.
- Zum Abschluss immer eine ruhige Blende.

## 4. Text
- Englisch, kurz: höchstens 2 Zeilen, ca. 28 Zeichen je Zeile, gut lesbar auf dem Handy (≥ 48 px bei 1080 px Breite).
- Kontrast: weißer Text auf Petrol-Band (Logo-Farbe), abgerundet; nie direkt auf unruhigem Bild ohne Band oder Kontur.
- Text bewegt sich mit: kurz einblenden und 20–30 px nach oben gleiten (0,4 s), nicht hart erscheinen.
- Zu langer Text wird nicht gekürzt oder verkleinert, sondern ist ein Fehler. Vorlagen dürfen Alternativen angeben (`text: ["{name_satz}", "{name_haupt}"]`); die erste, die auf 2 Zeilen passt, gilt.
- Info-Zeilen stehen in der Vorlage nach Vorrang; leere fallen weg, die ersten 4 kommen ins Video. Nur eindeutige Fakten (Maße, Stichzahl nur bei Einzelwerten, keine Spannen).
- **Kein Preis**, keine Rabatte, keine Daten, die veralten (Angebote wechseln wöchentlich). Ausnahme: „Free download“ für Gratis-Designs (Kategorie „free embroidery“).
- Reels: oben ~220 px, unten ~400 px, rechts ~160 px frei lassen (Instagram-Bedienelemente, ungeprüft).
- Galerie-Videos sind zeitlos (keine Saison), Saison nur in Reels.

## 5. Abschluss
- Hintergrund: Hauptbild hell überlagert, bewegt sich langsam weiter.
- Logo, Knopf „Download now“, Domain blenden nacheinander ein (je ~0,2 s versetzt).
- Mindestens 2,5 s ruhig stehen lassen, damit man den CTA lesen kann.

## 6. Technik
- H.264 (High), `yuv420p`, 30 fps, CRF 22–24, `+faststart`, AAC-Tonspur (leer, wenn keine lizenzierte Musik).
- Galerie 1080×1080, Reels 1080×1920. Ziel < 9 MB pro 22,5 s.
- Vorschaubild (Poster): ein Bild aus dem Hook mit voll sichtbarem Produkt, **ohne** Abschluss-Karte.

## 7. SEO
Ein Video hilft der Produktseite nur, wenn Suchmaschinen verstehen, was es zeigt:
- **Dateiname** mit Suchbegriffen, klein, Bindestriche: `<sku>-<slug>-machine-embroidery-design.mp4` (beginnt mit der SKU, Clemens 13.12.2026), Poster `…-poster.jpg`. Nie `video1.mp4`.
- **Titel** (Medien-Titel in WordPress, MP4-Metadaten `title`): `<Produktname> – Machine Embroidery Design`.
- **Beschreibung** (1–2 Sätze, eigener Text, nicht nur der Name): aus der Produktbeschreibung, plus Formate.
- **Alt-Text des Posters**: beschreibt das Motiv, z. B. „Freshly Hatched Chick machine embroidery design stitched on fabric“.
- **Strukturierte Daten** `VideoObject` (JSON-LD) mit `name`, `description`, `thumbnailUrl`, `contentUrl`, `uploadDate`, `duration` (`PT15S`). Der Renderer schreibt eine Vorlage nach `seo.json`; die URLs füllt der Upload-Schritt. Ob das SEO-Plugin des Shops `VideoObject` selbst ausgibt, ist zu prüfen, bevor wir es zusätzlich einbauen (keine doppelten Angaben).
- **Pinterest** (`seo.json`, Schlüssel `pinterest`, `renderer.seo.pinterest`): Pin-Titel bis 100 Zeichen mit Suchbegriff vorn, Beschreibung bis 500 Zeichen mit Schlüsselwörtern, Formaten, Shop-Name und höchstens 4 Hashtags am Ende, Alt-Text, Link auf die Produktseite. Gilt für jede Grundform; kein Preis. Board und Veröffentlichung entscheidet der Workflow nach Freigabe (Phase 6). Bei `sprache: de` (elfenidee) deutsch über `pinterest_de`: Titel „<Name> – Stickdatei für die Stickmaschine“, erster Satz der Beschreibung ohne technische Angaben, Rahmengrößen/Größe/Stiche wie im Video, Hashtags aus `hashtags_de`; bei Gratis-Artikeln der Hinweis aus `stil.yml: pin_gratis_hinweis` (sonst „Gratis-Download.“), damit der Pin z. B. eine nötige Anmeldung nicht verschweigt.
- **Facebook** (`seo.json`, Schlüssel `facebook`, `renderer.seo.facebook`): eigene Caption, nicht die von Instagram. Motiv und Art, kurzer Text zum Artikel, Link in den Shop; **kein Hashtag-Block**, kein Preis. `text` enthält den Link, `link` steht zusätzlich einzeln.
- Erstes Bild = Produkt (Google nimmt oft ein frühes Bild als Vorschau).
- Video nicht automatisch mit Ton starten; Galerie-Video stumm, Schleife erlaubt.

## 8. Prüfen vor der Freigabe
1. `python3 -m unittest discover -s tests` grün; nach Änderungen an Vorlagen oder `daten.py` die Stichprobe (`python3 -m renderer.pruefen`, siehe README) ohne Fehler.
2. Kontaktbogen ansehen (Bilder bei 1, 4, 7, 10, 13 s): Bewegung erkennbar, Text lesbar, nichts abgeschnitten.
3. Dauer 22,5 s, Größe < 9 MB, Poster vorhanden, `seo.json` vollständig.
4. Bewegungen und Übergänge im Log: keine Wiederholung direkt hintereinander.
5. Bildrechte: Für alle Shop-Bilder liegen sie vor (schriftliche Zusage der Ersteller, 30.11.2026). Bilder aus anderen Quellen nur nach Rückfrage. Ungeeignete Bilder (z. B. Datenblätter mit Stichzahlen) mit `auftrag.yml: ohne_bilder` ausschließen.
