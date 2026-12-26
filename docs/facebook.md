# Facebook-Reels für elvesideas (Phase 7)

Stand: 25.12.2026 · Gebaut; Reels **eingeschaltet** (26.12.2026, wirkt mit neuem Image), Workflow noch nicht aktiv. Seiten-ID 109543104301616; Seiten-Token am 25.12.2026 erzeugt. Meta-App „elvesideas.com“ (ID 827098145963591) von Clemens angelegt.

## Ablauf

1. Renderer (`facebook/elvesideas.yml: aktiv: true`) legt je Artikel `jobs/facebook/entwurf/<slug>/` an: Reel, Poster, `post.json` (Text aus `renderer.seo.facebook`, mit Link).
2. Clemens trägt freigegebene Slugs in `jobs/facebook/freigabe.txt` ein (Reihenfolge = Posting-Reihenfolge).
3. n8n „Shop elvesideas – Facebook posten“ (täglich 18:10 MEZ, Vorschlag) postet höchstens ein Reel und schreibt `jobs/facebook/gepostet/<slug>.json`; der Renderer räumt den Entwurf ab.

Schnittstelle: Graph API v27.0, `/{page-id}/video_reels` (start, Upload an `rupload.facebook.com`, finish, Status), Meta-Doku „Reels Publishing“ gelesen am 25.12.2026. Höchstens 30 API-Posts je 24 h.

## Einrichten (Clemens)

1. **App-Einstellungen → Allgemeines:** App-Symbol 1024×1024, Datenschutz-URL `https://elvesideas.com/privacy/`, Kategorie, speichern. Den App-Geheimcode braucht niemand.
   Das Symbol braucht einen **transparenten** Hintergrund (Herz aus `stil/elvesideas/herz.png`).
2. **Graph API Explorer** (<https://developers.facebook.com/tools/explorer/>): App elvesideas.com, Rechte nur `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, „Generate Access Token“, nur die Seite Elvesideas freigeben. Kein Systembenutzer und keine Business-Einstellungen nötig.
3. **Token Debugger** (<https://developers.facebook.com/tools/debug/accesstoken/>): „Zugriffstoken verlängern“.
4. **Seiten-Token:** mit dem langen Token im Explorer `109543104301616?fields=name,id,access_token` abfragen (`me/accounts` blieb leer, 25.12.2026). Im Debugger prüfen: Typ „Page“, Ablaufdatum „Nie“. Das Token ist **geheim** und kommt nur in n8n. „Datenzugriff läuft ab“ zeigt rund 3 Monate: ob dann eine neue Freigabe nötig ist, ist ungeprüft.
5. **n8n (SSH-Tunnel):** Credentials → Add → „Header Auth“, Name `Facebook elvesideas – Seite`, Header-Name `Authorization`, Wert `OAuth ` und dahinter das Seiten-Token; Allowed Domains `graph.facebook.com, rupload.facebook.com`.
6. **Workflow** `n8n/workflows/facebook-posten-elvesideas.json` (vom Merge-Commit) importieren, das Credential in „Upload anmelden“, „Video hochladen“, „Reel abschließen“ und „Status abfragen“ wählen, in „Einstellungen“ `page_id` eintragen, Error workflow „VPS – Fehlermeldung“, Tag `shop-videos`.

## Erster Test und Einschalten

- `video_state` steht auf `DRAFT`: „Execute workflow“ lädt ein Reel als **Entwurf** auf die Seite, ohne Nachweis in `gepostet/`.
- Sieht der Entwurf gut aus: `video_state` auf `PUBLISHED`, einmal von Hand starten, das Reel **abgemeldet im Browser** ansehen. Erst dann den Zeitplan veröffentlichen.

**Ungeprüft:** ob die App für öffentlich sichtbare Posts auf der eigenen Seite in den Modus „Live“ oder durch das App Review muss; ob `graph.facebook.com` das Token im Header `Authorization: OAuth …` annimmt (für den Upload dokumentiert). Der erste Lauf zeigt es.

Instagram ist nicht Teil davon.
