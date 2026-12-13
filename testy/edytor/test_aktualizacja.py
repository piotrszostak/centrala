"""Aktualizacja projektu z centrali w edytorze: klasyfikacja zmian wzoru i poziomu, naniesienie prostych z commitem."""
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CENTRALA = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(CENTRALA / "skrypty" / "edytor"))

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
        self.centrala = self.tmp / "centrala"
        self.centrala.mkdir()
        git(self.centrala, "init", "-q", "-b", "main")
        git(self.centrala, "config", "user.name", "Test")
        git(self.centrala, "config", "user.email", "test@example.com")
        zapisz(self.centrala, WZOR_A)
        (self.centrala / "wzor/zbuduj").chmod(0o755)
        (self.centrala / "skrypty/kontener/claude-w-kontenerze").chmod(0o755)
        self.wersja_a = commit(self.centrala, "wersja A")
        self.baza = self.tmp / "sandbox"

    def projekt(self, nazwa, poziom="izolacja", wersja=None, ustawienia=None):
        """Projekt jak po ./zaloz-projekt z wersji A: wzór ze znacznikami, poziom, wersja centrali.
        ustawienia: plik centrali, z którego projekt dostał .claude/settings.json (domyślnie plik poziomu)."""
        d = self.baza / nazwa
        shutil.copytree(self.centrala / "wzor", d)
        if poziom != "izolacja":
            zrodlo = ustawienia or A.P.plik_ustawien(self.centrala, poziom).relative_to(self.centrala)
            shutil.copy(self.centrala / zrodlo, d / ".claude/settings.json")
        if poziom == "kontener":
            shutil.copy2(self.centrala / "skrypty/kontener/claude-w-kontenerze", d / "claude-w-kontenerze")
            (d / ".claude/kontener").mkdir()
            shutil.copy(self.centrala / "skrypty/kontener/Containerfile", d / ".claude/kontener/Containerfile")
        subprocess.run([sys.executable, "-I", str(CENTRALA / "skrypty/wstaw_znaczniki.py"), str(d), str(d), nazwa],
                       check=True)
        (d / ".claude/poziom").write_text(f"{poziom}\n", encoding="utf-8")
        (d / ".claude/centrala-wersja").write_text(f"{wersja or self.wersja_a}\n", encoding="utf-8")
        git(d, "init", "-q", "-b", "main")
        git(d, "config", "user.name", "Test")
        git(d, "config", "user.email", "test@example.com")
        commit(d, "start")
        return d

    def miejsce(self, nazwa):
        return M.po_id(M.znajdz(self.centrala, self.baza, self.tmp / "brak.lista"), nazwa)

    def wersja_b(self, pliki):
        zapisz(self.centrala, pliki)
        return commit(self.centrala, "wersja B")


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
        w = A.policz(self.centrala, self.miejsce("alfa"))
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
        w = A.policz(self.centrala, self.miejsce("alfa"))
        self.assertEqual(w.proste, [])
        powody = {p.sciezka: p.powod for p in w.konflikty}
        self.assertIn("własny plik", powody["nowy.md"])
        self.assertIn("usunął", powody["docs/decyzje.md"])

    def test_bez_zmian_wzoru_projekt_aktualny(self):
        self.projekt("alfa")
        self.wersja_b({"README.md": "poza wzorem\n"})
        w = A.policz(self.centrala, self.miejsce("alfa"))
        self.assertEqual((w.stan, w.liczba), ("aktualny", 0))

    def test_projekt_bez_wersji_albo_z_wersja_spoza_historii(self):
        d = self.projekt("alfa")
        git(d, "rm", "-q", ".claude/centrala-wersja")
        commit(d, "bez wersji")
        self.projekt("beta", wersja="0123456789abcdef0123456789abcdef01234567")
        self.wersja_b({"wzor/CLAUDE.md": "# __NAZWA__\nnowa\n"})
        for nazwa, stan in (("alfa", "brak-wersji"), ("beta", "spoza-historii")):
            w = A.policz(self.centrala, self.miejsce(nazwa))
            self.assertEqual((w.stan, w.liczba, w.proste, w.konflikty), (stan, 0, [], []))
            # ./aktualizuj-projekt odmawia bez znanej wersji: droga to raz ./zaloz-projekt i prompt z formularza
            self.assertNotIn("aktualizuj-projekt", w.komunikat)
            s = A.szczegoly(self.centrala, self.miejsce(nazwa))
            self.assertIsNone(s["komenda"])
            self.assertEqual(s["zapis_wersji"], {"folder": str(self.centrala.resolve()),
                                                 "terminal": f"./zaloz-projekt {self.baza / nazwa}"})
        self.assertIn("nie ma zapisanej wersji centrali", A.policz(self.centrala, self.miejsce("alfa")).komunikat)
        self.assertIn("nie zna wersji „0123456789ab”", A.policz(self.centrala, self.miejsce("beta")).komunikat)

    def test_zwykly_projekt_bez_zapisu_wersji_w_szczegolach(self):
        self.projekt("alfa")
        self.assertIsNone(A.szczegoly(self.centrala, self.miejsce("alfa"))["zapis_wersji"])


