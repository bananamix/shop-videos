<?php
/**
 * Plugin Name: elfenidee Produktvideo
 * Description: REST-Endpunkt, mit dem der Benutzer medien-bot genau ein Feld setzt: das Galerie-Video eines Produkts.
 * Erzeugt aus elvesideas-produktvideo.php mit wordpress/bauen.py; nicht von Hand ändern.
 * Version: 0.3.0
 *
 * Quelle: Repo bananamix/shop-videos, wordpress/mu-plugins/. Konzept: bananamix/vps-ops,
 * docs/shops/konzept-shop-videos.md, Abschnitt 3.4 (Weg B: WooCommerce-Galerie-Video `_wc_video_gallery`).
 *
 *   POST   /wp-json/elfenidee/v1/produktvideo/<produkt-id>  {"video_id": <Anhang>, "poster_id": <Anhang>}
 *   DELETE /wp-json/elfenidee/v1/produktvideo/<produkt-id>
 *
 * Rechte: nur Benutzer mit der Fähigkeit `elfenidee_produktvideo` (Rolle medien_upload). Video und Poster
 * müssen dem Aufrufer gehören und jünger als 24 h sein, das Produkt muss veröffentlicht sein.
 * Gesetzt wird nur der Eintrag des Bots in der Video-Galerie; von Hand eingetragene Videos bleiben.
 * Das vorige Video des Bots (und sein Poster) wird gelöscht, damit die Mediathek nicht vollläuft.
 *
 * Der Speicherort steckt nur in elfenidee_pv_lesen() und elfenidee_pv_schreiben(): Die WooCommerce-Klasse
 * ist "Internal"/Beta, ein späterer Wechsel betrifft nur diese zwei Funktionen.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

const ELFENIDEE_PV_FAEHIGKEIT = 'elfenidee_produktvideo';
const ELFENIDEE_PV_META       = '_wc_video_gallery';
const ELFENIDEE_PV_HOECHSTALTER = DAY_IN_SECONDS;
const ELFENIDEE_PV_POSITION   = 0; // Index unter den Galeriebildern nach dem Hauptbild: 0 = gleich nach dem Hauptbild (geprüft 06.12.2026: 1 ergab Platz 3)
const ELFENIDEE_PV_KLASSE     = 'Automattic\\WooCommerce\\Internal\\ProductGallery\\ProductMediaGallery';

add_action( 'rest_api_init', 'elfenidee_pv_routen' );
add_filter( 'woocommerce_single_product_video_thumbnail_html', 'elfenidee_pv_video_html' );
add_action( 'wp_head', 'elfenidee_pv_jsonld', 30 );

/**
 * VideoObject (JSON-LD) für die Galerie-Videos eines Produkts.
 *
 * Geprüft 13.12.2026 an der Live-Seite Freshly Hatched Chick: Flatsome/Yoast-Schema enthalten kein VideoObject und
 * kein `video` im Product, nichts wird doppelt ausgegeben. Titel, Beschreibung und Alt-Text kommen aus der Mediathek
 * (vom Upload-Schritt gesetzt), Poster und Dauer aus den Anhängen. Ohne Video-URL oder Poster wird nichts ausgegeben.
 * uploadDate ist das Datum des Anhangs. Die Dauer steht nur, wenn WordPress sie gelesen hat (Metadaten `length`).
 */
