"""Krok „1 Przejmij do centrali” w „Do zrobienia”: zmiany do przejęcia z ~/.claude (kierunek z historii centrali),
akcje „Przejmij”, „Wgraj do ~/.claude” i „Pomiń” (pamiętane, dopóki treść się nie zmieni)."""
import shutil
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skrypty" / "edytor"))

import globalne as G  # noqa: E402
import miejsca as M  # noqa: E402
import centrala as S  # noqa: E402
from test_globalne import OGOLNY, PELNA, ZCentrala  # noqa: E402
from test_szkielet import SKILL, git  # noqa: E402


class Baza(ZCentrala):
    def setUp(self):
        super().setUp()
        with open(self.centrala / ".gitignore", "a") as f:  # jak w centrali: pominięcia poza gitem
            f.write(S.POMINIETE + "\n")
        git(self.centrala, "commit", "-qam", "pominięcia poza gitem")

    def pozycje(self, poczatek="ogolne:"):
        kod, w = self.ed.obsluz("GET", "/api/centrala", {}, {})
        self.assertEqual(kod, 200)
        return {p["id"]: p for p in w["pozycje"] if p["id"].startswith(poczatek)}

    def akcja(self, co, id_):
        kod, w = self.ed.obsluz("POST", f"/api/centrala/{co}", {}, {"id": id_})
        self.assertEqual(kod, 200)
        return w

    def zmien_w_centrali(self, sciezka, tresc):
        p = self.w_centrali(sciezka)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(tresc)
        git(self.centrala, "add", "-A")
        git(self.centrala, "commit", "-qm", "zmiana w centrali")