class Poziomy(Srodowisko):
    def test_kontener_pliki_poziomu_i_ustawienia_ze_zrodla_poziomu(self):
        self.projekt("kont", poziom="kontener")
        self.projekt("izo")
        self.wersja_b({
            "skrypty/kontener/claude-w-kontenerze": "#!/bin/sh\necho kontener 2\n",
            "skrypty/kontener/Containerfile": "FROM b\n",
            "skrypty/ustawienia-kontener.json": '{"permissions": {"defaultMode": "default"}, "y": 1}\n',
        })
        w = A.policz(self.centrala, self.miejsce("kont"))
        proste = {p.sciezka: p for p in w.proste}
        self.assertEqual(sorted(proste), [".claude/kontener/Containerfile", "claude-w-kontenerze"])
        self.assertTrue(proste["claude-w-kontenerze"].wykonywalny)
        self.assertEqual([(p.sciezka, p.powod.split(";")[0]) for p in w.konflikty],
                         [(".claude/settings.json", "zmieniło się źródło ustawień (skrypty/ustawienia-kontener.json)")])
        self.assertEqual(A.policz(self.centrala, self.miejsce("izo")).stan, "aktualny")

    def test_zestaw_poziomu_2_nie_dotyczy_kontenera(self):
        self.projekt("kont", poziom="kontener")
        self.projekt("pyt", poziom="pytania")
        self.wersja_b({"skrypty/ustawienia-bez-izolacji.json": '{"permissions": {"defaultMode": "default"}, "y": 1}\n'})
        self.assertEqual(A.policz(self.centrala, self.miejsce("kont")).stan, "aktualny")
        self.assertEqual([k.sciezka for k in A.policz(self.centrala, self.miejsce("pyt")).konflikty],
                         [".claude/settings.json"])

    def stara_centrala_bez_zestawu_kontenera(self):
        """Wersja centrali sprzed rozdzielenia: kontener brał ustawienia ze skrypty/ustawienia-bez-izolacji.json."""
        zapisz(self.centrala, {"skrypty/ustawienia-kontener.json": None})
        stara = commit(self.centrala, "przed rozdzieleniem")
        self.projekt("kont", poziom="kontener", wersja=stara, ustawienia="skrypty/ustawienia-bez-izolacji.json")

    def test_nowa_nazwa_zestawu_kontenera_bez_falszywej_zmiany(self):
        self.stara_centrala_bez_zestawu_kontenera()
        tresc = (self.centrala / "skrypty/ustawienia-bez-izolacji.json").read_text(encoding="utf-8")
        self.wersja_b({"skrypty/ustawienia-kontener.json": tresc})
        w = A.policz(self.centrala, self.miejsce("kont"))
        self.assertEqual((w.stan, w.proste, w.konflikty), ("aktualny", [], []))

    def test_nowy_zestaw_kontenera_inny_od_dawnego_to_zmiana_ustawien(self):
        self.stara_centrala_bez_zestawu_kontenera()
        stary = (self.centrala / "skrypty/ustawienia-bez-izolacji.json").read_text(encoding="utf-8")
        nowy = '{"permissions": {"defaultMode": "default"}, "k": 1}\n'
        self.wersja_b({"skrypty/ustawienia-kontener.json": nowy})
        w = A.policz(self.centrala, self.miejsce("kont"))
        self.assertEqual([k.sciezka for k in w.konflikty], [".claude/settings.json"])
        self.assertEqual((w.konflikty[0].stara, w.konflikty[0].nowa), (stary, nowy))

    def test_ustawienia_wzoru_licza_sie_dla_poziomu_z_innym_zrodlem(self):
        # scalanie dla poziomów 2–4 bierze z ustawień wzoru wspólne wpisy (np. attribution, hooki)
        self.projekt("pyt", poziom="pytania")
        self.wersja_b({"wzor/.claude/settings.json": '{"sandbox": {"enabled": true}, "z": 1}\n'})
        w = A.policz(self.centrala, self.miejsce("pyt"))
        self.assertEqual([(k.sciezka, k.powod.split(";")[0]) for k in w.konflikty],
                         [(".claude/settings.json", "zmieniło się źródło ustawień (wzor/.claude/settings.json)")])
        self.assertEqual(w.proste, [])