function elfenidee_pv_videoobjekte( $produkt_id ) {
	$ergebnis = array();
	foreach ( elfenidee_pv_lesen( $produkt_id ) as $e ) {
		if ( empty( $e['id'] ) || ( isset( $e['source_type'] ) && 'attachment' !== $e['source_type'] ) ) {
			continue;
		}
		$video = get_post( (int) $e['id'] );
		if ( ! $video || 'attachment' !== $video->post_type || 0 !== strpos( (string) $video->post_mime_type, 'video/' ) ) {
			continue;
		}
		$url    = wp_get_attachment_url( $video->ID );
		$poster = ! empty( $e['poster_id'] ) ? wp_get_attachment_image_url( (int) $e['poster_id'], 'full' ) : false;
		if ( ! $url || ! $poster ) {
			continue;
		}
		$name         = trim( (string) $video->post_title ) !== '' ? trim( (string) $video->post_title ) : get_the_title( $produkt_id );
		$beschreibung = trim( wp_strip_all_tags( (string) $video->post_content ) );
		if ( '' === $beschreibung ) {
			$beschreibung = trim( wp_strip_all_tags( (string) $video->post_excerpt ) );
		}
		if ( '' === $beschreibung ) {
			$beschreibung = $name;
		}
		$objekt = array(
			'@context'     => 'https://schema.org',
			'@type'        => 'VideoObject',
			'name'         => $name,
			'description'  => $beschreibung,
			'thumbnailUrl' => $poster,
			'contentUrl'   => $url,
			'uploadDate'   => get_post_time( 'c', true, $video->ID ),
		);
		$daten = wp_get_attachment_metadata( $video->ID );
		if ( is_array( $daten ) && ! empty( $daten['length'] ) && is_numeric( $daten['length'] ) ) {
			$objekt['duration'] = 'PT' . rtrim( rtrim( number_format( (float) $daten['length'], 1, '.', '' ), '0' ), '.' ) . 'S';
		}
		$ergebnis[] = $objekt;
	}
	return $ergebnis;
}

function elfenidee_pv_jsonld() {
	if ( ! function_exists( 'is_singular' ) || ! is_singular( 'product' ) ) {
		return;
	}
	foreach ( elfenidee_pv_videoobjekte( get_queried_object_id() ) as $objekt ) {
		echo '<script type="application/ld+json">',
			wp_json_encode( $objekt, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE | JSON_HEX_TAG ),
			'</script>', "\n";
	}
}

/**
 * Galerie-Video erst laden, wenn seine Folie gezeigt wird.
 *
 * WooCommerce 11.3.1 gibt <video autoplay preload="metadata"> aus. Das lud bei jedem Seitenaufruf das ganze Video
 * (gemessen 06.12.2026: 3,9 MB, Seite 4,3 statt 0,4 MB), obwohl es pausiert auf Folie 2 wartet. Das Galerie-Skript
 * (single-product.js) startet das Video der aktiven Folie selbst mit play() und pausiert die anderen; autoplay ist
 * dafür nicht nötig. Im Browser geprüft: ohne autoplay und mit preload="none" 0 KB beim Laden, Video läuft auf Folie 2.
 *
 * Ton (Clemens, 14.12.2026): WooCommerce setzt `muted`, und es gibt keine Bedienleiste, der Nähmaschinenton im Video war
 * für Besucher nicht erreichbar. `muted` bleibt (so darf der Browser das Video von selbst starten, auch Safari am iPhone);
 * dazu kommt `controls` (ohne Download-Knopf), damit Besucher den Ton selbst einschalten.
 */
function elfenidee_pv_video_html( $html ) {
	return preg_replace_callback(
		'/<video\b[^>]*\bwp-post-video\b[^>]*>/',
		function ( $treffer ) {
			$tag = preg_replace( '/\sautoplay(="[^"]*")?/', '', $treffer[0] );
			if ( preg_match( '/\spreload="[^"]*"/', $tag ) ) {
				$tag = preg_replace( '/\spreload="[^"]*"/', ' preload="none"', $tag );
			} else {
				$tag = preg_replace( '/^<video\b/', '<video preload="none"', $tag );
			}
			if ( ! preg_match( '/\scontrols\b/', $tag ) ) {
				$tag = preg_replace( '/^<video\b/', '<video controls controlslist="nodownload"', $tag );
			}
			return $tag;
		},
		(string) $html
	);
}

function elfenidee_pv_routen() {
	$pfad   = '/produktvideo/(?P<id>\d+)';
	$rechte = function () {
		return current_user_can( ELFENIDEE_PV_FAEHIGKEIT );
	};
	register_rest_route( 'elfenidee/v1', $pfad, array(
		array(
			'methods'             => 'POST',
			'callback'            => 'elfenidee_pv_setzen',
			'permission_callback' => $rechte,
			'args'                => array(
				'video_id'  => array( 'required' => true, 'type' => 'integer', 'minimum' => 1 ),
				'poster_id' => array( 'required' => true, 'type' => 'integer', 'minimum' => 1 ),
			),
		),
		array(
			'methods'             => 'DELETE',
			'callback'            => 'elfenidee_pv_entfernen',
			'permission_callback' => $rechte,
		),
	) );
}

