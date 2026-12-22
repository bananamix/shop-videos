<?php
/**
 * Plugin Name: Newsletter - WooCommerce Sale Fix
 * Description: Ergänzt den WooCommerce-Produktblock des Newsletter-Addons: nur Artikel, die jetzt reduziert sind, bei variablen Artikeln die reduzierten Varianten mit altem und neuem Preis.
 * Version: 1.1.0
 * Requires PHP: 7.4
 * Requires Plugins: woocommerce
 * Update URI: false
 * License: GPL-2.0-or-later
 */

defined('ABSPATH') || exit;

require_once __DIR__ . '/includes/sale.php';

// Der Block "woocommerce" bekommt eine Hülle, die den Originalblock des Addons ausführt.
// Code und Updates des Herstellers bleiben so wirksam. Bei gleichnamigen Blöcken gewinnt
// in Newsletter der zuerst eingetragene Ordner, deshalb steht unserer vorne.
add_filter('newsletter_blocks_dir', function ($dirs) {
    $candidates = $dirs;
    $candidates[] = WP_PLUGIN_DIR . '/newsletter-woocommerce/blocks';

    foreach ($candidates as $dir) {
        if (is_file($dir . '/woocommerce/block.php')) {
            nwsf_original_block_dir($dir . '/woocommerce');
            array_unshift($dirs, __DIR__ . '/blocks');
            break;
        }
    }
    // Ohne Originalblock bleibt alles, wie es ist
    return $dirs;
}, 100);
