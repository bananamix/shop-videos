import json
import tempfile
import unittest
from pathlib import Path

from renderer import pinliste

STIL = {"sprache": "de", "domain": "elfenidee.com", "marke": "Elfenidee", "von": "von"}
EINST = {"standard_board": "Stickdateien", "boards": {"Weihnachten": "Weihnachten", "Tiere": "Tiere"}}


def produkt(i, name, kategorien):
    return {"id": i, "slug": f"a{i}", "name": name, "permalink": f"https://elfenidee.com/a{i}/",
            "short_description": "", "description": "<p>Ein hübsches Motiv.</p>", "images": [], "attributes": [],
            "categories": [{"name": k} for k in kategorien], "tags": [], "prices": {}}


class TestPinliste(unittest.TestCase):
    def setUp(self):
        self.ordner = Path(tempfile.mkdtemp())
        f = self.ordner / "p.json"
        f.write_text(json.dumps([produkt(1, "Stickdatei Rentier", ["Tiere", "Weihnachten"]),
                                 produkt(2, "Stickdatei Fuchs", ["Tiere"]), produkt(3, "Stickdatei Katz & Maus", []),
                                 produkt(1, "doppelt", [])]), encoding="utf-8")
        self.liste = pinliste.pins(pinliste.lade_produkte([f]), STIL, EINST)

    def test_boards_und_doppelte(self):
        self.assertEqual([p["board"] for p in self.liste], ["Weihnachten", "Tiere", "Stickdateien"])
        self.assertTrue(all(not p["fehler"] for p in self.liste))

    def test_auswahl_verteilt_ueber_boards(self):
        self.assertEqual(len({p["board"] for p in pinliste.auswahl(self.liste, 3)}), 3)
        self.assertEqual(len(pinliste.auswahl(self.liste, 10)), 3)

    def test_seite_maskiert(self):
        s = pinliste.seite(self.liste, self.liste, "elfenidee")
        self.assertNotIn("Katz & Maus", s)
        self.assertIn("Katz &amp; Maus", s)


if __name__ == "__main__":
    unittest.main()
