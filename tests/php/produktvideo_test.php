<?php
// Test des MU-Plugins mit Attrappen für WordPress/WooCommerce. Aufruf: php tests/php/produktvideo_test.php
// (läuft auch über python3 -m unittest, siehe tests/test_produktvideo.py).
namespace Automattic\WooCommerce\Internal\ProductGallery {
	class ProductMediaGallery {
		public static $gespeichert = array();
		// Aufbau wie WooCommerce 11.3.1 (geprüft 06.12.2026): statisch, WC_Product statt ID.
		// Wie dort ändert die Attrappe nur das Objekt; gespeichert wird erst mit save_meta_data().
		public static function set_stored_video_gallery_items( \WC_Product $product, array $video_gallery ): array {
			$product->offen = $video_gallery;
			return $video_gallery;
		}
		public static function get_stored_video_gallery_items( \WC_Product $product ): array {
			$w = get_post_meta( $product->get_id(), '_wc_video_gallery', true );
			return is_array( $w ) ? $w : ( is_string( $w ) && $w !== '' ? json_decode( $w, true ) : array() );
		}
	}
}

namespace {
	define( 'ABSPATH', '/' );
	define( 'DAY_IN_SECONDS', 86400 );

	class WC_Product {
		public $offen = null; private $id;
		function __construct( $id ) { $this->id = $id; }
		function get_id() { return $this->id; }
		function save_meta_data() { if ( null !== $this->offen ) { update_post_meta( $this->id, '_wc_video_gallery', $this->offen ); $this->offen = null; } }
	}
	function wc_get_product( $id ) { return isset( $GLOBALS['posts'][ $id ] ) && 'product' === $GLOBALS['posts'][ $id ]->post_type ? new WC_Product( $id ) : false; }
	class WP_Error { public $code; public $daten; function __construct( $c, $m, $d ) { $this->code = $c; $this->daten = $d; } }
	class WP_REST_Request implements ArrayAccess {
		private $p; function __construct( $p ) { $this->p = $p; }
		function offsetExists( $k ): bool { return isset( $this->p[ $k ] ); }
		function offsetGet( $k ): mixed { return $this->p[ $k ] ?? null; }
		function offsetSet( $k, $v ): void { $this->p[ $k ] = $v; }
		function offsetUnset( $k ): void { unset( $this->p[ $k ] ); }
	}

	$GLOBALS['posts'] = array(); $GLOBALS['meta'] = array(); $GLOBALS['user'] = 7; $GLOBALS['geloescht'] = array();
	$GLOBALS['routen'] = array(); $GLOBALS['caps'] = array( 7 => array( 'elvesideas_produktvideo' ) );
	function add_action( $h, $f ) {}
	function add_filter( $h, $f ) {}
	function register_rest_route( $ns, $pfad, $def ) { $GLOBALS['routen'][ $ns . $pfad ] = $def; }
	function current_user_can( $c ) { return in_array( $c, $GLOBALS['caps'][ $GLOBALS['user'] ] ?? array(), true ); }
	function get_current_user_id() { return $GLOBALS['user']; }
	function get_post( $id ) { return $GLOBALS['posts'][ $id ] ?? null; }
	function get_post_meta( $id, $k, $s ) { return $GLOBALS['meta'][ $id ][ $k ] ?? ''; }
	function update_post_meta( $id, $k, $v ) { $GLOBALS['meta'][ $id ][ $k ] = $v; }
	function is_wp_error( $x ) { return $x instanceof WP_Error; }
	function rest_ensure_response( $x ) { return $x; }
	function clean_post_cache( $id ) {}
	function wp_get_attachment_url( $id ) { return isset( $GLOBALS['posts'][ $id ] ) ? "https://x/v$id.mp4" : false; }
	function wp_get_attachment_image_url( $id, $g ) { return isset( $GLOBALS['posts'][ $id ] ) ? "https://x/p$id.jpg" : false; }
	function wp_get_attachment_metadata( $id ) { return $GLOBALS['anhang_meta'][ $id ] ?? false; }
	function get_post_time( $f, $gmt, $id ) { return '2026-12-08T05:46:48+00:00'; }
	function get_the_title( $id ) { return 'Produkt ' . $id; }
	function wp_strip_all_tags( $s ) { return strip_tags( $s ); }
	function wp_json_encode( $x, $f = 0 ) { return json_encode( $x, $f ); }
	function is_singular( $t ) { return $GLOBALS['seite'] === $t; }
	function get_queried_object_id() { return 100; }
	function wp_delete_attachment( $id, $f ) { $GLOBALS['geloescht'][] = $id; unset( $GLOBALS['posts'][ $id ] ); }

