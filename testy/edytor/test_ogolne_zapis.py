"""Kolumna ogólnych w zasadach (źródło w centrali) i ustawieniach (~/.claude): porównanie, plany zmian i zapis
w ~/.claude z kopią obok pliku. Zapis zasad z centrali z commitem i wgraniem: test_globalne.py."""
import json
import re
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skrypty" / "edytor"))

import miejsca as M  # noqa: E402
import serwer  # noqa: E402
import skille  # noqa: E402
import uprawnienia as U  # noqa: E402
import zasady as Z  # noqa: E402
from test_uprawnienia import PLIK as USTAWIENIA  # noqa: E402
from test_uprawnienia import WZOR as WZOR_USTAWIEN  # noqa: E402
from test_szkielet import git  # noqa: E402
from test_uprawnienia import Srodowisko as SrodowiskoUprawnien  # noqa: E402
from test_zasady import KARTA, MALE, OPISUJ, POLSKU  # noqa: E402
from test_zasady import Srodowisko as SrodowiskoZasad  # noqa: E402

OGOLNE_ZASADY = """# Jak ze mną pracować

- Po polsku, prosto i krótko: najpierw wynik.
- Karta decyzji: zawsze kartą.
- Ogólna własna: tylko w ogólnych.
"""
WLASNA_OGOLNA = "jak ze mną pracować/ogólna własna"
KOPIA = re.compile(r"\.kopia-\d{4}-\d\d-\d\d-\d{6}(-\d+)?$")


class ZOgolnymiZasadami(SrodowiskoZasad):
    def setUp(self):
        super().setUp()
        self.dom = self.tmp / "dom"
        (self.dom / ".claude").mkdir(parents=True)
        (self.dom / ".claude/CLAUDE.md").write_text(OGOLNE_ZASADY)
        self.plik = self.centrala / "skrypty/globalne/osobiste/CLAUDE.md"  # pełna wersja, rozpoznana po treści
        self.plik.parent.mkdir(parents=True)
        self.plik.write_text(OGOLNE_ZASADY)
        (self.centrala / "skrypty/globalne/CLAUDE.md").write_text("# Krótka\n")
        git(self.centrala, "add", "-A")
        git(self.centrala, "commit", "-qm", "zasady ogólne")
        self.wszystkie = skille.z_ogolnymi(self.miejsca, self.dom)
        self.og = self.wszystkie[1]

    def plan_og(self, miejsce, akcja, **dane):
        return Z.plan(self.wszystkie, miejsce, akcja, dane)

    def wiersze(self):
        return {r["id"]: r for r in Z.macierz(self.wszystkie)["wiersze"]}

    def kopie(self):
        return sorted(p.name for p in (self.dom / ".claude").iterdir() if KOPIA.search(p.name))


class ZasadyWDomu(ZOgolnymiZasadami):
    """Mechanizm zapisu prosto w ~/.claude (dziś dla ustawień), sprawdzony na zasadach w ~/.claude/CLAUDE.md."""

    def setUp(self):
        super().setUp()
        self.plik = self.dom / ".claude/CLAUDE.md"
        self.wszystkie = M.z_ogolnymi(self.miejsca, M.ogolne(self.dom))
        self.og = self.wszystkie[1]


