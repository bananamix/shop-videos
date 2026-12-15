"""Tests für die Zuordnungsliste. Aufruf: python -m unittest discover -s tests"""
import json
import tempfile
import unittest
from pathlib import Path

from renderer import zuordnung

NUMMERN = {"5432": "vegetable-set1", "760": "chick", "760-S": "chick", "760-M": "chick", "999": "ohne-bilder"}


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
        self.assertEqual(erg["artikel"]["vegetable-set1"]["bilder"], ["2023/5432 Gemüse/IMG_001.jpg"])
        self.assertEqual(erg["artikel"]["vegetable-set1"]["videos"], ["2023/5432 Gemüse/clip.mp4"])

    def test_bericht_nennt_artikel_mit_video(self):
        datei(self.w, "2023/5432 Gemüse/clip.mp4", b"v")
        datei(self.w, "2023/760/a.jpg", b"a")
        erg = zuordnung.zuordnen(self.w, NUMMERN)
        text = zuordnung.bericht(erg, NUMMERN, [])
        self.assertIn("Artikel mit mindestens einem Video: 1", text)
        self.assertIn("vegetable-set1: 2023/5432 Gemüse/clip.mp4", text)

    def test_sammel_zip_zaehlt_nicht(self):
        import zipfile
        ordner = self.w / "2017/5432-Set"
        ordner.mkdir(parents=True)
        with zipfile.ZipFile(ordner / "5432-set-small.zip", "w") as z:          # nur ZIPs darin, aber die größte
            z.writestr("a.zip", b"x" * 5000)
            z.writestr("b.zip", b"y" * 5000)
        with zipfile.ZipFile(ordner / "5432-Set.zip", "w") as z:
            z.writestr("a.dst", b"d")
        liste = {"stickdateien": {"vegetable-set1": ["2017/5432-Set/5432-set-small.zip", "2017/5432-Set/5432-Set.zip"]},
                 "artikel": {"vegetable-set1": {"nummern": ["5432"]}}}
        self.assertTrue(zuordnung.ist_sammel_zip(ordner / "5432-set-small.zip"))
        self.assertFalse(zuordnung.ist_sammel_zip(ordner / "5432-Set.zip"))
        self.assertEqual(zuordnung.gewaehlte_zip(liste, "vegetable-set1", self.w), "2017/5432-Set/5432-Set.zip")

    def test_feste_zip_gilt_vor_der_regel(self):
        import zipfile
        for rel, inhalt in (("2024/5731-Kueken/5732-chick-medium.zip", b"k"), ("2024/5732-Hase/5732-Hase.zip", b"h" * 9000)):
            (self.w / rel).parent.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(self.w / rel, "w") as z:
                z.writestr("a.vp3", inhalt)
        liste = {"stickdateien": {"chick": ["2024/5731-Kueken/5732-chick-medium.zip", "2024/5732-Hase/5732-Hase.zip"]},
                 "artikel": {"chick": {"nummern": ["5728", "5732"]}}}
        # die Namensprobe (seit 14.12.2026) nimmt die ZIP, deren Pfad zum Slug passt, nicht die größere des Hasen
        self.assertEqual(zuordnung.gewaehlte_zip(liste, "chick", self.w), "2024/5731-Kueken/5732-chick-medium.zip")
        self.assertEqual(zuordnung.waehle_zip(liste["stickdateien"]["chick"], ["5728", "5732"], self.w),
                         "2024/5732-Hase/5732-Hase.zip")                       # ohne Slug: die größere
        self.assertEqual(zuordnung.gewaehlte_zip(liste, "chick", self.w, "2024/5732-Hase/5732-Hase.zip"),
                         "2024/5732-Hase/5732-Hase.zip")                       # stick_zip gilt vor allem
        with self.assertRaises(ValueError):
            zuordnung.gewaehlte_zip(liste, "chick", self.w, "2024/gibt-es-nicht.zip")

    def test_zip_mit_garnfarben_vor_groesserer_nur_dst(self):
        import zipfile
        ordner = self.w / "2018/5432-Vogel"
        ordner.mkdir(parents=True)
        with zipfile.ZipFile(ordner / "5432-Vogel-W6hochk.zip", "w") as z:
            z.writestr("5432-Vogel-W6hochk.DST", b"d" * 9000)
        with zipfile.ZipFile(ordner / "5432-Vogel.zip", "w") as z:
            z.writestr("5432-Vogel.vp3", b"v")
        liste = {"stickdateien": {"vegetable-set1": ["2018/5432-Vogel/5432-Vogel-W6hochk.zip", "2018/5432-Vogel/5432-Vogel.zip"]},
                 "artikel": {"vegetable-set1": {"nummern": ["5432"]}}}
        self.assertEqual(zuordnung.gewaehlte_zip(liste, "vegetable-set1", self.w), "2018/5432-Vogel/5432-Vogel.zip")

    def test_doppelte_nach_pruefsumme_nicht_nach_name(self):
        datei(self.w, "2023/760/a.jpg", b"gleich")
        datei(self.w, "2023/760/b_kopie.jpg", b"gleich")
        datei(self.w, "2023/760/c.jpg", b"anders")
        erg = zuordnung.zuordnen(self.w, NUMMERN)
        self.assertEqual(erg["artikel"]["chick"]["bilder"], ["2023/760/a.jpg", "2023/760/c.jpg"])
        self.assertEqual(len(erg["doppelte"]), 1)

    def test_nummer_nur_als_ganzes_stueck(self):
        datei(self.w, "2023/54321/a.jpg")
        erg = zuordnung.zuordnen(self.w, NUMMERN)
        self.assertEqual(erg["artikel"], {})
        self.assertEqual(erg["ordner_ohne_artikel"], ["2023/54321"])

    def test_artikel_ohne_originale_und_dateiname_widerspruch(self):
        datei(self.w, "2024/760/5432_foto.jpg")
        erg = zuordnung.zuordnen(self.w, NUMMERN)
        self.assertEqual(erg["artikel_ohne_originale"], ["ohne-bilder", "vegetable-set1"])
        self.assertEqual(len(erg["widerspruch_dateiname"]), 1)

    def test_nichts_wird_veraendert(self):
        datei(self.w, "2023/760/a.jpg", b"gleich")
        datei(self.w, "2023/760/b.jpg", b"gleich")
        vorher = sorted(p.as_posix() for p in self.w.rglob("*"))
        zuordnung.zuordnen(self.w, NUMMERN)
        self.assertEqual(vorher, sorted(p.as_posix() for p in self.w.rglob("*")))

    def test_variantenordner_gehoeren_zum_selben_artikel(self):
        datei(self.w, "2023/760-S/a.jpg", b"1")
        datei(self.w, "2023/760-M/b.jpg", b"2")
        erg = zuordnung.zuordnen(self.w, NUMMERN)
        self.assertEqual(len(erg["artikel"]["chick"]["bilder"]), 2)
        self.assertEqual(erg["mehrdeutig"], [])

    def test_varianten_liste_der_store_api_nach_parent(self):
        datei(self.w, "a/produkt.json", json.dumps({"id": 18548, "slug": "a", "sku": ""}).encode())
        varianten = [{"id": 18560, "sku": "5555", "parent": 18548}, {"id": 1, "sku": "9", "parent": 77}]
        nummern, ohne = zuordnung.artikelnummern(self.w, varianten)
        self.assertEqual(nummern, {"5555": "a"})
        self.assertEqual(ohne, [])

    def test_nummern_aus_produkt_json_sku_varianten_sonst_id(self):
        artikel = {"a": {"id": 1, "sku": "5432"},
                   "b": {"id": 2, "sku": "", "variations": [{"id": 5, "sku": "760-S"}, {"id": 6, "sku": "760-M"}]},
                   "c": {"id": 3, "sku": "", "variations": [{"id": 7, "sku": ""}]}}
        for slug, daten in artikel.items():
            datei(self.w, f"{slug}/produkt.json", json.dumps({**daten, "slug": slug}).encode())
        nummern, ohne = zuordnung.artikelnummern(self.w)
        self.assertEqual(nummern, {"5432": "a", "760-S": "b", "760-M": "b", "3": "c"})
        self.assertEqual(ohne, ["c"])


    def test_jahresordner_mit_praefix_und_zips_je_artikel(self):
        datei(self.w, "Elfenidee-Shop-2023/5432-Gemuese/a.jpg", b"a")
        datei(self.w, "Elfenidee-Shop-2023/5432-Gemuese/5432-Gemuese.zip", b"z1")
        datei(self.w, "Elfenidee-Shop-2023/5432-Gemuese/5432-Gemuese (2).ZIP", b"z2")
        datei(self.w, "Elfenidee-Shop-2023/760-Chick/b.jpg", b"b")
        datei(self.w, "Elfenidee-Shop-2023/9999-unbekannt/x.zip", b"u")
        erg = zuordnung.zuordnen(self.w, NUMMERN)
        self.assertEqual(erg["artikel"]["vegetable-set1"]["bilder"], ["Elfenidee-Shop-2023/5432-Gemuese/a.jpg"])
        self.assertEqual(sorted(erg["stickdateien"]), ["vegetable-set1"])
        self.assertEqual(len(erg["stickdateien"]["vegetable-set1"]), 2)
        text = zuordnung.bericht(erg, NUMMERN, [])
        self.assertIn("Artikel mit Stickdatei-ZIP (für die Sticksimulation): 1", text)
        self.assertIn("Artikel mit mehreren ZIPs", text)

    def test_zip_auswahl_nummer_im_namen_keine_kopie_groesste(self):
        w = self.w
        datei(w, "2023/5432-Gemuese/5432-Gemuese-klein.zip", b"1" * 10)
        datei(w, "2023/5432-Gemuese/5432-Gemuese-gross.zip", b"1" * 50)
        datei(w, "2023/5432-Gemuese/5432-Gemuese-gross (2).zip", b"1" * 90)      # Kopie, größer, aber ausgeschlossen
        datei(w, "2023/5432-Gemuese/Anleitung.zip", b"1" * 99)                     # keine Artikelnummer im Namen
        erg = zuordnung.zuordnen(w, NUMMERN)
        self.assertEqual(erg["stickdatei_wahl"]["vegetable-set1"], "2023/5432-Gemuese/5432-Gemuese-gross.zip")
        text = zuordnung.bericht(erg, NUMMERN, [])
        self.assertIn("gewählt 2023/5432-Gemuese/5432-Gemuese-gross.zip", text)

    def test_zip_auswahl_rueckfaelle_und_gleiche_groesse(self):
        w = self.w
        datei(w, "2023/760-Chick/ohne-nummer-a.zip", b"1" * 20)        # keine Nummer im Namen: alle zählen
        datei(w, "2023/760-Chick/ohne-nummer-b.zip", b"1" * 20)        # gleich groß: Pfad entscheidet
        datei(w, "2023/5432-Gemuese/5432 Kopie.zip", b"1" * 5)         # nur eine Kopie: bleibt als Rückfall
        erg = zuordnung.zuordnen(w, NUMMERN)
        self.assertEqual(erg["stickdatei_wahl"]["chick"], "2023/760-Chick/ohne-nummer-a.zip")
        self.assertEqual(erg["stickdatei_wahl"]["vegetable-set1"], "2023/5432-Gemuese/5432 Kopie.zip")

    def test_zip_auswahl_einzelne_zip_und_kopie_muster(self):
        for name in ("x (2)", "x - Kopie", "x_copy", "x Kopie 2", "x copy 3"):
            self.assertTrue(zuordnung.KOPIE.search(name), name)
        for name in ("x", "x2", "5488-Kritzelvogel-Chor18x30", "x (alt) neu"):
            self.assertFalse(zuordnung.KOPIE.search(name), name)

    def test_artikelordner_mit_jahreszahl_am_ende_ist_kein_jahresordner(self):
        datei(self.w, "Elfenidee-Shop-2017/760-Chick-Ostern-2030/a.jpg", b"a")
        datei(self.w, "Elfenidee-Shop-2017/760-Chick-Ostern-2030/760-Chick.zip", b"z")
        erg = zuordnung.zuordnen(self.w, NUMMERN)
        self.assertEqual(erg["artikel"]["chick"]["bilder"], ["Elfenidee-Shop-2017/760-Chick-Ostern-2030/a.jpg"])
        self.assertEqual(erg["dateien_ohne_ordner"], [])
        self.assertIn("chick", erg["stickdateien"])
        for name in ("2016", "elfenidee-shop-2023", "Elfenidee-Shop-1999"):
            self.assertTrue(zuordnung.JAHR.match(name), name)
        for name in ("6029-KBOsterei-Appli-2030", "Ostern-2019", "5237-Herzspiel2020", "Shop-2017"):
            self.assertFalse(zuordnung.JAHR.match(name), name)

    def test_basisnummer_aus_varianten_sku_und_eindeutigkeit(self):
        art = self.w / "artikel"
        for slug, pid, skus in (("jam", 1, ["5435-20", "5582-19"]), ("a", 2, ["9000-01"]), ("b", 3, ["9000-02"])):
            datei(art, f"{slug}/produkt.json",
                  json.dumps({"id": pid, "slug": slug, "sku": "", "variations": [{"sku": k} for k in skus]}).encode())
        nummern, _ = zuordnung.artikelnummern(art)
        self.assertEqual(nummern["5435"], "jam")
        self.assertEqual(nummern["5582"], "jam")
        self.assertNotIn("9000", nummern)            # gehört zu zwei Artikeln: nicht raten
        datei(self.w, "Elfenidee-Shop-2021/5582-Obstkringel-Set2/a.jpg", b"a")
        erg = zuordnung.zuordnen(self.w, nummern)
        self.assertEqual(erg["artikel"]["jam"]["bilder"], ["Elfenidee-Shop-2021/5582-Obstkringel-Set2/a.jpg"])

    def test_zip_name_mit_nummer_geht_vor_dem_ordner(self):
        datei(self.w, "Elfenidee-Shop-2024/760-Chick/a.jpg", b"a")
        datei(self.w, "Elfenidee-Shop-2024/760-Chick/5432-Gemuese.zip", b"zz")     # Name nennt anderen Artikel
        datei(self.w, "Elfenidee-Shop-2024/760-Chick/760-Chick.zip", b"z")
        erg = zuordnung.zuordnen(self.w, NUMMERN)
        self.assertEqual(erg["stickdateien"]["vegetable-set1"], ["Elfenidee-Shop-2024/760-Chick/5432-Gemuese.zip"])
        self.assertEqual(erg["stickdateien"]["chick"], ["Elfenidee-Shop-2024/760-Chick/760-Chick.zip"])

if __name__ == "__main__":
    unittest.main()