	function post( $id, $typ, $felder = array() ) {
		$GLOBALS['posts'][ $id ] = (object) array_merge( array( 'ID' => $id, 'post_type' => $typ, 'post_status' => 'publish',
			'post_mime_type' => '', 'post_excerpt' => '', 'post_author' => 7, 'post_date_gmt' => gmdate( 'Y-m-d H:i:s' ) ), $felder );
	}

	require __DIR__ . '/../../wordpress/mu-plugins/elvesideas-produktvideo.php';

	$fehler = 0;
	function pruefe( $bed, $text ) { global $fehler; echo ( $bed ? 'ok   ' : 'FEHLER ' ), $text, PHP_EOL; if ( ! $bed ) $fehler++; }
	function code( $x ) { return is_wp_error( $x ) ? $x->code . '/' . $x->daten['status'] : 'ok'; }

	elvesideas_pv_routen();
	$route = $GLOBALS['routen']['elvesideas/v1/produktvideo/(?P<id>\d+)'];
	pruefe( call_user_func( $route[0]['permission_callback'] ), 'Bot hat die Fähigkeit' );
	$GLOBALS['user'] = 8;
	pruefe( ! call_user_func( $route[0]['permission_callback'] ), 'anderer Benutzer ohne Fähigkeit wird abgewiesen' );
	$GLOBALS['user'] = 7;

	post( 100, 'product' ); post( 101, 'product', array( 'post_status' => 'draft' ) ); post( 102, 'page' );
	post( 200, 'attachment', array( 'post_mime_type' => 'video/mp4' ) );
	post( 201, 'attachment', array( 'post_mime_type' => 'image/jpeg' ) );
	post( 202, 'attachment', array( 'post_mime_type' => 'video/mp4', 'post_author' => 1 ) );
	post( 203, 'attachment', array( 'post_mime_type' => 'video/mp4', 'post_date_gmt' => gmdate( 'Y-m-d H:i:s', time() - 2 * 86400 ) ) );

	$r = fn( $p ) => elvesideas_pv_setzen( new WP_REST_Request( $p ) );
	pruefe( code( $r( array( 'id' => 999, 'video_id' => 200, 'poster_id' => 201 ) ) ) === 'elvesideas_pv_produkt/404', 'unbekanntes Produkt: 404' );
	pruefe( code( $r( array( 'id' => 102, 'video_id' => 200, 'poster_id' => 201 ) ) ) === 'elvesideas_pv_produkt/404', 'Seite statt Produkt: 404' );
	pruefe( code( $r( array( 'id' => 101, 'video_id' => 200, 'poster_id' => 201 ) ) ) === 'elvesideas_pv_produkt/409', 'Entwurf: 409' );
	pruefe( code( $r( array( 'id' => 100, 'video_id' => 201, 'poster_id' => 201 ) ) ) === 'elvesideas_pv_anhang/400', 'Bild als Video: 400' );
	pruefe( code( $r( array( 'id' => 100, 'video_id' => 200, 'poster_id' => 200 ) ) ) === 'elvesideas_pv_anhang/400', 'Video als Poster: 400' );
	pruefe( code( $r( array( 'id' => 100, 'video_id' => 202, 'poster_id' => 201 ) ) ) === 'elvesideas_pv_anhang/403', 'fremdes Video: 403' );
	pruefe( code( $r( array( 'id' => 100, 'video_id' => 203, 'poster_id' => 201 ) ) ) === 'elvesideas_pv_anhang/400', 'Video älter als 24 h: 400' );
	pruefe( ! isset( $GLOBALS['meta'][100] ), 'nach Fehlern nichts gespeichert' );

