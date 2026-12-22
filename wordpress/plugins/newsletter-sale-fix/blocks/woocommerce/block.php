<?php
/*
 * Name: WooCommerce products
 * Section: content
 * Description: Add some WooCommerce products to your newsletter
 * Type: dynamic
 *
 * WooCommerce functions reference
 * https://www.skyverge.com/blog/get-woocommerce-page-urls/
 *
 * A single block of CSS can be added where one or more classes can be definied as
 *
 * .classname {
 *   option: value;
 *   option: value;
 * }
 *
 * each element with class="classname" will be modified replacing the previous attribute with a style="..."
 * with all CSS values. This is called inlining CSS.
 * The CSS block is removed after the inlining.
 *
 * Some variables are available:
 * - $options contains all the options collected with the block configuration form
 * - $wpdb is the global WP object to access the database
 */

/** @var array $options */
/** @var array $composer */
/** @var array $context */

$defaults = [
    'block_background' => '',
    'block_padding_left' => 15,
    'block_padding_right' => 15,
    'block_padding_top' => 20,
    'block_padding_bottom' => 20,
    'show_price' => 1,
    'product_button' => 'view',
    'product_button_text' => 'View product',
    'show_excerpt' => 1,
    'max' => 4,
    'responsive' => 1,
    //'size' => 'medium',
    'image_height' => '',
    'image_crop' => '0',
    'button_background' => '#256F9C',
    'show_only_featured' => 0,
    'include_out_of_stock' => 0,
    'show_only_on_sale' => 0,
    'on_sale_label' => 'ON SALE',
    'show_variations' => 1,
    'columns' => 1,
    'automated_include' => 'new',
    'automated_no_contents' => 'No new products by now!',
    'automated' => '',
    'language' => '',
    'include_hidden_products' => 0,
    'font_family' => '',
    'font_size' => '',
    'font_color' => '',
    //'title_weight' => '',
    'title_font_family' => '',
    'title_font_size' => '',
    'title_font_color' => '',
    'title_font_weight' => '',
];

$options = array_merge($defaults, $options);

$image_width = round(($composer['width'] - $options['block_padding_left'] - $options['block_padding_right'] - 10 * 2 * $options['columns']) / $options['columns']);
$image_height = (int) $options['image_height'];
$crop = $image_height ? (bool) $options['image_crop'] : false;
$responsive = (bool) $options['responsive'];

// check if WooCommerce is installed and active
if (!class_exists('WooCommerce')) {
    ?>
    <table border="0" cellpadding="0" cellspacing="0" width="100%">
        <tr>
            <td bgcolor="#F5F7FA" align="center" style="padding: 20px 15px 20px 15px;" class="section-padding">
                WooCommerce plugin is not active, please install and activate it.
            </td>
        </tr>
    </table>
    <?php
    return;
}

include_once NEWSLETTER_INCLUDES_DIR . '/helper.php';

$args = ['post_type' => ['product']];

$args['tax_query'] = [];

if (!empty($options['categories'])) {
    $args['tax_query'][] = [
        'taxonomy' => 'product_cat',
        'field' => 'term_id',
        'terms' => $options['categories'],
        'operator' => 'IN'
    ];
}

if (!empty($options['tags'])) {
    $args['tax_query'][] = [
        'taxonomy' => 'product_tag',
        'field' => 'slug',
        'terms' => $options['tags'],
        'operator' => 'IN'
    ];
}

if (!empty($options['show_only_featured'])) {
    $args['tax_query'][] = [
        'taxonomy' => 'product_visibility',
        'field' => 'name',
        'terms' => 'featured',
    ];
}

if ($options['include_hidden_products'] == 0) {
    $args['tax_query'][] = [
        'taxonomy' => 'product_visibility',
        'field' => 'name',
        'terms' => ['exclude-from-search', 'exclude-from-catalog'],
        'operator' => 'NOT IN'
    ];
}

if ($options['include_out_of_stock'] == 0) {
    $args['meta_query'][] = [
        'key' => '_stock_status',
        'value' => ['instock', 'onbackorder'],
        'operator' => 'IN'
    ];
}

$on_sale_ids = null;

if (!empty($options['show_only_on_sale'])) {
    $on_sale_ids = nwsf_on_sale_ids(!empty($options['include_out_of_stock']));
}

