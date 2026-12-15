"""Tests für die Herkunftsprobe (renderer.namen). Aufruf: python -m unittest discover -s tests"""
import unittest

from renderer.namen import eigene_pfade, fremd, fremde, nach_namen, passt, woerter

BUCH = "Elfenidee-Shop-2018/5249-Buch-offen-1010/5249-Buch-offen1010.zip"
BITCOIN = "Elfenidee-Shop-2018/6044-SA-Bitcoin1010/5249-BitcoinSet1010/Bitcoin-Set.zip"


class TestNamen(unittest.TestCase):
    def test_fremde_nummer_im_pfad(self):
        self.assertIsNone(fremd(BUCH, ["5249"]))
        self.assertIn("6044", fremd(BITCOIN, ["5249"]))
        self.assertIsNone(fremd(BITCOIN, []))                                  # ohne Nummern keine Aussage
        self.assertIsNone(fremd("2024/5786-Sternenbaum-13x18/5785-Stern/a.jpg", ["5785", "5786-2"]))
        # fremde Nummer, aber der Name passt: bleibt (Küken-ZIP im Ordner 5731)
        self.assertIsNone(fremd("2024/5731-Kueken/5732-chick-medium.zip", ["5732"], "chick"))
        self.assertIn("6044", fremd(BITCOIN, ["5249"], "buch-offen-1010"))

    def test_anders_benannte_eigene_ordner_bleiben(self):
        pfade = ["Elfenidee-Shop-2023/5699-Happy-WoWa-13x18/a.jpg", "Elfenidee-Shop-2023/5701-Wohnwagen/b.jpg"]
        self.assertEqual(eigene_pfade(pfade, ["5699", "5701"]), pfade)

    def test_alt_nur_wenn_anderes_bleibt(self):
        alt = "Elfenidee-Shop-2019/5463-Erntedank-16x26 (ALT!! Neu=5747)/a.jpg"
        neu = "Elfenidee-Shop-2024/5747-Erntedank/b.jpg"
        self.assertEqual(fremde([alt, neu], ["5463", "5747"]), {alt})
        self.assertEqual(eigene_pfade([alt], ["5463"]), [alt])
        self.assertEqual(eigene_pfade([BUCH, BITCOIN], ["5249"]), [BUCH])
        self.assertEqual(eigene_pfade([BITCOIN], ["5249"]), [])               # fremde Nummer fällt immer weg

    def test_name_nur_hinweis(self):
        self.assertTrue(passt(BUCH, "buch-offen-1010"))
        self.assertFalse(passt(BITCOIN, "buch-offen-1010"))
        self.assertTrue(passt("2022/5666-Happy-Christbaeume-13x18/a.jpg", "elfenkritzeleien-christbaeumchen"))
        self.assertTrue(passt("2020/5532-HerbstblattRanke-2030/a.zip", "herbstgluehen"))
        self.assertTrue(passt("2020/5700-Apfelblüte/a.jpg", "apfelbluete-1318"))
        self.assertEqual(woerter("Elfenidee-Shop-Stickdateien-13x18"), [])
        self.assertEqual(nach_namen([BITCOIN, BUCH], "buch-offen-1010"), [BUCH, BITCOIN])   # Vorrang, nichts fällt weg


if __name__ == "__main__":
    unittest.main()
