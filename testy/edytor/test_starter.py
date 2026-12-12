"""Krok „1. Starter” na ekranie głównym edytora: zmiany do przejęcia z ~/.claude (kierunek z historii startera),
akcje „Przejmij”, „Wgraj do ~/.claude” i „Pomiń” (pamiętane, dopóki treść się nie zmieni)."""
import shutil
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skrypty" / "edytor"))

import globalne as G  # noqa: E402
import miejsca as M  # noqa: E402
import starter as S  # noqa: E402
from test_globalne import OGOLNY, PELNA, ZeStarterem  # noqa: E402
from test_szkielet import SKILL, git  # noqa: E402


class Baza(ZeStarterem):
    def setUp(self):
        super().setUp()
        with open(self.starter / ".gitignore", "a") as f:  # jak w starterze: pominięcia poza gitem
            f.write(S.POMINIETE + "\n")
        git(self.starter, "commit", "-qam", "pominięcia poza gitem")

    def pozycje(self, poczatek="ogolne:"):
        kod, w = self.ed.obsluz("GET", "/api/starter", {}, {})
        self.assertEqual(kod, 200)
        return {p["id"]: p for p in w["pozycje"] if p["id"].startswith(poczatek)}

    def akcja(self, co, id_):
        kod, w = self.ed.obsluz("POST", f"/api/starter/{co}", {}, {"id": id_})
        self.assertEqual(kod, 200)
        return w

    def zmien_w_starterze(self, sciezka, tresc):
        p = self.w_starterze(sciezka)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(tresc)
        git(self.starter, "add", "-A")
        git(self.starter, "commit", "-qm", "zmiana w starterze")