/** Produkt muss existieren und veröffentlicht sein. */
function elfenidee_pv_produkt( $id ) {
	$post = get_post( (int) $id );
	if ( ! $post || 'product' !== $post->post_type ) {
		return new WP_Error( 'elfenidee_pv_produkt', 'Produkt nicht gefunden', array( 'status' => 404 ) );
	}
	if ( 'publish' !== $post->post_status ) {
		return new WP_Error( 'elfenidee_pv_produkt', 'Produkt ist nicht veröffentlicht', array( 'status' => 409 ) );
	}
	return $post;
}

/** Anhang gehört dem Aufrufer, hat den passenden MIME-Typ und ist jünger als 24 h. */
function elfenidee_pv_anhang( $id, $mime_anfang ) {
	$a = get_post( (int) $id );
	if ( ! $a || 'attachment' !== $a->post_type ) {
		return new WP_Error( 'elfenidee_pv_anhang', "Anhang $id nicht gefunden", array( 'status' => 404 ) );
	}
	if ( 0 !== strpos( (string) $a->post_mime_type, $mime_anfang ) ) {
		return new WP_Error( 'elfenidee_pv_anhang', "Anhang $id ist kein $mime_anfang*", array( 'status' => 400 ) );
	}
	if ( (int) $a->post_author !== get_current_user_id() ) {
		return new WP_Error( 'elfenidee_pv_anhang', "Anhang $id gehört nicht dem Aufrufer", array( 'status' => 403 ) );
	}
	if ( time() - (int) strtotime( $a->post_date_gmt . ' UTC' ) > ELFENIDEE_PV_HOECHSTALTER ) {
		return new WP_Error( 'elfenidee_pv_anhang', "Anhang $id ist älter als 24 h", array( 'status' => 400 ) );
	}
	return $a;
}

/**
 * Einträge der Video-Galerie (id, source_type, position, poster_id).
 * WooCommerce 11.3.1: ProductMediaGallery::get_stored_video_gallery_items( WC_Product ), statisch (geprüft 06.12.2026).
 */
function elfenidee_pv_lesen( $produkt_id ) {
	$klasse  = ELFENIDEE_PV_KLASSE;
	$produkt = function_exists( 'wc_get_product' ) ? wc_get_product( $produkt_id ) : null;
	if ( $produkt && class_exists( $klasse ) && method_exists( $klasse, 'get_stored_video_gallery_items' ) ) {
		$wert = $klasse::get_stored_video_gallery_items( $produkt );
	} else {
		$wert = get_post_meta( $produkt_id, ELFENIDEE_PV_META, true );
		if ( is_string( $wert ) && '' !== $wert ) {
			$wert = json_decode( $wert, true );
		}
	}
	return is_array( $wert ) ? array_values( array_filter( $wert, 'is_array' ) ) : array();
}

/**
 * Über WooCommerce speichern: ProductMediaGallery::set_stored_video_gallery_items( WC_Product, array ): array,
 * statisch, normalisiert selbst (WooCommerce 11.3.1, geprüft 06.12.2026). Kein Rückfall auf update_post_meta:
 * Fehlt die Klasse, ist das ein Fehler, damit kein Format entsteht, das WooCommerce nicht liest.
 */
function elfenidee_pv_schreiben( $produkt_id, array $eintraege ) {
	$klasse  = ELFENIDEE_PV_KLASSE;
	$produkt = function_exists( 'wc_get_product' ) ? wc_get_product( $produkt_id ) : null;
	if ( ! $produkt || ! class_exists( $klasse ) || ! method_exists( $klasse, 'set_stored_video_gallery_items' ) ) {
		return new WP_Error( 'elfenidee_pv_woo', 'WooCommerce-Galerie-Video nicht verfügbar', array( 'status' => 501 ) );
	}
	$klasse::set_stored_video_gallery_items( $produkt, $eintraege );
	// Die private Methode update_video_gallery_meta() ist ungeprüft: Falls sie nur am Objekt ändert, hier speichern.
	// Schreibt sie selbst in die Datenbank, ist das ein leerer Aufruf.
	if ( method_exists( $produkt, 'save_meta_data' ) ) {
		$produkt->save_meta_data();
	}
	elfenidee_pv_caches_leeren( $produkt_id );
	return true;
}

