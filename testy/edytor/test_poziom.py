"""Poziom wpływu Claude'a na komputer w projekcie: zapis w .claude/poziom albo rozpoznanie z ustawień."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

STARTER = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(STARTER / "skrypty" / "edytor"))

import miejsca as M  # noqa: E402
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


class OpisyPoziomow(unittest.TestCase):
    """Zdania i punkty „+ − !” poziomów w skrypty/poziomy-opisy.txt: odczyt i zapis w edytorze."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.starter = Path(self.tmp.name)
        (self.starter / "skrypty").mkdir()
        for nazwa in ("poziomy.sh", P.PLIK_OPISOW.split("/")[-1]):
            shutil.copy(STARTER / "skrypty" / nazwa, self.starter / "skrypty" / nazwa)
        self.plik = self.starter / P.PLIK_OPISOW

    def tearDown(self):
        self.tmp.cleanup()

    def bash(self, komenda, starter=None):
        return subprocess.run(["bash", "-c", f'. "{starter or self.starter}/skrypty/poziomy.sh"; {komenda}'],
                              capture_output=True, text=True, check=True).stdout

    def test_odczyt_zgodny_z_przewodnikiem(self):
        opisy = P.opisy_poziomow(STARTER)
        self.assertEqual([(o["id"], o["numer"], o["nazwa"]) for o in opisy],
                         [(p, i + 1, P.NAZWY[p]) for i, p in enumerate(P.POZIOMY)])
        for o in opisy:
            self.assertEqual(o["zdanie"], self.bash(f"poziom_zdanie {o['id']}", STARTER).rstrip("\n"))
            punkty = []  # linie przewodnika „  + tekst” i dalszy ciąg punktu z głębszym wcięciem
            for linia in self.bash(f"poziom_szczegoly {o['id']}", STARTER).splitlines():
                if linia.startswith("    "):
                    punkty[-1]["tekst"] += " " + linia.strip()
                else:
                    punkty.append({"rodzaj": linia[2], "tekst": linia[4:]})
            self.assertEqual(o["szczegoly"], punkty, o["id"])
            self.assertTrue(punkty)
        swobodnie = opisy[2]["szczegoly"]  # punkt w dwóch liniach pliku to jeden punkt
        self.assertTrue(any("(od wersji 2.1.283) jest domyślny, poza tym Shift+Tab" in s["tekst"] for s in swobodnie))

    def test_zapis_jednego_poziomu_reszta_pliku_bez_zmian(self):
        przed = self.plik.read_text(encoding="utf-8")
        inne = [o for o in P.opisy_poziomow(self.starter) if o["id"] != "pytania"]
        wynik = P.zapisz_opis_poziomu(self.starter, "pytania", " Nowe zdanie. ",
                                      [{"rodzaj": "+", "tekst": "zaleta"}, {"rodzaj": "−", "tekst": "wada"},
                                       {"rodzaj": "!", "tekst": " wymaganie "}])
        oczekiwany = {"id": "pytania", "numer": 2, "nazwa": "Projekt i pytania", "zdanie": "Nowe zdanie.",
                      "szczegoly": [{"rodzaj": "+", "tekst": "zaleta"}, {"rodzaj": "−", "tekst": "wada"},
                                    {"rodzaj": "!", "tekst": "wymaganie"}]}
        self.assertEqual(wynik, oczekiwany)
        po = P.opisy_poziomow(self.starter)
        self.assertEqual(po[1], oczekiwany)
        self.assertEqual([o for o in po if o["id"] != "pytania"], inne)
        self.assertEqual(self.bash("poziom_zdanie pytania"), "Nowe zdanie.\n")
        self.assertEqual(self.bash("poziom_szczegoly pytania"), "  + zaleta\n  − wada\n  ! wymaganie\n")
        # poza sekcją poziomu plik jest ten sam co do znaku
        sekcja = re.compile(r"^\[pytania\]\n.*?(?=^\[)", re.S | re.M)
        self.assertEqual(sekcja.sub("", self.plik.read_text(encoding="utf-8")), sekcja.sub("", przed))

    def test_zapis_bez_zmian_zostawia_plik_co_do_bajtu(self):
        przed = self.plik.read_bytes()
        for o in P.opisy_poziomow(self.starter):
            P.zapisz_opis_poziomu(self.starter, o["id"], o["zdanie"], o["szczegoly"])
        self.assertEqual(self.plik.read_bytes(), przed)

    def test_zapis_bez_punktow_i_ostatniego_poziomu(self):
        P.zapisz_opis_poziomu(self.starter, "kontener", "Tylko zdanie.", [])
        self.assertEqual(P.opisy_poziomow(self.starter)[3]["szczegoly"], [])
        self.assertEqual(self.bash("poziom_zdanie kontener; poziom_szczegoly kontener"), "Tylko zdanie.\n")
        self.assertEqual(P.opisy_poziomow(self.starter)[2], P.opisy_poziomow(STARTER)[2])

    def test_zle_dane_odrzucone_bez_zmiany_pliku(self):
        przed = self.plik.read_bytes()
        dobre = [{"rodzaj": "+", "tekst": "zaleta"}]
        zle = [
            ("nieznany", "Zdanie.", dobre),
            ("pytania", "", dobre),
            ("pytania", "   ", dobre),
            ("pytania", None, dobre),
            ("pytania", "Zdanie\nw dwóch liniach.", dobre),
            ("pytania", "Zdanie.", [{"rodzaj": "-", "tekst": "minus ASCII"}]),
            ("pytania", "Zdanie.", [{"rodzaj": "*", "tekst": "gwiazdka"}]),
            ("pytania", "Zdanie.", [{"rodzaj": "+", "tekst": "dwie\nlinie"}]),
            ("pytania", "Zdanie.", [{"rodzaj": "+", "tekst": "powrót\rkaretki"}]),
            ("pytania", "Zdanie.", [{"rodzaj": "+", "tekst": "separator linii\u2028"}]),
            ("pytania", "Zdanie.", [{"rodzaj": "+", "tekst": "  "}]),
            ("pytania", "Zdanie.", [{"rodzaj": "+"}]),
            ("pytania", "Zdanie.", ["+ napis zamiast punktu"]),
            ("pytania", "Zdanie.", {"rodzaj": "+", "tekst": "nie lista"}),
        ]
        for poziom, zdanie, szczegoly in zle:
            with self.subTest(poziom=poziom, zdanie=zdanie, szczegoly=szczegoly):
                with self.assertRaises(M.BladUzytkownika):
                    P.zapisz_opis_poziomu(self.starter, poziom, zdanie, szczegoly)
        self.assertEqual(self.plik.read_bytes(), przed)

    def test_brak_pliku_albo_sekcji_to_czytelny_blad(self):
        tekst = self.plik.read_text(encoding="utf-8")
        self.plik.write_text(tekst.replace("[kontener]", "[inny]"), encoding="utf-8")
        with self.assertRaises(M.BladUzytkownika):
            P.opisy_poziomow(self.starter)
        with self.assertRaises(M.BladUzytkownika):
            P.zapisz_opis_poziomu(self.starter, "kontener", "Zdanie.", [])
        self.plik.unlink()
        with self.assertRaises(M.BladUzytkownika):
            P.opisy_poziomow(self.starter)


if __name__ == "__main__":
    unittest.main()