if (!empty($options['ids'])) {
    $args['post__in'] = $ids = wp_parse_id_list($options['ids']);
    $args['post_type'][] = 'product_variation';
}

if (!is_null($on_sale_ids)) {
    if (!empty($args['post__in'])) {
        $on_sale_ids = array_intersect($args['post__in'], $on_sale_ids);
    }
    // An empty post__in is ignored by WP_Query and every product would be listed
    $args['post__in'] = $on_sale_ids ? array_values($on_sale_ids) : [0];
}

if (!empty($options['max'])) {
    $args['posts_per_page'] = (int) $options['max'];
}

Newsletter::instance()->switch_language($options['language']);

if ($context['type'] != 'automated') {

    $products = Newsletter::instance()->get_posts($args, $options['language']);
} else {

    if (!empty($options['automated_disabled'])) {

        $products = Newsletter::instance()->get_posts($args, $options['language']);
    } else {

        // Can be empty when composing...
        if (!empty($context['last_run'])) {
            $args['date_query'] = [
                'after' => gmdate('c', $context['last_run'])
            ];
        }

        $products = Newsletter::instance()->get_posts($args, $options['language']);

        if (empty($products)) {
            if ($options['automated'] == '1') {
                $out['stop'] = true;
                return;
            } else if ($options['automated'] == '2') {
                $out['skip'] = true;
                return;
            } else {
                echo '<div inline-class="nocontents">', $options['automated_no_contents'], '</div>';
                return;
            }
        } else {
            if ($options['automated_include'] == 'max') {
                unset($args['date_query']);
                $products = Newsletter::instance()->get_posts($args, $options['language']);
            }
        }
    }
}

if (!empty($products)) {
    $out['subject'] = $products[0]->post_title;
}


// Available since WC 2.5
$cart_url = wc_get_cart_url();

// Style variables
$button_background = $options['button_background'];

$price_font = TNP_Composer::get_style($options, 'price', $composer, 'text');
$text_font = TNP_Composer::get_style($options, '', $composer, 'text');
$title_font = TNP_Composer::get_title_style($options, 'title', $composer);
?>

<style>
    .title {
        <?php $title_font->echo_css(1.1 - 0.20 * $options['columns']) ?>
        line-height: normal;
        padding: 15px 0 0 0;
        height: 60px;
    }

    .price {
        <?php $price_font->echo_css() ?>
        text-align: center;
        line-height: 1.5em;
        padding: 15px 0 0 0;
    }

    .price-value {
        <?php $price_font->echo_css() ?>
        text-align: center;
        line-height: normal;
        padding: 0;
    }

    .price-full {
        <?php $price_font->echo_css(.9) ?>
        text-decoration: line-through;
    }

    .price-sale {
        <?php $text_font->echo_css() ?>
        text-align: center;
        line-height: normal;
        padding: 0;
    }

    .excerpt {
        <?php $text_font->echo_css() ?>
        line-height: 1.5em;
        padding: 5px 0 0 0;
    }

    .button {
        padding: 15px 0;
        line-height: normal;
    }
</style>
<?php
//$button_template = file_get_contents(plugin_dir_path(__FILE__) . 'templates' . DIRECTORY_SEPARATOR . 'product-button.php');
//$price_template = file_get_contents(plugin_dir_path(__FILE__) . 'templates' . DIRECTORY_SEPARATOR . 'product-price.php');
$excerpt_template = file_get_contents(plugin_dir_path(__FILE__) . 'templates' . DIRECTORY_SEPARATOR . 'product-excerpt.php');
$product_template = file_get_contents(plugin_dir_path(__FILE__) . 'templates' . DIRECTORY_SEPARATOR . 'product.php');

$container = new TNP_Composer_Grid_System($options['columns']);

$items = [];

Newsletter::instance()->switch_language($options['language']);

$product_images = tnp_resize_product_list_featured_image($products, [$image_width, $image_height, $crop]);
$image_max_height_html = "height=\"" . tnp_get_max_height_of($product_images) . "\"";

$show_price = !empty($options['show_price']);
$have_on_sale = false;
foreach ($products as $idx => $p) {
    $wcproduct = wc_get_product($p->ID);
    if (!empty($options['show_only_on_sale']) || $wcproduct->is_on_sale()) {
        $have_on_sale = true;
    }
}

