"""Skille i zasady ogólne: źródło w starterze (skrypty/globalne/), zapis z commitem i od razu wgranie do ~/.claude
(tymczasowy dom), rozjazd ~/.claude ze starterem i akcje „Przejmij do startera” i „Przywróć ze startera”."""
import shutil
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skrypty" / "edytor"))

import globalne as G  # noqa: E402
import miejsca as M  # noqa: E402
import serwer  # noqa: E402
import skille  # noqa: E402
from test_szkielet import SKILL, Srodowisko, git  # noqa: E402

KROTKA = "# Zasady\n\n- Po polsku: krótko.\n"
PELNA = "# Zasady\n\n- Po polsku: krótko.\n- Karta decyzji: zawsze kartą.\n"
KARTA = "zasady/karta decyzji"
OGOLNY = "---\nname: {n}\ndescription: Ogólny {n}.\n---\n\nTreść {n}.\n"


class ZeStarterem(Srodowisko):
    def setUp(self):
        super().setUp()
        g = self.starter / "skrypty/globalne"
        for n in ("budget", "wspolny"):
            (g / "skills" / n).mkdir(parents=True)
            (g / "skills" / n / "SKILL.md").write_text(OGOLNY.format(n=n))
        (g / "osobiste").mkdir()
        (g / "CLAUDE.md").write_text(KROTKA)
        (g / "osobiste/CLAUDE.md").write_text(PELNA)
        (self.starter / ".gitignore").write_text(G.WYBOR + "\n")  # jak w starterze: wybór wersji poza gitem
        git(self.starter, "add", "-A")
        git(self.starter, "commit", "-qm", "globalne")
        self.dom = self.tmp / "dom"
        (self.dom / ".claude").mkdir(parents=True)
        shutil.copytree(g / "skills", self.dom / ".claude/skills")
        (self.dom / ".claude/CLAUDE.md").write_text(PELNA)
        self.ed = serwer.Edytor(self.starter, self.baza, dom=self.dom)

    # pomocnicze
    def w_domu(self, sciezka):
        return self.dom / ".claude" / sciezka

    def w_starterze(self, sciezka):
        return self.starter / "skrypty/globalne" / sciezka

    def zapisz(self, rodzaj, akcja, **dane):
        d = {"miejsce": M.OGOLNE, "akcja": akcja, "dane": dane}
        _, p = self.ed.obsluz("POST", f"/api/{rodzaj}/podglad", {}, d)
        kod, w = self.ed.obsluz("POST", f"/api/{rodzaj}/zapisz", {}, {**d, "znacznik": p["znacznik"]})
        self.assertEqual(kod, 200)
        return p, w

    def ostatni_commit(self):
        return git(self.starter, "log", "-1", "--format=%s%n%b")

    def czysty_starter(self):
        return git(self.starter, "status", "--porcelain") == ""

    def odlozone(self, nazwa):
        return sorted((self.dom / ".claude/skille-poprzednie").glob(f"*/{nazwa}"))

    def rozjazd(self):
        _, m = self.ed.obsluz("GET", "/api/miejsca", {}, {})
        return m["ogolne"]["rozjazd"]

    def komorka(self, rodzaj, id_):
        _, x = self.ed.obsluz("GET", f"/api/{rodzaj}/macierz", {}, {})
        return {w["id"]: w for w in x["wiersze"]}[id_]["komorki"][M.OGOLNE]