class Pozycje(Baza):
    def test_zgodne_bez_pozycji(self):
        self.assertEqual(self.pozycje(), {})

    def test_skill_zmieniony_w_claude_do_startera_i_przejmij(self):
        self.w_domu("skills/budget/SKILL.md").write_text(OGOLNY.format(n="budget") + "Z innego projektu.\n")
        p = self.pozycje()["ogolne:skill:budget"]
        self.assertEqual((p["rodzaj"], p["nazwa"], p["kierunek"]), ("skill", "budget", "do-startera"))
        self.assertIn("+Z innego projektu.", p["roznica"])
        w = self.akcja("przejmij", "ogolne:skill:budget")
        self.assertTrue(w["commit"])
        self.assertEqual(self.w_starterze("skills/budget/SKILL.md").read_text(), OGOLNY.format(n="budget") + "Z innego projektu.\n")
        self.assertTrue(self.czysty_starter())
        self.assertEqual(self.pozycje(), {})

    def test_skill_zmieniony_w_starterze_do_claude_i_wgraj(self):
        self.zmien_w_starterze("skills/budget/SKILL.md", OGOLNY.format(n="budget") + "Nowsze w starterze.\n")
        p = self.pozycje()["ogolne:skill:budget"]
        self.assertEqual(p["kierunek"], "do-claude")
        self.assertIn("+Nowsze w starterze.", p["roznica"], "różnica pokazuje skutek wgrania")
        self.assertIn("+++ starter/skrypty/globalne/skills/budget/SKILL.md", p["roznica"])
        with self.assertRaisesRegex(M.BladUzytkownika, "nowsz"):
            self.ed.obsluz("POST", "/api/starter/przejmij", {}, {"id": "ogolne:skill:budget"})
        self.akcja("wgraj", "ogolne:skill:budget")
        self.assertEqual(self.w_domu("skills/budget/SKILL.md").read_text(), OGOLNY.format(n="budget") + "Nowsze w starterze.\n")
        self.assertEqual(self.pozycje(), {})

    def test_nowe_linie_po_obu_stronach_to_obie(self):
        self.zmien_w_starterze("skills/budget/SKILL.md", OGOLNY.format(n="budget") + "Nowsze w starterze.\n")
        self.w_domu("skills/budget/SKILL.md").write_text(OGOLNY.format(n="budget") + "Własne w ~/.claude.\n")
        self.assertEqual(self.pozycje()["ogolne:skill:budget"]["kierunek"], "obie")
        self.akcja("przejmij", "ogolne:skill:budget")  # wybór użytkownika: obie akcje dozwolone
        self.assertEqual(self.pozycje(), {})

    def test_bez_nowych_linii_w_claude_starter_nowszy(self):
        """~/.claude nie pasuje do żadnej wersji startera, ale każda jego linia była w starterze (np. jedna zmiana
        wgrana, a późniejszej brak): nowszy jest starter, przejęcie skasowałoby nową linię."""
        baza = OGOLNY.format(n="budget")
        self.zmien_w_starterze("skills/budget/SKILL.md", baza + "A.\n")
        self.zmien_w_starterze("skills/budget/SKILL.md", "Nowa na górze.\n" + baza + "A.\nB.\n")
        self.w_domu("skills/budget/SKILL.md").write_text(baza + "A.\nB.\n")
        self.assertEqual(self.pozycje()["ogolne:skill:budget"]["kierunek"], "do-claude")

    def test_skill_tylko_w_claude_i_niewgrany(self):
        (self.w_domu("skills/moj")).mkdir()
        self.w_domu("skills/moj/SKILL.md").write_text(OGOLNY.format(n="moj"))
        shutil.rmtree(self.w_domu("skills/wspolny"))
        p = self.pozycje()
        self.assertEqual(p["ogolne:skill:moj"]["kierunek"], "do-startera")
        self.assertEqual(p["ogolne:skill:wspolny"]["kierunek"], "do-claude")

    def test_zasady_w_obie_strony(self):
        (self.starter / G.WYBOR).write_text("pelna\n")
        self.w_domu("CLAUDE.md").write_text(PELNA + "- Dopisane w innym projekcie.\n")
        p = self.pozycje()["ogolne:zasady"]
        self.assertEqual((p["rodzaj"], p["kierunek"]), ("zasady", "do-startera"))
        self.akcja("przejmij", "ogolne:zasady")
        self.assertEqual(self.w_starterze("osobiste/CLAUDE.md").read_text(), PELNA + "- Dopisane w innym projekcie.\n")
        self.assertEqual(self.pozycje(), {})
        self.zmien_w_starterze("osobiste/CLAUDE.md", PELNA + "- Nowsze w starterze.\n")
        self.assertEqual(self.pozycje()["ogolne:zasady"]["kierunek"], "do-claude")
        self.akcja("wgraj", "ogolne:zasady")
        self.assertEqual(self.w_domu("CLAUDE.md").read_text(), PELNA + "- Nowsze w starterze.\n")

    def test_pomin_az_do_kolejnej_zmiany(self):
        self.w_domu("skills/budget/SKILL.md").write_text("eksperyment\n")
        self.akcja("pomin", "ogolne:skill:budget")
        self.assertEqual(self.pozycje(), {})
        self.assertEqual(self.ed.obsluz("GET", "/api/starter", {}, {})[1]["pominiete"], 1)
        self.assertTrue(self.czysty_starter(), "pominięcia są poza gitem")
        self.w_domu("skills/budget/SKILL.md").write_text("eksperyment 2\n")
        self.assertIn("ogolne:skill:budget", self.pozycje())

    def test_zepsuty_plik_pominiec_to_nic_pominietego(self):
        self.w_domu("skills/budget/SKILL.md").write_text("eksperyment\n")
        (self.starter / S.POMINIETE).write_text("{zepsuty")
        self.assertIn("ogolne:skill:budget", self.pozycje())
        self.akcja("pomin", "ogolne:skill:budget")
        self.assertEqual(self.pozycje(), {})

    def test_nieznana_pozycja(self):
        for co in ("przejmij", "wgraj", "pomin"):
            with self.assertRaisesRegex(M.BladUzytkownika, "Nie ma takiej"):
                self.ed.obsluz("POST", f"/api/starter/{co}", {}, {"id": "ogolne:skill:nie-ma"})


