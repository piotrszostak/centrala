"""Skille ogólne (źródło w centrali, wgrane do ~/.claude/skills): kolumna, prawdziwy stan „wyłączony” w projekcie,
daty zmian. Zapis, wgranie i rozjazd: test_globalne.py."""
import json
import os
import subprocess
import sys
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skrypty" / "edytor"))

import miejsca as M  # noqa: E402
import serwer  # noqa: E402
import skille  # noqa: E402
from test_szkielet import SKILL, Srodowisko, git  # noqa: E402

STARA = 1600000000  # 2020-09-13
NOWA = 1900000000  # 2030-03-17


def czas(t):
    """Godzina z sekundami w czasie lokalnym, jak w API (do porównania dwóch dat z tego samego dnia)."""
    return datetime.fromtimestamp(t).strftime("%H:%M:%S")


def commit_z_data(repo, opis, kiedy):
    env = dict(os.environ, GIT_AUTHOR_DATE=f"@{kiedy} +0000", GIT_COMMITTER_DATE=f"@{kiedy} +0000")
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", opis], check=True, env=env, capture_output=True)


class ZOgolnymi(Srodowisko):
    def setUp(self):
        super().setUp()
        self.dom = self.tmp / "dom"
        for n in ("budget", "mindmap", "wspolny"):
            for p in (self.dom / ".claude/skills" / n, self.centrala / "skrypty/globalne/skills" / n):
                p.mkdir(parents=True)
                (p / "SKILL.md").write_text(SKILL.format(n=n))
                os.utime(p / "SKILL.md", (STARA, STARA))
        commit_z_data(self.centrala, "skille ogólne", STARA)
        self.wzor, self.alfa, self.beta = self.miejsca
        # beta: stare kopie zapasowe skilli ogólnych i wyłączenie w ustawieniach
        for n in ("budget", "mindmap"):
            p = self.beta.tresc / ".claude/skille-wylaczone" / n
            p.mkdir(parents=True)
            (p / "SKILL.md").write_text(SKILL.format(n=n))
        (self.beta.tresc / ".claude/settings.json").write_text(json.dumps({"skillOverrides": {"mindmap": "off"}}))
        # alfa: własna kopia skilla ogólnego „wspolny” i „budget” tylko na hasło użytkownika (ustawienia lokalne)
        (self.alfa.tresc / ".claude/skills/wspolny").mkdir(parents=True)
        (self.alfa.tresc / ".claude/skills/wspolny/SKILL.md").write_text(SKILL.format(n="wspolny"))
        (self.alfa.tresc / ".claude/settings.local.json").write_text(
            json.dumps({"skillOverrides": {"budget": "user-invocable-only", "naprawa": "off"}}))
        git(self.alfa.repo, "add", "-A")
        git(self.alfa.repo, "commit", "-qm", "wspolny")
        git(self.beta.repo, "add", "-A")
        git(self.beta.repo, "commit", "-qm", "kopie")
        self.wszystkie = skille.z_ogolnymi(self.miejsca, self.dom)

    def wiersze(self):
        return {w["id"]: w for w in skille.macierz(self.wszystkie)["wiersze"]}


