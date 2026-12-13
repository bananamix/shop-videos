# Einstellungen je Artikel (Server)

Eine Datei `<slug>.yml` je Artikel, gleiche Schlüssel wie `auftrag.yml` (siehe `renderer/render.py`):

```yaml
video: false          # kein Galerie-Video für diesen Artikel
ohne_bilder: [856]    # Bild-IDs nicht verwenden
mit_bilder: [870]     # Bild trotz Datenblatt-Erkennung verwenden
vorlage_galerie: standard
stick_motiv: 5719-Lilly-naeht-13x18/Wolly   # Motiv in der Stickdatei-ZIP (Name wie in renderer.motivwahl)
stick_drehen: 90      # Sticksimulation um 90/180/270 Grad gegen den Uhrzeigersinn drehen
zusatz_drehen: 90     # alle Zusatzfotos um 90/180/270 Grad im Uhrzeigersinn drehen (renderer.medien)
stick_zip: Ordner/Name.zip   # feste ZIP für die Sticksimulation (bei doppelten Artikelnummern in OneDrive), gilt vor der Regel
stick_drehen_plus: 90 # zusätzlich zum Vorschlag der Motivwahl um 90/180/270 Grad drehen (renderer.medien)
video_datei: IMG_3773.MOV   # dieses Originalvideo für den Ausschnitt (renderer.medien --auftraege), statt der Auswahl
video_ausschnitt: false     # keinen Videoausschnitt, Kamerafahrt (mit Nähmaschinenton, wenn --ton angegeben)
grundform: rahmen           # Grundform des Galerie-Videos (karten, rahmen), siehe docs/qualitaet-phase5.md
welt: walnuss               # Farbwelt dazu (hell, anthrazit, nacht, walnuss)
ohne_zusatz: [5432-07.jpg]   # Originalfoto nicht als Zusatzbild verwenden (Dateiname oder Ordnername, siehe renderer.zusatzbilder)
```

`stick_motiv` und `stick_drehen` überschreiben den Vorschlag von `renderer.motivwahl` (Sticksimulation, Phase 5); die Werte oben sind nur ein Beispiel.

Eine Änderung hier ändert den Fingerabdruck des Artikels: nach dem nächsten Image-Build wird er neu gerendert.
