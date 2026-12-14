"""Tests für die Namensprobe (renderer.namen). Aufruf: python -m unittest discover -s tests"""
import unittest

from renderer.namen import fremde, nach_namen, passt, woerter


class TestNamen(unittest.TestCase):
    def test_buch_offen_und_bitcoin(self):
        self.assertTrue(passt("Elfenidee-Shop-2018/5249-Buch-offen-1010/5249-Buch-offen1010.zip", "buch-offen-1010"))
        self.assertFalse(passt("Elfenidee-Shop-2018/6044-SA-Bitcoin1010/5249-BitcoinSet1010/Bitcoin-Set.zip",
                               "buch-offen-1010"))

    def test_zusammengesetzte_woerter_und_umlaute(self):
        self.assertTrue(passt("2019/5600-Christbaumkugeln-Set/foto.jpg", "christbaum-kugeln-set-10-dateien"))
        self.assertTrue(passt("2020/5700-Apfelbluete-13x18/a.jpg", "apfelbluete-1318"))
        self.assertTrue(passt("2020/5700-Apfelblüte/a.jpg", "apfelbluete-1318"))

    def test_jahr_und_allgemeine_woerter_zaehlen_nicht(self):
        self.assertEqual(woerter("Elfenidee-Shop-Stickdateien-13x18"), [])
        self.assertFalse(passt("Elfenidee-Shop-2018/5249-Stickdatei/x.zip", "elfenidee-stickdatei-buch"))

    def test_fremde_nur_wenn_etwas_passt(self):
        pfade = ["2018/5249-Buch-offen-1010/a.jpg", "2018/6044-SA-Bitcoin1010/5249-BitcoinSet1010/b.jpg"]
        self.assertEqual(fremde(pfade, "buch-offen-1010"), {pfade[1]})
        englisch = ["2021/5732-Osterhase/a.jpg", "2021/5732-Kueken/b.jpg"]
        self.assertEqual(nach_namen(englisch, "freshly-hatched-chick"), englisch)   # nichts passt: alles bleibt


if __name__ == "__main__":
    unittest.main()
