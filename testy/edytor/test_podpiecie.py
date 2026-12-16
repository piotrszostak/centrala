"""Klon projektu bez bramki przed commitem albo autora commitów (np. na drugim komputerze): edytor go
rozpoznaje i podpina przyciskiem przez ./podepnij-projekt."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

CENTRALA = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(CENTRALA / "skrypty" / "edytor"))

import miejsca as M  # noqa: E402
import serwer  # noqa: E402


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout


def lokalnie(repo, klucz):
    return subprocess.run(["git", "-C", str(repo), "config", "--local", "--get", klucz],
                          capture_output=True, text=True).stdout.strip()


def repo(sciezka, pliki, autor=True):
    sciezka.mkdir(parents=True)
    git(sciezka, "init", "-q", "-b", "main")
    for nazwa, tresc in {"README.md": "x\n", **pliki}.items():
        (sciezka / nazwa).parent.mkdir(parents=True, exist_ok=True)
        (sciezka / nazwa).write_text(tresc)
    if autor:
        git(sciezka, "config", "user.name", "Test")
        git(sciezka, "config", "user.email", "test@example.com")
    return sciezka


Z_CENTRALI = {".claude/centrala-wersja": "abc\n", ".githooks/pre-commit": "#!/bin/sh\nexit 0\n"}


class Srodowisko(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.centrala = repo(self.tmp / "centrala", {"wzor/CLAUDE.md": "x\n"})
        for plik in ("podepnij-projekt", "skrypty/autor_gita.sh"):
            (self.centrala / plik).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(CENTRALA / plik, self.centrala / plik)
        self.baza = self.tmp / "sandbox"
        self.baza.mkdir()
        self.lista = self.tmp / "projekty.lista"
        self.edytor = serwer.Edytor(self.centrala, self.baza, self.lista, self.tmp / "dom")

    def podpiete(self):
        kod, wynik = self.edytor.obsluz("GET", "/api/miejsca", {}, {})
        self.assertEqual(kod, 200)
        return {m["id"]: m.get("podpiety") for m in wynik["miejsca"]}


class TestRozpoznanie(Srodowisko):
    def test_stan_podpiecia_w_miejscach(self):
        repo(self.baza / "klon", Z_CENTRALI)  # klon: bez core.hooksPath
        bez_autora = repo(self.baza / "bez-autora", Z_CENTRALI, autor=False)
        git(bez_autora, "config", "core.hooksPath", ".githooks")
        gotowy = repo(self.baza / "gotowy", Z_CENTRALI)
        git(gotowy, "config", "core.hooksPath", ".githooks")
        repo(self.baza / "obcy", {})  # nie z centrali: nie dotyczy
        repo(self.baza / "bez-bramki", {".claude/centrala-wersja": "abc\n"})  # przycisk by jej nie dołożył
        self.assertEqual(self.podpiete(), {"wzor": None, "klon": False, "bez-autora": False, "gotowy": True,
                                           "obcy": None, "bez-bramki": True})

    def test_wlasne_hooki_projektu_to_podpiecie(self):
        wlasne = repo(self.baza / "wlasne", Z_CENTRALI)
        git(wlasne, "config", "core.hooksPath", "moje-hooki")
        self.assertTrue(self.podpiete()["wlasne"])


class TestPodpiecie(Srodowisko):
    def test_przycisk_uruchamia_skrypt_z_lista_edytora(self):
        klon = repo(self.baza / "klon", Z_CENTRALI)
        kod, wynik = self.edytor.obsluz("POST", "/api/podepnij", {}, {"miejsce": "klon"})
        self.assertEqual(kod, 200, wynik)
        self.assertEqual(lokalnie(klon, "core.hooksPath"), ".githooks")
        self.assertIn("bramka", wynik["wyjscie"])
        self.assertIn(str(klon.resolve()), self.lista.read_text().splitlines())
        self.assertTrue(self.podpiete()["klon"])

    def test_blad_skryptu_trafia_do_uzytkownika(self):
        repo(self.baza / "klon", Z_CENTRALI, autor=False)
        pusta = self.tmp / "gitconfig"
        pusta.write_text("")
        with mock.patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": str(pusta), "GIT_CONFIG_NOSYSTEM": "1"}):
            with self.assertRaises(M.BladUzytkownika) as blad:
                self.edytor.obsluz("POST", "/api/podepnij", {}, {"miejsce": "klon"})
        self.assertIn("user.name", str(blad.exception))


if __name__ == "__main__":
    unittest.main()