class TestZasadyOgolne(ZOgolnymiZasadami):
    def test_kolumna_porownana_ze_wzorem(self):
        w = self.wiersze()
        self.assertEqual(w[POLSKU]["komorki"][M.OGOLNE], "jak-wzor")
        self.assertEqual(w[KARTA]["komorki"][M.OGOLNE], "inny")
        self.assertEqual(w[WLASNA_OGOLNA]["komorki"], {"wzor": "brak", M.OGOLNE: "tylko-tutaj", "alfa": "brak",
                                                       "beta": "brak", "gamma": "brak"})
        self.assertEqual(w[MALE]["komorki"][M.OGOLNE], "brak")
        self.assertEqual(w[OPISUJ]["komorki"][M.OGOLNE], "brak")

    def test_bez_pliku_kolumna_pusta(self):
        self.plik.unlink()
        self.assertTrue(all(r["komorki"][M.OGOLNE] == "brak" for r in self.wiersze().values()))

    def test_wylaczona_w_zasady_wylaczone_obok(self):
        p = self.plan_og(M.OGOLNE, "wylacz", id=KARTA)
        z = {x.sciezka: x.nowa for x in p.zmiany}
        self.assertEqual(set(z), {".claude/CLAUDE.md", ".claude/zasady-wylaczone.md"})
        self.assertNotIn("Karta decyzji", z[".claude/CLAUDE.md"])
        self.assertEqual(z[".claude/zasady-wylaczone.md"], "# Jak ze mną pracować\n\n- Karta decyzji: zawsze kartą.\n")
        (self.plik.parent / "zasady-wylaczone.md").write_text(z[".claude/zasady-wylaczone.md"])
        self.plik.write_text(z[".claude/CLAUDE.md"])
        self.assertEqual(self.wiersze()[KARTA]["komorki"][M.OGOLNE], "wylaczony")
        s = Z.szczegoly(self.wszystkie, M.OGOLNE, KARTA)
        self.assertFalse(s["wlaczony"])
        self.assertEqual(s["plik"], "skrypty/globalne/osobiste/zasady-wylaczone.md", "obok pliku wersji w centrali")

    def test_szczegoly_i_edycja(self):
        s = Z.szczegoly(self.wszystkie, M.OGOLNE, KARTA)
        self.assertEqual((s["tekst"], s["plik"]), ("- Karta decyzji: zawsze kartą.\n", "skrypty/globalne/osobiste/CLAUDE.md"))
        p = self.plan_og(M.OGOLNE, "edytuj", id=KARTA, tekst="- Karta decyzji: tylko przy wyglądzie.")
        self.assertEqual(p.zmiany[0].nowa, OGOLNE_ZASADY.replace("zawsze kartą", "tylko przy wyglądzie"))

    def test_kopiowanie_w_obie_strony_bez_znacznikow(self):
        p = self.plan_og("alfa", "kopiuj", id=WLASNA_OGOLNA, z=M.OGOLNE)
        self.assertIn("- Ogólna własna: tylko w ogólnych.\n", p.zmiany[0].nowa)
        p = self.plan_og(M.OGOLNE, "kopiuj", id=KARTA, z="alfa")
        self.assertEqual(p.zmiany[0].nowa, OGOLNE_ZASADY.replace("zawsze kartą", "pytaj zawsze"))
        p = self.plan_og(M.OGOLNE, "kopiuj", id=MALE, z="wzor")
        self.assertIn("# Praca z kodem\n\n- Małe kroki: każdy kończy się commitem.\n", p.zmiany[0].nowa)
        self.assertIn("z Ogólne (~/.claude) do wzoru", self.plan_og("wzor", "kopiuj", id=WLASNA_OGOLNA, z=M.OGOLNE).opis)

    def test_znaczniki_wzoru_nie_trafiaja_do_ogolnych(self):
        with self.assertRaisesRegex(M.BladUzytkownika, "znacznik"):
            self.plan_og(M.OGOLNE, "kopiuj", id=OPISUJ, z="wzor")
        with self.assertRaisesRegex(M.BladUzytkownika, "znacznik"):
            self.plan_og(M.OGOLNE, "edytuj", id=KARTA, tekst="- Karta decyzji: w __NAZWA__.")