	// von Hand eingetragenes Video (gehört Benutzer 1) muss bleiben
	post( 300, 'attachment', array( 'post_mime_type' => 'video/mp4', 'post_author' => 1 ) );
	update_post_meta( 100, '_wc_video_gallery', array( array( 'id' => 300, 'source_type' => 'attachment', 'position' => 3, 'poster_id' => 0 ) ) );
	$x = $r( array( 'id' => 100, 'video_id' => 200, 'poster_id' => 201 ) );
	pruefe( code( $x ) === 'ok' && count( $x['video_gallery'] ) === 2, 'Video gesetzt, fremdes Video bleibt' );
	pruefe( $x['video_gallery'][1] === array( 'id' => 200, 'source_type' => 'attachment', 'position' => 0, 'poster_id' => 201 ), 'Eintrag im WooCommerce-Format' );

	// zweites Video ersetzt das erste und löscht es samt Poster
	post( 210, 'attachment', array( 'post_mime_type' => 'video/mp4' ) ); post( 211, 'attachment', array( 'post_mime_type' => 'image/jpeg' ) );
	$x = $r( array( 'id' => 100, 'video_id' => 210, 'poster_id' => 211 ) );
	pruefe( array_column( $x['video_gallery'], 'id' ) === array( 300, 210 ), 'neues Video ersetzt das alte' );
	pruefe( $GLOBALS['geloescht'] === array( 200, 201 ), 'altes Video und Poster gelöscht, fremdes nicht' );

	$x = elvesideas_pv_entfernen( new WP_REST_Request( array( 'id' => 100 ) ) );
	pruefe( $x['entfernt'] === 1 && array_column( elvesideas_pv_lesen( 100 ), 'id' ) === array( 300 ), 'DELETE entfernt nur das Bot-Video' );
	pruefe( in_array( 210, $GLOBALS['geloescht'], true ) && ! in_array( 300, $GLOBALS['geloescht'], true ), 'DELETE löscht nur Bot-Anhänge' );

	update_post_meta( 100, '_wc_video_gallery', '[{"id":300,"source_type":"attachment","position":3,"poster_id":0}]' );
	pruefe( array_column( elvesideas_pv_lesen( 100 ), 'id' ) === array( 300 ), 'Meta als JSON-Text wird gelesen' );

	// Ausgabe von WooCommerce 11.3.1 (gekürzt, Live-Seite 06.12.2026)
	$woo = '<div class="woocommerce-product-gallery__image"><video autoplay="autoplay" class="wp-post-video" src="https://x/v.mp4" loop="loop" muted="muted" playsinline="playsinline" preload="metadata" poster="https://x/p.jpg"></video></div>';
	$neu = elvesideas_pv_video_html( $woo );
	pruefe( false === strpos( $neu, 'autoplay' ), 'Galerie-Video ohne autoplay' );
	pruefe( 1 === substr_count( $neu, 'preload="none"' ) && false === strpos( $neu, 'metadata' ), 'preload="none" statt metadata' );
	pruefe( false !== strpos( $neu, 'muted="muted"' ) && false !== strpos( $neu, 'poster="https://x/p.jpg"' ) && false !== strpos( $neu, 'loop="loop"' ), 'übrige Attribute bleiben' );
	pruefe( false !== strpos( elvesideas_pv_video_html( '<video class="wp-post-video" src="v.mp4">' ), 'preload="none" class' ), 'preload ergänzt, wenn es fehlt' );
	pruefe( 1 === substr_count( $neu, ' controls ' ) && false !== strpos( $neu, 'controlslist="nodownload"' ), 'Bedienleiste (controls) ohne Download-Knopf' );
	pruefe( 1 === substr_count( elvesideas_pv_video_html( $neu ), ' controls ' ), 'controls wird nicht doppelt gesetzt' );
	pruefe( '<video autoplay class="anders">' === elvesideas_pv_video_html( '<video autoplay class="anders">' ), 'fremde Videos unverändert' );

