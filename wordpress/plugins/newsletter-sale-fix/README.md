# Newsletter – WooCommerce Sale Fix

Eigenes Plugin, das den Produktblock „WooCommerce products“ des Newsletter-Addons ersetzt.
Ein Update des Addons überschreibt es nicht. Grundlage ist der Block aus der
Vorabfassung 2.0.2 des Herstellers (Support-Ticket 352046).

## Verhalten mit „Show only on sale products“
- Nur Artikel, die beim Erzeugen des Newsletters reduziert sind (Angebotszeitraum wird selbst geprüft,
  unabhängig von WP-Cron).
- Variable Artikel: je reduzierte Variante eine Zeile mit Attribut, altem und neuem Preis
  (abschaltbar mit „List variations on sale“). Nicht reduzierte Varianten fehlen.
- Ausverkaufte Artikel und Varianten fehlen, solange „Out of stock“ auf „No“ steht.

Für wöchentliche Angebots-Newsletter im Block „Do not check for new products“ wählen, sonst
erscheinen nur Artikel, die seit dem letzten Newsletter neu angelegt wurden.

## Einspielen
ZIP des Ordners `newsletter-sale-fix` unter Plugins → Installieren → Plugin hochladen, aktivieren.
Das Addon „Newsletter - WooCommerce“ bleibt aktiv. Zurück zum Original: dieses Plugin deaktivieren.

## Nach Updates
Geprüft mit Newsletter 9.6.2. Ändert sich im Newsletter-Plugin, wie Blöcke geladen werden, kann der
Block des Addons wieder greifen: nach größeren Updates eine Vorschau ansehen. Korrekturen des
Herstellers am Block kommen nicht an, solange dieses Plugin aktiv ist.
