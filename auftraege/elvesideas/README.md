# Einstellungen je Artikel (Server)

Eine Datei `<slug>.yml` je Artikel, gleiche Schlüssel wie `auftrag.yml` (siehe `renderer/render.py`):

```yaml
video: false          # kein Galerie-Video für diesen Artikel
ohne_bilder: [856]    # Bild-IDs nicht verwenden
mit_bilder: [870]     # Bild trotz Datenblatt-Erkennung verwenden
vorlage_galerie: standard
```

Eine Änderung hier ändert den Fingerabdruck des Artikels: nach dem nächsten Image-Build wird er neu gerendert.
