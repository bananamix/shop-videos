<?php
// Test des vorübergehenden Galerie-Tests mit Attrappen. Aufruf: php tests/php/galerie_test_test.php
define( 'ABSPATH', '/' );
$GLOBALS['opt'] = array(); $GLOBALS['seite'] = 0; $GLOBALS['admin'] = false;
$GLOBALS['filter'] = array(); $GLOBALS['support'] = array();
function add_action( $h, $f ) {}
function get_option( $k, $d ) { return $GLOBALS['opt'][ $k ] ?? $d; }
function is_admin() { return $GLOBALS['admin']; }
function is_product() { return $GLOBALS['seite'] > 0; }
function get_queried_object_id() { return $GLOBALS['seite']; }
function add_filter( $h, $f ) { $GLOBALS['filter'][ $h ] = $f; }
function add_theme_support( $s ) { $GLOBALS['support'][] = $s; }
function __return_true() { return true; }
require __DIR__ . '/../../wordpress/mu-plugins/elvesideas-galerie-test.php';

$fehler = 0;
function pruefe( $bed, $text ) { global $fehler; echo ( $bed ? 'ok   ' : 'FEHLER ' ), $text, PHP_EOL; if ( ! $bed ) $fehler++; }
function lauf( $seite, $admin = false ) {
	$GLOBALS['seite'] = $seite; $GLOBALS['admin'] = $admin; $GLOBALS['filter'] = array(); $GLOBALS['support'] = array();
	elvesideas_galerie_test_einschalten();
	return $GLOBALS['filter'] || $GLOBALS['support'];
}
pruefe( ! lauf( 18552 ), 'ohne Option: nirgends aktiv' );
$GLOBALS['opt']['elvesideas_wc_galerie_test'] = array( '18552' );
pruefe( lauf( 18552 ), 'Testartikel: aktiv' );
pruefe( $GLOBALS['support'] === array( 'wc-product-gallery-slider', 'wc-product-gallery-lightbox' ), 'Slider und Lightbox wie Flatsome' );
pruefe( call_user_func( $GLOBALS['filter']['theme_mod_product_gallery_woocommerce'] ) === true, 'Einstellung gefiltert auf an' );
pruefe( call_user_func( $GLOBALS['filter']['theme_mod_product_lightbox'] ) === 'default', 'Lightbox wie Flatsome auf default' );
pruefe( ! lauf( 760 ), 'anderer Artikel: nicht aktiv' );
pruefe( ! lauf( 0 ), 'keine Produktseite: nicht aktiv' );
pruefe( ! lauf( 18552, true ), 'Backend: nicht aktiv' );
$GLOBALS['opt']['elvesideas_wc_galerie_test'] = 'kaputt';
pruefe( ! lauf( 18552 ), 'Option kein Array: nicht aktiv' );
echo $fehler ? "$fehler Fehler" . PHP_EOL : 'alle ok' . PHP_EOL;
exit( $fehler ? 1 : 0 );
