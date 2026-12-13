"""Vorschau der fertig gestickten Motive mehrerer Stickdatei-ZIPs auf einem Bogen (zum Vergleichen, z. B. bei falscher ZIP).

Aufruf (im Repo-Ordner): python3 scripts/motivvorschau.py <ausgabe.jpg> <zip> [<zip> …]
Die Ausgabe zeigt bezahlte Motive: nicht ins Repo legen, nur ansehen und löschen.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from renderer.sticksim import Sticksimulation, motive  # noqa: E402

K, KOPF, SPALTEN = 360, 44, 3


def main() -> None:
    ausgabe, zips = Path(sys.argv[1]), [Path(p) for p in sys.argv[2:]]
    try:
        f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15)
    except OSError:
        f = ImageFont.load_default()
    zeilen = (len(zips) + SPALTEN - 1) // SPALTEN
    bogen = Image.new("RGB", (SPALTEN * K, zeilen * (K + KOPF)), "white")
    d = ImageDraw.Draw(bogen)
    for n, z in enumerate(zips):
        x, y = (n % SPALTEN) * K, (n // SPALTEN) * (K + KOPF)
        d.text((x + 4, y + 4), f"{n + 1}  {z.name}", fill="black", font=f)
        try:
            namen = motive(z)
            sim = Sticksimulation(z, Image.new("RGB", (64, 64), "white"), kante=K - 4)
            bogen.paste(sim.bild(1.0, nadel=False), (x + 2, y + KOPF))
            d.text((x + 4, y + 24), f"{len(namen)} Motiv(e)", fill=(90, 90, 90), font=f)
        except Exception as e:  # noqa: BLE001
            d.text((x + 4, y + 24), f"Fehler: {e}"[:48], fill="red", font=f)
    bogen.save(ausgabe, quality=85)
    print(ausgabe, len(zips), "Motive")


if __name__ == "__main__":
    main()
