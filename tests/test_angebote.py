import unittest

from renderer.angebote import Angebot, auswahl, prozent_rabatt, signatur, umbrechen
from renderer.daten import Produkt


def produkt(slug: str, normal: int, angebot: int | None, gratis: bool = False) -> Produkt:
    return Produkt.aus_store_api({
        "id": abs(hash(slug)) % 10**6, "name": slug, "slug": slug, "permalink": "", "images": [],
        "on_sale": angebot is not None,
        "prices": {"regular_price": str(normal), "sale_price": str(angebot if angebot is not None else normal)},
        "categories": [{"name": "free embroidery"}] if gratis else [],
    })


class Wochenangebote(unittest.TestCase):
    def test_prozent_abgerundet(self):
        self.assertEqual(prozent_rabatt(produkt("a", 590, 413)), 30)   # 30,0 %
        self.assertEqual(prozent_rabatt(produkt("b", 1000, 667)), 33)  # 33,3 % abgerundet
        self.assertEqual(prozent_rabatt(produkt("c", 590, None)), 0)

    def test_ohne_angebotsflag_kein_rabatt(self):
        p = produkt("d", 1000, 500)
        p.roh["on_sale"] = False
        self.assertEqual(prozent_rabatt(p), 0)

    def test_weniger_als_vier_kein_video(self):
        self.assertEqual(auswahl([produkt(s, 1000, 800) for s in "abc"] + [produkt("x", 1000, None)]), [])

    def test_vier_hoechste_rabatte(self):
        liste = [produkt("a", 1000, 900), produkt("b", 1000, 500), produkt("c", 1000, 800),
                 produkt("d", 1000, 700), produkt("e", 1000, 600), produkt("f", 1000, None)]
        self.assertEqual([p.slug for p, _ in auswahl(liste)], ["b", "e", "d", "c"])

    def test_gratisartikel_zaehlen_nicht(self):
        liste = [produkt(s, 1000, 800) for s in "abc"] + [produkt("g", 1000, 100, gratis=True)]
        self.assertEqual(auswahl(liste), [])

    def test_signatur_aendert_sich_mit_angeboten(self):
        a = [produkt("a", 1000, 800), produkt("b", 1000, 700)]
        self.assertEqual(signatur(a), signatur(list(reversed(a))))
        self.assertNotEqual(signatur(a), signatur(a + [produkt("c", 1000, 900)]))
        self.assertNotEqual(signatur(a), signatur([produkt("a", 1000, 800), produkt("b", 1000, 600)]))

    def test_zu_langer_name_ist_fehler(self):
        from PIL import ImageFont
        font = ImageFont.load_default(size=64)
        with self.assertRaises(ValueError):
            umbrechen("word " * 60, font, 500)


if __name__ == "__main__":
    unittest.main()


class AuswahlMitMedien(unittest.TestCase):
    def test_ohne_medienordner_uebersprungen(self):
        import tempfile
        from pathlib import Path
        from renderer.angebote import auswahl
        liste = [produkt(s, 1000, 900 - 10 * k) for k, s in enumerate("abcde")]    # Rabatte 10, 11, 12, 13, 14 %
        with tempfile.TemporaryDirectory() as t:
            medien = Path(t)
            for s in "abcd":                                                      # e (14 %) hat keinen Ordner
                (medien / s).mkdir()
                (medien / s / "stick.pes").write_bytes(b"x")
            (medien / "e").mkdir()
            (medien / "e" / "stick.yml").write_text("drehen: 0\n")               # nur stick.yml zählt nicht
            self.assertEqual({p.slug for p, _ in auswahl(liste, medien)}, set("abcd"))
            (medien / "d" / "stick.pes").unlink()
            self.assertEqual(auswahl(liste, medien), [])                           # nur drei übrig → kein Video