class ZProjektow(Baza):
    """Skille wzoru zmienione w projektach (po zamianie wartości projektu na znaczniki wzoru)."""
    NAPRAWA = SKILL.format(n="naprawa")

    def projekty(self):
        return self.pozycje("projekt:")

    def skill_w(self, katalog, nazwa, tresc, opis="zmiana w projekcie"):
        p = katalog / ".claude/skills" / nazwa / "SKILL.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(tresc)
        git(katalog, "add", "-A")
        git(katalog, "commit", "-qm", opis)

    def wzor(self, nazwa, tresc):
        self.skill_w(self.starter / "wzor", nazwa, tresc, "wzór")

    def test_dopisek_w_projekcie_do_startera_i_przejmij(self):
        self.skill_w(self.a, "naprawa", self.NAPRAWA.replace("__NAZWA__", "alfa") + "Nowa linia dla alfa.\n")
        p = self.projekty()["projekt:alfa:skill:naprawa"]
        self.assertEqual((p["rodzaj"], p["nazwa"], p["skad"], p["kierunek"]), ("skill", "naprawa", "alfa", "do-startera"))
        self.assertIn("+Nowa linia dla __NAZWA__.", p["roznica"], "wartości projektu wracają do znaczników")
        w = self.akcja("przejmij", "projekt:alfa:skill:naprawa")
        self.assertTrue(w["commit"])
        self.assertEqual((self.starter / "wzor/.claude/skills/naprawa/SKILL.md").read_text(),
                         self.NAPRAWA + "Nowa linia dla __NAZWA__.\n")
        self.assertTrue(self.czysty_starter())
        self.assertNotIn("projekt:alfa:skill:naprawa", self.projekty())

    def test_stara_wersja_w_projekcie_to_nie_pozycja(self):
        self.wzor("naprawa", self.NAPRAWA + "Nowsze we wzorze.\n")
        self.assertNotIn("projekt:alfa:skill:naprawa", self.projekty())

    def test_zmiany_po_obu_stronach_to_obie(self):
        self.wzor("naprawa", self.NAPRAWA + "Nowsze we wzorze.\n")
        self.skill_w(self.a, "naprawa", self.NAPRAWA.replace("__NAZWA__", "alfa") + "Własne alfa.\n")
        self.assertEqual(self.projekty()["projekt:alfa:skill:naprawa"]["kierunek"], "obie")

    def test_obie_z_projektu_tylko_pomin(self):
        self.wzor("naprawa", self.NAPRAWA + "Nowsze we wzorze.\n")
        self.skill_w(self.a, "naprawa", self.NAPRAWA.replace("__NAZWA__", "alfa") + "Własne alfa.\n")
        self.assertIn("/aktualizuj-projekt", self.projekty()["projekt:alfa:skill:naprawa"]["opis"])
        with self.assertRaisesRegex(M.BladUzytkownika, "/aktualizuj-projekt"):
            self.akcja("przejmij", "projekt:alfa:skill:naprawa")
        self.assertEqual((self.starter / "wzor/.claude/skills/naprawa/SKILL.md").read_text(),
                         self.NAPRAWA + "Nowsze we wzorze.\n", "wzór nietknięty")
        self.akcja("pomin", "projekt:alfa:skill:naprawa")
        self.assertNotIn("projekt:alfa:skill:naprawa", self.projekty())

    def test_skill_spoza_wzoru_i_identyczny_to_nie_pozycja(self):
        self.assertEqual(set(self.projekty()), {"projekt:alfa:skill:prototyp"})  # wlasny – spoza wzoru, naprawa – jak wzór

    def test_dwie_wersje_przejecie_jednej_chowa_druga(self):
        self.skill_w(self.a, "naprawa", self.NAPRAWA.replace("__NAZWA__", "alfa") + "Wersja pierwsza.\n")
        self.skill_w(self.b, "naprawa", self.NAPRAWA.replace("__NAZWA__", "beta") + "Wersja druga.\n")
        self.assertIn("projekt:beta:skill:naprawa", self.projekty())
        self.akcja("przejmij", "projekt:alfa:skill:naprawa")
        p = self.projekty()
        self.assertNotIn("projekt:alfa:skill:naprawa", p)
        self.assertNotIn("projekt:beta:skill:naprawa", p, "użyta inna wersja")
        self.assertEqual(self.ed.obsluz("GET", "/api/starter", {}, {})[1]["pominiete"], 1)

    def test_wgrac_do_projektu_sie_nie_da(self):
        self.skill_w(self.a, "naprawa", self.NAPRAWA.replace("__NAZWA__", "alfa") + "Nowa.\n")
        with self.assertRaisesRegex(M.BladUzytkownika, "Aktualizuj"):
            self.ed.obsluz("POST", "/api/starter/wgraj", {}, {"id": "projekt:alfa:skill:naprawa"})


if __name__ == "__main__":
    unittest.main()
