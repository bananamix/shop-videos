# Phase 5: Qualitätsmaßstab und nötige Werkzeuge

Stand: 10.12.2026 · Grundlage: Bildschirmaufnahme von Clemens vom 08.12.2026 (84,8 s, Facebook-Reels des Mitbewerbers Mesamasili, Stickdateien). Zu sehen sind drei Reels im Quadrat-Format: „Sternzeichen“ (zwölf Zeichen in einem Video), „Frohe Ostern“, „Danke“-Collage mit Neujahrsgruß. Die 9:16-Clips am Ende sind verpixelt und nicht beurteilt. Die Tonspur der Aufnahme ist stumm; ob die Reels Musik haben, ist offen.

## Vergleich

| Merkmal | Mitbewerber | Unsere Videos (`renderer/clip.py`) |
|---|---|---|
| Bildmaterial | **Freigestellte Motive** (Stickrahmen mit Stoffrand, ohne Hintergrund), **Polaroid-Karten** mit weißem Rand und Schatten | Foto vollflächig, quadratisch zugeschnitten |
| Hintergrund | Markenvorlage (Creme/Violett, Logo oben links, Schriftzug), Raster aus vielen kleinen Produktbildern („Katalog“); bei der Collage unscharfer Bokeh-Hintergrund | unscharfe Kopie des Fotos, abgedunkelt |
| Bewegung | Motive **poppen auf**, drehen sich leicht und landen schräg (ca. ±5–12°); Karten fliegen gedreht von oben und unten ein; nach etwa 2 s wieder weg | Kamerafahrt über das Foto (Zoom, Schwenk, Detail), Easing `weich()` (Smoothstep) |
| Übergänge | **Kreis-/Spiralwischer** zum Aufdecken, **Unschärfe → scharf**, Ein-/Ausblenden | Blende, Schieben, Wischen, Kreis, Zoom |
| Text | **Schreibschrift** in Markenfarbe, **Buchstabe für Buchstabe getippt**, Name als Schriftzug direkt auf dem Motiv | Inter (serifenlos) im Textband, 0,4 s Einblenden und Hochgleiten |
| Zusatzelemente | Garnrolle mit Etikett als Aufkleber, dauerhaft sichtbare Web-Adresse, Profilzeile | Logo und „Download now“ nur im Abschluss |
| Dramaturgie | Serie oder Stimmung, kaum Produktinfos, ca. 3–4 s je Motiv | ein Artikel: Hook, vier Infozeilen (Maße, Formate, Stiche), Abschluss, fest 15 s |
| Ton | in der Aufnahme nicht erkennbar | Stille (`anullsrc`) |

Fazit: Der Mitbewerber arbeitet mit **mehrschichtigem Motion-Design** (Ebenen, Cutouts, Bewegung je Ebene), wir mit **Foto, Kamerafahrt und Textband**. Unsere Videos sind informativer und für SEO besser, seine emotionaler und markenstärker.

## Nötige Werkzeuge

Alles lässt sich mit dem vorhandenen Stack (Python, Pillow, numpy, ffmpeg) bauen. Neu sind wenige Bausteine:

1. **Freistellen** (Hintergrund entfernen): wichtigster neuer Baustein, ohne ihn kein Aufpoppen und keine Collage. Möglich: `rembg` (nutzt `onnxruntime`, in der Umgebung schon installiert) oder eine Kreiserkennung für Stickrahmen. Das Modell (ca. 170 MB) muss ins Docker-Image, weil der Dienst ohne Netz läuft. **Qualität bei Stickerei auf weißem Stoff ungeprüft.**
2. **Ebenen-Compositor mit Keyframes** (numpy + Pillow): Ebenen mit Position, Drehung, Skalierung, Deckkraft, Schatten über der Zeit. Ersetzt die Logik „ein Foto pro Szene“.
3. **Neue Effekte**: Wischer nach Winkel (Spirale), Unschärfe → scharf, Aufpoppen mit Überschwingen (`weich()` kann das nicht), Polaroid-Rahmen mit Schatten, Tipp-Effekt.
4. **Schreibschrift** unter freier Lizenz (OFL) für Namen und Hook; Pfad im `stil.yml` und im Docker-Image (Paket noch auszusuchen).
5. **Markenvorlage und Assets** als Dateien: Rahmen/Hintergrund-PNG, Aufkleber (z. B. Garnrolle), Logo. Das Produktraster kann der Renderer aus den Katalogbildern selbst bauen.
6. **Musik** (optional): per ffmpeg unterlegen und ausblenden. Nur Titel mit Lizenz; die Meta-Musikbibliothek ist über die API (n8n) nicht nutzbar.

Nicht nötig: After Effects, Premiere, Blender. Einzige echte Alternative wäre Remotion bzw. HTML mit Chromium (viele Effekte gratis, aber deutlich schwereres Image); Entscheidung: bei Python bleiben.

Die Originale aus Phase 5 sind Voraussetzung: Freistellen und Polaroid-Collagen wirken mit den verkleinerten, zugeschnittenen Shop-Bildern deutlich schlechter.

## Nächster Schritt

Prototyp an einem Artikel (Freistellung, Aufpoppen, Polaroid-Karten, Tipp-Text, Schreibschrift), danach Vergleich mit der Aufnahme, erst dann Umbau der Vorlagen. Die Regeln aus `AGENTS.md` bleiben (kein Preis, höchstens 2 Zeilen je Text, sichere Bereiche im Reel).

## Offen

- Qualitätskriterien abnehmen (Clemens): Was am Mitbewerber soll übernommen werden, was nicht?
- Musik: gewünscht, und wenn ja, woher mit Lizenz?
- Welche Schreibschrift passt zu elvesideas?