class Naniesienie(Srodowisko):
    def nanies(self, nazwa):
        miejsce = self.miejsce(nazwa)
        p = A.podglad(self.centrala, miejsce)
        return A.nanies(self.centrala, miejsce, p["znacznik"], M.Dziennik())

    def test_bez_konfliktow_commit_i_nowa_wersja(self):
        d = self.projekt("kont", poziom="kontener")
        wersja_b = self.wersja_b({
            "wzor/CLAUDE.md": "# __NAZWA__\nZasada 2.\n",
            "wzor/zbuduj": "#!/bin/sh\necho 2\n",
            "wzor/.githooks/pre-commit": "#!/bin/sh\nexit 0\n",
            "skrypty/kontener/claude-w-kontenerze": "#!/bin/sh\necho kontener 2\n",
        })
        (self.centrala / "wzor/.githooks/pre-commit").chmod(0o755)
        wersja_b = commit(self.centrala, "hook wykonywalny")
        head = git(d, "rev-parse", "HEAD")
        podglad = A.podglad(self.centrala, self.miejsce("kont"))
        self.assertTrue(podglad["wersja"])
        self.assertIn(".claude/centrala-wersja", [z["sciezka"] for z in podglad["zmiany"]])
        wynik = self.nanies("kont")
        self.assertNotEqual(git(d, "rev-parse", "HEAD"), head)
        self.assertEqual(git(d, "status", "--porcelain"), "")
        self.assertTrue(wynik["wersja_zapisana"])
        self.assertIsNone(wynik["komenda"])
        self.assertEqual((d / ".claude/centrala-wersja").read_text(), f"{wersja_b}\n")
        self.assertEqual((d / "CLAUDE.md").read_text(), "# kont\nZasada 2.\n")
        for plik in ("claude-w-kontenerze", "zbuduj", ".githooks/pre-commit"):
            self.assertTrue(wykonywalny(d / plik), plik)
            self.assertEqual(git(d, "ls-files", "-s", plik)[:6], "100755", plik)
        self.assertIn("aktualizacja z centrali", (d / ".claude/MOJA-KONFIGURACJA.md").read_text())
        self.assertIn("aktualizacja z centrali", git(d, "log", "-1", "--format=%s"))
        self.assertEqual(A.policz(self.centrala, self.miejsce("kont")).stan, "aktualny")

    def test_konflikty_zostawiaja_wersje_i_podaja_komende(self):
        d = self.projekt("alfa")
        zapisz(d, {"docs/decyzje.md": "# Decyzje\n- własna\n"})
        commit(d, "projekt")
        self.wersja_b({"wzor/CLAUDE.md": "# __NAZWA__\nZasada 2.\n", "wzor/docs/decyzje.md": "# Decyzje 2\n"})
        self.assertFalse(A.podglad(self.centrala, self.miejsce("alfa"))["wersja"])
        wynik = self.nanies("alfa")
        self.assertFalse(wynik["wersja_zapisana"])
        self.assertEqual((d / ".claude/centrala-wersja").read_text(), f"{self.wersja_a}\n")
        self.assertEqual(wynik["komenda"], {"folder": str(d), "projekt": "/aktualizuj-projekt"})
        self.assertEqual(git(d, "status", "--porcelain"), "")
        w = A.policz(self.centrala, self.miejsce("alfa"))  # naniesione liczą się jako „już jest”
        self.assertEqual(([p.sciezka for p in w.proste], [p.sciezka for p in w.konflikty]), ([], ["docs/decyzje.md"]))
        szczegoly = A.szczegoly(self.centrala, self.miejsce("alfa"))
        self.assertEqual(szczegoly["komenda"], {"folder": str(d), "projekt": "/aktualizuj-projekt"})
        self.assertFalse(szczegoly["przygotowane"])

    def test_odmowa_przy_niezacommitowanych_zmianach_i_po_zmianie_od_podgladu(self):
        d = self.projekt("alfa")
        self.wersja_b({"wzor/CLAUDE.md": "# __NAZWA__\nZasada 2.\n", "wzor/stary.md": "nowy\n"})
        p = A.podglad(self.centrala, self.miejsce("alfa"))
        (d / "inny.md").write_text("brudno\n")
        with self.assertRaisesRegex(M.BladUzytkownika, "niezacommitowane"):
            A.nanies(self.centrala, self.miejsce("alfa"), p["znacznik"], M.Dziennik())
        (d / "inny.md").unlink()
        (d / "stary.md").write_text("inaczej\n")
        commit(d, "zmiana po podglądzie")
        with self.assertRaisesRegex(M.BladUzytkownika, "od podglądu"):
            A.nanies(self.centrala, self.miejsce("alfa"), p["znacznik"], M.Dziennik())

    def test_bez_prostych_nie_ma_czego_nanosic(self):
        self.projekt("alfa")
        self.wersja_b({"wzor/.claude/settings.json": "{}\n"})
        with self.assertRaisesRegex(M.BladUzytkownika, "Nie ma prostych"):
            A.podglad(self.centrala, self.miejsce("alfa"))


