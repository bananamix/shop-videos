import json
import unittest

from renderer import boardseite
from renderer.daten import Produkt

EINST = {"standard_board": "Stickdateien", "boards": {"Weihnachten": "Weihnachten", "Tiere": "Tiere"},
         "artikel": {"fuchs": "Herbst"}}


def produkt(i, slug, name, kategorien):
    return Produkt.aus_store_api({"id": i, "slug": slug, "name": name, "permalink": f"https://x/{slug}/",
                                  "description": "", "short_description": "", "attributes": [], "tags": [],
                                  "categories": [{"name": k} for k in kategorien],
                                  "images": [{"id": i, "src": "s.jpg", "thumbnail": "t.jpg"}]})


class TestBoardseite(unittest.TestCase):
    def setUp(self):
        self.d = boardseite.daten([produkt(1, "rentier", "Rentier", ["Tiere", "Weihnachten", "10 x 10 cm Rahmen"]),
                                   produkt(2, "fuchs", "Fuchs</script><script>alert(1)", ["Tiere"])], EINST)

    def test_daten(self):
        a, b = self.d["artikel"]
        self.assertEqual((a["board"], a["regel"], a["bild"]), ("Weihnachten", "Weihnachten", "t.jpg"))
        self.assertEqual(a["kat"], ["Tiere", "Weihnachten"])          # Rahmengröße ausgeblendet
        self.assertEqual((b["board"], b["regel"]), ("Herbst", "Tiere"))
        self.assertEqual(self.d["boards"], ["Weihnachten", "Tiere", "Stickdateien"])

    def test_seite_ohne_skript_ausbruch(self):
        self.d["artikel"][1]["name"] = "Fuchs</script><script>alert(1)"
        s = boardseite.seite(self.d, "elfenidee")
        self.assertEqual(s.count("</script>"), 2)
        daten = s.split('type="application/json">')[1].split("</script>")[0]
        self.assertEqual(json.loads(daten)["artikel"][1]["name"], "Fuchs</script><script>alert(1)")


if __name__ == "__main__":
    unittest.main()
