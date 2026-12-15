# WordPress-Teil (Phase 3: Galerie-Video)

**elfenidee (15.12.2026):** `mu-plugins/elfenidee-produktvideo.php` ist eine Kopie mit Präfix `elfenidee` (Endpunkt `/wp-json/elfenidee/v1/produktvideo/<id>`, Fähigkeit `elfenidee_produktvideo`), erzeugt mit `python3 wordpress/bauen.py`. Nur das elvesideas-Plugin von Hand ändern, danach neu erzeugen; der PHP-Test läuft für beide.

`mu-plugins/elvesideas-produktvideo.php` ist ein REST-Endpunkt, über den der Benutzer `medien-bot` genau ein Feld setzt: das Galerie-Video eines Produkts (`_wc_video_gallery`, WooCommerce „Produktgalerie-Videos“, Beta). Konzept: `bananamix/vps-ops`, `docs/shops/konzept-shop-videos.md`, Abschnitt 3.4 und Phase 3.

| Aufruf | Wirkung |
|---|---|
| `POST /wp-json/elvesideas/v1/produktvideo/<id>` mit `{"video_id": …, "poster_id": …}` | setzt das Video des Bots (Position 0 = gleich nach dem Hauptbild), löscht sein voriges Video samt Poster |
| `DELETE /wp-json/elvesideas/v1/produktvideo/<id>` | entfernt das Video des Bots (für `video: false` und zum Zurückrollen) |

Anzeige: Das Plugin entfernt `autoplay` am Galerie-Video und setzt `preload="none"`. Ohne das lud jeder Seitenaufruf das ganze Video (3,9 MB), obwohl es erst auf Folie 2 läuft. Das Galerie-Skript von WooCommerce startet das Video der aktiven Folie selbst.

Ton: WooCommerce setzt `muted` und zeigt keine Bedienleiste, der Ton im Video war nicht erreichbar. Das Plugin ergänzt `controls controlslist="nodownload"`; `muted` bleibt, das Video startet weiterhin stumm, Besucher schalten den Ton selbst ein (Entscheidung Clemens, 14.12.2026).

SEO: Das Plugin gibt für jedes Galerie-Video mit Poster ein `VideoObject` (JSON-LD) in den Seitenkopf der Produktseite aus (`elvesideas_pv_jsonld`, Version 0.3.0): `name` und `description` aus Titel und Beschreibung des Anhangs (setzt der Upload-Schritt), `thumbnailUrl` = Poster, `contentUrl`, `uploadDate` = Datum des Anhangs, `duration` nur, wenn WordPress sie aus der Datei gelesen hat. Geprüft am 13.12.2026 auf der Live-Seite Freshly Hatched Chick: Flatsome und das SEO-Plugin geben kein `VideoObject` und kein `video` im `Product` aus, es entsteht nichts doppelt. Nach dem Einspielen den Seiten-Cache (WP Rocket) leeren, sonst zeigen die schon gespeicherten Seiten es erst nach einem neuen Upload; danach mit dem Rich-Results-Test von Google an einem Artikel prüfen.

Prüfungen: Fähigkeit `elvesideas_produktvideo`; Produkt veröffentlicht; Video `video/*` und Poster `image/*`, beide vom Aufrufer hochgeladen und jünger als 24 h. Von Hand eingetragene Videos bleiben unberührt. Tests ohne Server: `python3 -m unittest discover -s tests` (braucht `php`).

**Voraussetzung in Flatsome:** „WooCommerce product gallery“ (Flatsome → Advanced → WooCommerce) muss an sein. Flatsome 3.20.13 nimmt Galerie-Videos nur in die WooCommerce-Galerie auf (`product-thumbnails.php`, Zeile 36). Eingeschaltet von Clemens am 06.12.2026, nach einem Test an einem Artikel mit dem inzwischen entfernten MU-Plugin `elvesideas-galerie-test.php` (Git-Verlauf).

## Stand

