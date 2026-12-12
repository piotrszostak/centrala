"""Aktualizacja projektu ze startera w edytorze: klasyfikacja zmian wzoru i poziomu, naniesienie prostych z commitem."""
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

STARTER = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(STARTER / "skrypty" / "edytor"))

import aktualizacja as A  # noqa: E402
import miejsca as M  # noqa: E402
import serwer  # noqa: E402


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout


def zapisz(korzen, pliki):
    for nazwa, tresc in pliki.items():
        p = korzen / nazwa
        if tresc is None:
            p.unlink()
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(tresc, encoding="utf-8")


def commit(repo, opis="zmiana"):
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", opis)
    return git(repo, "rev-parse", "HEAD").strip()


def wykonywalny(p):
    return bool(p.stat().st_mode & stat.S_IXUSR)


WZOR_A = {
    "wzor/CLAUDE.md": "# __NAZWA__\nZasada 1.\n",
    "wzor/docs/decyzje.md": "# Decyzje\n",
    "wzor/stary.md": "do usunięcia\n",
    "wzor/zbuduj": "#!/bin/sh\necho 1\n",
    "wzor/.claude/settings.json": '{"sandbox": {"enabled": true}}\n',
    "wzor/.claude/MOJA-KONFIGURACJA.md": "# Mapa __NAZWA__\n",
    "skrypty/ustawienia-bez-izolacji.json": '{"permissions": {"defaultMode": "default"}}\n',
    "skrypty/ustawienia-kontener.json": '{"permissions": {"defaultMode": "default"}}\n',
    "skrypty/ustawienia-swobodnie.json": "{}\n",
    "skrypty/kontener/claude-w-kontenerze": "#!/bin/sh\necho kontener 1\n",
    "skrypty/kontener/Containerfile": "FROM a\n",
}


