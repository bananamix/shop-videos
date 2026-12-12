"""Tests für renderer.pruefseite (HTML-Seite zur Prüfung der Motivwahl)."""
import json
import re
import tempfile
import unittest
from pathlib import Path

from renderer import pruefseite

ERG = {
    "huhn": {"motiv": "5432/Chick", "drehen": 90, "gesamt": 0.6, "sicher": True, "zip": "a.zip", "motive": 2,
             "kandidaten": [{"motiv": "5432/Chick", "drehen": 90, "gesamt": 0.6}]},
    "hase": {"motiv": "5433/Ei", "drehen": 0, "gesamt": 0.3, "sicher": False, "grund": "knapp: Hase 90° (0.27)",
             "kandidaten": [{"motiv": "5433/Ei", "drehen": 0}, {"motiv": "5433/Hase", "drehen": 90}]},
    "kaputt": {"zip": "x.zip", "sicher": False, "fehler": "Fehler: kein lesbares Motiv </script>"},
}


class PruefseiteTest(unittest.TestCase):
    def daten(self, html):
        m = re.search(r"const DATEN = (.*?);\nconst SCHLUESSEL", html, re.S)
        return json.loads(m.group(1).replace("<\\/", "</"))

    def test_daten_stehen_unveraendert_in_der_seite_und_brechen_das_script_nicht_ab(self):
        html = pruefseite.seite(ERG, "k1")
        daten = self.daten(html)
        self.assertEqual(daten["hase"]["grund"], ERG["hase"]["grund"])
        self.assertEqual(daten["kaputt"]["fehler"], ERG["kaputt"]["fehler"])
        self.assertEqual(daten["__kennung"], "k1")
        self.assertEqual(html.count("</script>"), 1)             # der Text „</script>“ in den Daten ist entschärft

    def test_aufruf_schreibt_index_html_neben_die_bogen(self):
        with tempfile.TemporaryDirectory() as tmp:
            ordner = Path(tmp)
            (ordner / "motivwahl.json").write_text(json.dumps(ERG))
            self.assertEqual(pruefseite.main([str(ordner)]), 0)
            self.assertIn("bogen/${s}.jpg", (ordner / "index.html").read_text(encoding="utf-8"))
            self.assertEqual(pruefseite.main([]), 2)


if __name__ == "__main__":
    unittest.main()
