"""Tests für die Zuordnungsliste. Aufruf: python -m unittest discover -s tests"""
import json
import tempfile
import unittest
from pathlib import Path

from renderer import zuordnung

NUMMERN = {"5432": "vegetable-set1", "760": "chick", "999": "ohne-bilder"}


def datei(wurzel: Path, pfad: str, inhalt: bytes = b"x") -> None:
    p = wurzel / pfad
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(inhalt)


class TestZuordnung(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.w = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def test_ordner_ist_hauptzuordnung_auch_ohne_nummer_im_dateinamen(self):
        datei(self.w, "2023/5432 Gemüse/IMG_001.jpg", b"a")
        datei(self.w, "2023/5432 Gemüse/clip.mp4", b"v")
        erg = zuordnung.zuordnen(self.w, NUMMERN)
        self.assertEqual(erg["artikel"]["5432"]["bilder"], ["2023/5432 Gemüse/IMG_001.jpg"])
        self.assertEqual(erg["artikel"]["5432"]["videos"], ["2023/5432 Gemüse/clip.mp4"])

    def test_doppelte_nach_pruefsumme_nicht_nach_name(self):
        datei(self.w, "2023/760/a.jpg", b"gleich")
        datei(self.w, "2023/760/b_kopie.jpg", b"gleich")
        datei(self.w, "2023/760/c.jpg", b"anders")
        erg = zuordnung.zuordnen(self.w, NUMMERN)
        self.assertEqual(erg["artikel"]["760"]["bilder"], ["2023/760/a.jpg", "2023/760/c.jpg"])
        self.assertEqual(len(erg["doppelte"]), 1)

    def test_nummer_nur_als_ganzes_stueck(self):
        datei(self.w, "2023/54321/a.jpg")
        erg = zuordnung.zuordnen(self.w, NUMMERN)
        self.assertEqual(erg["artikel"], {})
        self.assertEqual(erg["ordner_ohne_artikel"], ["2023/54321"])

    def test_artikel_ohne_originale_und_dateiname_widerspruch(self):
        datei(self.w, "2024/760/5432_foto.jpg")
        erg = zuordnung.zuordnen(self.w, NUMMERN)
        self.assertEqual(erg["artikel_ohne_originale"], ["5432", "999"])
        self.assertEqual(len(erg["widerspruch_dateiname"]), 1)

    def test_nichts_wird_veraendert(self):
        datei(self.w, "2023/760/a.jpg", b"gleich")
        datei(self.w, "2023/760/b.jpg", b"gleich")
        vorher = sorted(p.as_posix() for p in self.w.rglob("*"))
        zuordnung.zuordnen(self.w, NUMMERN)
        self.assertEqual(vorher, sorted(p.as_posix() for p in self.w.rglob("*")))

    def test_nummern_aus_produkt_json_sku_sonst_id(self):
        for slug, daten in {"a": {"id": 1, "sku": "5432"}, "b": {"id": 2, "sku": ""}}.items():
            datei(self.w, f"{slug}/produkt.json", json.dumps({**daten, "slug": slug}).encode())
        nummern, ohne = zuordnung.artikelnummern(self.w)
        self.assertEqual(nummern, {"5432": "a", "2": "b"})
        self.assertEqual(ohne, ["b"])


if __name__ == "__main__":
    unittest.main()