class TestZapisOgolnych(ZasadyWDomu):
    def test_zapis_z_kopia_obok_bez_dziennika(self):
        p = self.plan_og(M.OGOLNE, "wylacz", id=KARTA)
        teraz = datetime(2026, 12, 5, 14, 3, 9)
        sciezki, kopie = M.zapisz_ogolne(self.og, p, M.znacznik(self.og, p), teraz)
        self.assertEqual(sorted(sciezki), [".claude/CLAUDE.md", ".claude/zasady-wylaczone.md"])
        self.assertEqual(kopie, [str(self.dom / ".claude/CLAUDE.md.kopia-2026-12-05-140309")])
        self.assertEqual(Path(kopie[0]).read_text(), OGOLNE_ZASADY, "kopia to poprzednia treść")
        self.assertNotIn("Karta decyzji", self.plik.read_text())
        self.assertTrue((self.dom / ".claude/zasady-wylaczone.md").is_file())

    def test_druga_kopia_w_tej_samej_sekundzie_nie_nadpisuje_pierwszej(self):
        teraz = datetime(2026, 12, 5, 14, 3, 9)
        p = self.plan_og(M.OGOLNE, "edytuj", id=KARTA, tekst="- Karta decyzji: raz.")
        M.zapisz_ogolne(self.og, p, M.znacznik(self.og, p), teraz)
        p = self.plan_og(M.OGOLNE, "edytuj", id=KARTA, tekst="- Karta decyzji: dwa.")
        _, kopie = M.zapisz_ogolne(self.og, p, M.znacznik(self.og, p), teraz)
        self.assertEqual(kopie, [str(self.dom / ".claude/CLAUDE.md.kopia-2026-12-05-140309-2")])
        self.assertEqual(Path(kopie[0]).read_text(), OGOLNE_ZASADY.replace("zawsze kartą", "raz"))
        self.assertEqual(len(self.kopie()), 2)

    def test_odmowa_gdy_plik_zmienil_sie_od_podgladu(self):
        p = self.plan_og(M.OGOLNE, "wylacz", id=KARTA)
        znacznik = M.znacznik(self.og, p)
        self.plik.write_text(OGOLNE_ZASADY + "- Dopisane ręcznie.\n")
        with self.assertRaisesRegex(M.BladUzytkownika, "zmieniły się"):
            M.zapisz_ogolne(self.og, p, znacznik)
        self.assertEqual(self.kopie(), [])
        self.assertIn("Karta decyzji", self.plik.read_text())

    def test_wpis_w_mapie_ogolnej_tez_z_kopia(self):
        mapa = self.dom / ".claude/MOJA-KONFIGURACJA.md"
        mapa.write_text("# Mapa\n")
        p = self.plan_og(M.OGOLNE, "wylacz", id=KARTA)
        sciezki, kopie = M.zapisz_ogolne(self.og, p, M.znacznik(self.og, p))
        self.assertIn(".claude/MOJA-KONFIGURACJA.md", sciezki)
        self.assertIn("## Zmiany z edytora", mapa.read_text())
        self.assertIn("Karta decyzji", mapa.read_text())
        self.assertEqual(len(kopie), 2)

    def test_tylko_w_folderze_claude(self):
        p = M.Plan("x", [M.Zmiana("CLAUDE.md", "x")])
        with self.assertRaisesRegex(M.BladUzytkownika, "poza"):
            M.zapisz_ogolne(self.og, p, M.znacznik(self.og, p))
        self.assertFalse((self.dom / "CLAUDE.md").exists())

    def test_zwykly_zapis_dalej_odrzuca_ogolne(self):
        p = self.plan_og(M.OGOLNE, "wylacz", id=KARTA)
        with self.assertRaises(M.BladUzytkownika):
            M.zapisz(self.og, p, M.znacznik(self.og, p), M.Dziennik())


