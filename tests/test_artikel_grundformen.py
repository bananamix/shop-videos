"""Die Zuordnung der Grundformen (stil/elvesideas/artikel_grundformen.yml) ist vollständig und gültig."""
import unittest
from pathlib import Path

import yaml

from renderer.varianten import ERLAUBT

STIL = Path(__file__).resolve().parent.parent / "stil" / "elvesideas"


class ArtikelGrundformen(unittest.TestCase):
    def test_alle_artikel_mit_gueltiger_form(self):
        formen = yaml.safe_load((STIL / "artikel_grundformen.yml").read_text(encoding="utf-8"))
        artikel = yaml.safe_load((STIL / "artikel_varianten.yml").read_text(encoding="utf-8"))
        self.assertEqual(set(formen), set(artikel))
        self.assertEqual(len(formen), 107)
        self.assertLessEqual(set(formen.values()), ERLAUBT["form"])
        for form in ("karten", "rahmen", "kamerafahrt"):
            self.assertGreaterEqual(list(formen.values()).count(form), 30)


if __name__ == "__main__":
    unittest.main()


class FestePruefung(unittest.TestCase):
    def test_grundform_fest(self):
        from renderer.varianten import grundform_fest
        self.assertEqual(grundform_fest(STIL, "doodled-hiking-boots"), "rahmen")
        self.assertEqual(grundform_fest(STIL, "solid-hiking-boots"), "kamerafahrt")
        self.assertIsNone(grundform_fest(STIL, "gibt-es-nicht"))