class Pozycje(Baza):
    def test_zgodne_bez_pozycji(self):
        self.assertEqual(self.pozycje(), {})

    def test_skill_zmieniony_w_claude_do_centrali_i_przejmij(self):
        self.w_domu("skills/budget/SKILL.md").write_text(OGOLNY.format(n="budget") + "Z innego projektu.\n")
        p = self.pozycje()["ogolne:skill:budget"]
        self.assertEqual((p["rodzaj"], p["nazwa"], p["kierunek"]), ("skill", "budget", "do-centrali"))
        self.assertIn("+Z innego projektu.", p["roznica"])
        w = self.akcja("przejmij", "ogolne:skill:budget")
        self.assertTrue(w["commit"])
        self.assertEqual(self.w_centrali("skills/budget/SKILL.md").read_text(), OGOLNY.format(n="budget") + "Z innego projektu.\n")
        self.assertTrue(self.czysta_centrala())
        self.assertEqual(self.pozycje(), {})

    def test_skill_zmieniony_w_centrali_do_claude_i_wgraj(self):
        self.zmien_w_centrali("skills/budget/SKILL.md", OGOLNY.format(n="budget") + "Nowsze w centrali.\n")
        p = self.pozycje()["ogolne:skill:budget"]
        self.assertEqual(p["kierunek"], "do-claude")
        self.assertIn("+Nowsze w centrali.", p["roznica"], "różnica pokazuje skutek wgrania")
        self.assertIn("+++ centrala/skrypty/globalne/skills/budget/SKILL.md", p["roznica"])
        with self.assertRaisesRegex(M.BladUzytkownika, "nowsz"):
            self.ed.obsluz("POST", "/api/centrala/przejmij", {}, {"id": "ogolne:skill:budget"})
        self.akcja("wgraj", "ogolne:skill:budget")
        self.assertEqual(self.w_domu("skills/budget/SKILL.md").read_text(), OGOLNY.format(n="budget") + "Nowsze w centrali.\n")
        self.assertEqual(self.pozycje(), {})

    def test_skill_usuniety_z_centrali_wgraj_zdejmuje_z_claude(self):
        shutil.rmtree(self.w_centrali("skills/budget"))
        git(self.centrala, "add", "-A")
        git(self.centrala, "commit", "-qm", "usunięcie skilla")
        p = self.pozycje()["ogolne:skill:budget"]
        self.assertEqual((p["kierunek"], p["opis"]), ("do-claude", "usunięty z centrali"))
        w = self.akcja("wgraj", "ogolne:skill:budget")
        self.assertIn("zdjęty", w["wgrane"][0])
        self.assertFalse(self.w_domu("skills/budget").exists())
        self.assertEqual(self.pozycje(), {})

    def test_nowe_linie_po_obu_stronach_to_obie(self):
        self.zmien_w_centrali("skills/budget/SKILL.md", OGOLNY.format(n="budget") + "Nowsze w centrali.\n")
        self.w_domu("skills/budget/SKILL.md").write_text(OGOLNY.format(n="budget") + "Własne w ~/.claude.\n")
        self.assertEqual(self.pozycje()["ogolne:skill:budget"]["kierunek"], "obie")
        self.akcja("przejmij", "ogolne:skill:budget")  # wybór użytkownika: obie akcje dozwolone
        self.assertEqual(self.pozycje(), {})

    def test_bez_nowych_linii_w_claude_centrala_nowsza(self):
        """~/.claude nie pasuje do żadnej wersji centrali, ale każda jego linia była w centrali (np. jedna zmiana
        wgrana, a późniejszej brak): nowsza jest centrala, przejęcie skasowałoby nową linię."""
        baza = OGOLNY.format(n="budget")
        self.zmien_w_centrali("skills/budget/SKILL.md", baza + "A.\n")
        self.zmien_w_centrali("skills/budget/SKILL.md", "Nowa na górze.\n" + baza + "A.\nB.\n")
        self.w_domu("skills/budget/SKILL.md").write_text(baza + "A.\nB.\n")
        self.assertEqual(self.pozycje()["ogolne:skill:budget"]["kierunek"], "do-claude")

    def test_skill_tylko_w_claude_i_niewgrany(self):
        (self.w_domu("skills/moj")).mkdir()
        self.w_domu("skills/moj/SKILL.md").write_text(OGOLNY.format(n="moj"))
        shutil.rmtree(self.w_domu("skills/wspolny"))
        p = self.pozycje()
        self.assertEqual(p["ogolne:skill:moj"]["kierunek"], "do-centrali")
        self.assertEqual(p["ogolne:skill:wspolny"]["kierunek"], "do-claude")

    def test_zasady_w_obie_strony(self):
        (self.centrala / G.WYBOR).write_text("pelna\n")
        self.w_domu("CLAUDE.md").write_text(PELNA + "- Dopisane w innym projekcie.\n")
        p = self.pozycje()["ogolne:zasady"]
        self.assertEqual((p["rodzaj"], p["kierunek"]), ("zasady", "do-centrali"))
        self.akcja("przejmij", "ogolne:zasady")
        self.assertEqual(self.w_centrali("osobiste/CLAUDE.md").read_text(), PELNA + "- Dopisane w innym projekcie.\n")
        self.assertEqual(self.pozycje(), {})
        self.zmien_w_centrali("osobiste/CLAUDE.md", PELNA + "- Nowsze w centrali.\n")
        self.assertEqual(self.pozycje()["ogolne:zasady"]["kierunek"], "do-claude")
        self.akcja("wgraj", "ogolne:zasady")
        self.assertEqual(self.w_domu("CLAUDE.md").read_text(), PELNA + "- Nowsze w centrali.\n")

    def test_pomin_az_do_kolejnej_zmiany(self):
        self.w_domu("skills/budget/SKILL.md").write_text("eksperyment\n")
        self.akcja("pomin", "ogolne:skill:budget")
        self.assertEqual(self.pozycje(), {})
        self.assertEqual(self.ed.obsluz("GET", "/api/centrala", {}, {})[1]["pominiete"], 1)
        self.assertTrue(self.czysta_centrala(), "pominięcia są poza gitem")
        self.w_domu("skills/budget/SKILL.md").write_text("eksperyment 2\n")
        self.assertIn("ogolne:skill:budget", self.pozycje())

    def test_zepsuty_plik_pominiec_to_nic_pominietego(self):
        self.w_domu("skills/budget/SKILL.md").write_text("eksperyment\n")
        (self.centrala / S.POMINIETE).write_text("{zepsuty")
        self.assertIn("ogolne:skill:budget", self.pozycje())
        self.akcja("pomin", "ogolne:skill:budget")
        self.assertEqual(self.pozycje(), {})

    def test_nieznana_pozycja(self):
        for co in ("przejmij", "wgraj", "pomin"):
            with self.assertRaisesRegex(M.BladUzytkownika, "Nie ma takiej"):
                self.ed.obsluz("POST", f"/api/centrala/{co}", {}, {"id": "ogolne:skill:nie-ma"})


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
        self.skill_w(self.centrala / "wzor", nazwa, tresc, "wzór")

    def test_dopisek_w_projekcie_do_centrali_i_przejmij(self):
        self.skill_w(self.a, "naprawa", self.NAPRAWA.replace("__NAZWA__", "alfa") + "Nowa linia dla alfa.\n")
        p = self.projekty()["projekt:alfa:skill:naprawa"]
        self.assertEqual((p["rodzaj"], p["nazwa"], p["skad"], p["kierunek"]), ("skill", "naprawa", "alfa", "do-centrali"))
        self.assertIn("+Nowa linia dla __NAZWA__.", p["roznica"], "wartości projektu wracają do znaczników")
        w = self.akcja("przejmij", "projekt:alfa:skill:naprawa")
        self.assertTrue(w["commit"])
        self.assertEqual((self.centrala / "wzor/.claude/skills/naprawa/SKILL.md").read_text(),
                         self.NAPRAWA + "Nowa linia dla __NAZWA__.\n")
        self.assertTrue(self.czysta_centrala())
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
        self.assertEqual((self.centrala / "wzor/.claude/skills/naprawa/SKILL.md").read_text(),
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
        self.assertEqual(self.ed.obsluz("GET", "/api/centrala", {}, {})[1]["pominiete"], 1)

    def test_wgrac_do_projektu_sie_nie_da(self):
        self.skill_w(self.a, "naprawa", self.NAPRAWA.replace("__NAZWA__", "alfa") + "Nowa.\n")
        with self.assertRaisesRegex(M.BladUzytkownika, "Aktualizuj"):
            self.ed.obsluz("POST", "/api/centrala/wgraj", {}, {"id": "projekt:alfa:skill:naprawa"})


class ScalDoWzoru(Baza):
    """Skill z nowymi liniami w projekcie i we wzorze: „Scal do wzoru” – scalenie trójstronne względem wzoru z wersji
    centrali zapisanej w projekcie (bez niej albo przy konflikcie tylko „Pomiń”)."""
    ID = "projekt:alfa:skill:naprawa"
    BAZA = ZProjektow.NAPRAWA + "\nLinia pierwsza.\nLinia druga.\nLinia trzecia.\nLinia czwarta.\n"
    skill_w, wzor, projekty = ZProjektow.skill_w, ZProjektow.wzor, ZProjektow.projekty

    def setUp(self):
        super().setUp()
        self.wzor("naprawa", self.BAZA)
        self.wersja = git(self.centrala, "rev-parse", "HEAD").strip()

    def w_projekcie(self, tresc, wersja=True, plik=".claude/centrala-wersja"):
        if wersja:
            (self.a / plik).write_text((self.wersja if wersja is True else wersja) + "\n")
        self.skill_w(self.a, "naprawa", tresc.replace("__NAZWA__", "alfa"))

    def plik_wzoru(self):
        return (self.centrala / "wzor/.claude/skills/naprawa/SKILL.md").read_text()

    def obie_strony(self, **kw):
        self.w_projekcie(self.BAZA.replace("Linia pierwsza.", "Linia pierwsza poprawiona w __NAZWA__."), **kw)
        self.wzor("naprawa", self.BAZA + "Nowsze we wzorze.\n")

    def test_scalenie_bez_konfliktu_przycisk_i_commit(self):
        self.obie_strony()
        p = self.projekty()[self.ID]
        self.assertEqual(p["kierunek"], "obie")
        self.assertTrue(p["scal"])
        self.assertIn("Scal do wzoru", p["opis"])
        self.assertIn("+Linia pierwsza poprawiona w __NAZWA__.", p["roznica"])
        self.assertNotIn("-Nowsze we wzorze.", p["roznica"], "różnica to zmiana wzoru, nowsze linie zostają")
        w = self.akcja("scal", self.ID)
        self.assertTrue(w["commit"])
        self.assertEqual(self.plik_wzoru(), self.BAZA.replace("Linia pierwsza.", "Linia pierwsza poprawiona w __NAZWA__.")
                         + "Nowsze we wzorze.\n")
        self.assertIn("scalenie", self.ostatni_commit())
        self.assertTrue(self.czysta_centrala())
        self.assertNotIn(self.ID, self.projekty())

    def test_poprawiona_linia_bez_zmian_wzoru(self):
        self.w_projekcie(self.BAZA.replace("Linia druga.", "Linia druga poprawiona."))
        p = self.projekty()[self.ID]
        self.assertEqual((p["kierunek"], p["scal"]), ("obie", True), "zmieniona linia: brakuje starej linii wzoru")
        self.assertIn("poprawionymi liniami", p["opis"])
        self.akcja("scal", self.ID)
        self.assertEqual(self.plik_wzoru(), self.BAZA.replace("Linia druga.", "Linia druga poprawiona."))
        self.assertNotIn(self.ID, self.projekty())

    def test_dawny_plik_wersji_tez_sie_liczy(self):
        self.obie_strony(plik=".claude/starter-wersja")
        self.assertTrue(self.projekty()[self.ID]["scal"])

    def test_konflikt_bez_przycisku(self):
        self.w_projekcie(self.BAZA.replace("Linia druga.", "Linia druga z projektu."))
        self.wzor("naprawa", self.BAZA.replace("Linia druga.", "Linia druga ze wzoru."))
        p = self.projekty()[self.ID]
        self.assertFalse(p.get("scal"))
        self.assertIn("/aktualizuj-projekt", p["opis"])
        with self.assertRaisesRegex(M.BladUzytkownika, "/aktualizuj-projekt"):
            self.akcja("scal", self.ID)
        self.assertIn("Linia druga ze wzoru.", self.plik_wzoru(), "wzór nietknięty")

    def test_bez_wersji_centrali_bez_przycisku(self):
        self.obie_strony(wersja=False)
        p = self.projekty()[self.ID]
        self.assertFalse(p.get("scal"))
        self.assertIn("/aktualizuj-projekt", p["opis"])

    def test_wersja_spoza_historii_bez_przycisku(self):
        self.obie_strony(wersja="0" * 40)
        self.assertFalse(self.projekty()[self.ID].get("scal"))

    def test_przejmij_nadal_odmawia(self):
        self.obie_strony()
        with self.assertRaisesRegex(M.BladUzytkownika, "Scal do wzoru"):
            self.akcja("przejmij", self.ID)

    def test_scal_tylko_dla_obu_stron(self):
        self.w_projekcie(self.BAZA + "Tylko w projekcie.\n")
        with self.assertRaisesRegex(M.BladUzytkownika, "Przejmij"):
            self.akcja("scal", self.ID)


if __name__ == "__main__":
    unittest.main()