class ListaWyjatkowStylow(Srodowisko):
    """Pierwsze wgranie narzędzia stylów: lista wyjątków z obecnych miejsc projektu, nie pusta ze wzoru."""

    LISTA = "narzedzia/style-wyjatki.txt"

    def wersja_z_narzedziem(self):
        narzedzia = CENTRALA / "wzor/narzedzia"
        return self.wersja_b({f"wzor/narzedzia/{n}": (narzedzia / n).read_text(encoding="utf-8")
                              for n in ("style-zmienne.js", "style-wyjatki.txt")})

    def test_lista_z_obecnych_miejsc_projektu_jako_prosta_zmiana(self):
        d = self.projekt("alfa")
        zapisz(d, {"web/a.css": ".a { color: #fff; }\n.b { gap: var(--g); }\n", "web/b.svelte": "<style>\n.c { margin: 3px; }\n</style>\n"})
        commit(d, "style")
        self.wersja_z_narzedziem()
        proste = {p.sciezka: p for p in A.policz(self.centrala, self.miejsce("alfa")).proste}
        szablon = (CENTRALA / "wzor" / self.LISTA).read_text(encoding="utf-8")
        self.assertEqual(proste[self.LISTA].nowa, szablon + "web/a.css: color: #fff\nweb/b.svelte: margin: 3px\n")
        self.assertEqual(proste[self.LISTA].rodzaj, "dodany")
        miejsce = self.miejsce("alfa")
        A.nanies(self.centrala, miejsce, A.podglad(self.centrala, miejsce)["znacznik"], M.Dziennik())
        self.assertEqual((d / self.LISTA).read_text(encoding="utf-8"), proste[self.LISTA].nowa)

    def test_projekt_z_wlasna_lista_bez_zmiany(self):
        d = self.projekt("beta")
        zapisz(d, {self.LISTA: "# moja\nweb/a.css: color: #fff\n"})
        commit(d, "lista")
        self.wersja_z_narzedziem()
        w = A.policz(self.centrala, self.miejsce("beta"))
        self.assertNotIn(self.LISTA, [p.sciezka for p in w.proste + w.konflikty])

    def test_projekt_bez_stylow_dostaje_pusta_liste(self):
        self.projekt("gamma")
        self.wersja_z_narzedziem()
        proste = {p.sciezka: p for p in A.policz(self.centrala, self.miejsce("gamma")).proste}
        self.assertEqual(proste[self.LISTA].nowa, (CENTRALA / "wzor" / self.LISTA).read_text(encoding="utf-8"))