class TestKolumna(ZOgolnymi):
    def test_kolumna_po_wzorze(self):
        self.assertEqual([m.id for m in self.wszystkie], ["wzor", M.OGOLNE, "alfa", "beta"])
        og = self.wszystkie[1]
        self.assertTrue(og.ogolne)
        self.assertFalse(og.wzor)
        self.assertEqual(og.plik(".claude/skills/budget/SKILL.md"),
                         self.centrala.resolve() / "skrypty/globalne/skills/budget/SKILL.md", "źródło w centrali")

    def test_bez_folderu_ogolnych_tez_kolumna(self):
        wszystkie = skille.z_ogolnymi(self.miejsca, self.tmp / "nie-ma")
        w = {r["id"]: r for r in skille.macierz(wszystkie)["wiersze"]}
        self.assertEqual(w["naprawa"]["komorki"][M.OGOLNE], "brak")

    def test_stany(self):
        w = self.wiersze()
        self.assertEqual(w["budget"]["komorki"],
                         {"wzor": "brak", M.OGOLNE: "jest", "alfa": "tylko-recznie", "beta": "dziala-ogolny"})
        self.assertEqual(w["mindmap"]["komorki"],
                         {"wzor": "brak", M.OGOLNE: "jest", "alfa": "dziala-ogolny", "beta": "wylaczony-ogolny"})
        self.assertEqual(w["wspolny"]["komorki"]["alfa"], "jak-ogolny")
        self.assertEqual(w["budget"]["opis"], "Opis budget")

    def test_skille_projektowe_jak_dotad(self):
        w = self.wiersze()
        self.assertEqual(w["naprawa"]["komorki"],
                         {"wzor": "jest", M.OGOLNE: "brak", "alfa": "jak-wzor", "beta": "wylaczony"},
                         "skillOverrides nie zmienia stanu skilla, którego nie ma w ~/.claude/skills")
        self.assertEqual(w["wlasny"]["komorki"]["alfa"], "tylko-tutaj")

    def test_inna_kopia_niz_ogolna(self):
        (self.alfa.tresc / ".claude/skills/wspolny/SKILL.md").write_text(SKILL.format(n="wspolny") + "dopisek\n")
        self.assertEqual(self.wiersze()["wspolny"]["komorki"]["alfa"], "inny")
        p = skille.szczegoly(self.wszystkie, "alfa", "wspolny")["odniesienie"]
        self.assertEqual(p["z"], M.OGOLNE, "bez wzoru porównanie ze skillem ogólnym")
        self.assertIn("+dopisek\n", p["roznica"])

    def test_lokalne_ustawienia_wazniejsze(self):
        (self.beta.tresc / ".claude/settings.local.json").write_text(json.dumps({"skillOverrides": {"mindmap": "on"}}))
        self.assertEqual(self.wiersze()["mindmap"]["komorki"]["beta"], "dziala-ogolny")

    def test_zle_ustawienia_nie_psuja_macierzy(self):
        (self.beta.tresc / ".claude/settings.json").write_text("{zepsute")
        self.assertEqual(self.wiersze()["mindmap"]["komorki"]["beta"], "dziala-ogolny")
        (self.beta.tresc / ".claude/settings.json").write_text(json.dumps({"skillOverrides": ["mindmap"]}))
        self.assertEqual(self.wiersze()["mindmap"]["komorki"]["beta"], "dziala-ogolny")

    def test_bez_kolumny_ogolnych_jak_dawniej(self):
        w = {r["id"]: r for r in skille.macierz(self.miejsca)["wiersze"]}
        self.assertEqual(w["budget"]["komorki"], {"wzor": "brak", "alfa": "brak", "beta": "wylaczony"})


class TestSzczegoly(ZOgolnymi):
    def test_stara_kopia_to_nie_wylaczenie(self):
        s = skille.szczegoly(self.wszystkie, "beta", "budget")
        self.assertFalse(s["istnieje"])
        self.assertEqual(s["ogolny"], {"stan": "dziala-ogolny", "stara_kopia": True, "nadpisanie": None})

    def test_wylaczony_w_ustawieniach(self):
        s = skille.szczegoly(self.wszystkie, "beta", "mindmap")
        self.assertEqual(s["ogolny"]["nadpisanie"], "off")
        s = skille.szczegoly(self.wszystkie, "alfa", "budget")
        self.assertEqual(s["ogolny"], {"stan": "tylko-recznie", "stara_kopia": False, "nadpisanie": "user-invocable-only"})

    def test_kolumna_ogolnych_i_skill_projektowy(self):
        s = skille.szczegoly(self.wszystkie, M.OGOLNE, "budget")
        self.assertTrue(s["istnieje"])
        self.assertIn("SKILL.md", s["pliki"])
        s = skille.szczegoly(self.wszystkie, "beta", "naprawa")
        self.assertFalse(s["wlaczony"])
        self.assertTrue(s["istnieje"])
        self.assertIsNone(s.get("ogolny"))


class TestPlany(ZOgolnymi):
    def plan(self, miejsce_id, akcja, **dane):
        return skille.plan(self.wszystkie, miejsce_id, akcja, dane)

    def test_kopia_wzoru_ze_znacznikiem_nie_trafia_do_ogolnych(self):
        with self.assertRaisesRegex(M.BladUzytkownika, "znacznik"):
            self.plan(M.OGOLNE, "kopiuj", id="naprawa", z="wzor")

    def test_zwykly_zapis_z_dziennikiem_odrzuca_ogolne(self):
        og = self.wszystkie[1]
        p = M.Plan("x", [M.Zmiana(".claude/skills/budget/SKILL.md", "x")])
        with self.assertRaises(M.BladUzytkownika):
            M.zapisz(og, p, M.znacznik(og, p), M.Dziennik())
        self.assertEqual((self.dom / ".claude/skills/budget/SKILL.md").read_text(), SKILL.format(n="budget"))

    def test_kopiuj_z_ogolnych_bez_znacznikow(self):
        (self.centrala / "skrypty/globalne/skills/budget/SKILL.md").write_text(
            SKILL.format(n="budget") + f"ścieżka {self.dom}, dom\n")
        p = self.plan("beta", "kopiuj", id="budget", z=M.OGOLNE)
        z = {x.sciezka: x.nowa for x in p.zmiany}
        self.assertEqual(z[".claude/skills/budget/SKILL.md"], SKILL.format(n="budget") + f"ścieżka {self.dom}, dom\n")
        self.assertIsNone(z[".claude/skille-wylaczone/budget/SKILL.md"])
        self.assertIn("z Ogólne", p.opis)

    def test_stara_kopia_nie_jest_zrodlem(self):
        with self.assertRaisesRegex(M.BladUzytkownika, "kopia zapasowa"):
            self.plan("alfa", "kopiuj", id="budget", z="beta")

    def test_usuniecie_starej_kopii(self):
        p = self.plan("beta", "usun", id="budget")
        self.assertEqual({x.sciezka: x.nowa for x in p.zmiany}, {".claude/skille-wylaczone/budget/SKILL.md": None})


