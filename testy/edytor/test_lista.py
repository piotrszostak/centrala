"""Lista projektów spoza folderu bazowego: znajdowanie, usuwanie linii z listy i zabezpieczenia zapytania."""
import http.client
import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path

CENTRALA = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(CENTRALA / "skrypty" / "edytor"))

import miejsca as M  # noqa: E402
import serwer  # noqa: E402
import skille  # noqa: E402
from test_szkielet import SKILL, Srodowisko, repo  # noqa: E402


class ZLista(Srodowisko):
    def setUp(self):
        super().setUp()
        self.inne = self.tmp / "inne"
        self.gamma = repo(self.inne / "gamma", {
            ".claude/skills/naprawa/SKILL.md": SKILL.format(n="naprawa").replace("__NAZWA__", "gamma")})
        self.alfa2 = repo(self.inne / "alfa", {"CLAUDE.md": "# alfa\n"})  # ta sama nazwa folderu co alfa w bazie
        (self.inne / "bez-gita").mkdir()
        self.lista = self.centrala / M.LISTA
        self.tekst = (f"# Projekty spoza folderu bazowego\n\n{self.gamma}\n  \n{self.baza / 'alfa'}\n"
                      f"{self.centrala}\n# {self.tmp / 'zakomentowany'}\n{self.inne / 'nie-ma'}\n"
                      f"{self.inne / 'bez-gita'}\n{self.alfa2}\n{self.gamma}/\nwzgledna/sciezka\n")
        self.lista.write_text(self.tekst)

    def przeglad(self):
        return M.przeglad(self.centrala, self.baza)


class TestZnajdowanie(ZLista):
    def test_baza_potem_lista_bez_powtorek_centrali_i_zlych_wpisow(self):
        miejsca = M.znajdz(self.centrala, self.baza)
        self.assertEqual([m.id for m in miejsca],
                         ["wzor", "alfa", "beta", str(self.gamma.resolve()), str(self.alfa2.resolve())])
        self.assertEqual(miejsca[3].repo, self.gamma.resolve())
        self.assertFalse(miejsca[3].wzor)

    def test_stan_kazdego_wpisu(self):
        _, wpisy = self.przeglad()
        self.assertEqual([(w.sciezka, w.stan) for w in wpisy], [
            (str(self.gamma), "projekt"),
            (str(self.baza / "alfa"), "w-bazie"),
            (str(self.centrala), "centrala"),
            (str(self.inne / "nie-ma"), "brak-folderu"),
            (str(self.inne / "bez-gita"), "bez-gita"),
            (str(self.alfa2), "projekt"),
            (f"{self.gamma}/", "powtorka"),
            ("wzgledna/sciezka", "nie-bezwzgledna"),
        ])
        self.assertEqual(wpisy[1].miejsce, "alfa")
        self.assertEqual(wpisy[6].miejsce, str(self.gamma.resolve()))

    def test_ta_sama_nazwa_w_dwoch_miejscach(self):
        miejsca = M.znajdz(self.centrala, self.baza)
        alfa, alfa2 = miejsca[1], miejsca[4]
        self.assertEqual((alfa.id, alfa.nazwa), ("alfa", "alfa"), "id i nazwa projektu z bazy bez zmian")
        self.assertNotEqual(alfa.id, alfa2.id)
        self.assertEqual(alfa2.nazwa, "alfa (inne)")
        self.assertEqual(miejsca[3].nazwa, "gamma")
        self.assertIs(M.po_id(miejsca, alfa2.id), alfa2)

    def test_ta_sama_nazwa_i_folder_nadrzedny(self):
        trzecia = repo(self.tmp / "x" / "inne" / "alfa", {"CLAUDE.md": "# alfa\n"})
        with self.lista.open("a") as f:
            f.write(f"{trzecia}\n")
        nazwy = [m.nazwa for m in M.znajdz(self.centrala, self.baza)]
        self.assertEqual(nazwy[-2:], [f"alfa ({self.inne.resolve()})", f"alfa ({trzecia.parent.resolve()})"])
        self.assertEqual(len(set(nazwy)), len(nazwy))

    def test_dowiazanie_na_liscie_to_ten_sam_projekt(self):
        os.symlink(self.gamma, self.tmp / "skrot")
        with self.lista.open("a") as f:
            f.write(f"{self.tmp / 'skrot'}\n")
        _, wpisy = self.przeglad()
        self.assertEqual(wpisy[-1].stan, "powtorka")

    def test_brak_listy_i_pusta_lista(self):
        self.lista.unlink()
        self.assertEqual([m.id for m in M.znajdz(self.centrala, self.baza)], ["wzor", "alfa", "beta"])
        self.lista.write_text("# tylko komentarz\n\n")
        self.assertEqual(self.przeglad()[1], [])

    def test_inny_plik_listy(self):
        inna = self.tmp / "moja.lista"
        inna.write_text(f"{self.alfa2}\n")
        self.assertEqual([m.id for m in M.znajdz(self.centrala, self.baza, inna)][-1], str(self.alfa2.resolve()))

    def test_macierz_z_projektem_z_listy(self):
        w = {r["id"]: r for r in skille.macierz(M.znajdz(self.centrala, self.baza))["wiersze"]}
        self.assertEqual(w["naprawa"]["komorki"][str(self.gamma.resolve())], "jak-wzor")


