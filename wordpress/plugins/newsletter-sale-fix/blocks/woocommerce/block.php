<?php
/*
 * Name: WooCommerce products
 * Section: content
 * Description: Add some WooCommerce products to your newsletter
 * Type: dynamic
 */

defined('ABSPATH') || exit;

/** @var array $options */

$nwsf_stop = null;
if (!empty($options['show_only_on_sale']) && class_exists('WooCommerce')) {
    $nwsf_stop = nwsf_start(!empty($options['include_out_of_stock']));
    // Die Auswahl übernimmt die Erweiterung, unabhängig davon, wie das Addon sie gerade löst
    $options['show_only_on_sale'] = 0;
}

try {
    include nwsf_original_block_dir() . '/block.php';
} finally {
    if ($nwsf_stop) {
        $nwsf_stop();
    }
}