class TestDaty(ZOgolnymi):
    def setUp(self):
        super().setUp()
        (self.alfa.tresc / ".claude/skills/prototyp/SKILL.md").write_text("jeszcze inna treść\n")
        commit_z_data(self.alfa.repo, "prototyp", NOWA)

    def test_data_commita_i_najnowsza(self):
        w = self.wiersze()["prototyp"]
        self.assertEqual(w["daty"]["alfa"], {"data": "2030-03-17", "czas": czas(NOWA), "zrodlo": "commit", "t": NOWA})
        self.assertEqual(w["daty"]["wzor"]["zrodlo"], "commit")
        self.assertNotIn("beta", w["daty"], "komórka bez treści nie ma daty")
        self.assertEqual(w["najnowsza"], ["alfa"])

    def test_takie_same_tresci_bez_najnowszej(self):
        self.assertEqual(self.wiersze()["naprawa"]["najnowsza"], [], "alfa ma treść wzoru po zamianie znaczników")

    def test_niezacommitowane_i_bez_gita(self):
        plik = self.wzor.tresc / ".claude/skills/prototyp/SKILL.md"
        plik.write_text(SKILL.format(n="prototyp") + "zmiana\n")
        os.utime(plik, (NOWA + 100, NOWA + 100))
        w = self.wiersze()
        self.assertEqual(w["prototyp"]["daty"]["wzor"], {"data": "2030-03-17", "czas": czas(NOWA + 100), "zrodlo": "zmiany",
                                                    "t": NOWA + 100})
        self.assertEqual(w["prototyp"]["najnowsza"], ["wzor"])
        self.assertEqual(w["budget"]["daty"][M.OGOLNE]["zrodlo"], "commit", "data z commita w centrali")
        self.assertEqual(w["budget"]["daty"][M.OGOLNE]["t"], STARA)

    def test_wylaczony_projektowy_ma_date_a_stara_kopia_nie(self):
        w = self.wiersze()
        self.assertIn("beta", w["naprawa"]["daty"])
        self.assertNotIn("beta", w["budget"]["daty"])

    def test_rozne_tresci_ogolnego_i_kopii(self):
        (self.alfa.tresc / ".claude/skills/wspolny/SKILL.md").write_text("inna\n")
        commit_z_data(self.alfa.repo, "wspolny", NOWA)
        self.assertEqual(self.wiersze()["wspolny"]["najnowsza"], ["alfa"])


class TestSerwer(ZOgolnymi):
    def test_api_kolumna_skilli(self):
        ed = serwer.Edytor(self.centrala, self.baza, dom=self.dom)
        kod, m = ed.obsluz("GET", "/api/miejsca", {}, {})
        self.assertEqual([x["id"] for x in m["miejsca"]], ["wzor", "alfa", "beta"])
        self.assertEqual(m["ogolne"]["id"], M.OGOLNE)
        self.assertEqual(m["ogolne"]["tylko_odczyt"], [])
        _, x = ed.obsluz("GET", "/api/skille/macierz", {}, {})
        self.assertEqual({r["id"]: r for r in x["wiersze"]}["budget"]["komorki"][M.OGOLNE], "jest")
        _, p = ed.obsluz("POST", "/api/skille/podglad", {}, {"miejsce": M.OGOLNE, "akcja": "usun", "dane": {"id": "budget"}})
        self.assertEqual([z["sciezka"] for z in p["zmiany"]], ["skrypty/globalne/skills/budget/SKILL.md"])
        kod, s = ed.obsluz("GET", "/api/skille/szczegoly", {"miejsce": M.OGOLNE, "id": "budget"}, {})
        self.assertTrue(s["istnieje"])
        with self.assertRaises(M.BladUzytkownika):
            ed.obsluz("POST", "/api/commit", {}, {"miejsce": M.OGOLNE})


if __name__ == "__main__":
    unittest.main()