class TestUsuwanie(ZLista):
    def test_usuwa_tylko_te_linie(self):
        M.usun_z_listy(self.lista, str(self.inne / "nie-ma"))
        self.assertEqual(self.lista.read_text(), self.tekst.replace(f"{self.inne / 'nie-ma'}\n", ""))
        self.assertTrue(self.gamma.is_dir())

    def test_projekt_z_listy_znika_z_macierzy_a_pliki_zostaja(self):
        M.usun_z_listy(self.lista, f"  {self.alfa2}  ")
        self.assertNotIn(str(self.alfa2.resolve()), [m.id for m in M.znajdz(self.centrala, self.baza)])
        self.assertTrue((self.alfa2 / "CLAUDE.md").is_file())
        self.assertIn("# Projekty spoza folderu bazowego\n\n", self.lista.read_text())

    def test_sciezka_spoza_listy_albo_komentarz_to_blad(self):
        for zla in (str(self.tmp / "inny"), f"# {self.tmp / 'zakomentowany'}", str(self.tmp / "zakomentowany"), "", "  "):
            with self.assertRaises(M.BladUzytkownika):
                M.usun_z_listy(self.lista, zla)
        self.assertEqual(self.lista.read_text(), self.tekst)

    def test_zapis_atomowy_zachowuje_uprawnienia_i_nie_zostawia_smieci(self):
        self.lista.chmod(0o640)
        M.usun_z_listy(self.lista, "wzgledna/sciezka")
        self.assertEqual(self.lista.stat().st_mode & 0o777, 0o640)
        self.assertEqual(sorted(p.name for p in self.centrala.iterdir() if p.name.startswith(".projekty")), [])

    def test_brak_pliku_listy(self):
        self.lista.unlink()
        with self.assertRaises(M.BladUzytkownika):
            M.usun_z_listy(self.lista, str(self.gamma))