class PrzygotowanieDlaAgenta(Srodowisko):
    """Konflikty: edytor sam uruchamia ./aktualizuj-projekt, więc zostaje tylko /aktualizuj-projekt w projekcie."""

    def setUp(self):
        super().setUp()
        self.skopiuj_skrypty()

    def skopiuj_skrypty(self):
        pliki = ["aktualizuj-projekt", "skrypty/wersja_centrali.sh", "skrypty/autor_gita.sh", "skrypty/poziomy.sh",
                 "skrypty/wstaw_znaczniki.py", *(f"skrypty/edytor/{p.name}" for p in (CENTRALA / "skrypty/edytor").glob("*.py"))]
        for plik in pliki:
            (self.centrala / plik).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(CENTRALA / plik, self.centrala / plik)
        self.wersja_a = commit(self.centrala, "skrypty")

    def test_konflikty_przygotowane_dla_agenta(self):
        d = self.projekt("alfa")
        zapisz(d, {"docs/decyzje.md": "# Decyzje\n- własna\n"})
        commit(d, "projekt")
        self.wersja_b({"wzor/docs/decyzje.md": "# Decyzje 2\n"})
        wynik = A.przygotuj(self.centrala, self.miejsce("alfa"))
        self.assertEqual(wynik["projekt"], "/aktualizuj-projekt")
        self.assertEqual(wynik["folder"], str(d))
        self.assertIn("docs/decyzje.md", (d / ".centrala-aktualizacja/zmiany.txt").read_text())
        self.assertEqual(git(d, "status", "--porcelain"), "")
        self.assertTrue(A.szczegoly(self.centrala, self.miejsce("alfa"))["przygotowane"])
        self.assertTrue(A.podsumowanie(self.centrala, [self.miejsce("alfa")])["alfa"]["przygotowane"])
        self.assertTrue(A.przygotuj(self.centrala, self.miejsce("alfa"))["przygotowane"])  # drugi raz: już gotowe

    def test_material_ze_starszej_wersji_przygotowany_od_nowa(self):
        d = self.projekt("alfa")
        zapisz(d, {"docs/decyzje.md": "# Decyzje\n- własna\n"})
        commit(d, "projekt")
        self.wersja_b({"wzor/docs/decyzje.md": "# Decyzje 2\n"})
        A.przygotuj(self.centrala, self.miejsce("alfa"))
        nowsza = self.wersja_b({"wzor/docs/decyzje.md": "# Decyzje 3\n"})
        self.assertFalse(A.podsumowanie(self.centrala, [self.miejsce("alfa")])["alfa"]["przygotowane"])
        self.assertFalse(A.szczegoly(self.centrala, self.miejsce("alfa"))["przygotowane"])
        self.assertTrue(A.przygotuj(self.centrala, self.miejsce("alfa"))["przygotowane"])
        self.assertEqual((d / ".centrala-aktualizacja/wersja").read_text().strip(), nowsza)
        self.assertEqual(git(d, "status", "--porcelain"), "")

    def test_bez_konfliktow_nie_ma_czego_przygotowac(self):
        self.projekt("alfa")
        self.wersja_b({"wzor/CLAUDE.md": "# __NAZWA__\nZasada 2.\n"})
        with self.assertRaisesRegex(M.BladUzytkownika, "Nie ma zmian dla agenta"):
            A.przygotuj(self.centrala, self.miejsce("alfa"))

    def test_blad_skryptu_trafia_do_komunikatu(self):
        d = self.projekt("alfa")
        zapisz(d, {"docs/decyzje.md": "# Decyzje\n- własna\n"})
        commit(d, "projekt")
        self.wersja_b({"wzor/docs/decyzje.md": "# Decyzje 2\n"})
        (d / ".centrala").mkdir()  # poza gitem, jak po ./zaloz-projekt
        (d / ".centrala/.gitignore").write_text("*\n")
        with self.assertRaisesRegex(M.BladUzytkownika, "dokończ start projektu"):
            A.przygotuj(self.centrala, self.miejsce("alfa"))

    def test_przez_serwer(self):
        d = self.projekt("alfa")
        zapisz(d, {"docs/decyzje.md": "# Decyzje\n- własna\n"})
        commit(d, "projekt")
        self.wersja_b({"wzor/docs/decyzje.md": "# Decyzje 2\n"})
        e = serwer.Edytor(self.centrala, self.baza, self.tmp / "brak.lista", self.tmp / "dom")
        kod, w = e.obsluz("POST", "/api/aktualizacja/przygotuj", {}, {"miejsce": "alfa"})
        self.assertEqual(kod, 200)
        self.assertTrue(w["przygotowane"])
        self.assertTrue((d / ".centrala-aktualizacja").is_dir())


