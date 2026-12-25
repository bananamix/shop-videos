# Facebook-Reels für elvesideas (Phase 7)

Stand: 25.12.2026 · Gebaut, **ausgeschaltet**, auf dem Server noch nichts davon. Meta-App „elvesideas.com“ (ID 827098145963591) von Clemens angelegt.

## Ablauf

1. Renderer (`facebook/elvesideas.yml: aktiv: true`) legt je Artikel `jobs/facebook/entwurf/<slug>/` an: Reel, Poster, `post.json` (Text aus `renderer.seo.facebook`, mit Link).
2. Clemens trägt freigegebene Slugs in `jobs/facebook/freigabe.txt` ein (Reihenfolge = Posting-Reihenfolge).
3. n8n „Shop elvesideas – Facebook posten“ (täglich 18:10 MEZ, Vorschlag) postet höchstens ein Reel und schreibt `jobs/facebook/gepostet/<slug>.json`; der Renderer räumt den Entwurf ab.

Schnittstelle: Graph API v27.0, `/{page-id}/video_reels` (start, Upload an `rupload.facebook.com`, finish, Status), Meta-Doku „Reels Publishing“ gelesen am 25.12.2026. Höchstens 30 API-Posts je 24 h.

## Einrichten (Clemens)

1. **App-Einstellungen → Allgemeines:** App-Symbol 1024×1024, Datenschutz-URL `https://elvesideas.com/privacy/`, Kategorie, speichern. Den App-Geheimcode braucht niemand.
2. **business.facebook.com → Einstellungen:** Die Facebook-Seite und die App müssen im selben Unternehmensportfolio liegen (Konten → Seiten bzw. Apps).
3. **Benutzer → Systembenutzer:** hinzufügen (`n8n-elvesideas`, Rolle Mitarbeiter). Assets zuweisen: nur die Seite elvesideas (Inhalte erstellen) und die App. Dann „Token generieren“: App elvesideas.com, Ablauf „nie“, Rechte nur `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`.
4. **Seiten-Token holen:** <https://developers.facebook.com/tools/explorer/>, das Systembenutzer-Token in das Feld „Zugriffsschlüssel“ einfügen, Abfrage `me/accounts?fields=name,id,access_token`. Die `id` ist die Seiten-ID (nicht geheim), `access_token` ist das Seiten-Token (**geheim**, nur in n8n).
5. **n8n (SSH-Tunnel):** Credentials → Add → „Header Auth“, Name `Facebook elvesideas – Seite`, Header-Name `Authorization`, Wert `OAuth ` und dahinter das Seiten-Token; Allowed Domains `graph.facebook.com, rupload.facebook.com`.
6. **Workflow** `n8n/workflows/facebook-posten-elvesideas.json` (vom Merge-Commit) importieren, das Credential in „Upload anmelden“, „Video hochladen“, „Reel abschließen“ und „Status abfragen“ wählen, in „Einstellungen“ `page_id` eintragen, Error workflow „VPS – Fehlermeldung“, Tag `shop-videos`.

## Erster Test und Einschalten

- `video_state` steht auf `DRAFT`: „Execute workflow“ lädt ein Reel als **Entwurf** auf die Seite, ohne Nachweis in `gepostet/`.
- Sieht der Entwurf gut aus: `video_state` auf `PUBLISHED`, einmal von Hand starten, das Reel **abgemeldet im Browser** ansehen. Erst dann den Zeitplan veröffentlichen.

**Ungeprüft:** ob die App für öffentlich sichtbare Posts auf der eigenen Seite in den Modus „Live“ oder durch das App Review muss; ob das Seiten-Token aus einem nie ablaufenden Systembenutzer-Token ebenfalls nicht abläuft; ob `graph.facebook.com` das Token im Header `Authorization: OAuth …` annimmt (für den Upload dokumentiert). Der erste Lauf zeigt es.

Instagram ist nicht Teil davon.
