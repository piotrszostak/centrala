"""Poziom wpływu Claude'a na komputer w projekcie: zapis w .claude/poziom albo rozpoznanie z ustawień."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

STARTER = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(STARTER / "skrypty" / "edytor"))

import poziom as P  # noqa: E402


class Poziom(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        (self.dir / ".claude").mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def ustawienia(self, dane):
        (self.dir / ".claude" / "settings.json").write_text(json.dumps(dane), encoding="utf-8")

    def test_zapisany_poziom_wygrywa_z_ustawieniami(self):
        self.ustawienia({"sandbox": {"enabled": True}})
        (self.dir / ".claude" / "poziom").write_text("# komentarz\n\nswobodnie\n", encoding="utf-8")
        self.assertEqual(P.poziom_projektu(self.dir), ("swobodnie", "zapisany"))

    def test_rozpoznanie_z_ustawien(self):
        self.ustawienia({"sandbox": {"enabled": True}})
        self.assertEqual(P.poziom_projektu(self.dir), ("izolacja", "rozpoznany"))
        self.ustawienia({"permissions": {"defaultMode": "default"}})
        self.assertEqual(P.poziom_projektu(self.dir), ("pytania", "rozpoznany"))
        (self.dir / "claude-w-kontenerze").write_text("#!/bin/sh\n", encoding="utf-8")
        self.assertEqual(P.poziom_projektu(self.dir), ("kontener", "rozpoznany"))

    def test_stary_projekt_bez_izolacji_i_bez_ustawien_to_pytania(self):
        self.assertEqual(P.poziom_projektu(self.dir), ("pytania", "rozpoznany"))
        (self.dir / ".claude" / "settings.json").write_text("{zepsuty", encoding="utf-8")
        self.assertEqual(P.poziom_projektu(self.dir), ("pytania", "rozpoznany"))

    def test_nieznana_wartosc_w_pliku_to_rozpoznanie(self):
        self.ustawienia({"sandbox": {"enabled": True}})
        (self.dir / ".claude" / "poziom").write_text("cokolwiek\n", encoding="utf-8")
        self.assertEqual(P.poziom_projektu(self.dir), ("izolacja", "rozpoznany"))

    def test_plik_ustawien_poziomu_istnieje_w_starterze(self):
        for p in P.POZIOMY:
            self.assertTrue(P.plik_ustawien(STARTER, p).is_file(), p)
        # zestawy 2 i 4 to osobne pliki (na start o tej samej treści), żeby edytor zmieniał je osobno
        self.assertNotEqual(P.plik_ustawien(STARTER, "kontener"), P.plik_ustawien(STARTER, "pytania"))

    def test_plik_ustawien_zgodny_ze_skryptem(self):
        import subprocess
        for p in P.POZIOMY:
            wynik = subprocess.run(["bash", "-c", f'. "{STARTER}/skrypty/poziomy.sh"; poziom_plik_ustawien {p}'],
                                   capture_output=True, text=True, check=True).stdout.strip()
            self.assertEqual(P.plik_ustawien(STARTER, p), STARTER / wynik, p)

    def test_nazwy_zgodne_z_przewodnikiem_w_terminalu(self):
        tekst = (STARTER / "skrypty" / "poziomy.sh").read_text(encoding="utf-8")
        for p in P.POZIOMY:
            self.assertIn(f'{p}) echo "{P.NAZWY[p]}"', tekst)

    def test_plik_ze_skryptu_czyta_edytor(self):
        import subprocess
        wynik = subprocess.run(["bash", "-c", f'. "{STARTER}/skrypty/poziomy.sh"; tresc_poziomu kontener'],
                               capture_output=True, text=True, check=True).stdout
        self.assertEqual(wynik, P.tresc_pliku("kontener"))
        (self.dir / ".claude" / "poziom").write_text(wynik, encoding="utf-8")
        self.assertEqual(P.poziom_projektu(self.dir), ("kontener", "zapisany"))


if __name__ == "__main__":
    unittest.main()
