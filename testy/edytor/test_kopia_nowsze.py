"""Kopia skilla albo zasady w tabelach Skille i Zasady: uwaga w podglądzie, gdy cel ma nowsze linie, które kopia usunie
(kierunek z historii gita celu, jak w kroku „1 Przejmij do centrali”). Kopia nadal jest możliwa."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skrypty" / "edytor"))

import miejsca as M  # noqa: E402
import skille as SK  # noqa: E402
import zasady as Z  # noqa: E402
from test_szkielet import SKILL, Srodowisko, git  # noqa: E402

NAPRAWA = SKILL.format(n="naprawa")


def zapisz(katalog, sciezka, tresc, commit=True):
    p = katalog / sciezka
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(tresc)
    if commit:
        git(katalog, "add", "-A")
        git(katalog, "commit", "-qm", "zmiana")


class Baza(Srodowisko):
    def miejsca_(self):
        return M.znajdz(self.centrala, self.baza)

    def uwagi_skilla(self, cel, z, nazwa="naprawa"):
        return SK.plan(self.miejsca_(), cel, "kopiuj", {"id": nazwa, "z": z}).uwagi

    def uwagi_zasady(self, cel, z, id_):
        return Z.plan(self.miejsca_(), cel, "kopiuj", {"id": id_, "z": z}).uwagi

    def nowsze(self, uwagi):
        return [u for u in uwagi if "usunie" in u]


class Skille(Baza):
    SKILL_MD = ".claude/skills/naprawa/SKILL.md"

    def test_stara_wersja_z_projektu_do_wzoru_daje_uwage(self):
        zapisz(self.centrala, "wzor/" + self.SKILL_MD, NAPRAWA + "Nowsze we wzorze.\n")
        uwagi = self.nowsze(self.uwagi_skilla("wzor", "alfa"))
        self.assertEqual(len(uwagi), 1, uwagi)
        self.assertIn("starsza wersja", uwagi[0])
        self.assertIn("Nowsze we wzorze", uwagi[0])
        self.assertIn("niż w miejscu „Wzór centrali”", uwagi[0])
        self.assertNotIn(".”.", uwagi[0])

    def test_nowsza_wersja_bez_uwagi(self):
        zapisz(self.a, self.SKILL_MD, NAPRAWA.replace("__NAZWA__", "alfa") + "Własne alfa.\n")
        self.assertEqual(self.nowsze(self.uwagi_skilla("wzor", "alfa")), [])

    def test_zmiany_po_obu_stronach_daja_uwage_obie(self):
        zapisz(self.centrala, "wzor/" + self.SKILL_MD, NAPRAWA + "Nowsze we wzorze.\n")
        zapisz(self.a, self.SKILL_MD, NAPRAWA.replace("__NAZWA__", "alfa") + "Własne alfa.\n")
        uwagi = self.nowsze(self.uwagi_skilla("wzor", "alfa"))
        self.assertEqual(len(uwagi), 1, uwagi)
        self.assertIn("oba miejsca", uwagi[0])

    def test_kopia_ze_wzoru_do_projektu_z_wlasna_linia(self):
        zapisz(self.a, self.SKILL_MD, NAPRAWA.replace("__NAZWA__", "alfa") + "Własne alfa.\n", commit=False)
        uwagi = self.nowsze(self.uwagi_skilla("alfa", "wzor"))
        self.assertEqual(len(uwagi), 1, uwagi)
        self.assertIn("Własne alfa.", uwagi[0])

    def test_nowsze_linie_w_wylaczonej_kopii_celu(self):
        zapisz(self.a, ".claude/skille-wylaczone/naprawa/SKILL.md",
               NAPRAWA.replace("__NAZWA__", "alfa") + "Tylko w wyłączonej.\n")
        uwagi = self.nowsze(self.uwagi_skilla("alfa", "wzor"))
        self.assertEqual(len(uwagi), 1, uwagi)
        self.assertIn("Tylko w wyłączonej.", uwagi[0])

    def test_cel_bez_skilla_bez_uwagi(self):
        self.assertEqual(self.nowsze(self.uwagi_skilla("beta", "wzor", "prototyp")), [])

    def test_kopia_mozliwa_mimo_uwagi(self):
        zapisz(self.centrala, "wzor/" + self.SKILL_MD, NAPRAWA + "Nowsze we wzorze.\n")
        plan = SK.plan(self.miejsca_(), "wzor", "kopiuj", {"id": "naprawa", "z": "alfa"})
        self.assertEqual([z.nowa for z in plan.zmiany], [NAPRAWA])


class Zasady(Baza):
    def setUp(self):
        super().setUp()
        zapisz(self.centrala, "wzor/CLAUDE.md", "# __NAZWA__\n\n# Praca\n\n- Testy: najpierw test.\n")
        zapisz(self.a, "CLAUDE.md", "# alfa\n\n# Praca\n\n- Testy: najpierw test.\n")
        self.id_ = next(iter(Z._pliki(self.miejsca_(), self.miejsca_()[0])[0].punkty))

    def test_stara_zasada_z_projektu_do_wzoru_daje_uwage(self):
        zapisz(self.centrala, "wzor/CLAUDE.md", "# __NAZWA__\n\n# Praca\n\n- Testy: najpierw test.\n  Także przy poprawce.\n")
        uwagi = self.nowsze(self.uwagi_zasady("wzor", "alfa", self.id_))
        self.assertEqual(len(uwagi), 1, uwagi)
        self.assertIn("Także przy poprawce.", uwagi[0])

    def test_nowsza_zasada_bez_uwagi(self):
        zapisz(self.a, "CLAUDE.md", "# alfa\n\n# Praca\n\n- Testy: najpierw test.\n  Własne alfa.\n")
        self.assertEqual(self.nowsze(self.uwagi_zasady("wzor", "alfa", self.id_)), [])

    def test_inne_zasady_celu_sie_nie_licza(self):
        zapisz(self.centrala, "wzor/CLAUDE.md", "# __NAZWA__\n\n# Praca\n\n- Testy: najpierw test.\n- Inna: tylko we wzorze.\n")
        self.assertEqual(self.nowsze(self.uwagi_zasady("wzor", "alfa", self.id_)), [])


if __name__ == "__main__":
    unittest.main()