class DawneNazwy(Srodowisko):
    """Projekty sprzed zmiany nazwy startera na centralę: .claude/starter-wersja i .starter-aktualizacja/."""

    def projekt_z_dawna_wersja(self, nazwa):
        d = self.projekt(nazwa)
        git(d, "mv", ".claude/centrala-wersja", ".claude/starter-wersja")
        commit(d, "dawna nazwa pliku wersji")
        return d

    def test_dawny_plik_wersji_czytany_a_po_naniesieniu_zastapiony(self):
        d = self.projekt_z_dawna_wersja("alfa")
        self.assertEqual(A.policz(self.centrala, self.miejsce("alfa")).stan, "aktualny")
        wersja_b = self.wersja_b({"wzor/CLAUDE.md": "# __NAZWA__\nZasada 2.\n"})
        w = A.policz(self.centrala, self.miejsce("alfa"))
        self.assertEqual((w.stan, w.stara), ("zmiany", self.wersja_a))
        p = A.podglad(self.centrala, self.miejsce("alfa"))
        self.assertTrue(A.nanies(self.centrala, self.miejsce("alfa"), p["znacznik"], M.Dziennik())["wersja_zapisana"])
        self.assertEqual((d / ".claude/centrala-wersja").read_text(), f"{wersja_b}\n")
        self.assertFalse((d / ".claude/starter-wersja").exists())
        self.assertEqual(git(d, "status", "--porcelain"), "")
        self.assertEqual(A.policz(self.centrala, self.miejsce("alfa")).stan, "aktualny")

    def test_nowy_plik_wersji_ma_pierwszenstwo(self):
        d = self.projekt("alfa")
        (d / ".claude/starter-wersja").write_text("0123456789ab\n", encoding="utf-8")
        commit(d, "dawny plik obok")
        self.assertEqual(A.policz(self.centrala, self.miejsce("alfa")).stan, "aktualny")

    def test_material_w_dawnym_folderze_liczy_sie_jako_przygotowany(self):
        d = self.projekt("alfa")
        (d / ".starter-aktualizacja").mkdir()
        (d / ".starter-aktualizacja/wersja").write_text(f"{self.wersja_a}\n", encoding="utf-8")
        self.assertTrue(A.szczegoly(self.centrala, self.miejsce("alfa"))["przygotowane"])
        self.wersja_b({"wzor/CLAUDE.md": "# __NAZWA__\nZasada 2.\n"})
        self.assertFalse(A.szczegoly(self.centrala, self.miejsce("alfa"))["przygotowane"], "z innej wersji")


