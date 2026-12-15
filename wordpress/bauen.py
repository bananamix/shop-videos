"""Erzeugt die MU-Plugins der übrigen Shops aus wordpress/mu-plugins/elvesideas-produktvideo.php.

Aufruf: python3 wordpress/bauen.py. Nur das elvesideas-Plugin wird von Hand bearbeitet; die Kopien unterscheiden sich
nur im Präfix (Funktionen, Konstanten, Fähigkeit `<shop>_produktvideo`, REST-Namensraum `<shop>/v1`).
tests/test_produktvideo.py prüft, dass die Kopien aktuell sind, und lässt den PHP-Test für jede laufen.
"""
from __future__ import annotations

import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
QUELLE = HIER / "mu-plugins" / "elvesideas-produktvideo.php"
SHOPS = ("elfenidee",)


def fuer_shop(text: str, shop: str) -> str:
    kopf = (f" * Erzeugt aus elvesideas-produktvideo.php mit wordpress/bauen.py; nicht von Hand ändern.\n")
    text = text.replace("elvesideas", shop).replace("ELVESIDEAS", shop.upper())
    return text.replace(" * Version:", kopf + " * Version:", 1)


def bauen() -> dict[str, str]:
    q = QUELLE.read_text(encoding="utf-8")
    return {f"{s}-produktvideo.php": fuer_shop(q, s) for s in SHOPS}


def main() -> int:
    for name, inhalt in bauen().items():
        (HIER / "mu-plugins" / name).write_text(inhalt, encoding="utf-8")
        print("gebaut:", HIER / "mu-plugins" / name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