foreach ($products as $idx => $p) {

    setup_postdata($p);
    // Product initialization
    $wcproduct = wc_get_product($p->ID);

    $price_html = '';

    $variations = [];
    if ($show_price && !empty($options['show_only_on_sale']) && !empty($options['show_variations']) && $wcproduct->is_type('variable')) {
        $variations = nwsf_sale_variations($wcproduct, !empty($options['include_out_of_stock']));
    }

    if ($show_price) {
        if ($variations) {
            $lines = [];
            foreach ($variations as $variation) {
                $lines[] = esc_html($variation['label']) . ': ' . $variation['price'];
            }
            $wc_price = implode('<br>', $lines);
        } elseif (!$wcproduct->is_type('variable') && $wcproduct->is_on_sale()) {
            $wc_price = nwsf_sale_price_html($wcproduct);
        } else {
            $wc_price = $wcproduct->get_price_html();
        }
        if (!empty($wc_price)) {
            $wc_price = str_replace(['<bdi>', '</bdi>', '<ins>', '</ins>'], ['', ''], $wc_price);
            $wc_price = str_replace(['<del ', '</del>'], ['<span inline-class="price-full"', '</span>'], $wc_price);
            $wc_price = preg_replace('|<span class="screen-reader-text">.*?</span>|', '', $wc_price);

            $price_html = '<tr><td align="center" inline-class="price"><table align="center">';
            if ($have_on_sale) {
                $price_html .= '<tr><td inline-class="price-sale">' . (!empty($options['show_only_on_sale']) || $wcproduct->is_on_sale() ? $options['on_sale_label'] : '&nbsp;') . '</td></tr>';
            }

            $price_html .= '<tr><td inline-class="price-value">' . $wc_price . '</td></tr>';

            $price_html .= '</table></td></tr>';
        }
    }

    $excerpt_html = '';
    if (!empty($options['show_excerpt'])) {
        $excerpt_html = str_replace('TNP_EXCERPT_PH', tnp_post_excerpt($p), $excerpt_template);
    }

    $button_html = '';
    if (!empty($options['product_button'])) {
        $button_options = [];
        $button_options['button_font_family'] = $text_font->font_family;
        $button_options['button_font_size'] = $text_font->font_size;
        $button_options['button_font_color'] = '#ffffff';
        $button_options['button_font_weight'] = $text_font->font_weight;
        $button_options['button_background'] = $button_background;

        // Ein variabler Artikel kann nicht direkt in den Warenkorb: zur Produktseite
        if ($options['product_button'] === 'cart' && !$wcproduct->is_type('variable')) {
            $button_url = add_query_arg(['add-to-cart' => $p->ID], $cart_url);
        } else {
            $button_url = $wcproduct->get_permalink();
        }

        $button_options['button_url'] = $button_url;
        $button_options['button_label'] = $options['product_button_text'];

        $button_html = '<tr><td align="center" inline-class="button">' . TNP_Composer::button($button_options) . '</td></tr>';
    }

    $image = $product_images[$p->ID] ?? null;
    $image_html = '';
    if ($image) {
        $image->link = $wcproduct->get_permalink();
        $image_html = TNP_Composer::image($image);
    }


    $product_html = str_replace(
            [
                'TNP_PRODUCT_PERMALINK_PH',
                'TNP_PRODUCT_MEDIA_PH',
                'TNP_PRODUCT_MEDIA_HEIGHT_PH',
                'TNP_PRODUCT_TITLE_PH',
                'TNP_PRODUCT_EXCERPT_PH',
                'TNP_PRODUCT_PRICE_PH',
                'TNP_PRODUCT_BUTTON_PH',
            ],
            [
                get_permalink($p),
                $image_html,
                $options['columns'] > 1 && $responsive ? $image_max_height_html : '',
                tnp_post_title($p),
                $excerpt_html,
                $price_html,
                $button_html,
            ],
            $product_template);

    $items[] = $product_html;
}

echo TNP_Composer::grid($items, ['responsive' => $responsive, 'columns' => $options['columns'], 'width' => $composer['width'] - $options['block_padding_left'] - $options['block_padding_right']]);

