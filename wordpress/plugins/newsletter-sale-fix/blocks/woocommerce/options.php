<?php
defined('ABSPATH') || exit;

/** @var array $options */
/** @var NewsletterControls $controls */
/** @var NewsletterFields $fields */
$ids = wp_parse_id_list($options['ids'] ?? []);
?>

<?php if ($context['type'] == 'automated') { ?>

    <?php
    $fields->select('automated_disabled', '',
            [
                '' => 'Check for new products since last newsletter',
                '1' => 'Do not check for new products'
            ])
    ?>

    <div class="tnp-field-row">
        <div class="tnp-field-col-2">
            <?php
            $fields->select('automated_include', __('If there are new products...', 'newsletter'),
                    [
                        'new' => __('Include only new products', 'newsletter'),
                        'max' => __('Include specified max products', 'newsletter')
                    ],
                    ['description' => 'This option is effective only when the newsletter is generated, not while composing'])
            ?>
        </div>
        <div class="tnp-field-col-2">
            <?php
            $fields->select('automated', __('If there are no new products...', 'newsletter'),
                    [
                        '' => 'Show the message below',
                        '1' => 'Do not send the newsletter',
                        '2' => 'Remove the block'
                    ],
                    ['description' => 'Works only on automatic newsletter creation'])
            ?>
            <?php $fields->text('automated_no_contents', 'No products text') ?>
        </div>
    </div>

<?php } ?>


<div class="tnp-field-row">
    <div class="tnp-field-col-3">
        <?php $fields->select_number('max', 'Max', 1, 40) ?>
    </div>
    <div class="tnp-field-col-3">
        <?php $fields->yesno('show_price', 'Price'); ?>
    </div>
    <div class="tnp-field-col-3">
        <?php $fields->yesno('show_excerpt', 'Excerpt'); ?>
    </div>
</div>

<div class="tnp-field-row">
    <div class="tnp-field-col-2">
        <?php $fields->select_number('columns', 'Columns', 1, 4) ?>
    </div>
    <div class="tnp-field-col-2">
        <?php $fields->yesno('responsive', 'Responsive') ?>
    </div>
</div>
<div class="tnp-field-row">
    <div class="tnp-field-col-2">
        <?php $fields->size('image_height', 'Image height'); ?>
    </div>
    <div class="tnp-field-col-2">
        <?php $fields->yesno('image_crop', 'Crop'); ?>
    </div>
</div>


<div class="tnp-field-row">
    <div class="tnp-field-col-3">
        <?php $fields->select('product_button', 'Button', array('' => 'No', 'cart' => 'Add to cart', 'view' => 'View product')); ?>
    </div>
    <div class="tnp-field-col-3">
        <?php $fields->text('product_button_text', 'Label'); ?>
    </div>
    <div class="tnp-field-col-3">
        <?php $fields->color('button_background', 'Color') ?>
    </div>
</div>

<?php $fields->language(); ?>

<div class="tnp-field-row">
    <div class="tnp-field-col-2">
        <?php $fields->yesno('show_only_on_sale', 'Show only on sale products'); ?>
    </div>
    <div class="tnp-field-col-2">
        <?php $fields->text('on_sale_label', 'On sale label'); ?>
    </div>
</div>

<div class="tnp-field-row">
    <div class="tnp-field-col-2">
        <?php $fields->yesno('show_variations', 'List variations on sale'); ?>
    </div>
</div>

<div class="tnp-field-row">
    <div class="tnp-field-col-3">
        <?php $fields->yesno('include_out_of_stock', 'Out of stock'); ?>
    </div>
    <div class="tnp-field-col-3">
        <?php $fields->yesno('include_hidden_products', 'Hidden products'); ?>
    </div>
    <div class="tnp-field-col-3">
        <?php $fields->yesno('show_only_featured', 'Only featured'); ?>
    </div>
</div>

<div class="tnp-field-row">
    <div class="tnp-field-col-2">
        <?php $fields->terms('product_cat', 'Categories', ['name' => 'categories']); ?>
    </div>
    <div class="tnp-field-col-2">
        <?php $fields->text('tags', 'Tags', ['description' => 'comma separated']); ?>
    </div>
</div>

<?php $fields->_open(); ?>
<?php $fields->_label('Products'); ?>
<select name="options[ids][]" data-security="<?php echo wp_create_nonce('search-products'); ?>" multiple class="tnp-product-search" style="width: 100%">
    <?php
    foreach ($ids as $id) {
        $product = wc_get_product($id);
        if ($product) {
            echo '<option value="', esc_attr($id), '" selected>', esc_html($product->get_name()), '</option>';
        }
    }
    ?>
</select>
<?php $fields->_close(); ?>



<?php $fields->font('title_font', __('Title font', 'newsletter'), ['family_default' => true, 'size_default' => true, 'weight_default' => true]) ?>
<?php $fields->font('font', __('Excerpt font', 'newsletter'), ['family_default' => true, 'size_default' => true, 'weight_default' => true]) ?>
<?php $fields->font('price_font', __('Price font', 'newsletter'), ['family_default' => true, 'size_default' => true, 'weight_default' => true]) ?>

<?php $fields->block_commons() ?>

<script>
    // FIX for automatic updade button text on button type change
    (function autoUpdateButtonText() {
        var productButtonEl = document.getElementById('options-product_button');
        if (productButtonEl) {
            productButtonEl.addEventListener('change', function (e) {
                var buttonType = e.target.value;
                var buttonTextInput = document.getElementById('options-product_button_text');
                if (buttonType === 'cart') {
                    buttonTextInput.value = 'Add to cart';
                }
                if (buttonType === 'view') {
                    buttonTextInput.value = 'View product';
                }
            });
        }
    })();

    // products select2
    (function ($) {
        $(function () {
            $('.tnp-product-search').select2({ajax: {url: ajaxurl, data: function (params) {
                        return {term: params.term, action: 'woocommerce_json_search_products_and_variations', security: $(this).attr('data-security'), };
                    }, processResults: function (data) {
                        var terms = [];
                        if (data) {
                            $.each(data, function (id, text) {
                                terms.push({id: id, text: text});
                            });
                        }
                        return {results: terms};
                    }, cache: true}, placeholder: 'Search...'});
        });
    })(jQuery)

</script>
