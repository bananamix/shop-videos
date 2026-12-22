<?php

defined('ABSPATH') || exit;

/** Merkt sich den Ordner des Originalblocks. */
function nwsf_original_block_dir($set = null) {
    static $dir = '';
    if ($set !== null) {
        $dir = $set;
    }
    return $dir;
}

/**
 * Schaltet die Korrekturen ein, solange der Originalblock mit "nur Angebote" läuft.
 *
 * @return callable Schaltet sie wieder ab
 */
function nwsf_start($include_out_of_stock) {
    $ids = nwsf_on_sale_ids($include_out_of_stock);

    // Auswahl: nur die Produktabfragen des Blocks auf die reduzierten Artikel begrenzen
    $query = function ($q) use ($ids) {
        if (!in_array('product', (array) $q->get('post_type'), true)) {
            return;
        }
        $wanted = $q->get('post__in') ? array_intersect((array) $q->get('post__in'), $ids) : $ids;
        // Ein leeres post__in würde WordPress ignorieren und alles liefern
        $q->set('post__in', $wanted ? array_values($wanted) : [0]);
    };

    $on_sale = function ($value, $product) use ($ids) {
        return in_array($product->get_id(), $ids, true) ? true : $value;
    };

    $price = function ($html, $product) use ($ids, $include_out_of_stock) {
        if (!in_array($product->get_id(), $ids, true)) {
            return $html;
        }
        if (!$product->is_type('variable')) {
            return nwsf_sale_price_html($product);
        }
        $lines = [];
        foreach (nwsf_sale_variations($product, $include_out_of_stock) as $variation) {
            $lines[] = esc_html($variation['label']) . ': ' . $variation['price'];
        }
        return $lines ? implode('<br>', $lines) : $html;
    };

    add_action('pre_get_posts', $query, PHP_INT_MAX);
    add_filter('woocommerce_product_is_on_sale', $on_sale, PHP_INT_MAX, 2);
    add_filter('woocommerce_get_price_html', $price, PHP_INT_MAX, 2);

    return function () use ($query, $on_sale, $price) {
        remove_action('pre_get_posts', $query, PHP_INT_MAX);
        remove_filter('woocommerce_product_is_on_sale', $on_sale, PHP_INT_MAX);
        remove_filter('woocommerce_get_price_html', $price, PHP_INT_MAX);
    };
}

/**
 * IDs aller Artikel, die in diesem Moment reduziert sind.
 *
 * Prüft die Angebotsdaten selbst, statt sich auf die Liste von WooCommerce zu verlassen:
 * die wird erst durch WP-Cron nachgezogen und kann beim Erzeugen des Newsletters veraltet sein.
 *
 * @param bool $include_out_of_stock Auch ausverkaufte Artikel und Varianten berücksichtigen
 * @return int[] Einfache Artikel, reduzierte Varianten und deren Hauptartikel
 */
function nwsf_on_sale_ids($include_out_of_stock) {
    global $wpdb;

    $candidates = $wpdb->get_col(
            "SELECT DISTINCT p.ID FROM {$wpdb->posts} p
             INNER JOIN {$wpdb->postmeta} m ON m.post_id = p.ID AND m.meta_key = '_sale_price' AND m.meta_value <> ''
             WHERE p.post_type IN ('product', 'product_variation') AND p.post_status = 'publish'");

    _prime_post_caches($candidates);

    $ids = [];
    foreach ($candidates as $id) {
        $product = wc_get_product($id);
        // Bei variablen Artikeln zählen nur die Varianten
        if (!$product || $product->is_type('variable') || !$product->is_on_sale()) {
            continue;
        }
        if (!$include_out_of_stock && !$product->is_in_stock()) {
            continue;
        }
        if ($product->is_type('variation')) {
            if (get_post_status($product->get_parent_id()) !== 'publish') {
                continue;
            }
            $ids[] = $product->get_parent_id();
        }
        $ids[] = $product->get_id();
    }

    return array_values(array_unique($ids));
}

/**
 * Durchgestrichener alter und neuer Preis eines reduzierten Artikels (nicht für variable Artikel).
 * Rechnet aus Normal- und Angebotspreis, weil der "aktive Preis" ebenfalls am WP-Cron hängt.
 */
function nwsf_sale_price_html($product) {
    $regular = wc_get_price_to_display($product, ['price' => $product->get_regular_price()]);
    $sale = wc_get_price_to_display($product, ['price' => $product->get_sale_price()]);

    return wc_format_sale_price($regular, $sale) . $product->get_price_suffix();
}

/**
 * Die reduzierten Varianten eines variablen Artikels in der Reihenfolge des Shops.
 *
 * @return array<int, array{label: string, price: string}>
 */
function nwsf_sale_variations($product, $include_out_of_stock) {
    $rows = [];
    foreach ($product->get_children() as $id) {
        $variation = wc_get_product($id);
        if (!$variation || $variation->get_status() !== 'publish' || !$variation->is_on_sale()) {
            continue;
        }
        if (!$include_out_of_stock && !$variation->is_in_stock()) {
            continue;
        }
        $rows[] = [
            'label' => wp_strip_all_tags(wc_get_formatted_variation($variation, true, false, false)),
            'price' => nwsf_sale_price_html($variation),
        ];
    }

    return $rows;
}
