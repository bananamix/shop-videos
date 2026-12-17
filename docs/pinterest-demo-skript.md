# Demo-Video für Pinterest (Upgrade auf Standardzugriff)

Stand: 18.12.2026 · App `elfenidee.com` (ID 1499217) · Aufnahme am PC (Windows: Win+Alt+R, Xbox Game Bar, oder OBS), MP4, unter 2 GB. Die Pinterest-Anforderungen stehen im Formular beim Symbol „Videoanforderungen“, vorher lesen (Länge, Format).

Pinterest verlangt: (1) wie die App Pinterest-Nutzer anmeldet, (2) die Hauptfunktionen, (3) optional Sprache. Bildschirmtexte auf Englisch, damit die Prüfer sie lesen können; Sprache ist nicht nötig.

**Nie ins Bild:** Token, App-Geheimschlüssel, Passwörter. Im Portal nicht auf das Auge klicken. In n8n das Credential nur in der Liste zeigen, nicht den Wert. Das Token nicht neu erzeugen (das alte würde ungültig, der Lauf scheitert).

**Vorher:** Nur das Fenster aufnehmen, in dem die Schritte laufen, andere Tabs schließen. Nichts Privates im Bild (Lesezeichenleiste ausblenden: Strg+Umschalt+B). Eingeblendete Texte als Titelkarten (z. B. in Clipchamp) oder als gesprochener Satz.

| Nr. | Ca. Zeit | Was im Bild passiert | Text (Englisch) |
|---|---|---|---|
| 1 | 0:00 | Titelbild | "Elfenidee – automatic video pins for our own product catalog" |
| 2 | 0:10 | Pinterest Developers → My Apps: App „elfenidee.com“ mit „Trial access active“ | "Our app 'elfenidee.com' publishes product video pins to our own business account only." |
| 3 | 0:25 | App öffnen → „Configure“: Abschnitt „Generate access token“, **Sandbox** ausgewählt, Token verdeckt (Punkte) | "Authentication: the account owner generates an access token in the developer portal. The token is stored only in our automation server (n8n)." |
| 4 | 0:50 | n8n → Credentials: Eintrag „Pinterest elfenidee – Zugang“ in der Liste (nicht öffnen) | "The token is saved as an encrypted credential. It is never shown or shared." |
| 5 | 1:05 | n8n-Workflow „Pinterest Test (Trial)“ im Überblick (Taste 1) | "The workflow takes a finished product video and its pin text and creates one pin." |
| 6 | 1:20 | Knoten „Einstellungen“ öffnen: `slug` = Artikel, `api` = Sandbox | "A person selects one product. At most one pin per day, only after manual approval." |
| 7 | 1:35 | „Execute workflow“ drücken, Knoten werden grün (Seo lesen, Pin vorbereiten, Boards laden) | "Step 1: read pin title, description and link from our product data. Step 2: choose the board." |
| 8 | 2:00 | Knoten „Video hochladen“, dann die Schleife „Warten/Status“: Output zeigt `processing` | "Step 3: upload the product video to Pinterest and wait until it is processed." |
| 9 | 2:30 | (Aufnahme schneiden oder beschleunigen, die Verarbeitung dauert rund 3,5 Minuten) Status `succeeded` | "The video is processed." |
| 10 | 2:45 | „Pin anlegen“ öffnen: Output mit Pin-ID, Titel, Beschreibung | "Step 4: create the pin with title, description and alt text in our own account." |
| 11 | 3:05 | Wenn sichtbar: der Pin im Konto elfenidee (Pinterest → Profil → Pins), sonst Output stehen lassen | "Result: the product video pin in our own account." |
| 12 | 3:20 | Schlusskarte | "We only publish our own products, on our own account, with manual approval. No data of other users is read or stored." |

Hinweis zu 7 bis 11: In der Sandbox sieht den Pin nur das eigene Konto (Tabelle „Zugriffsebenen“). Das gilt auch im Video.

## Ausfüllen des Formulars (Vorschlag)

- **Zweck der App** (statt „Verkauf von Stickdateien“): "We publish short product videos of our own machine embroidery designs as pins on our own Pinterest business account. Videos are rendered automatically and posted after manual approval, at most one pin per day. We do not read or store data of other Pinterest users."
- **Anwendungsfälle:** nur „Erstellung und Planung von Pins“, optional „Berichte“. Nicht: Anzeigenkampagnen, Nutzer-App, E-Commerce.
- **Zielgruppe:** nur, was zutrifft (eigenes Unternehmen), nicht „Werbetreibende“ oder „Content-Creators“.
- **Website** und **Datenschutz-Link** sind eingetragen (`http://elfenidee.com/`, `https://elfenidee.com/datenschutz/`); die Website besser mit `https://` eintragen.

## Vor der Aufnahme prüfen

- Ein zweiter Lauf mit demselben `slug` bricht ab, wenn neben dem Video `gepostet.json` liegt („Doppelt verhindern“). Nach einem Probelauf die Datei im Ordner `jobs/elfenidee/pinterest/<slug>/` auf dem Server löschen, dann läuft der nächste Versuch wieder.
- Pro Lauf entsteht in der Sandbox ein Pin; das ist unproblematisch.
