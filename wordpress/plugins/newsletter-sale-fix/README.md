# Newsletter – WooCommerce Sale Fix

Erweiterung zum Produktblock „WooCommerce products“ des Newsletter-Addons (Support-Ticket 352046).
Sie enthält keine Kopie des Blocks: Der Originalblock läuft weiter, auch nach Updates. Nur bei
„Show only on sale products“ korrigiert die Erweiterung Artikelauswahl und Preise.

## Verhalten mit „Show only on sale products“
- Nur Artikel, die beim Erzeugen des Newsletters reduziert sind (Angebotszeitraum wird selbst geprüft,
  unabhängig von WP-Cron).
- Variable Artikel: je reduzierte Variante eine Zeile mit Attribut, altem und neuem Preis
  Nicht reduzierte Varianten fehlen.
- Ausverkaufte Artikel und Varianten fehlen, solange „Out of stock“ auf „No“ steht.

Für wöchentliche Angebots-Newsletter im Block „Do not check for new products“ wählen, sonst
erscheinen nur Artikel, die seit dem letzten Newsletter neu angelegt wurden.

## Einspielen
ZIP des Ordners `newsletter-sale-fix` unter Plugins → Installieren → Plugin hochladen, aktivieren.
Das Addon „Newsletter - WooCommerce“ bleibt aktiv. Zurück zum Original: dieses Plugin deaktivieren.

## Nach Updates
Geprüft mit Newsletter 9.6.2 und der Vorabfassung 2.0.2 des Addons. Baut der Hersteller den Block
grundlegend um, kann die Korrektur ausbleiben: nach größeren Updates eine Vorschau ansehen.
"Add to cart" bleibt wie im Original; bei variablen Artikeln besser „View product“ wählen.
