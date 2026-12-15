import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from shop_luecken import nummern_von_namen  # noqa: E402


class Nummern(unittest.TestCase):
    def test_ordner_dateien_unternummer(self):
        erg = nummern_von_namen(["5786-Sternenbaum-13x18", "5785-Sternenbaum-10x10.zip", "5785 Christbaum Sterne nah02.jpg",
                                 "5250-01-Kritzelvogel-Kopf-6cm", "5741-Urlaubsinsel-10x10-2024", "Notizen.txt"])
        self.assertEqual(erg, {"5786", "5785", "5250", "5250-01", "5741"})


if __name__ == "__main__":
    unittest.main()