class JednymKliknieciem(Srodowisko):
    """„Aktualizuj” bez podglądu: proste zmiany z commitem, konflikty od razu przygotowane dla agenta."""

    def setUp(self):
        super().setUp()
        PrzygotowanieDlaAgenta.skopiuj_skrypty(self)

    def test_same_proste_commit_i_nowa_wersja(self):
        d = self.projekt("alfa")
        wersja_b = self.wersja_b({"wzor/CLAUDE.md": "# __NAZWA__\nZasada 2.\n"})
        w = A.aktualizuj(self.centrala, self.miejsce("alfa"), M.Dziennik())
        self.assertTrue(w["commit"])
        self.assertTrue(w["wersja_zapisana"])
        self.assertIsNone(w["komenda"])
        self.assertEqual((d / ".claude/centrala-wersja").read_text(), f"{wersja_b}\n")
        self.assertEqual(git(d, "status", "--porcelain"), "")

    def test_proste_i_konflikty_commit_i_material_dla_agenta(self):
        d = self.projekt("alfa")
        zapisz(d, {"docs/decyzje.md": "# Decyzje\n- własna\n"})
        commit(d, "projekt")
        self.wersja_b({"wzor/CLAUDE.md": "# __NAZWA__\nZasada 2.\n", "wzor/docs/decyzje.md": "# Decyzje 2\n"})
        w = A.aktualizuj(self.centrala, self.miejsce("alfa"), M.Dziennik())
        self.assertTrue(w["commit"])
        self.assertFalse(w["wersja_zapisana"])
        self.assertEqual(w["komenda"], {"folder": str(d), "projekt": "/aktualizuj-projekt"})
        self.assertTrue(w["przygotowane"])
        self.assertEqual((d / "CLAUDE.md").read_text(), "# alfa\nZasada 2.\n")
        self.assertTrue((d / ".centrala-aktualizacja").is_dir())

    def test_same_konflikty_bez_commita(self):
        d = self.projekt("alfa")
        zapisz(d, {"docs/decyzje.md": "# Decyzje\n- własna\n"})
        head = commit(d, "projekt")
        self.wersja_b({"wzor/docs/decyzje.md": "# Decyzje 2\n"})
        w = A.aktualizuj(self.centrala, self.miejsce("alfa"), M.Dziennik())
        self.assertIsNone(w["commit"])
        self.assertTrue(w["przygotowane"])
        self.assertEqual(w["komenda"], {"folder": str(d), "projekt": "/aktualizuj-projekt"})
        self.assertEqual(git(d, "rev-parse", "HEAD").strip(), head)

    def test_aktualny_projekt_to_blad(self):
        self.projekt("alfa")
        with self.assertRaisesRegex(M.BladUzytkownika, "aktualny"):
            A.aktualizuj(self.centrala, self.miejsce("alfa"), M.Dziennik())

    def test_niezacommitowane_zmiany_blokuja(self):
        d = self.projekt("alfa")
        self.wersja_b({"wzor/CLAUDE.md": "# __NAZWA__\nZasada 2.\n"})
        (d / "inny.md").write_text("brudno\n")
        with self.assertRaisesRegex(M.BladUzytkownika, "niezacommitowane"):
            A.aktualizuj(self.centrala, self.miejsce("alfa"), M.Dziennik())

    def test_przez_serwer(self):
        self.projekt("alfa")
        self.wersja_b({"wzor/CLAUDE.md": "# __NAZWA__\nZasada 2.\n"})
        e = serwer.Edytor(self.centrala, self.baza, self.tmp / "brak.lista", self.tmp / "dom")
        kod, w = e.obsluz("POST", "/api/aktualizacja/aktualizuj", {}, {"miejsce": "alfa"})
        self.assertEqual(kod, 200)
        self.assertTrue(w["wersja_zapisana"])


class Api(Srodowisko):
    def test_podsumowanie_i_szczegoly_przez_serwer(self):
        self.projekt("alfa")
        self.wersja_b({"wzor/CLAUDE.md": "# __NAZWA__\nZasada 2.\n"})
        e = serwer.Edytor(self.centrala, self.baza, self.tmp / "brak.lista", self.tmp / "dom")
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
