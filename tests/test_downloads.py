"""Tests für die ZIP-Wahl aus den Download-Dateien (renderer.downloads). Aufruf: python -m unittest discover -s tests"""
import tempfile
import unittest
from pathlib import Path

from renderer.downloads import datei_waehlen, flaeche, zuordnen


class TestDownloads(unittest.TestCase):
    def test_flaeche(self):
        self.assertEqual(flaeche(["13 x 18 cm"]), 234)
        self.assertEqual(flaeche(["gefüllt 10x10"]), 100)
        self.assertLess(flaeche(["small"]), flaeche(["medium"]))
        self.assertLess(flaeche(["medium"]), flaeche(["extra large"]))
        self.assertEqual(flaeche(["5249-Buch-offen1010.zip"]), 100)
        self.assertIsNone(flaeche(["Kirsche"]))

    def test_kleinste_variante(self):
        e = {"slug": "x", "varianten": [
            {"id": 1, "attribute": {"pa_stickrahmengroesse": "13 x 18 cm"}, "dateien": ["a-1318.zip"]},
            {"id": 2, "attribute": {"pa_stickrahmengroesse": "10 x 10 cm"}, "dateien": ["a-1010.zip"]},
            {"id": 3, "attribute": {"pa_stickrahmengroesse": "20 x 30 cm"}, "dateien": []}]}
        self.assertEqual(datei_waehlen(e)[0], "a-1010.zip")
        e = {"slug": "y", "varianten": [{"id": 1, "attribute": {"size": "large"}, "dateien": ["L.zip"]},
                                        {"id": 2, "attribute": {"size": "small"}, "dateien": ["S.zip"]}]}
        self.assertEqual(datei_waehlen(e)[0], "S.zip")
        self.assertEqual(datei_waehlen({"slug": "z", "dateien": ["3D-Drachen-Triketra.zip"]}), ("3D-Drachen-Triketra.zip", "Artikel"))
        self.assertEqual(datei_waehlen({"slug": "z", "dateien": []})[0], None)

    def test_zuordnen_nach_dateiname(self):
        with tempfile.TemporaryDirectory() as tmp:
            o = Path(tmp)
            for rel in ("2018/5249-Buch-offen-1010/5249-Buch-offen1010.zip", "2018/6044-SA/5249-Bitcoin/Bitcoin-Set.zip",
                        "2017/a/Doppelt.zip", "2019/b/doppelt.zip"):
                (o / rel).parent.mkdir(parents=True, exist_ok=True)
                (o / rel).write_bytes(b"x")
            export = [{"slug": "buch-offen-1010", "dateien": ["5249-Buch-offen1010.zip"]},
                      {"slug": "fehlt", "dateien": ["gibt-es-nicht.zip"]},
                      {"slug": "zwei", "dateien": ["Doppelt.zip"]},
                      {"slug": "ohne", "dateien": []}]
            liste = {"stickdatei_wahl": {"buch-offen-1010": "2018/6044-SA/5249-Bitcoin/Bitcoin-Set.zip"}}
            erg = zuordnen(export, o, liste)
            self.assertEqual(erg["wahl"], {"buch-offen-1010": "2018/5249-Buch-offen-1010/5249-Buch-offen1010.zip"})
            self.assertEqual(len(erg["nicht_gefunden"]), 1)
            self.assertEqual(len(erg["mehrdeutig"]), 1)
            self.assertEqual(erg["ohne_datei"], ["ohne"])
            self.assertEqual(len(erg["anders_als_regel"]), 1)
            erg = zuordnen(export, o, dict(liste, stickdateien={"zwei": ["2019/b/doppelt.zip"]}))
            self.assertEqual(erg["wahl"]["zwei"], "2019/b/doppelt.zip")


if __name__ == "__main__":
    unittest.main()
