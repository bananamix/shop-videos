"""Ruft den PHP-Test des MU-Plugins auf (wird übersprungen, wenn kein php installiert ist)."""
import shutil
import subprocess
import unittest
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent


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
