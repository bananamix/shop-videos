"""Ruft den PHP-Test des MU-Plugins auf (wird übersprungen, wenn kein php installiert ist)."""
import shutil
import subprocess
import unittest
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent


@unittest.skipUnless(shutil.which("php"), "php nicht installiert")
class TestProduktvideoPlugin(unittest.TestCase):
    def test_syntax(self):
        r = subprocess.run(["php", "-l", str(WURZEL / "wordpress/mu-plugins/elvesideas-produktvideo.php")],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_endpunkt(self):
        r = subprocess.run(["php", str(WURZEL / "tests/php/produktvideo_test.php")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
