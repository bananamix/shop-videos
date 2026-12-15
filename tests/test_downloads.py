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
            self.assertEqual(erg["wahl"]["buch-offen-1010"], "2018/5249-Buch-offen-1010/5249-Buch-offen1010.zip")
            self.assertEqual(len(erg["nicht_gefunden"]), 1)
            self.assertEqual(len(erg["mehrdeutig"]), 1)            # gleiche Datei zweimal: eine Kopie gewählt
            self.assertIn(erg["wahl"]["zwei"], ("2017/a/Doppelt.zip", "2019/b/doppelt.zip"))
            self.assertEqual(erg["ohne_datei"], ["ohne"])
            self.assertEqual(len(erg["anders_als_regel"]), 1)
            erg = zuordnen(export, o, dict(liste, stickdateien={"zwei": ["2019/b/doppelt.zip"]}))
            self.assertEqual(erg["wahl"]["zwei"], "2019/b/doppelt.zip")

    def test_wordpress_zusatz_und_beste_kopie(self):
        from renderer.downloads import ohne_zusatz
        self.assertEqual(ohne_zusatz("5222-Lace-3D-ElfensternSet1010-jzwpdj.zip"), "5222-lace-3d-elfensternset1010.zip")
        self.assertEqual(ohne_zusatz("5800-Kawaii-Hund-13x18-1.zip"), "5800-kawaii-hund-13x18.zip")
        self.assertEqual(ohne_zusatz("5417-SchmetterlingSet-2019.zip"), "5417-schmetterlingset-2019.zip")
        with tempfile.TemporaryDirectory() as tmp:
            o = Path(tmp)
            for rel in ("S-2017/5222-Lace/5222-Lace-Set1010.zip",
                        "S-2019/5465-Ernte (ALT!! Neu=5749)/5465-Herbst.zip", "S-2024/5749-Herbst/5465-Herbst.zip"):
                (o / rel).parent.mkdir(parents=True, exist_ok=True)
                (o / rel).write_bytes(b"x")
            erg = zuordnen([{"slug": "lace", "dateien": ["5222-Lace-Set1010-jzwpdj.zip"]},
                            {"slug": "herbst", "dateien": ["5465-Herbst.zip"]},
                            {"slug": "muster", "dateien": ["Schnittmuster.pdf"]}], o)
            self.assertEqual(erg["wahl"], {"lace": "S-2017/5222-Lace/5222-Lace-Set1010.zip",
                                           "herbst": "S-2024/5749-Herbst/5465-Herbst.zip", "muster": None})
            self.assertEqual(len(erg["ohne_zusatz"]), 1)
            self.assertEqual(len(erg["keine_zip"]), 1)

    def test_download_wahl_vor_regel(self):
        import json
        from renderer.zuordnung import gewaehlte_zip, liste_laden
        with tempfile.TemporaryDirectory() as tmp:
            o = Path(tmp) / "orig"
            for rel in ("a/5249-Buch-offen1010.zip", "b/5249-Bitcoin-Set.zip"):
                (o / rel).parent.mkdir(parents=True, exist_ok=True)
                (o / rel).write_bytes(b"x")
            zo = Path(tmp) / "zo"
            zo.mkdir()
            (zo / "liste.json").write_text(json.dumps({"stickdateien": {"buch": ["b/5249-Bitcoin-Set.zip"]}}))
            self.assertEqual(gewaehlte_zip(liste_laden(zo / "liste.json"), "buch", o), "b/5249-Bitcoin-Set.zip")
            (zo / "download-wahl.json").write_text(json.dumps({"buch": "a/5249-Buch-offen1010.zip"}))
            liste = liste_laden(zo / "liste.json")
            self.assertEqual(gewaehlte_zip(liste, "buch", o), "a/5249-Buch-offen1010.zip")
            self.assertEqual(gewaehlte_zip(liste, "buch", o, "b/5249-Bitcoin-Set.zip"), "b/5249-Bitcoin-Set.zip")
            from renderer.zuordnung import kein_video
            liste["download_wahl"]["muster"] = None
            liste["stickdateien"]["muster"] = ["b/5249-Bitcoin-Set.zip"]
            self.assertTrue(kein_video(liste, "muster"))
            self.assertIsNone(gewaehlte_zip(liste, "muster", o))


if __name__ == "__main__":
    unittest.main()


class NummerVorZugabeTest(unittest.TestCase):
    def test_nummerierte_datei_vor_zugabe(self):
        from renderer.downloads import datei_waehlen
        e = {"sku": "5120", "typ": "simple", "dateien": ["5120-LagodiGarda1318.zip", "Urlaubsmotive-Mini.zip"]}
        self.assertEqual(datei_waehlen(e)[0], "5120-LagodiGarda1318.zip")
        fussball = {"sku": "5306", "dateien": ["5306-Kritzelvogel-Jubel1318.zip", "5305-Kritzelvogel-Jubel1010.zip"]}
        self.assertEqual(datei_waehlen(fussball)[0], "5305-Kritzelvogel-Jubel1010.zip")
        gleich = {"sku": "5321", "dateien": ["5318-Meerschnecke-Art1010.zip", "5321-Seestern-Art1010.zip"]}
        self.assertEqual(datei_waehlen(gleich)[0], "5318-Meerschnecke-Art1010.zip")   # gleiche Größe: erste wie bisher
        ohne = {"sku": "", "dateien": ["a-1318.zip", "b-1010.zip"]}
        self.assertEqual(datei_waehlen(ohne)[0], "b-1010.zip")