class TestWersjaZasad(ZeStarterem):
    def test_zapamietany_wybor_wazniejszy_niz_tresc(self):
        (self.starter / G.WYBOR).write_text("krotka\n")
        self.assertEqual(G.wersja_zasad(self.starter, self.dom), ("krotka", "wybor"))

    def test_bez_wyboru_rozpoznana_po_tresci(self):
        self.assertEqual(G.wersja_zasad(self.starter, self.dom), ("pelna", "tresc"))
        self.w_domu("CLAUDE.md").write_text(KROTKA)
        self.assertEqual(G.wersja_zasad(self.starter, self.dom), ("krotka", "tresc"))

    def test_bez_wyboru_i_niepasujaca_tresc(self):
        self.w_domu("CLAUDE.md").write_text("moje\n")
        self.assertEqual(G.wersja_zasad(self.starter, self.dom), (None, None))
        (self.starter / G.WYBOR).write_text("cos-innego\n")
        self.assertEqual(G.wersja_zasad(self.starter, self.dom), (None, None))

    def test_kolumna_czyta_pliki_startera(self):
        (self.starter / G.WYBOR).write_text("krotka\n")
        og = G.miejsce(self.starter, self.dom)
        self.assertTrue(og.ogolne)
        self.assertEqual(og.plik(".claude/skills/budget/SKILL.md"), self.w_starterze("skills/budget/SKILL.md").resolve())
        self.assertEqual(og.plik(".claude/CLAUDE.md"), self.w_starterze("CLAUDE.md").resolve())
        self.assertEqual(og.plik(".claude/zasady-wylaczone.md"), self.w_starterze("zasady-wylaczone.md").resolve())
        _, m = self.ed.obsluz("GET", "/api/miejsca", {}, {})
        self.assertEqual(m["ogolne"]["tylko_odczyt"], [])
        self.assertEqual(m["ogolne"]["sciezki"]["zasady"], str(self.w_starterze("CLAUDE.md").resolve()))


class TestZapisSkilla(ZeStarterem):
    def test_edycja_w_starterze_z_commitem_i_wgraniem(self):
        nowa = OGOLNY.format(n="budget") + "Dopisek.\n"
        p, w = self.zapisz("skille", "edytuj", id="budget", pliki={"SKILL.md": nowa})
        self.assertEqual([z["sciezka"] for z in p["zmiany"]], ["skrypty/globalne/skills/budget/SKILL.md"])
        self.assertEqual(self.w_starterze("skills/budget/SKILL.md").read_text(), nowa)
        self.assertTrue(self.czysty_starter(), "zmiana zacommitowana")
        self.assertIn("budget", self.ostatni_commit())
        self.assertEqual(w["commit"], git(self.starter, "rev-parse", "--short", "HEAD").strip())
        self.assertEqual(self.w_domu("skills/budget/SKILL.md").read_text(), nowa, "wgrane do ~/.claude")
        [stara] = self.odlozone("budget")
        self.assertEqual((stara / "SKILL.md").read_text(), OGOLNY.format(n="budget"), "poprzednia wersja odłożona")
        self.assertTrue(any("budget" in t and "skille-poprzednie" in t for t in w["wgrane"]), w["wgrane"])
        self.assertEqual(self.komorka("skille", "budget"), "jest")

    def test_kopia_z_projektu_do_ogolnych(self):
        (self.a / ".claude/skills/wlasny/SKILL.md").write_text(OGOLNY.format(n="wlasny"))
        git(self.a, "commit", "-qam", "bez znacznika")
        p, w = self.zapisz("skille", "kopiuj", id="wlasny", z="alfa")
        self.assertTrue(self.w_starterze("skills/wlasny/SKILL.md").is_file())
        self.assertTrue(self.w_domu("skills/wlasny/SKILL.md").is_file())
        self.assertTrue(any("katalog" in u for u in p["uwagi"]), "nowy skill ogólny wymaga wpisu w katalogu formularza")
        self.assertTrue(self.czysty_starter())

    def test_znacznik_wzoru_nie_trafia_do_ogolnych(self):
        with self.assertRaisesRegex(M.BladUzytkownika, "znacznik"):
            self.zapisz("skille", "edytuj", id="budget", pliki={"SKILL.md": OGOLNY.format(n="budget") + "__NAZWA__\n"})

    def test_wylaczenie_i_wlaczenie(self):
        self.zapisz("skille", "wylacz", id="budget")
        self.assertFalse(self.w_starterze("skills/budget").exists())
        self.assertTrue(self.w_starterze("skille-wylaczone/budget/SKILL.md").is_file())
        self.assertFalse(self.w_domu("skills/budget").exists(), "zdjęty z ~/.claude")
        self.assertEqual(len(self.odlozone("budget")), 1)
        self.assertTrue(self.czysty_starter())
        self.assertEqual(self.komorka("skille", "budget"), "wylaczony")
        self.zapisz("skille", "wlacz", id="budget")
        self.assertEqual(self.w_domu("skills/budget/SKILL.md").read_text(), OGOLNY.format(n="budget"))
        self.assertEqual(self.komorka("skille", "budget"), "jest")

    def test_obce_zmiany_w_starterze_blokuja(self):
        self.w_starterze("skills/budget/SKILL.md").write_text("ręcznie\n")
        with self.assertRaisesRegex(M.BladUzytkownika, "niezacommitowane"):
            self.zapisz("skille", "edytuj", id="budget", pliki={"SKILL.md": OGOLNY.format(n="budget") + "x\n"})
        self.assertEqual(self.w_domu("skills/budget/SKILL.md").read_text(), OGOLNY.format(n="budget"))

    def test_kolumna_nie_ma_zbiorczego_commita(self):
        with self.assertRaisesRegex(M.BladUzytkownika, "od razu"):
            self.ed.obsluz("POST", "/api/commit", {}, {"miejsce": M.OGOLNE})