class TestSerwerZasad(ZOgolnymiZasadami):
    def test_api_kolumna_zapis_w_centrali_z_wgraniem(self):
        ed = serwer.Edytor(self.centrala, self.baza, dom=self.dom)
        _, m = ed.obsluz("GET", "/api/miejsca", {}, {})
        self.assertEqual(m["ogolne"]["rodzaje"], ["skille", "zasady", "uprawnienia"])
        self.assertEqual(m["ogolne"]["tylko_odczyt"], [])
        self.assertEqual(m["ogolne"]["sciezki"]["zasady"], str(self.plik.resolve()))
        _, x = ed.obsluz("GET", "/api/zasady/macierz", {}, {})
        self.assertEqual({r["id"]: r for r in x["wiersze"]}[KARTA]["komorki"][M.OGOLNE], "inny")
        dane = {"miejsce": M.OGOLNE, "akcja": "edytuj", "dane": {"id": KARTA, "tekst": "- Karta decyzji: nowa."}}
        _, w = ed.obsluz("POST", "/api/zasady/podglad", {}, dane)
        kod, z = ed.obsluz("POST", "/api/zasady/zapisz", {}, {**dane, "znacznik": w["znacznik"]})
        self.assertEqual(kod, 200)
        self.assertTrue(z["commit"])
        self.assertIn("Karta decyzji: nowa.", self.plik.read_text())
        self.assertEqual((self.dom / ".claude/CLAUDE.md").read_text(), self.plik.read_text())
        self.assertEqual(self.kopie(), [], "bez kopii obok: poprzednia wersja w skille-poprzednie")
        self.assertEqual(z["niezacommitowane"], [])
        _, m = ed.obsluz("GET", "/api/miejsca", {}, {})
        self.assertTrue(all(not x["niezacommitowane"] for x in m["miejsca"]), "commit pomija ogólne")
        with self.assertRaisesRegex(M.BladUzytkownika, "gita"):
            ed.obsluz("POST", "/api/commit", {}, {"miejsce": M.OGOLNE})

    def test_start_pod_claude_tylko_z_domem_w_tmp(self):
        tmp = tempfile.gettempdir()
        with self.assertRaises(SystemExit):
            serwer.sprawdz_start(tmp, tmp, {"CLAUDECODE": "1"}, dom=Path.home())
        serwer.sprawdz_start(tmp, tmp, {"CLAUDECODE": "1"}, dom=self.dom)


OGOLNE_USTAWIENIA = {"model": "opus", "statusLine": {"type": "command", "command": "~/pasek.sh"},
                     "permissions": {"allow": ["Bash(ls)"]},
                     "sandbox": {"filesystem": {"allowRead": ["~/.claude/skills", "~/.claude/projects"]}}}


def zwykly_json(d):
    return json.dumps(d, ensure_ascii=False, indent=2) + "\n"  # jak zapisuje ./wgraj-ogolne


class ZOgolnymiUstawieniami(SrodowiskoUprawnien):
    def setUp(self):
        super().setUp()
        self.projekt("alfa", WZOR_USTAWIEN)
        self.dom = self.tmp / "dom"
        self.plik = self.dom / ".claude/settings.json"
        self.plik.parent.mkdir(parents=True)
        self.plik.write_text(zwykly_json(OGOLNE_USTAWIENIA))

    def wszystkie(self):
        return M.z_ogolnymi(self.miejsca(), M.ogolne(self.dom))

    def plan_og(self, miejsce, akcja, **dane):
        return U.plan(self.wszystkie(), miejsce, akcja, dane)

    def komorki(self):
        return {w["id"]: w["komorki"] for w in U.macierz(self.wszystkie())["wiersze"]}


