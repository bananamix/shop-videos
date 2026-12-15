"""Ruft den PHP-Test des MU-Plugins auf (wird übersprungen, wenn kein php installiert ist)."""
import importlib.util
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("wordpress_bauen", WURZEL / "wordpress" / "bauen.py")
wp_bauen = importlib.util.module_from_spec(_spec)   # eigener Name: n8n/bauen.py heißt ebenfalls „bauen“
_spec.loader.exec_module(wp_bauen)


class TestKopien(unittest.TestCase):
    def test_kopien_aktuell(self):
        for name, inhalt in wp_bauen.bauen().items():
            datei = WURZEL / "wordpress/mu-plugins" / name
            self.assertEqual(datei.read_text(encoding="utf-8"), inhalt, f"{name} veraltet: python3 wordpress/bauen.py")
            self.assertNotIn("elvesideas", inhalt.lower().replace("erzeugt aus elvesideas-produktvideo.php", ""))


@unittest.skipUnless(shutil.which("php"), "php nicht installiert")
class TestProduktvideoPlugin(unittest.TestCase):
    def test_syntax(self):
        for datei in sorted((WURZEL / "wordpress/mu-plugins").glob("*.php")):
            r = subprocess.run(["php", "-l", str(datei)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_endpunkt(self):
        for test in sorted((WURZEL / "tests/php").glob("*_test.php")):
            r = subprocess.run(["php", str(test)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, test.name + "\n" + r.stdout + r.stderr)

    def test_endpunkt_kopien(self):
        """Derselbe PHP-Test gegen jede erzeugte Kopie (Präfix ersetzt wie in wordpress/bauen.py)."""
        test = (WURZEL / "tests/php/produktvideo_test.php").read_text(encoding="utf-8")
        for shop in wp_bauen.SHOPS:
            plugin = WURZEL / f"wordpress/mu-plugins/{shop}-produktvideo.php"
            inhalt = test.replace("elvesideas", shop).replace("__DIR__ . '/../../wordpress/mu-plugins/" + shop + "-produktvideo.php'",
                                                             repr(str(plugin)))
            with tempfile.NamedTemporaryFile("w", suffix=".php", delete=False, encoding="utf-8") as f:
                f.write(inhalt)
            r = subprocess.run(["php", f.name], capture_output=True, text=True)
            Path(f.name).unlink()
            self.assertEqual(r.returncode, 0, shop + "\n" + r.stdout + r.stderr)
            self.assertNotIn("FEHLER", r.stdout)