- **Phase 3 erledigt (06.12.2026):** Plugin auf dem Server (Commit `9e78162`), Rolle `medien_upload`, Benutzer `medien-bot` (ID 2085), Funktion „Produktgalerie-Videos“ an, „WooCommerce product gallery“ an, Video an Artikel 18552 (Anhänge 19055/19056). Das Anwendungspasswort für n8n fehlt noch (Phase 4).
- Prüfblock ausgeführt (06.12.2026): WooCommerce 11.3.1, Schalter `woocommerce_feature_product_gallery_videos_enabled` = `no`. `ProductMediaGallery::set_stored_video_gallery_items( WC_Product, array ): array` und `get_stored_video_gallery_items( WC_Product )` sind statisch; das Plugin ist darauf angepasst. `mu-plugins/` gibt es (`www-data`, 755), Rolle `medien_upload` noch nicht, Testartikel 18552 veröffentlicht.
- Erster Test 06.12.2026 an 18552: Upload als `medien-bot`, Endpunkt 200, Bot darf das Produkt nicht bearbeiten, ohne Anmeldung 401. Der Eintrag steht in `_wc_video_gallery`, WooCommerce liefert das Video für die Anzeige.
- **Auf der Seite fehlte das Video:** Flatsome 3.20.13 nimmt Videos nur in die Galerie, wenn `product_gallery_woocommerce` an ist (`product-thumbnails.php`, Zeile 36: „Flatsome galleries keep the image-only list“). Zurzeit ist die Einstellung `0`, `product_lightbox` steht auf `flatsome`, `additional_variation_images` auf `0` (geht also nicht verloren). Nach dem Test an einem Artikel hat Clemens die Einstellung am 06.12.2026 für alle Seiten eingeschaltet.
- `position` 1 ergab Platz 3; jetzt 0 = gleich nach dem Hauptbild.
- Test an 18552 (06.12.2026, Playwright, Pixel 7): Video auf Folie 2, stumm, startet beim Wechsel und pausiert auf Folie 3. LCP 2,5 s gegenüber 2,2 s bei „Spring Gnome“. Aber 3,9 MB Video schon beim Laden → `autoplay` entfernt, `preload="none"`; simuliert: 0 KB beim Laden, Video läuft trotzdem. WP Rocket „JavaScript verzögern“ startet die Galerie erst nach der ersten Berührung; das gilt für alle Galerien.
- Noch ungeprüft: ob die private Methode `update_video_gallery_meta()` selbst speichert. Das Plugin ruft danach vorsichtshalber `save_meta_data()` auf.

- Kontrolle danach (Playwright, Handy und PC; Freshly Hatched Chick, Spring Gnome, vegetable-set1): Galerie und Miniaturen funktionieren, Video nur auf 18552, beim Laden 0 KB Video. Seiten 0,5–0,7 MB, LCP 2,2–3,6 s; wie vorher, die Werte schwanken je Lauf. Offen: WP Rocket „Kritisches CSS neu generieren“ (Clemens).

## Schritt 1: Prüfblock (nur lesend, als adm-cab) – erledigt 06.12.2026

Liest die Schnittstelle von WooCommerce, den Funktionsschalter, das MU-Plugin-Verzeichnis und die Rollen. Ändert nichts, gibt keine Geheimnisse aus. Pfad `/opt/stack/elvesideas/data/wp-content` wie im Backup-Skript; *ungeprüft*, ob WooCommerce dort unter `plugins/woocommerce` liegt.

```bash
W=/opt/stack/elvesideas/data/wp-content
G=$W/plugins/woocommerce/src/Internal/ProductGallery/ProductMediaGallery.php
echo "== WooCommerce-Version =="; wp-elves plugin get woocommerce --field=version
echo "== Schalter Galerie-Videos =="; wp-elves option get woocommerce_feature_product_gallery_videos_enabled
echo "== Klasse: Namespace, Konstanten, Methoden =="; sudo grep -nE "^namespace|const |function " "$G"
echo "== set_stored_video_gallery_items =="; sudo grep -n -A30 "function set_stored_video_gallery_items" "$G"
echo "== get_stored_video_gallery_items / is_feature_enabled =="; sudo grep -n -A12 -E "function (get_stored_video_gallery_items|is_feature_enabled)" "$G"
echo "== Aufrufer der Klasse =="; sudo grep -rln "ProductMediaGallery" "$W/plugins/woocommerce/src" "$W/plugins/woocommerce/includes" | head -20
echo "== MU-Plugins =="; sudo ls -la "$W/mu-plugins/"
echo "== Rollen =="; wp-elves role list --fields=role,name
echo "== Testartikel Freshly Hatched Chick =="; wp-elves post get 18552 --fields=ID,post_status,post_title
```

## Danach (nächste Blöcke, erst nach der Ausgabe von Schritt 1)

2. MU-Plugin an die Schnittstelle anpassen, Tests, PR.
3. Als adm-cab: Datei nach `mu-plugins/` kopieren und `php -l`, Rolle `medien_upload` (`read`, `upload_files`, `elvesideas_produktvideo`) und Benutzer `medien-bot` anlegen. Das Anwendungspasswort legt Clemens selbst an und trägt es nur in n8n ein.
4. Funktionsschalter „Produktgalerie-Videos“ einschalten, ein Video für **Freshly Hatched Chick** von Hand hochladen und den Endpunkt aufrufen.
5. Abnahme: Video in der Galerie, Seite nicht langsamer (`preload`, Poster), WP Rocket „Kritisches CSS neu generieren“, und Probe, dass der Bot nichts anderes kann (Preis ändern → 403).
