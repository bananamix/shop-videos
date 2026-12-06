<?php
/**
 * Plugin Name: elvesideas Galerie-Test (vorübergehend)
 * Description: Schaltet die WooCommerce-Produktgalerie (mit Videos) nur auf den Produktseiten ein, deren ID in der Option elvesideas_wc_galerie_test steht.
 * Version: 0.1.0
 *
 * Quelle: Repo bananamix/shop-videos, wordpress/mu-plugins/. Zweck: Flatsome zeigt Galerie-Videos nur mit
 * "WooCommerce product gallery" (Flatsome → Advanced, theme_mod product_gallery_woocommerce). Diese Einstellung
 * wirkt sofort auf alle Seiten und hat keine Vorschau. Hier lässt sie sich an einzelnen Artikeln ansehen.
 *
 * Nachgebildet wird, was Flatsome 3.20.13 bei eingeschalteter Einstellung tut (inc/woocommerce/structure-wc-global.php,
 * Zeilen 5–14, geprüft 06.12.2026): Theme-Support für den WooCommerce-Slider und die WooCommerce-Lightbox.
 * Diese Anmeldung geschieht in Flatsome beim Laden des Themes, also vor der Seitenabfrage; deshalb hier am Hook "wp".
 *
 * Ein:  wp-elves option update elvesideas_wc_galerie_test '[18552]' --format=json
 * Aus:  wp-elves option delete elvesideas_wc_galerie_test
 * Weg:  Datei löschen (nach der Entscheidung: Einstellung global ein oder Test verworfen).
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

const ELVESIDEAS_GALERIE_TEST_OPTION = 'elvesideas_wc_galerie_test';

/** Produkt-IDs, für die der Test gilt. */
function elvesideas_galerie_test_ids() {
	$ids = get_option( ELVESIDEAS_GALERIE_TEST_OPTION, array() );
	return array_map( 'intval', is_array( $ids ) ? $ids : array() );
}

add_action( 'wp', 'elvesideas_galerie_test_einschalten' );

function elvesideas_galerie_test_einschalten() {
	if ( is_admin() || ! function_exists( 'is_product' ) || ! is_product() ) {
		return;
	}
	if ( ! in_array( (int) get_queried_object_id(), elvesideas_galerie_test_ids(), true ) ) {
		return;
	}
	add_filter( 'theme_mod_product_gallery_woocommerce', '__return_true' );
	add_filter( 'theme_mod_product_lightbox', 'elvesideas_galerie_test_lightbox' );
	add_theme_support( 'wc-product-gallery-slider' );
	add_theme_support( 'wc-product-gallery-lightbox' );
}

function elvesideas_galerie_test_lightbox() {
	return 'default';
}