class TestSerwerLista(ZLista):
    def setUp(self):
        super().setUp()
        self.serwer, self.edytor, _ = serwer.uruchom(self.centrala, self.baza, srodowisko={}, dom=self.tmp / "dom")
        self.port = self.serwer.server_address[1]
        threading.Thread(target=self.serwer.serve_forever, daemon=True).start()
        self.addCleanup(self.serwer.server_close)
        self.addCleanup(self.serwer.shutdown)

    def zapytaj(self, sciezka, dane=None, haslo=None, host=None, typ="application/json"):
        c = http.client.HTTPConnection("127.0.0.1", self.port)
        naglowki = {"Host": host or f"127.0.0.1:{self.port}", "X-Edytor": self.edytor.haslo if haslo is None else haslo}
        cialo = None
        if dane is not None:
            cialo, naglowki["Content-Type"] = json.dumps(dane), typ
        c.request("POST" if dane is not None else "GET", sciezka, body=cialo, headers=naglowki)
        r = c.getresponse()
        return r.status, json.loads(r.read() or b"{}")

    def test_miejsca_z_wpisami_listy(self):
        kod, w = self.zapytaj("/api/miejsca")
        self.assertEqual(kod, 200)
        self.assertEqual(w["lista"]["plik"], str(self.lista))
        self.assertIn({"sciezka": str(self.inne / "nie-ma"), "stan": "brak-folderu", "miejsce": None}, w["lista"]["wpisy"])
        self.assertEqual(w["miejsca"][-1]["sciezka"], str(self.alfa2.resolve()))

    def test_usuwanie_wymaga_hasla_hosta_i_jsona(self):
        cel = {"sciezka": str(self.gamma)}
        self.assertEqual(self.zapytaj("/api/lista/usun", cel, haslo="")[0], 403)
        self.assertEqual(self.zapytaj("/api/lista/usun", cel, haslo="zle")[0], 403)
        self.assertEqual(self.zapytaj("/api/lista/usun", cel, host="evil.example:80")[0], 403)
        self.assertEqual(self.zapytaj("/api/lista/usun", cel, typ="text/plain")[0], 415)
        self.assertEqual(self.zapytaj("/api/lista/usun")[0], 404, "GET nie usuwa")
        self.assertEqual(self.lista.read_text(), self.tekst)
        kod, w = self.zapytaj("/api/lista/usun", cel)
        self.assertEqual((kod, w), (200, {"usunieta": str(self.gamma)}))
        self.assertNotIn(f"{self.gamma}\n", self.lista.read_text())
        self.assertIn(f"{self.gamma}/\n", self.lista.read_text(), "inna linia tego samego projektu zostaje")

    def test_usuwanie_sciezki_spoza_listy(self):
        kod, w = self.zapytaj("/api/lista/usun", {"sciezka": "/etc/passwd"})
        self.assertEqual(kod, 409)
        self.assertIn("nie ma na liście", w["blad"])
        self.assertEqual(self.zapytaj("/api/lista/usun", {"sciezka": ["x"]})[0], 409)


class TestStartZLista(unittest.TestCase):
    def test_lista_poza_folderem_tymczasowym_pod_claude_code(self):
        tmp = tempfile.gettempdir()
        with self.assertRaises(SystemExit):
            serwer.sprawdz_start(tmp, tmp, {"CLAUDECODE": "1"}, Path.home() / "projekty.lista", dom=tmp)
        with self.assertRaises(SystemExit):
            serwer.sprawdz_start(CENTRALA, tmp, {"CLAUDECODE": "1"}, Path(tmp) / "projekty.lista", dom=tmp)
        serwer.sprawdz_start(tmp, tmp, {"CLAUDECODE": "1"}, Path(tmp) / "projekty.lista", dom=tmp)
        serwer.sprawdz_start(tmp, tmp, {"CLAUDECODE": "1"}, dom=tmp)
        serwer.sprawdz_start(CENTRALA, Path.home(), {}, Path.home() / "projekty.lista")

    def test_opcja_centrali_i_dawna_nazwa_opcji(self):
        self.assertEqual(serwer.argumenty([]).centrala, str(CENTRALA))
        self.assertEqual(serwer.argumenty(["--centrala", "/x"]).centrala, "/x")
        self.assertEqual(serwer.argumenty(["--starter", "/y"]).centrala, "/y", "dawna nazwa opcji działa dalej")


if __name__ == "__main__":
    unittest.main()