class TestUstawieniaOgolne(ZOgolnymiUstawieniami):
    def test_kolumna_bez_oceny_wzgledem_wzoru(self):
        k = self.komorki()
        self.assertEqual(k["sandbox.enabled"], {"wzor": "jest", M.OGOLNE: "brak", "alfa": "jak-wzor"})
        self.assertEqual(k["permissions.allow|Bash(ls)"][M.OGOLNE], "jest")
        self.assertEqual(k["inne|model"], {"wzor": "brak", M.OGOLNE: "jest", "alfa": "brak"})
        self.assertEqual(k["permissions.deny|mcp__terminal__*"][M.OGOLNE], "brak")
        self.assertEqual(k["sandbox.filesystem.allowRead|~/.claude/skills"][M.OGOLNE], "jest")

    def test_wyjatek_w_ogolnych_odkrywa_zakaz_projektu(self):
        s = json.loads(json.dumps(WZOR_USTAWIEN))
        s["sandbox"]["filesystem"]["allowRead"] = ["."]
        s["permissions"]["deny"] = [w for w in s["permissions"]["deny"] if not w.startswith("Read(")]
        self.projekt("beta", s)
        wiersz = "permissions.deny|Read(~/.claude/sessions/**)"
        self.assertEqual(self.komorki()[wiersz]["beta"], "pokryty")
        og = json.loads(json.dumps(OGOLNE_USTAWIENIA))
        og["sandbox"]["filesystem"]["allowRead"].append("~/.claude")
        self.plik.write_text(zwykly_json(og))
        self.assertEqual(self.komorki()[wiersz]["beta"], "luz")

    def test_szczegoly_z_plikiem_w_domu(self):
        s = U.szczegoly(self.wszystkie(), M.OGOLNE, "inne|model")
        self.assertEqual((s["plik"], s["wartosc"]), ("~/.claude/settings.json", "opus"))

    def test_zmiana_nie_gubi_kluczy_spoza_izolacji(self):
        p = self.plan_og(M.OGOLNE, "ustaw", klucz="sandbox.enabled", wartosc=True)
        self.assertEqual([z.sciezka for z in p.zmiany], [USTAWIENIA])
        nowe = json.loads(p.zmiany[0].nowa)
        oczekiwane = json.loads(json.dumps(OGOLNE_USTAWIENIA))
        oczekiwane["sandbox"]["enabled"] = True
        self.assertEqual(nowe, oczekiwane)
        self.assertEqual(p.zmiany[0].nowa, zwykly_json(oczekiwane), "format pliku zostaje")
        self.assertEqual(p.poluzowania, [])

    def test_bez_poluzowan_w_podgladzie(self):
        p = self.plan_og(M.OGOLNE, "dodaj", lista="sandbox.network.allowedDomains", wpis="example.com")
        self.assertEqual(p.poluzowania, [])
        self.assertEqual(json.loads(p.zmiany[0].nowa)["model"], "opus")

    def test_kopiowanie_w_obie_strony(self):
        p = self.plan_og(M.OGOLNE, "kopiuj", z="wzor", id="permissions.deny|mcp__terminal__*")
        self.assertIn("mcp__terminal__*", json.loads(p.zmiany[0].nowa)["permissions"]["deny"])
        p = self.plan_og("alfa", "kopiuj", z=M.OGOLNE, id="permissions.allow|Bash(ls)")
        przed = WZOR_USTAWIEN["permissions"].get("allow", [])
        self.assertEqual(json.loads(p.zmiany[0].nowa)["permissions"]["allow"], przed + ["Bash(ls)"])
        self.assertTrue(p.poluzowania)

    def test_znaczniki_wzoru_nie_trafiaja_do_ogolnych(self):
        wzor = json.loads(json.dumps(WZOR_USTAWIEN))
        wzor["sandbox"]["filesystem"]["denyRead"].append("__FOLDER_PROJEKTU__/sekret")
        (self.centrala / "wzor" / USTAWIENIA).write_text(json.dumps(wzor, indent=2))
        with self.assertRaisesRegex(M.BladUzytkownika, "znacznik"):
            self.plan_og(M.OGOLNE, "kopiuj", z="wzor", id="sandbox.filesystem.denyRead|__FOLDER_PROJEKTU__/sekret")

    def test_zapis_przez_serwer_z_kopia_i_uwaga(self):
        ed = serwer.Edytor(self.centrala, self.baza, dom=self.dom)
        _, m = ed.obsluz("GET", "/api/miejsca", {}, {})
        self.assertEqual(m["ogolne"]["sciezki"]["uprawnienia"], str(self.plik))
        dane = {"miejsce": M.OGOLNE, "akcja": "ustaw", "dane": {"klucz": "sandbox.enabled", "wartosc": True}}
        _, w = ed.obsluz("POST", "/api/uprawnienia/podglad", {}, dane)
        kod, z = ed.obsluz("POST", "/api/uprawnienia/zapisz", {}, {**dane, "znacznik": w["znacznik"]})
        self.assertEqual(kod, 200)
        self.assertEqual(len(z["kopie"]), 1)
        self.assertTrue(Path(z["kopie"][0]).name.startswith("settings.json.kopia-"))
        self.assertEqual(json.loads(Path(z["kopie"][0]).read_text()), OGOLNE_USTAWIENIA)
        self.assertIn("wgraj-ogolne", z["uwaga"])
        self.assertIn("dopisuje", z["uwaga"])
        self.assertNotIn("nadpisze", z["uwaga"])
        self.assertIs(json.loads(self.plik.read_text())["sandbox"]["enabled"], True)
        self.assertEqual(json.loads(self.plik.read_text())["model"], "opus")


if __name__ == "__main__":
    unittest.main()