function elfenidee_pv_caches_leeren( $produkt_id ) {
	clean_post_cache( $produkt_id );
	if ( function_exists( 'wc_delete_product_transients' ) ) {
		wc_delete_product_transients( $produkt_id );
	}
	if ( function_exists( 'rocket_clean_post' ) ) { // WP Rocket: Seite neu aufbauen
		rocket_clean_post( $produkt_id );
	}
}

/** Teilt die Einträge in die des Aufrufers (Bot) und alle übrigen. */
function elfenidee_pv_aufteilen( array $eintraege ) {
	$eigene = array();
	$fremde = array();
	foreach ( $eintraege as $e ) {
		$a = isset( $e['id'] ) ? get_post( (int) $e['id'] ) : null;
		if ( $a && (int) $a->post_author === get_current_user_id() ) {
			$eigene[] = $e;
		} else {
			$fremde[] = $e;
		}
	}
	return array( $eigene, $fremde );
}

/** Alte Videos und Poster des Bots löschen; nie Anhänge, die noch anderswo stehen. */
function elfenidee_pv_alte_loeschen( array $eigene, array $behalten ) {
	foreach ( $eigene as $e ) {
		foreach ( array( 'id', 'poster_id' ) as $feld ) {
			$id = isset( $e[ $feld ] ) ? (int) $e[ $feld ] : 0;
			$a  = $id ? get_post( $id ) : null;
			if ( $a && ! in_array( $id, $behalten, true ) && (int) $a->post_author === get_current_user_id() ) {
				wp_delete_attachment( $id, true );
			}
		}
	}
}

function elfenidee_pv_setzen( WP_REST_Request $anfrage ) {
	$produkt = elfenidee_pv_produkt( $anfrage['id'] );
	if ( is_wp_error( $produkt ) ) {
		return $produkt;
	}
	$video = elfenidee_pv_anhang( $anfrage['video_id'], 'video/' );
	if ( is_wp_error( $video ) ) {
		return $video;
	}
	$poster = elfenidee_pv_anhang( $anfrage['poster_id'], 'image/' );
	if ( is_wp_error( $poster ) ) {
		return $poster;
	}
	list( $eigene, $fremde ) = elfenidee_pv_aufteilen( elfenidee_pv_lesen( $produkt->ID ) );
	$neu = array(
		'id'          => $video->ID,
		'source_type' => 'attachment',
		'position'    => ELFENIDEE_PV_POSITION,
		'poster_id'   => $poster->ID,
	);
	$eintraege = array_merge( $fremde, array( $neu ) );
	$ok        = elfenidee_pv_schreiben( $produkt->ID, $eintraege );
	if ( is_wp_error( $ok ) ) {
		return $ok;
	}
	// Erst nach erfolgreichem Speichern löschen; so bleibt bei einem Fehler das alte Video sichtbar.
	elfenidee_pv_alte_loeschen( $eigene, array( $video->ID, $poster->ID ) );
	return rest_ensure_response( array( 'produkt' => $produkt->ID, 'video_gallery' => elfenidee_pv_lesen( $produkt->ID ) ) );
}

function elfenidee_pv_entfernen( WP_REST_Request $anfrage ) {
	$produkt = elfenidee_pv_produkt( $anfrage['id'] );
	if ( is_wp_error( $produkt ) ) {
		return $produkt;
	}
	list( $eigene, $fremde ) = elfenidee_pv_aufteilen( elfenidee_pv_lesen( $produkt->ID ) );
	if ( $eigene ) {
		$ok = elfenidee_pv_schreiben( $produkt->ID, $fremde );
		if ( is_wp_error( $ok ) ) {
			return $ok;
		}
		elfenidee_pv_alte_loeschen( $eigene, array() );
	}
	return rest_ensure_response( array( 'produkt' => $produkt->ID, 'entfernt' => count( $eigene ) ) );
}