class TestZapisZasad(ZeStarterem):
    def test_wg_zapamietanej_wersji(self):
        (self.starter / G.WYBOR).write_text("krotka\n")
        self.w_domu("CLAUDE.md").write_text(PELNA)
        _, w = self.zapisz("zasady", "edytuj", id="zasady/po polsku", tekst="- Po polsku: bardzo krótko.")
        self.assertEqual(self.w_starterze("CLAUDE.md").read_text(), KROTKA.replace("krótko", "bardzo krótko"))
        self.assertEqual(self.w_starterze("osobiste/CLAUDE.md").read_text(), PELNA, "pełna bez zmian")
        self.assertEqual(self.w_domu("CLAUDE.md").read_text(), KROTKA.replace("krótko", "bardzo krótko"))
        [stara] = self.odlozone("CLAUDE.md")
        self.assertEqual(stara.read_text(), PELNA)
        self.assertTrue(self.czysty_starter())

    def test_rozpoznana_po_tresci(self):
        self.zapisz("zasady", "edytuj", id=KARTA, tekst="- Karta decyzji: tylko przy wyglądzie.")
        nowa = PELNA.replace("zawsze kartą", "tylko przy wyglądzie")
        self.assertEqual(self.w_starterze("osobiste/CLAUDE.md").read_text(), nowa)
        self.assertEqual(self.w_domu("CLAUDE.md").read_text(), nowa)

    def test_bez_wyboru_i_niepasujaca_tresc_bez_wgrania(self):
        self.w_domu("CLAUDE.md").write_text("# Zasady\n\n- Moje: inne.\n")
        _, w = self.zapisz("zasady", "edytuj", id=KARTA, tekst="- Karta decyzji: rzadko.")
        self.assertIn("rzadko", self.w_starterze("osobiste/CLAUDE.md").read_text())
        self.assertTrue(self.czysty_starter())
        self.assertEqual(self.w_domu("CLAUDE.md").read_text(), "# Zasady\n\n- Moje: inne.\n", "bez wgrania")
        self.assertFalse((self.dom / ".claude/skille-poprzednie").exists())
        self.assertTrue(any("nie wgrane" in t and "zainstaluj-globalne" in t for t in w["wgrane"]), w["wgrane"])

    def test_wylaczona_obok_pliku_wersji_bez_wgrania(self):
        self.zapisz("zasady", "wylacz", id=KARTA)
        self.assertIn("Karta decyzji", self.w_starterze("osobiste/zasady-wylaczone.md").read_text())
        self.assertNotIn("Karta decyzji", self.w_domu("CLAUDE.md").read_text())
        self.assertFalse(self.w_domu("zasady-wylaczone.md").exists())


