"""Zestawy poziomów w edytorze (karta „Poziomy” → „Zestawy”): kolumny to pliki ustawień poziomów w centrali,
wiersze jak w karcie Uprawnienia, edycja przez plan uprawnień, commit razem ze zmianami wzoru."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CENTRALA = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(CENTRALA / "skrypty" / "edytor"))

import miejsca as M  # noqa: E402
import poziom as P  # noqa: E402
import serwer  # noqa: E402
import zestawy as Z  # noqa: E402


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout


class Zestawy(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.centrala = self.tmp / "centrala"
        pliki = [P.plik_ustawien(CENTRALA, p) for p in P.POZIOMY] + [CENTRALA / P.PLIK_OPISOW]
        for zrodlo in pliki:
            cel = self.centrala / zrodlo.relative_to(CENTRALA)
            cel.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(zrodlo, cel)
        (self.centrala / "wzor/CLAUDE.md").write_text("# __NAZWA__\n")
        git(self.centrala, "init", "-q", "-b", "main")
        git(self.centrala, "config", "user.name", "Test")
        git(self.centrala, "config", "user.email", "test@example.com")
        git(self.centrala, "add", "-A")
        git(self.centrala, "commit", "-q", "-m", "start")
        (self.tmp / "sandbox").mkdir()
        self.edytor = serwer.Edytor(self.centrala, self.tmp / "sandbox", self.tmp / "lista", self.tmp / "dom")

    def api(self, metoda, sciezka, dane=None, zapytanie=None):
        return self.edytor.obsluz(metoda, sciezka, zapytanie or {}, dane or {})

    def test_macierz_kolumny_poziomow_i_obecnosc_ustawien(self):
        kod, m = self.api("GET", "/api/zestawy/macierz")
        self.assertEqual(kod, 200)
        self.assertEqual([k["id"] for k in m["kolumny"]], [f"zestaw-{p}" for p in P.POZIOMY])
        self.assertEqual(m["kolumny"][1]["nazwa"], "2. Projekt i pytania")
        self.assertTrue(all(k["wzor"] for k in m["kolumny"]))
        sandbox = next(w for w in m["wiersze"] if w["id"] == "sandbox.enabled")
        self.assertEqual(sandbox["komorki"], {"zestaw-izolacja": "jest", "zestaw-pytania": "brak",
                                              "zestaw-swobodnie": "brak", "zestaw-kontener": "brak"})

    def test_macierz_z_grupami_i_wartosciami(self):
        kod, m = self.api("GET", "/api/zestawy/macierz")
        self.assertEqual(m["grupy"][0]["id"], "ogolne")
        tryb = next(w for w in m["wiersze"] if w["id"] == "permissions.defaultMode")
        self.assertEqual(tryb["grupa"], "ogolne")
        self.assertTrue(all(isinstance(v, str) for v in tryb.get("wartosci", {}).values()))
        sandbox = next(w for w in m["wiersze"] if w["id"] == "sandbox.enabled")
        self.assertEqual(sandbox["wartosci"]["zestaw-izolacja"], "true")

    def test_zapis_w_pliku_poziomu_i_commit_razem_ze_wzorem(self):
        dane = {"miejsce": "zestaw-swobodnie", "akcja": "dodaj",
                "dane": {"lista": "permissions.deny", "wpis": "WebFetch"}}
        kod, p = self.api("POST", "/api/zestawy/podglad", dane)
        self.assertEqual(kod, 200)
        self.assertIn("3. Swobodnie", p["opis"])
        self.assertEqual([z["sciezka"] for z in p["zmiany"]], ["skrypty/ustawienia-swobodnie.json"])
        kod, w = self.api("POST", "/api/zestawy/zapisz", {**dane, "znacznik": p["znacznik"]})
        self.assertEqual(kod, 200)
        plik = P.plik_ustawien(self.centrala, "swobodnie")
        self.assertIn("WebFetch", json.loads(plik.read_text())["permissions"]["deny"])
        self.assertNotIn("WebFetch", json.dumps(json.loads(P.plik_ustawien(self.centrala, "pytania").read_text())))
        # Zmiana czeka na commit pod wzorem centrali (przycisk na dole strony), nie pod osobną kolumną.
        wzor = next(m for m in M.znajdz(self.centrala, self.tmp / "sandbox") if m.wzor)
        _, miejsca = self.api("GET", "/api/miejsca")
        self.assertEqual(next(m for m in miejsca["miejsca"] if m["wzor"])["niezacommitowane"],
                         [p["opis"]])
        kod, c = self.api("POST", "/api/commit", {"miejsce": wzor.id})
        self.assertEqual(kod, 200)
        self.assertIn("ustawienia-swobodnie.json", git(self.centrala, "show", "--name-only", "--format=", "HEAD"))
        self.assertEqual(git(self.centrala, "status", "--porcelain"), "")

    def test_szczegoly_i_kopiowanie_miedzy_poziomami(self):
        kod, s = self.api("GET", "/api/zestawy/szczegoly", zapytanie={"miejsce": "zestaw-pytania", "id": "sandbox.enabled"})
        self.assertEqual(kod, 200)
        dane = {"miejsce": "zestaw-pytania", "akcja": "kopiuj", "dane": {"z": "zestaw-izolacja", "id": "sandbox.enabled"}}
        kod, p = self.api("POST", "/api/zestawy/podglad", dane)
        self.assertEqual(kod, 200)
        self.api("POST", "/api/zestawy/zapisz", {**dane, "znacznik": p["znacznik"]})
        self.assertIs(json.loads(P.plik_ustawien(self.centrala, "pytania").read_text())["sandbox"]["enabled"], True)

    def test_opisy_poziomow_odczyt_zapis_i_commit_pod_wzorem(self):
        kod, o = self.api("GET", "/api/zestawy/opisy")
        self.assertEqual(kod, 200)
        self.assertEqual([p["id"] for p in o["poziomy"]], list(P.POZIOMY))
        swob = o["poziomy"][2]
        dane = {"poziom": "swobodnie", "zdanie": "nowe zdanie.", "szczegoly": swob["szczegoly"][:1] + [{"rodzaj": "!", "tekst": "uwaga testowa"}]}
        kod, w = self.api("POST", "/api/zestawy/opis", dane)
        self.assertEqual(kod, 200)
        self.assertEqual(w["poziom"]["zdanie"], "nowe zdanie.")
        self.assertIn("uwaga testowa", (self.centrala / P.PLIK_OPISOW).read_text())
        _, miejsca = self.api("GET", "/api/miejsca")
        self.assertEqual(next(m for m in miejsca["miejsca"] if m["wzor"])["niezacommitowane"], ["opis poziomu 3. Swobodnie"])
        with self.assertRaises(M.BladUzytkownika):
            self.api("POST", "/api/zestawy/opis", {"poziom": "swobodnie", "zdanie": "", "szczegoly": []})

    def test_obca_zmiana_w_pliku_opisow_blokuje_zapis_opisu(self):
        # Ręczna, niezacommitowana poprawka pliku opisów nie może wejść do commita edytora po cichu.
        plik = self.centrala / P.PLIK_OPISOW
        plik.write_text(plik.read_text() + "\n# ręczna poprawka\n")
        swob = self.api("GET", "/api/zestawy/opisy")[1]["poziomy"][2]
        with self.assertRaisesRegex(M.BladUzytkownika, "spoza edytora"):
            self.api("POST", "/api/zestawy/opis", {"poziom": "swobodnie", "zdanie": "nowe zdanie.",
                                                  "szczegoly": swob["szczegoly"]})
        self.assertIn("# ręczna poprawka", plik.read_text())
        self.assertNotIn("nowe zdanie.", plik.read_text())
        _, miejsca = self.api("GET", "/api/miejsca")
        self.assertEqual(next(m for m in miejsca["miejsca"] if m["wzor"])["niezacommitowane"], [])

    def test_drugi_zapis_opisu_po_pierwszym_przechodzi(self):
        # Zmiana zapisana wcześniej przez edytor nie jest obca.
        swob = self.api("GET", "/api/zestawy/opisy")[1]["poziomy"][2]
        for zdanie in ("pierwsze.", "drugie."):
            kod, _ = self.api("POST", "/api/zestawy/opis", {"poziom": "swobodnie", "zdanie": zdanie,
                                                           "szczegoly": swob["szczegoly"]})
            self.assertEqual(kod, 200)

    def test_zmiana_zestawu_przypomina_o_opisie(self):
        _, p = self.api("POST", "/api/zestawy/podglad", {"miejsce": "zestaw-swobodnie", "akcja": "dodaj",
                                                        "dane": {"lista": "permissions.deny", "wpis": "WebFetch"}})
        self.assertTrue(any("opis poziomu 3. Swobodnie" in u for u in p["uwagi"]))

    def test_znaczniki_wzoru_zostaja(self):
        m = Z.miejsca(self.centrala)[1]
        self.assertEqual(M.przenies_tekst("__FOLDER_PROJEKTU__/x", Z.miejsca(self.centrala)[0], m), "__FOLDER_PROJEKTU__/x")

    def test_nieznane_miejsce_i_sciezka_poza_plikiem_poziomu(self):
        with self.assertRaises(M.BladUzytkownika):  # 409 zwraca dopiero handler HTTP
            self.api("POST", "/api/zestawy/podglad", {"miejsce": "nie-ma", "akcja": "dodaj",
                                                     "dane": {"lista": "permissions.deny", "wpis": "X"}})
        with self.assertRaises(M.BladUzytkownika):
            M._bezpieczna(Z.miejsca(self.centrala)[2], "../poza.json")


if __name__ == "__main__":
    unittest.main()
