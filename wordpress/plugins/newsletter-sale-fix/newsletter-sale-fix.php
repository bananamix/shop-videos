<?php
/**
 * Plugin Name: Newsletter - WooCommerce Sale Fix
 * Description: Ersetzt den WooCommerce-Produktblock des Newsletter-Addons: nur Artikel, die jetzt reduziert sind, bei variablen Artikeln nur die reduzierten Varianten mit altem und neuem Preis.
 * Version: 1.0.0
 * Requires PHP: 7.4
 * Requires Plugins: woocommerce
 * Update URI: false
 * License: GPL-2.0-or-later
 */

defined('ABSPATH') || exit;

require_once __DIR__ . '/includes/sale.php';

// Bei gleichnamigen Blöcken gewinnt in Newsletter der zuerst eingetragene Ordner.
// Deshalb steht unserer vorne: Der Block "woocommerce" ersetzt den des Addons,
// vorhandene Newsletter bleiben unverändert.
add_filter('newsletter_blocks_dir', function ($dirs) {
    array_unshift($dirs, __DIR__ . '/blocks');
    return $dirs;
}, 100);