	// VideoObject
	$GLOBALS['anhang_meta'] = array( 310 => array( 'length' => 22.5 ) );
	post( 310, 'attachment', array( 'post_mime_type' => 'video/mp4', 'post_title' => 'Chick – Machine Embroidery Design', 'post_content' => 'Cute chick. Formats: dst, pes.' ) );
	post( 311, 'attachment', array( 'post_mime_type' => 'image/jpeg' ) );
	post( 312, 'attachment', array( 'post_mime_type' => 'video/mp4' ) );
	update_post_meta( 100, '_wc_video_gallery', array(
		array( 'id' => 310, 'source_type' => 'attachment', 'position' => 0, 'poster_id' => 311 ),
		array( 'id' => 312, 'source_type' => 'attachment', 'position' => 1, 'poster_id' => 0 ),   // ohne Poster: nichts ausgeben
		array( 'id' => 311, 'source_type' => 'attachment', 'position' => 2, 'poster_id' => 0 ),   // kein Video
		array( 'id' => 0, 'source_type' => 'external', 'position' => 3 ),
	) );
	$vo = elvesideas_pv_videoobjekte( 100 );
	pruefe( count( $vo ) === 1, 'VideoObject nur für Video mit Poster' );
	pruefe( $vo[0]['@type'] === 'VideoObject' && $vo[0]['name'] === 'Chick – Machine Embroidery Design'
		&& $vo[0]['description'] === 'Cute chick. Formats: dst, pes.' && $vo[0]['contentUrl'] === 'https://x/v310.mp4'
		&& $vo[0]['thumbnailUrl'] === 'https://x/p311.jpg' && $vo[0]['uploadDate'] === '2026-12-08T05:46:48+00:00', 'Felder aus Anhang und Poster' );
	pruefe( $vo[0]['duration'] === 'PT22.5S', 'Dauer aus den Metadaten' );
	$GLOBALS['anhang_meta'][310]['length'] = 30;
	pruefe( elvesideas_pv_videoobjekte( 100 )[0]['duration'] === 'PT30S', 'ganze Sekunden ohne Nachkommastelle' );
	unset( $GLOBALS['anhang_meta'][310] );
	pruefe( ! isset( elvesideas_pv_videoobjekte( 100 )[0]['duration'] ), 'ohne Metadaten keine erfundene Dauer' );
	$GLOBALS['posts'][310]->post_content = ''; $GLOBALS['posts'][310]->post_title = '';
	$vo = elvesideas_pv_videoobjekte( 100 );
	pruefe( $vo[0]['name'] === 'Produkt 100' && $vo[0]['description'] === 'Produkt 100', 'Rückfall auf Produkttitel' );
	$GLOBALS['posts'][310]->post_title = 'A </script><b>'; 
	$GLOBALS['seite'] = 'page'; ob_start(); elvesideas_pv_jsonld(); pruefe( '' === ob_get_clean(), 'außerhalb von Produktseiten keine Ausgabe' );
	$GLOBALS['seite'] = 'product'; ob_start(); elvesideas_pv_jsonld(); $aus = ob_get_clean();
	pruefe( 1 === substr_count( $aus, 'application/ld+json' ) && 1 === substr_count( $aus, '</script>' ), 'Ausgabe: ein Block, </script> im Titel entschärft' );
	pruefe( null !== json_decode( strip_tags( $aus ), true ), 'Ausgabe ist gültiges JSON' );

	echo $fehler ? "$fehler Fehler" . PHP_EOL : 'alle ok' . PHP_EOL;
	exit( $fehler ? 1 : 0 );
}
