import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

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


class TestUmsatz(unittest.TestCase):
    def test_motivschluessel(self):
        self.assertEqual(boardseite.motivschluessel("Herbstfreude Stickdatei 13 x 18 cm"),
                         boardseite.motivschluessel("Herbstfreude Stickdatei 10 x 10 cm"))
        self.assertEqual(boardseite.motivschluessel("Stickdatei Hase Konrad 1318"),
                         boardseite.motivschluessel("Stickdatei Hase Konrad 1010"))
        self.assertNotEqual(boardseite.motivschluessel("Narzissen 10x10"), boardseite.motivschluessel("Narzissen in Linien 10x10"))

    def test_jahresumsatz(self):
        stand = dt.date(2026, 12, 17)
        self.assertAlmostEqual(boardseite.jahresumsatz(100, "2024-12-17", stand), 50, delta=0.1)
        self.assertEqual(boardseite.jahresumsatz(30, "2026-11-17", stand), 60)    # mindestens ein halbes Jahr

    def test_daten_mit_umsatz(self):
        tsv = Path(tempfile.mkdtemp()) / "u.tsv"
        tsv.write_text("id\tslug\tstatus\tveroeffentlicht\tjahr\terster_verkauf\tmenge\tnetto\n"
                       "1\ta\tpublish\t2024-12-17\t2025\t2025-01-01\t3\t60\n"
                       "1\ta\tpublish\t2024-12-17\t2026\t2026-01-01\t2\t40\n"
                       "2\tb\tpublish\t2024-12-17\t2025\t2025-01-01\t1\t20\n"
                       "3\tc\tpublish\t2026-11-01\t2026\t2026-11-02\t1\t5\n", encoding="utf-8")
        produkte = [produkt(1, "herz-1010", "Herz Stickdatei 10 x 10 cm", ["Tiere"]),
                    produkt(2, "herz-1318", "Herz Stickdatei 13 x 18 cm", ["Tiere"]),
                    produkt(3, "neu", "Neues Motiv", ["Tiere"])]
        d = boardseite.daten(produkte, EINST, boardseite.umsatz_lesen(tsv), dt.date(2026, 12, 17))
        a, b, c = d["artikel"]
        self.assertTrue(d["umsatz"])
        self.assertAlmostEqual(a["u"], 50, delta=0.1)
        self.assertAlmostEqual(a["mu"], 60, delta=0.1)                       # Motiv: beide Größen zusammen
        self.assertEqual((a["doppelt_von"], b["doppelt_von"]), ("", "herz-1010"))
        self.assertEqual((a["rang"], c["rang"]), (1, 2))
        self.assertNotIn("rang", b)
        self.assertTrue(c["neu"])


if __name__ == "__main__":
    unittest.main()