class TestRozjazd(ZeStarterem):
    def test_zgodne_bez_rozjazdu(self):
        self.assertEqual(self.rozjazd(), {"skille": {}, "zasady": None})

    def test_skill_zmieniony_w_claude(self):
        self.w_domu("skills/budget/SKILL.md").write_text("zmiana z innego projektu\n")
        (self.w_domu("skills/budget/__pycache__")).mkdir()
        self.assertEqual(self.rozjazd()["skille"], {"budget": "rozjazd"})
        self.assertEqual(self.komorka("skille", "budget"), "rozjazd")
        s = skille.szczegoly(skille.z_ogolnymi(M.znajdz(self.starter, self.baza), self.dom), M.OGOLNE, "budget")
        self.assertEqual(s["rozjazd"]["stan"], "rozjazd")
        self.assertIn("+zmiana z innego projektu", s["rozjazd"]["roznica"])

    def test_skill_tylko_w_claude_i_niewgrany(self):
        (self.w_domu("skills/moj")).mkdir()
        self.w_domu("skills/moj/SKILL.md").write_text(OGOLNY.format(n="moj"))
        shutil.rmtree(self.w_domu("skills/wspolny"))
        self.assertEqual(self.rozjazd()["skille"], {"moj": "tylko-w-claude", "wspolny": "nie-wgrany"})
        self.assertEqual(self.komorka("skille", "moj"), "tylko-w-claude")
        self.assertEqual(self.komorka("skille", "wspolny"), "nie-wgrany")

    def test_przejmij_skill(self):
        self.w_domu("skills/budget/SKILL.md").write_text(OGOLNY.format(n="budget") + "Z innego projektu.\n")
        p, _ = self.zapisz("skille", "przejmij", id="budget")
        self.assertIn("przejęty", p["opis"])
        self.assertEqual(self.w_starterze("skills/budget/SKILL.md").read_text(), OGOLNY.format(n="budget") + "Z innego projektu.\n")
        self.assertTrue(self.czysty_starter())
        self.assertIn("budget", self.ostatni_commit())
        self.assertEqual(self.odlozone("budget"), [], "nic do odłożenia: ~/.claude już ma tę treść")
        self.assertEqual(self.rozjazd()["skille"], {})

    def test_przejmij_skill_tylko_z_claude(self):
        (self.w_domu("skills/moj")).mkdir()
        self.w_domu("skills/moj/SKILL.md").write_text(OGOLNY.format(n="moj"))
        self.zapisz("skille", "przejmij", id="moj")
        self.assertEqual(self.w_starterze("skills/moj/SKILL.md").read_text(), OGOLNY.format(n="moj"))
        self.assertEqual(self.rozjazd()["skille"], {})

    def test_przywroc_skill(self):
        self.w_domu("skills/budget/SKILL.md").write_text("zmiana ręczna\n")
        kod, w = self.ed.obsluz("POST", "/api/ogolne/przywroc", {}, {"rodzaj": "skille", "id": "budget"})
        self.assertEqual(kod, 200)
        self.assertEqual(self.w_domu("skills/budget/SKILL.md").read_text(), OGOLNY.format(n="budget"))
        [stara] = self.odlozone("budget")
        self.assertEqual((stara / "SKILL.md").read_text(), "zmiana ręczna\n")
        self.assertTrue(w["wgrane"])
        self.assertEqual(self.rozjazd()["skille"], {})
        with self.assertRaisesRegex(M.BladUzytkownika, "starterze"):
            self.ed.obsluz("POST", "/api/ogolne/przywroc", {}, {"rodzaj": "skille", "id": "nie-ma"})

    def test_zasady_zmienione_w_claude_przejmij_i_przywroc(self):
        (self.starter / G.WYBOR).write_text("pelna\n")
        zmienione = PELNA + "- Dopisane w innym projekcie.\n"
        self.w_domu("CLAUDE.md").write_text(zmienione)
        r = self.rozjazd()["zasady"]
        self.assertEqual((r["stan"], r["wersja"]), ("rozjazd", "pelna"))
        self.assertIn("+- Dopisane w innym projekcie.", r["roznica"])
        kod, w = self.ed.obsluz("POST", "/api/ogolne/przywroc", {}, {"rodzaj": "zasady"})
        self.assertEqual(self.w_domu("CLAUDE.md").read_text(), PELNA)
        self.assertEqual(self.odlozone("CLAUDE.md")[0].read_text(), zmienione)
        self.assertIsNone(self.rozjazd()["zasady"])
        self.w_domu("CLAUDE.md").write_text(zmienione)
        self.zapisz("zasady", "przejmij")
        self.assertEqual(self.w_starterze("osobiste/CLAUDE.md").read_text(), zmienione)
        self.assertTrue(self.czysty_starter())
        self.assertIsNone(self.rozjazd()["zasady"])

    def test_zasady_nieznanej_wersji(self):
        self.w_domu("CLAUDE.md").write_text("moje\n")
        r = self.rozjazd()["zasady"]
        self.assertEqual((r["stan"], r["wersja"]), ("nieznana-wersja", None))
        with self.assertRaisesRegex(M.BladUzytkownika, "zainstaluj-globalne"):
            self.ed.obsluz("POST", "/api/ogolne/przywroc", {}, {"rodzaj": "zasady"})
        self.assertEqual(self.w_domu("CLAUDE.md").read_text(), "moje\n")


if __name__ == "__main__":
    unittest.main()
