# WordPress-Teil (Phase 3: Galerie-Video)

`mu-plugins/elvesideas-produktvideo.php` ist ein REST-Endpunkt, über den der Benutzer `medien-bot` genau ein Feld setzt: das Galerie-Video eines Produkts (`_wc_video_gallery`, WooCommerce „Produktgalerie-Videos“, Beta). Konzept: `bananamix/vps-ops`, `docs/shops/konzept-shop-videos.md`, Abschnitt 3.4 und Phase 3.

| Aufruf | Wirkung |
|---|---|
| `POST /wp-json/elvesideas/v1/produktvideo/<id>` mit `{"video_id": …, "poster_id": …}` | setzt das Video des Bots (Position 0 = gleich nach dem Hauptbild), löscht sein voriges Video samt Poster |
| `DELETE /wp-json/elvesideas/v1/produktvideo/<id>` | entfernt das Video des Bots (für `video: false` und zum Zurückrollen) |

Anzeige: Das Plugin entfernt `autoplay` am Galerie-Video und setzt `preload="none"`. Ohne das lud jeder Seitenaufruf das ganze Video (3,9 MB), obwohl es erst auf Folie 2 läuft. Das Galerie-Skript von WooCommerce startet das Video der aktiven Folie selbst.

Prüfungen: Fähigkeit `elvesideas_produktvideo`; Produkt veröffentlicht; Video `video/*` und Poster `image/*`, beide vom Aufrufer hochgeladen und jünger als 24 h. Von Hand eingetragene Videos bleiben unberührt. Tests ohne Server: `python3 -m unittest discover -s tests` (braucht `php`).

`mu-plugins/elvesideas-galerie-test.php` (vorübergehend) schaltet die WooCommerce-Produktgalerie nur auf den Produktseiten ein, deren ID in der Option `elvesideas_wc_galerie_test` steht. Grund: Flatsome zeigt Galerie-Videos nur mit „WooCommerce product gallery“ (Flatsome → Advanced). Diese Einstellung wirkt sofort auf alle Seiten und hat keine Vorschau.

## Stand

- Endpunkt und Tests fertig, **noch nicht auf dem Server**.
- Prüfblock ausgeführt (06.12.2026): WooCommerce 11.3.1, Schalter `woocommerce_feature_product_gallery_videos_enabled` = `no`. `ProductMediaGallery::set_stored_video_gallery_items( WC_Product, array ): array` und `get_stored_video_gallery_items( WC_Product )` sind statisch; das Plugin ist darauf angepasst. `mu-plugins/` gibt es (`www-data`, 755), Rolle `medien_upload` noch nicht, Testartikel 18552 veröffentlicht.
- Erster Test 06.12.2026 an 18552: Upload als `medien-bot`, Endpunkt 200, Bot darf das Produkt nicht bearbeiten, ohne Anmeldung 401. Der Eintrag steht in `_wc_video_gallery`, WooCommerce liefert das Video für die Anzeige.
- **Auf der Seite fehlte das Video:** Flatsome 3.20.13 nimmt Videos nur in die Galerie, wenn `product_gallery_woocommerce` an ist (`product-thumbnails.php`, Zeile 36: „Flatsome galleries keep the image-only list“). Zurzeit ist die Einstellung `0`, `product_lightbox` steht auf `flatsome`, `additional_variation_images` auf `0` (geht also nicht verloren). Test an einem Artikel mit `elvesideas-galerie-test.php`, danach Entscheidung durch Clemens.
- `position` 1 ergab Platz 3; jetzt 0 = gleich nach dem Hauptbild.
- Test mit Galerie-Test an 18552 (06.12.2026, Playwright, Pixel 7): Video auf Folie 2, stumm, startet beim Wechsel und pausiert auf Folie 3. LCP 2,5 s gegenüber 2,2 s bei „Spring Gnome“. Aber 3,9 MB Video schon beim Laden → `autoplay` entfernt, `preload="none"`; simuliert: 0 KB beim Laden, Video läuft trotzdem. WP Rocket „JavaScript verzögern“ startet die Galerie erst nach der ersten Berührung; das gilt für alle Galerien.
- Noch ungeprüft: ob die private Methode `update_video_gallery_meta()` selbst speichert. Das Plugin ruft danach vorsichtshalber `save_meta_data()` auf.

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
