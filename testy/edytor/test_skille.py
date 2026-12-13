"""Rodzaj „skille”: plany edycji, wyłączania, włączania, kopiowania i usuwania skilli."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skrypty" / "edytor"))

import miejsca as M  # noqa: E402
import skille  # noqa: E402
from test_szkielet import SKILL, Srodowisko, git  # noqa: E402

SKRYPT = ".claude/skills/post-mortem/scripts/session_digest.py"
USTAWIENIA = json.dumps({"sandbox": {"excludedCommands": [f"python3 -I {SKRYPT} *"]}})


class Plany(Srodowisko):
    def setUp(self):
        super().setUp()
        self.wzor, self.alfa, self.beta = self.miejsca

    def plan(self, miejsce, akcja, **dane):
        return skille.plan(self.miejsca, miejsce.id, akcja, dane)

    def zmiany(self, plan):
        return {z.sciezka: z.nowa for z in plan.zmiany}

    def wykonaj(self, miejsce, plan):
        M.zapisz(miejsce, plan, M.znacznik(miejsce, plan), M.Dziennik())


class TestEdytuj(Plany):
    def test_edycja_skill_md_wlaczonego(self):
        nowa = SKILL.format(n="wlasny").replace("Treść", "Nowa treść")
        p = self.plan(self.alfa, "edytuj", id="wlasny", pliki={"SKILL.md": nowa})
        self.assertEqual(self.zmiany(p), {".claude/skills/wlasny/SKILL.md": nowa})
        self.assertIn("wlasny", p.opis)
        self.assertEqual(p.poluzowania, [])

    def test_edycja_wylaczonego_tam_gdzie_lezy(self):
        nowa = SKILL.format(n="naprawa") + "dopisek\n"
        p = self.plan(self.beta, "edytuj", id="naprawa", pliki={"SKILL.md": nowa})
        self.assertEqual(list(self.zmiany(p)), [".claude/skille-wylaczone/naprawa/SKILL.md"])

    def test_naglowek_wymagany(self):
        for zly in ("bez nagłówka\n", "---\nname: x\n---\n", "---\ndescription: d\n---\n", "---\nname: x\ndescription: d\n"):
            with self.assertRaisesRegex(M.BladUzytkownika, "name"):
                self.plan(self.alfa, "edytuj", id="wlasny", pliki={"SKILL.md": zly})

    def test_tylko_istniejace_pliki(self):
        with self.assertRaisesRegex(M.BladUzytkownika, "inne.md"):
            self.plan(self.alfa, "edytuj", id="wlasny", pliki={"inne.md": "x"})
        with self.assertRaises(M.BladUzytkownika):
            self.plan(self.alfa, "edytuj", id="wlasny", pliki={"../prototyp/SKILL.md": "x"})

    def test_bez_zmian_i_brak_skilla(self):
        with self.assertRaisesRegex(M.BladUzytkownika, "nie zmienia"):
            self.plan(self.alfa, "edytuj", id="wlasny", pliki={"SKILL.md": SKILL.format(n="wlasny")})
        with self.assertRaisesRegex(M.BladUzytkownika, "nie ma"):
            self.plan(self.beta, "edytuj", id="wlasny", pliki={"SKILL.md": SKILL.format(n="wlasny")})

    def test_zla_nazwa_i_akcja(self):
        for zla in ("../x", "Duza", "", "a b"):
            with self.assertRaisesRegex(M.BladUzytkownika, "Nazwa"):
                self.plan(self.alfa, "usun", id=zla)
        with self.assertRaises(M.BladUzytkownika):
            self.plan(self.alfa, "zgadnij", id="wlasny")


class TestWylaczWlacz(Plany):
    def test_wylacz_przenosi_pliki(self):
        (self.alfa.tresc / ".claude/skills/wlasny/odnosniki.md").write_text("odnośnik\n")
        p = self.plan(self.alfa, "wylacz", id="wlasny")
        self.assertEqual(self.zmiany(p), {
            ".claude/skills/wlasny/SKILL.md": None, ".claude/skills/wlasny/odnosniki.md": None,
            ".claude/skille-wylaczone/wlasny/SKILL.md": SKILL.format(n="wlasny"),
            ".claude/skille-wylaczone/wlasny/odnosniki.md": "odnośnik\n"})
        git(self.alfa.repo, "add", "-A")
        git(self.alfa.repo, "commit", "-qm", "odnośnik")
        self.wykonaj(self.alfa, p)
        self.assertEqual(skille.stan(M.znajdz(self.centrala, self.baza), "wlasny")["alfa"], "wylaczony")
        self.assertFalse((self.alfa.tresc / ".claude/skills/wlasny").exists())

    def test_wlacz_we_wzorze(self):
        p = self.plan(self.wzor, "wylacz", id="naprawa")
        self.assertIn(".claude/skille-wylaczone/naprawa/SKILL.md", self.zmiany(p))
        self.wykonaj(self.wzor, p)
        self.assertTrue((self.centrala / "wzor/.claude/skille-wylaczone/naprawa/SKILL.md").is_file())
        p = self.plan(self.beta, "wlacz", id="naprawa")
        self.assertEqual(set(self.zmiany(p)), {".claude/skille-wylaczone/naprawa/SKILL.md", ".claude/skills/naprawa/SKILL.md"})

    def test_odmowy(self):
        with self.assertRaisesRegex(M.BladUzytkownika, "wyłączony"):
            self.plan(self.beta, "wylacz", id="naprawa")
        with self.assertRaisesRegex(M.BladUzytkownika, "włączony"):
            self.plan(self.alfa, "wlacz", id="wlasny")

    def test_plik_binarny_blokuje_przeniesienie(self):
        (self.alfa.tresc / ".claude/skills/wlasny/obraz.png").write_bytes(b"\x89PNG\xff\x00")
        with self.assertRaisesRegex(M.BladUzytkownika, "obraz.png"):
            self.plan(self.alfa, "wylacz", id="wlasny")

    def test_pycache_pomijany(self):
        pc = self.alfa.tresc / ".claude/skills/wlasny/__pycache__"
        pc.mkdir()
        (pc / "x.pyc").write_bytes(b"\xff\x00")
        p = self.plan(self.alfa, "wylacz", id="wlasny")
        self.assertFalse(any("__pycache__" in s for s in self.zmiany(p)))


class TestKopiuj(Plany):
    def test_z_projektu_do_wzoru_ze_znacznikami(self):
        (self.alfa.tresc / ".claude/skills/wlasny/SKILL.md").write_text(SKILL.format(n="wlasny").replace("__NAZWA__", "alfa"))
        git(self.alfa.repo, "commit", "-qam", "zmiana")
        p = self.plan(self.wzor, "kopiuj", id="wlasny", z="alfa")
        self.assertEqual(self.zmiany(p), {".claude/skills/wlasny/SKILL.md": SKILL.format(n="wlasny")})
        self.assertEqual(p.opis, "skill wlasny: z alfa do wzoru")

    def test_pelna_podmiana_z_usunieciem_zbednych(self):
        (self.alfa.tresc / ".claude/skills/naprawa/stary.md").write_text("stary\n")
        p = self.plan(self.alfa, "kopiuj", id="naprawa", z="wzor")
        self.assertEqual(self.zmiany(p), {".claude/skills/naprawa/stary.md": None})
        self.assertEqual(p.opis, "skill naprawa: ze wzoru do alfa")

    def test_do_miejsca_z_wylaczonym_jako_wlaczony(self):
        p = self.plan(self.beta, "kopiuj", id="prototyp", z="wzor")
        self.assertEqual(self.zmiany(p), {".claude/skills/prototyp/SKILL.md": SKILL.format(n="prototyp").replace("__NAZWA__", "beta")})
        p = self.plan(self.beta, "kopiuj", id="naprawa", z="alfa")
        z = self.zmiany(p)
        self.assertIsNone(z[".claude/skille-wylaczone/naprawa/SKILL.md"])
        self.assertIn("w beta", z[".claude/skills/naprawa/SKILL.md"])

    def test_odmowy(self):
        with self.assertRaisesRegex(M.BladUzytkownika, "nie ma"):
            self.plan(self.wzor, "kopiuj", id="wlasny", z="beta")
        with self.assertRaises(M.BladUzytkownika):
            self.plan(self.alfa, "kopiuj", id="wlasny", z="alfa")
        with self.assertRaises(M.BladUzytkownika):
            self.plan(self.alfa, "kopiuj", id="naprawa", z="nieznane")


class TestUsun(Plany):
    def test_usun_wlaczony_i_wylaczony(self):
        self.assertEqual(self.zmiany(self.plan(self.alfa, "usun", id="prototyp")), {".claude/skills/prototyp/SKILL.md": None})
        self.assertEqual(self.zmiany(self.plan(self.beta, "usun", id="naprawa")),
                         {".claude/skille-wylaczone/naprawa/SKILL.md": None})
        with self.assertRaisesRegex(M.BladUzytkownika, "nie ma"):
            self.plan(self.beta, "usun", id="prototyp")


class TestPoluzowania(Plany):
    def setUp(self):
        super().setUp()
        for m in (self.wzor, self.alfa):
            (m.tresc / ".claude").mkdir(exist_ok=True)
            (m.tresc / ".claude/settings.json").write_text(USTAWIENIA)
        skill = self.wzor.tresc / ".claude/skills/post-mortem"
        (skill / "scripts").mkdir(parents=True)
        (skill / "SKILL.md").write_text(SKILL.format(n="post-mortem"))
        (skill / "scripts/session_digest.py").write_text("print('wzor')\n")
        git(self.centrala, "add", "-A")
        git(self.centrala, "commit", "-qm", "post-mortem")

    def test_kopia_skryptu_spoza_sandboxa(self):
        p = self.plan(self.alfa, "kopiuj", id="post-mortem", z="wzor")
        self.assertEqual(len(p.poluzowania), 1)
        self.assertIn(SKRYPT, p.poluzowania[0])
        self.assertIn("poza sandboxem", p.poluzowania[0])

    def test_edycja_skryptu_tak_a_samego_opisu_nie(self):
        p = self.plan(self.wzor, "edytuj", id="post-mortem", pliki={"scripts/session_digest.py": "print('inny')\n"})
        self.assertEqual(len(p.poluzowania), 1)
        p = self.plan(self.wzor, "edytuj", id="post-mortem", pliki={"SKILL.md": SKILL.format(n="post-mortem") + "x\n"})
        self.assertEqual(p.poluzowania, [])

    def test_bez_wpisu_w_ustawieniach_bez_poluzowania(self):
        p = self.plan(self.beta, "kopiuj", id="post-mortem", z="wzor")
        self.assertEqual(p.poluzowania, [])


class TestSzczegoly(Plany):
    def test_pomijane_pliki(self):
        (self.alfa.tresc / ".claude/skills/wlasny/obraz.png").write_bytes(b"\x89PNG\xff\x00")
        s = skille.szczegoly(self.miejsca, "alfa", "wlasny")
        self.assertEqual(s["pominiete"], ["obraz.png"])
        self.assertEqual(list(s["pliki"]), ["SKILL.md"])


if __name__ == "__main__":
    unittest.main()