class Srodowisko(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.starter = self.tmp / "starter"
        self.starter.mkdir()
        git(self.starter, "init", "-q", "-b", "main")
        git(self.starter, "config", "user.name", "Test")
        git(self.starter, "config", "user.email", "test@example.com")
        zapisz(self.starter, WZOR_A)
        (self.starter / "wzor/zbuduj").chmod(0o755)
        (self.starter / "skrypty/kontener/claude-w-kontenerze").chmod(0o755)
        self.wersja_a = commit(self.starter, "wersja A")
        self.baza = self.tmp / "sandbox"

    def projekt(self, nazwa, poziom="izolacja", wersja=None, ustawienia=None):
        """Projekt jak po ./zaloz-projekt z wersji A: wzór ze znacznikami, poziom, wersja startera.
        ustawienia: plik startera, z którego projekt dostał .claude/settings.json (domyślnie plik poziomu)."""
        d = self.baza / nazwa
        shutil.copytree(self.starter / "wzor", d)
        if poziom != "izolacja":
            zrodlo = ustawienia or A.P.plik_ustawien(self.starter, poziom).relative_to(self.starter)
            shutil.copy(self.starter / zrodlo, d / ".claude/settings.json")
        if poziom == "kontener":
            shutil.copy2(self.starter / "skrypty/kontener/claude-w-kontenerze", d / "claude-w-kontenerze")
            (d / ".claude/kontener").mkdir()
            shutil.copy(self.starter / "skrypty/kontener/Containerfile", d / ".claude/kontener/Containerfile")
        subprocess.run([sys.executable, "-I", str(STARTER / "skrypty/wstaw_znaczniki.py"), str(d), str(d), nazwa],
                       check=True)
        (d / ".claude/poziom").write_text(f"{poziom}\n", encoding="utf-8")
        (d / ".claude/starter-wersja").write_text(f"{wersja or self.wersja_a}\n", encoding="utf-8")
        git(d, "init", "-q", "-b", "main")
        git(d, "config", "user.name", "Test")
        git(d, "config", "user.email", "test@example.com")
        commit(d, "start")
        return d

    def miejsce(self, nazwa):
        return M.po_id(M.znajdz(self.starter, self.baza, self.tmp / "brak.lista"), nazwa)

    def wersja_b(self, pliki):
        zapisz(self.starter, pliki)
        return commit(self.starter, "wersja B")


class Klasyfikacja(Srodowisko):
    def test_proste_juz_jest_konflikt_i_ustawienia(self):
        d = self.projekt("alfa")
        zapisz(d, {"docs/decyzje.md": "# Decyzje\n- własna\n", "zbuduj": "#!/bin/sh\necho 2\n"})
        commit(d, "projekt")
        self.wersja_b({
            "wzor/CLAUDE.md": "# __NAZWA__\nZasada 1.\nZasada 2.\n",  # projekt nietknięty → prosta
            "wzor/docs/decyzje.md": "# Decyzje wzoru\n",  # projekt zmienił → konflikt
            "wzor/zbuduj": "#!/bin/sh\necho 2\n",  # projekt ma już nową treść → nie liczy się
            "wzor/.claude/skills/nowy/SKILL.md": "Skill w __NAZWA__.\n",  # nowy plik → prosta
            "wzor/stary.md": None,  # usunięty, projekt równy staremu → prosta
            "wzor/.claude/settings.json": '{"sandbox": {"enabled": true}, "x": 1}\n',  # zawsze dla agenta
            "wzor/.claude/skille-wylaczone/off/SKILL.md": "wyłączony we wzorze\n",  # pominięty jak przy zakładaniu
            "wzor/.claude/zasady-wylaczone.md": "wyłączone\n",
            "wzor/narzedzia/__pycache__/x.pyc": "pamięć\n",
        })
        w = A.policz(self.starter, self.miejsce("alfa"))
        self.assertEqual(w.stan, "zmiany")
        proste = {p.sciezka: p for p in w.proste}
        self.assertEqual(sorted(proste), [".claude/skills/nowy/SKILL.md", "CLAUDE.md", "stary.md"])
        self.assertEqual(proste["stary.md"].rodzaj, "usuniety")
        self.assertIsNone(proste["stary.md"].nowa)
        self.assertEqual(proste[".claude/skills/nowy/SKILL.md"].nowa, "Skill w alfa.\n")
        self.assertEqual(proste["CLAUDE.md"].rodzaj, "zmieniony")
        self.assertIn("+Zasada 2.", proste["CLAUDE.md"].roznica)
        konflikty = {p.sciezka: p for p in w.konflikty}
        self.assertEqual(sorted(konflikty), [".claude/settings.json", "docs/decyzje.md"])
        self.assertIn("zmienił", konflikty["docs/decyzje.md"].powod)
        self.assertIn("scal", konflikty[".claude/settings.json"].powod)
        self.assertEqual(w.liczba, 5)
        self.assertEqual(w.stara, self.wersja_a)

    def test_wlasny_plik_o_tej_nazwie_i_usuniety_w_projekcie_to_konflikty(self):
        d = self.projekt("alfa")
        zapisz(d, {"nowy.md": "mój\n", "docs/decyzje.md": None})
        commit(d, "projekt")
        self.wersja_b({"wzor/nowy.md": "wzoru\n", "wzor/docs/decyzje.md": "# Decyzje 2\n"})
        w = A.policz(self.starter, self.miejsce("alfa"))
        self.assertEqual(w.proste, [])
        powody = {p.sciezka: p.powod for p in w.konflikty}
        self.assertIn("własny plik", powody["nowy.md"])
        self.assertIn("usunął", powody["docs/decyzje.md"])

    def test_bez_zmian_wzoru_projekt_aktualny(self):
        self.projekt("alfa")
        self.wersja_b({"README.md": "poza wzorem\n"})
        w = A.policz(self.starter, self.miejsce("alfa"))
        self.assertEqual((w.stan, w.liczba), ("aktualny", 0))

    def test_projekt_bez_wersji_albo_z_wersja_spoza_historii(self):
        d = self.projekt("alfa")
        git(d, "rm", "-q", ".claude/starter-wersja")
        commit(d, "bez wersji")
        self.projekt("beta", wersja="0123456789abcdef0123456789abcdef01234567")
        self.wersja_b({"wzor/CLAUDE.md": "# __NAZWA__\nnowa\n"})
        for nazwa, stan in (("alfa", "brak-wersji"), ("beta", "spoza-historii")):
            w = A.policz(self.starter, self.miejsce(nazwa))
            self.assertEqual((w.stan, w.liczba, w.proste, w.konflikty), (stan, 0, [], []))
            # ./aktualizuj-projekt odmawia bez znanej wersji: droga to raz ./zaloz-projekt i prompt z formularza
            self.assertNotIn("aktualizuj-projekt", w.komunikat)
            s = A.szczegoly(self.starter, self.miejsce(nazwa))
            self.assertIsNone(s["komenda"])
            self.assertEqual(s["zapis_wersji"], {"folder": str(self.starter.resolve()),
                                                 "terminal": f"./zaloz-projekt {self.baza / nazwa}"})
        self.assertIn("nie ma zapisanej wersji startera", A.policz(self.starter, self.miejsce("alfa")).komunikat)
        self.assertIn("nie zna wersji „0123456789ab”", A.policz(self.starter, self.miejsce("beta")).komunikat)

    def test_zwykly_projekt_bez_zapisu_wersji_w_szczegolach(self):
        self.projekt("alfa")
        self.assertIsNone(A.szczegoly(self.starter, self.miejsce("alfa"))["zapis_wersji"])


class Poziomy(Srodowisko):
    def test_kontener_pliki_poziomu_i_ustawienia_ze_zrodla_poziomu(self):
        self.projekt("kont", poziom="kontener")
        self.projekt("izo")
        self.wersja_b({
            "skrypty/kontener/claude-w-kontenerze": "#!/bin/sh\necho kontener 2\n",
            "skrypty/kontener/Containerfile": "FROM b\n",
            "skrypty/ustawienia-kontener.json": '{"permissions": {"defaultMode": "default"}, "y": 1}\n',
        })
        w = A.policz(self.starter, self.miejsce("kont"))
        proste = {p.sciezka: p for p in w.proste}
        self.assertEqual(sorted(proste), [".claude/kontener/Containerfile", "claude-w-kontenerze"])
        self.assertTrue(proste["claude-w-kontenerze"].wykonywalny)
        self.assertEqual([(p.sciezka, p.powod.split(";")[0]) for p in w.konflikty],
                         [(".claude/settings.json", "zmieniło się źródło ustawień (skrypty/ustawienia-kontener.json)")])
        self.assertEqual(A.policz(self.starter, self.miejsce("izo")).stan, "aktualny")

    def test_zestaw_poziomu_2_nie_dotyczy_kontenera(self):
        self.projekt("kont", poziom="kontener")
        self.projekt("pyt", poziom="pytania")
        self.wersja_b({"skrypty/ustawienia-bez-izolacji.json": '{"permissions": {"defaultMode": "default"}, "y": 1}\n'})
        self.assertEqual(A.policz(self.starter, self.miejsce("kont")).stan, "aktualny")
        self.assertEqual([k.sciezka for k in A.policz(self.starter, self.miejsce("pyt")).konflikty],
                         [".claude/settings.json"])

    def stary_starter_bez_zestawu_kontenera(self):
        """Wersja startera sprzed rozdzielenia: kontener brał ustawienia ze skrypty/ustawienia-bez-izolacji.json."""
        zapisz(self.starter, {"skrypty/ustawienia-kontener.json": None})
        stara = commit(self.starter, "przed rozdzieleniem")
        self.projekt("kont", poziom="kontener", wersja=stara, ustawienia="skrypty/ustawienia-bez-izolacji.json")

    def test_nowa_nazwa_zestawu_kontenera_bez_falszywej_zmiany(self):
        self.stary_starter_bez_zestawu_kontenera()
        tresc = (self.starter / "skrypty/ustawienia-bez-izolacji.json").read_text(encoding="utf-8")
        self.wersja_b({"skrypty/ustawienia-kontener.json": tresc})
        w = A.policz(self.starter, self.miejsce("kont"))
        self.assertEqual((w.stan, w.proste, w.konflikty), ("aktualny", [], []))

    def test_nowy_zestaw_kontenera_inny_od_dawnego_to_zmiana_ustawien(self):
        self.stary_starter_bez_zestawu_kontenera()
        stary = (self.starter / "skrypty/ustawienia-bez-izolacji.json").read_text(encoding="utf-8")
        nowy = '{"permissions": {"defaultMode": "default"}, "k": 1}\n'
        self.wersja_b({"skrypty/ustawienia-kontener.json": nowy})
        w = A.policz(self.starter, self.miejsce("kont"))
        self.assertEqual([k.sciezka for k in w.konflikty], [".claude/settings.json"])
        self.assertEqual((w.konflikty[0].stara, w.konflikty[0].nowa), (stary, nowy))

    def test_ustawienia_wzoru_licza_sie_dla_poziomu_z_innym_zrodlem(self):
        # scalanie dla poziomów 2–4 bierze z ustawień wzoru wspólne wpisy (np. attribution, hooki)
        self.projekt("pyt", poziom="pytania")
        self.wersja_b({"wzor/.claude/settings.json": '{"sandbox": {"enabled": true}, "z": 1}\n'})
        w = A.policz(self.starter, self.miejsce("pyt"))
        self.assertEqual([(k.sciezka, k.powod.split(";")[0]) for k in w.konflikty],
                         [(".claude/settings.json", "zmieniło się źródło ustawień (wzor/.claude/settings.json)")])
        self.assertEqual(w.proste, [])


class Naniesienie(Srodowisko):
    def nanies(self, nazwa):
        miejsce = self.miejsce(nazwa)
        p = A.podglad(self.starter, miejsce)
        return A.nanies(self.starter, miejsce, p["znacznik"], M.Dziennik())

    def test_bez_konfliktow_commit_i_nowa_wersja(self):
        d = self.projekt("kont", poziom="kontener")
        wersja_b = self.wersja_b({
            "wzor/CLAUDE.md": "# __NAZWA__\nZasada 2.\n",
            "wzor/zbuduj": "#!/bin/sh\necho 2\n",
            "wzor/.githooks/pre-commit": "#!/bin/sh\nexit 0\n",
            "skrypty/kontener/claude-w-kontenerze": "#!/bin/sh\necho kontener 2\n",
        })
        (self.starter / "wzor/.githooks/pre-commit").chmod(0o755)
        wersja_b = commit(self.starter, "hook wykonywalny")
        head = git(d, "rev-parse", "HEAD")
        podglad = A.podglad(self.starter, self.miejsce("kont"))
        self.assertTrue(podglad["wersja"])
        self.assertIn(".claude/starter-wersja", [z["sciezka"] for z in podglad["zmiany"]])
        wynik = self.nanies("kont")
        self.assertNotEqual(git(d, "rev-parse", "HEAD"), head)
        self.assertEqual(git(d, "status", "--porcelain"), "")
        self.assertTrue(wynik["wersja_zapisana"])
        self.assertIsNone(wynik["komenda"])
        self.assertEqual((d / ".claude/starter-wersja").read_text(), f"{wersja_b}\n")
        self.assertEqual((d / "CLAUDE.md").read_text(), "# kont\nZasada 2.\n")
        for plik in ("claude-w-kontenerze", "zbuduj", ".githooks/pre-commit"):
            self.assertTrue(wykonywalny(d / plik), plik)
            self.assertEqual(git(d, "ls-files", "-s", plik)[:6], "100755", plik)
        self.assertIn("aktualizacja ze startera", (d / ".claude/MOJA-KONFIGURACJA.md").read_text())
        self.assertIn("aktualizacja ze startera", git(d, "log", "-1", "--format=%s"))
        self.assertEqual(A.policz(self.starter, self.miejsce("kont")).stan, "aktualny")

    def test_konflikty_zostawiaja_wersje_i_podaja_komende(self):
        d = self.projekt("alfa")
        zapisz(d, {"docs/decyzje.md": "# Decyzje\n- własna\n"})
        commit(d, "projekt")
        self.wersja_b({"wzor/CLAUDE.md": "# __NAZWA__\nZasada 2.\n", "wzor/docs/decyzje.md": "# Decyzje 2\n"})
        self.assertFalse(A.podglad(self.starter, self.miejsce("alfa"))["wersja"])
        wynik = self.nanies("alfa")
        self.assertFalse(wynik["wersja_zapisana"])
        self.assertEqual((d / ".claude/starter-wersja").read_text(), f"{self.wersja_a}\n")
        self.assertEqual(wynik["komenda"], {"folder": str(d), "projekt": "/aktualizuj-projekt"})
        self.assertEqual(git(d, "status", "--porcelain"), "")
        w = A.policz(self.starter, self.miejsce("alfa"))  # naniesione liczą się jako „już jest”
        self.assertEqual(([p.sciezka for p in w.proste], [p.sciezka for p in w.konflikty]), ([], ["docs/decyzje.md"]))
        szczegoly = A.szczegoly(self.starter, self.miejsce("alfa"))
        self.assertEqual(szczegoly["komenda"], {"folder": str(d), "projekt": "/aktualizuj-projekt"})
        self.assertFalse(szczegoly["przygotowane"])

    def test_odmowa_przy_niezacommitowanych_zmianach_i_po_zmianie_od_podgladu(self):
        d = self.projekt("alfa")
        self.wersja_b({"wzor/CLAUDE.md": "# __NAZWA__\nZasada 2.\n", "wzor/stary.md": "nowy\n"})
        p = A.podglad(self.starter, self.miejsce("alfa"))
        (d / "inny.md").write_text("brudno\n")
        with self.assertRaisesRegex(M.BladUzytkownika, "niezacommitowane"):
            A.nanies(self.starter, self.miejsce("alfa"), p["znacznik"], M.Dziennik())
        (d / "inny.md").unlink()
        (d / "stary.md").write_text("inaczej\n")
        commit(d, "zmiana po podglądzie")
        with self.assertRaisesRegex(M.BladUzytkownika, "od podglądu"):
            A.nanies(self.starter, self.miejsce("alfa"), p["znacznik"], M.Dziennik())

    def test_bez_prostych_nie_ma_czego_nanosic(self):
        self.projekt("alfa")
        self.wersja_b({"wzor/.claude/settings.json": "{}\n"})
        with self.assertRaisesRegex(M.BladUzytkownika, "Nie ma prostych"):
            A.podglad(self.starter, self.miejsce("alfa"))


class PrzygotowanieDlaAgenta(Srodowisko):
    """Konflikty: edytor sam uruchamia ./aktualizuj-projekt, więc zostaje tylko /aktualizuj-projekt w projekcie."""

    def setUp(self):
        super().setUp()
        self.skopiuj_skrypty()

    def skopiuj_skrypty(self):
        pliki = ["aktualizuj-projekt", "skrypty/wersja_startera.sh", "skrypty/autor_gita.sh", "skrypty/poziomy.sh",
                 "skrypty/wstaw_znaczniki.py", *(f"skrypty/edytor/{p.name}" for p in (STARTER / "skrypty/edytor").glob("*.py"))]
        for plik in pliki:
            (self.starter / plik).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(STARTER / plik, self.starter / plik)
        self.wersja_a = commit(self.starter, "skrypty")

    def test_konflikty_przygotowane_dla_agenta(self):
        d = self.projekt("alfa")
        zapisz(d, {"docs/decyzje.md": "# Decyzje\n- własna\n"})
        commit(d, "projekt")
        self.wersja_b({"wzor/docs/decyzje.md": "# Decyzje 2\n"})
        wynik = A.przygotuj(self.starter, self.miejsce("alfa"))
        self.assertEqual(wynik["projekt"], "/aktualizuj-projekt")
        self.assertEqual(wynik["folder"], str(d))
        self.assertIn("docs/decyzje.md", (d / ".starter-aktualizacja/zmiany.txt").read_text())
        self.assertEqual(git(d, "status", "--porcelain"), "")
        self.assertTrue(A.szczegoly(self.starter, self.miejsce("alfa"))["przygotowane"])
        self.assertTrue(A.podsumowanie(self.starter, [self.miejsce("alfa")])["alfa"]["przygotowane"])
        self.assertTrue(A.przygotuj(self.starter, self.miejsce("alfa"))["przygotowane"])  # drugi raz: już gotowe

    def test_material_ze_starszej_wersji_przygotowany_od_nowa(self):
        d = self.projekt("alfa")
        zapisz(d, {"docs/decyzje.md": "# Decyzje\n- własna\n"})
        commit(d, "projekt")
        self.wersja_b({"wzor/docs/decyzje.md": "# Decyzje 2\n"})
        A.przygotuj(self.starter, self.miejsce("alfa"))
        nowsza = self.wersja_b({"wzor/docs/decyzje.md": "# Decyzje 3\n"})
        self.assertFalse(A.podsumowanie(self.starter, [self.miejsce("alfa")])["alfa"]["przygotowane"])
        self.assertFalse(A.szczegoly(self.starter, self.miejsce("alfa"))["przygotowane"])
        self.assertTrue(A.przygotuj(self.starter, self.miejsce("alfa"))["przygotowane"])
        self.assertEqual((d / ".starter-aktualizacja/wersja").read_text().strip(), nowsza)
        self.assertEqual(git(d, "status", "--porcelain"), "")

    def test_bez_konfliktow_nie_ma_czego_przygotowac(self):
        self.projekt("alfa")
        self.wersja_b({"wzor/CLAUDE.md": "# __NAZWA__\nZasada 2.\n"})
        with self.assertRaisesRegex(M.BladUzytkownika, "Nie ma zmian dla agenta"):
            A.przygotuj(self.starter, self.miejsce("alfa"))

    def test_blad_skryptu_trafia_do_komunikatu(self):
        d = self.projekt("alfa")
        zapisz(d, {"docs/decyzje.md": "# Decyzje\n- własna\n"})
        commit(d, "projekt")
        self.wersja_b({"wzor/docs/decyzje.md": "# Decyzje 2\n"})
        (d / ".starter").mkdir()  # poza gitem, jak po ./zaloz-projekt
        (d / ".starter/.gitignore").write_text("*\n")
        with self.assertRaisesRegex(M.BladUzytkownika, "dokończ start projektu"):
            A.przygotuj(self.starter, self.miejsce("alfa"))

    def test_przez_serwer(self):
        d = self.projekt("alfa")
        zapisz(d, {"docs/decyzje.md": "# Decyzje\n- własna\n"})
        commit(d, "projekt")
        self.wersja_b({"wzor/docs/decyzje.md": "# Decyzje 2\n"})
        e = serwer.Edytor(self.starter, self.baza, self.tmp / "brak.lista", self.tmp / "dom")
        kod, w = e.obsluz("POST", "/api/aktualizacja/przygotuj", {}, {"miejsce": "alfa"})
        self.assertEqual(kod, 200)
        self.assertTrue(w["przygotowane"])
        self.assertTrue((d / ".starter-aktualizacja").is_dir())


class JednymKliknieciem(Srodowisko):
    """„Aktualizuj” bez podglądu: proste zmiany z commitem, konflikty od razu przygotowane dla agenta."""

    def setUp(self):
        super().setUp()
        PrzygotowanieDlaAgenta.skopiuj_skrypty(self)

    def test_same_proste_commit_i_nowa_wersja(self):
        d = self.projekt("alfa")
        wersja_b = self.wersja_b({"wzor/CLAUDE.md": "# __NAZWA__\nZasada 2.\n"})
        w = A.aktualizuj(self.starter, self.miejsce("alfa"), M.Dziennik())
        self.assertTrue(w["commit"])
        self.assertTrue(w["wersja_zapisana"])
        self.assertIsNone(w["komenda"])
        self.assertEqual((d / ".claude/starter-wersja").read_text(), f"{wersja_b}\n")
        self.assertEqual(git(d, "status", "--porcelain"), "")

    def test_proste_i_konflikty_commit_i_material_dla_agenta(self):
        d = self.projekt("alfa")
        zapisz(d, {"docs/decyzje.md": "# Decyzje\n- własna\n"})
        commit(d, "projekt")
        self.wersja_b({"wzor/CLAUDE.md": "# __NAZWA__\nZasada 2.\n", "wzor/docs/decyzje.md": "# Decyzje 2\n"})
        w = A.aktualizuj(self.starter, self.miejsce("alfa"), M.Dziennik())
        self.assertTrue(w["commit"])
        self.assertFalse(w["wersja_zapisana"])
        self.assertEqual(w["komenda"], {"folder": str(d), "projekt": "/aktualizuj-projekt"})
        self.assertTrue(w["przygotowane"])
        self.assertEqual((d / "CLAUDE.md").read_text(), "# alfa\nZasada 2.\n")
        self.assertTrue((d / ".starter-aktualizacja").is_dir())

    def test_same_konflikty_bez_commita(self):
        d = self.projekt("alfa")
        zapisz(d, {"docs/decyzje.md": "# Decyzje\n- własna\n"})
        head = commit(d, "projekt")
        self.wersja_b({"wzor/docs/decyzje.md": "# Decyzje 2\n"})
        w = A.aktualizuj(self.starter, self.miejsce("alfa"), M.Dziennik())
        self.assertIsNone(w["commit"])
        self.assertTrue(w["przygotowane"])
        self.assertEqual(w["komenda"], {"folder": str(d), "projekt": "/aktualizuj-projekt"})
        self.assertEqual(git(d, "rev-parse", "HEAD").strip(), head)

    def test_aktualny_projekt_to_blad(self):
        self.projekt("alfa")
        with self.assertRaisesRegex(M.BladUzytkownika, "aktualny"):
            A.aktualizuj(self.starter, self.miejsce("alfa"), M.Dziennik())

    def test_niezacommitowane_zmiany_blokuja(self):
        d = self.projekt("alfa")
        self.wersja_b({"wzor/CLAUDE.md": "# __NAZWA__\nZasada 2.\n"})
        (d / "inny.md").write_text("brudno\n")
        with self.assertRaisesRegex(M.BladUzytkownika, "niezacommitowane"):
            A.aktualizuj(self.starter, self.miejsce("alfa"), M.Dziennik())

    def test_przez_serwer(self):
        self.projekt("alfa")
        self.wersja_b({"wzor/CLAUDE.md": "# __NAZWA__\nZasada 2.\n"})
        e = serwer.Edytor(self.starter, self.baza, self.tmp / "brak.lista", self.tmp / "dom")
        kod, w = e.obsluz("POST", "/api/aktualizacja/aktualizuj", {}, {"miejsce": "alfa"})
        self.assertEqual(kod, 200)
        self.assertTrue(w["wersja_zapisana"])


class Api(Srodowisko):
    def test_podsumowanie_i_szczegoly_przez_serwer(self):
        self.projekt("alfa")
        self.wersja_b({"wzor/CLAUDE.md": "# __NAZWA__\nZasada 2.\n"})
        e = serwer.Edytor(self.starter, self.baza, self.tmp / "brak.lista", self.tmp / "dom")
        kod, wynik = e.obsluz("GET", "/api/aktualizacja", {}, {})
        self.assertEqual(kod, 200)
        self.assertEqual(wynik["miejsca"]["alfa"]["liczba"], 1)
        self.assertNotIn("wzor", wynik["miejsca"])
        kod, wynik = e.obsluz("GET", "/api/aktualizacja/szczegoly", {"miejsce": "alfa"}, {})
        self.assertEqual([p["sciezka"] for p in wynik["proste"]], ["CLAUDE.md"])
        kod, p = e.obsluz("POST", "/api/aktualizacja/podglad", {}, {"miejsce": "alfa"})
        kod, w = e.obsluz("POST", "/api/aktualizacja/nanies", {}, {"miejsce": "alfa", "znacznik": p["znacznik"]})
        self.assertEqual(kod, 200)
        self.assertTrue(w["commit"])


if __name__ == "__main__":
    unittest.main()
