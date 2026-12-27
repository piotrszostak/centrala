"""Audyt poziomu projektów: sygnały z rozmów Claude Code (~/.claude/projects/<folder>/*.jsonl), werdykt
(za ciasny, za luźny, w porządku, za mało danych) z naprawą jednym kliknięciem i „Pomiń”."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

CENTRALA = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(CENTRALA / "skrypty" / "edytor"))

import audyt as A  # noqa: E402
import miejsca as M  # noqa: E402
import poziom as P  # noqa: E402
import serwer  # noqa: E402

PLIK = ".claude/settings.json"


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout


def repo(sciezka, pliki, email="test@example.com"):
    sciezka.mkdir(parents=True)
    git(sciezka, "init", "-q", "-b", "main")
    git(sciezka, "config", "user.name", "Test")
    git(sciezka, "config", "user.email", email)
    for nazwa, tresc in {"README.md": "x\n", **pliki}.items():
        (sciezka / nazwa).parent.mkdir(parents=True, exist_ok=True)
        (sciezka / nazwa).write_text(tresc if isinstance(tresc, str) else json.dumps(tresc, indent=2))
    git(sciezka, "add", "-A")
    git(sciezka, "commit", "-q", "-m", "start")
    return sciezka


# --- zapisy rozmowy w formacie Claude Code (zwarty JSON, jedna linia na zapis) ---------------------------

class Rozmowa:
    def __init__(self):
        self.linie, self.n = [], 0

    def _id(self):
        self.n += 1
        return f"toolu_{self.n:04d}"

    def narzedzie(self, nazwa, wejscie, wynik="ok", decyzja=None, blad=False, sandboxed=None, naruszenia=None):
        id_ = self._id()
        self.linie.append({"type": "assistant", "timestamp": "2026-12-01T10:00:00.000Z", "message": {
            "role": "assistant", "content": [{"type": "tool_use", "id": id_, "name": nazwa, "input": wejscie}]}})
        uzytkownik = {"type": "user", "timestamp": "2026-12-01T10:00:01.000Z",
                      "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": id_,
                                                               "content": wynik, "is_error": blad}]},
                      "toolUseResult": ("Error: " + wynik) if blad else {"stdout": wynik, "stderr": ""},
                      "permissionDecision": decyzja or {"decision": "accept", "source": "config", "reasonType": "mode"}}
        if sandboxed is not None:
            uzytkownik["sandboxed"] = sandboxed
        if naruszenia is not None:
            uzytkownik["sandboxViolations"] = naruszenia
        self.linie.append(uzytkownik)
        return self

    def bash(self, komenda, **kw):
        return self.narzedzie("Bash", {"command": komenda, "description": "x"}, **kw)

    def pytanie(self, komenda="npm test"):
        """Komenda, o którą Claude Code zapytał, a użytkownik zgodził się raz."""
        return self.bash(komenda, decyzja={"decision": "accept", "source": "user_temporary", "grantScope": "once",
                                           "reasonCode": "bashMiss:no-rule-match"})

    def zwykle(self, ile, komenda="ls"):
        for _ in range(ile):
            self.bash(komenda)
        return self

    def zapisz(self, plik, dni_temu=0):
        plik.parent.mkdir(parents=True, exist_ok=True)
        with open(plik, "w", encoding="utf-8") as f:
            f.write(json.dumps({"type": "queue-operation", "operation": "enqueue"}, separators=(",", ":")) + "\n")
            f.write(json.dumps({"type": "api-request-blob", "body": "tool_use permissionDecision"}) + "\n")
            for linia in self.linie:
                f.write(json.dumps(linia, ensure_ascii=False, separators=(",", ":")) + "\n")
        if dni_temu:
            czas = time.time() - dni_temu * 86400
            os.utime(plik, (czas, czas))
        return plik


class Srodowisko(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.dom = self.tmp / "dom"
        (self.dom / ".claude" / "projects").mkdir(parents=True)
        self.baza = self.tmp / "sandbox"
        self.baza.mkdir()
        self.pamiec = self.tmp / "pamiec.json"

    def projekt(self, nazwa="projekt-a", poziom=None, ustawienia=None, email="test@example.com", pliki=None):
        p = dict(pliki or {})
        if poziom == "izolacja" and ustawienia is None:
            ustawienia = json.loads((CENTRALA / "wzor" / PLIK).read_text(encoding="utf-8"))
        if ustawienia is not None:
            p[PLIK] = ustawienia
        if poziom is not None:
            p[P.PLIK] = P.tresc_pliku(poziom)
        return repo(self.baza / nazwa, p, email)

    def katalog(self, projekt):
        return self.dom / ".claude" / "projects" / A.nazwa_katalogu(projekt)

    def rozmowy(self, projekt, *rozmowy, dni_temu=0):
        for i, r in enumerate(rozmowy):
            r.zapisz(self.katalog(projekt) / f"sesja-{i}.jsonl", dni_temu)

    def sygnaly(self, projekt):
        return A.sygnaly(self.dom, projekt)

    def ocen(self, projekt):
        miejsce = M.Miejsce(projekt.name, projekt.name, projekt, projekt)
        return A.ocen(CENTRALA, miejsce, self.sygnaly(projekt))


class TestKatalogRozmow(Srodowisko):
    def test_nazwa_jak_w_claude_code(self):
        self.assertEqual(A.nazwa_katalogu(Path("/home/ktos/sandbox/moj_projekt.v2")), "-home-ktos-sandbox-moj-projekt-v2")

    def test_rozmowy_z_worktree_projektu_i_subagentow_sie_licza(self):
        p = self.projekt()
        Rozmowa().zwykle(3).zapisz(self.katalog(p) / "a.jsonl")
        Rozmowa().zwykle(2).zapisz(self.katalog(p) / "a" / "subagents" / "agent-1.jsonl")
        Rozmowa().zwykle(4).zapisz(self.dom / ".claude/projects" / (A.nazwa_katalogu(p) + "--claude-worktrees-x") / "b.jsonl")
        Rozmowa().zwykle(50).zapisz(self.dom / ".claude/projects" / (A.nazwa_katalogu(p) + "-inny") / "c.jsonl")
        s = self.sygnaly(p)
        self.assertEqual(s["narzedzia"], 9)
        self.assertEqual(s["rozmowy"], 2)  # subagent to część rozmowy, nie osobna rozmowa

    def test_starsze_niz_okno_pominiete(self):
        p = self.projekt()
        self.rozmowy(p, Rozmowa().zwykle(5))
        Rozmowa().zwykle(7).zapisz(self.katalog(p) / "stara.jsonl", dni_temu=A.OKNO_DNI + 1)
        self.assertEqual(self.sygnaly(p)["narzedzia"], 5)


class TestSygnaly(Srodowisko):
    def test_pytania_o_zgode_bez_pytan_claudea_do_uzytkownika(self):
        p = self.projekt()
        r = Rozmowa().pytanie("npm run build").pytanie()
        r.narzedzie("AskUserQuestion", {"questions": []},
                    decyzja={"decision": "accept", "source": "user_temporary", "grantScope": "once"})
        self.rozmowy(p, r)
        s = self.sygnaly(p)
        self.assertEqual(s["pytania"], 2)
        self.assertEqual(s["przyklad_pytania"], "npm run build")

    def test_przyklad_pytania_o_plik_ze_sciezka_od_domu(self):
        p = self.projekt()
        r = Rozmowa()
        r.narzedzie("Edit", {"file_path": str(self.dom / ".claude/settings.json")},
                    decyzja={"decision": "accept", "source": "user_temporary", "grantScope": "once"})
        self.rozmowy(p, r)
        self.assertEqual(self.sygnaly(p)["przyklad_pytania"], "~/.claude/settings.json")

    def test_domena_zablokowana_w_sandboksie(self):
        p = self.projekt()
        blok = [{"kind": "network", "host": "commons.wikimedia.org", "port": 443}]
        self.rozmowy(p, Rozmowa().bash("curl -sI https://commons.wikimedia.org/x", blad=True, wynik="403",
                                       sandboxed=True, naruszenia=blok))
        self.assertEqual(self.sygnaly(p)["domeny"], {"commons.wikimedia.org": 1})

    def test_domeny_przykladowe_i_adresy_ip_pominiete(self):
        p = self.projekt()
        blok = [{"kind": "network", "host": "example.com", "port": 443}]
        self.rozmowy(p, Rozmowa().bash("curl https://example.com https://img.example/a http://10.0.0.5:8080 "
                                       "https://x/y", blad=True, sandboxed=True, naruszenia=blok))
        s = self.sygnaly(p)
        self.assertEqual((s["domeny"], s["siec"]), ({}, {}))

    def test_blokady_z_testu_izolacji_sie_nie_licza(self):
        p = self.projekt()
        r = Rozmowa()
        r.linie.append({"type": "user", "message": {"role": "user", "content":
                        "<command-message>sprawdz-izolacje</command-message>\n<command-name>/sprawdz-izolacje</command-name>"}})
        r.bash("busctl --user list", blad=True, sandboxed=True, wynik="Operation not permitted")
        r.bash("curl https://codeberg.org", blad=True, sandboxed=True,
               naruszenia=[{"kind": "network", "host": "codeberg.org", "port": 443}])
        self.rozmowy(p, r)
        s = self.sygnaly(p)
        self.assertEqual((s["domeny"], s["programy"], s["narzedzia"]), ({}, {}, 2))

    def test_prosba_o_wylaczenie_sandboksa_to_program(self):
        p = self.projekt()
        self.rozmowy(p, Rozmowa().narzedzie("Bash", {"command": "cd /tmp/x && podman volume rm konto",
                                                     "dangerouslyDisableSandbox": True}))
        programy = self.sygnaly(p)["programy"]
        self.assertEqual(list(programy), ["podman volume"])
        self.assertEqual(programy["podman volume"]["ile"], 1)
        self.assertIn("podman volume rm", programy["podman volume"]["przyklad"])

    def test_operacja_niedozwolona_w_sandboksie_to_program(self):
        p = self.projekt()
        self.rozmowy(p, Rozmowa().bash("busctl --user list", blad=True, sandboxed=True,
                                       wynik="Failed to connect to user scope bus: Operation not permitted"))
        self.assertEqual(list(self.sygnaly(p)["programy"]), ["busctl --user list"])

    def test_zapis_poza_projektem_zablokowany_to_folder(self):
        p = self.projekt()
        cel = self.dom / ".cache" / "narzedzie" / "plik"
        self.rozmowy(p, Rozmowa().bash(f"touch {cel}", blad=True, sandboxed=True,
                                       wynik=f"touch: cannot touch '{cel}': Read-only file system"))
        foldery = self.sygnaly(p)["foldery"]
        self.assertEqual(list(foldery), ["~/.cache/narzedzie"])
        self.assertEqual(foldery["~/.cache/narzedzie"]["lista"], "sandbox.filesystem.allowWrite")

    def test_zablokowany_zapis_w_projekcie_i_w_claude_to_nie_wyjatek(self):
        p = self.projekt()
        r = Rozmowa().bash("touch narzedzia/x", blad=True, sandboxed=True,
                           wynik="touch: cannot touch 'narzedzia/x': Read-only file system")
        r.bash(f"cp a {self.dom}/.claude/skills/x/SKILL.md", blad=True, sandboxed=True,
               wynik=f"cp: cannot create regular file '{self.dom}/.claude/skills/x/SKILL.md': Read-only file system")
        self.rozmowy(p, r)
        s = self.sygnaly(p)
        self.assertEqual((s["foldery"], s["programy"]), ({}, {}))

    def test_siegniecie_poza_folder_projektu(self):
        p = self.projekt()
        r = Rozmowa().narzedzie("Read", {"file_path": str(p / "src" / "a.js")})
        r.narzedzie("Read", {"file_path": str(self.dom / ".claude" / "skills" / "x" / "SKILL.md")})
        r.bash("ls /tmp/claude-1000/scratchpad && cat /usr/share/dict/words")
        r.bash(f"cat {self.katalog(p)}/sesja.jsonl")
        self.rozmowy(p, r)
        self.assertEqual(self.sygnaly(p)["poza"]["ile"], 0)
        self.rozmowy(p, r.bash("ls ~/sandbox/inny-projekt"))
        poza = self.sygnaly(p)["poza"]
        self.assertEqual((poza["ile"], poza["przyklad"]), (1, "~/sandbox/inny-projekt"))

    def test_sieć_i_programy_spoza_sandboksa_w_komendach(self):
        p = self.projekt()
        self.rozmowy(p, Rozmowa().bash("curl -s https://api.openverse.org/v1/images?q=kot | head")
                     .bash("npm install && git push https://github.com/x/y").bash("FOO=1 adb devices"))
        s = self.sygnaly(p)
        self.assertEqual(s["siec"], {"api.openverse.org": 1, "github.com": 1})  # listę izolacji sprawdza werdykt
        self.assertEqual(s["wymagajace"], {"adb": 1})

    def test_zepsuta_linia_nie_przerywa(self):
        p = self.projekt()
        plik = Rozmowa().pytanie().zapisz(self.katalog(p) / "a.jsonl")
        with open(plik, "a", encoding="utf-8") as f:
            f.write('{"type":"user","permissionDecision": ucięte\n')
        self.assertEqual(self.sygnaly(p)["pytania"], 1)


def duzo(r, ile=60):
    return r.zwykle(ile)


class TestWerdykt(Srodowisko):
    def test_za_malo_danych(self):
        p = self.projekt(poziom="pytania")
        self.rozmowy(p, Rozmowa().zwykle(5))
        w = self.ocen(p)
        self.assertEqual(w["stan"], "za-malo-danych")
        self.assertIsNone(w["naprawa"])
        self.assertIn("1 rozmow", w["powod"])

    def test_pytania_z_wieloma_pytaniami_za_ciasny(self):
        p = self.projekt(poziom="pytania")
        rozmowy = [duzo(Rozmowa()) for _ in range(A.MIN_ROZMOW)]
        for r in rozmowy:
            for _ in range(5):
                r.pytanie("npm run build")
        self.rozmowy(p, *rozmowy)
        w = self.ocen(p)
        self.assertEqual(w["stan"], "za-ciasny")
        self.assertEqual(w["naprawa"]["rodzaj"], "poziom")
        self.assertEqual(w["naprawa"]["poziom"], "izolacja")
        self.assertIn("15", w["powod"])
        self.assertIn("npm run build", w["powod"])
        self.assertTrue(w["naprawa"]["zamyka"] and w["naprawa"]["otwiera"])
        # Projekt bez zapisanej wersji centrali: okno naprawy mówi, że zmiana poziomu go nie dołączy.
        self.assertFalse(w["z_centrali"])
        (p / ".claude/centrala-wersja").write_text("abc\n", encoding="utf-8")
        self.assertTrue(self.ocen(p)["z_centrali"])

    def test_pytania_z_wieloma_pytaniami_ale_potrzebami_poza_do_przejrzenia(self):
        p = self.projekt(poziom="pytania")
        rozmowy = [duzo(Rozmowa()) for _ in range(A.MIN_ROZMOW)]
        for r in rozmowy:
            for _ in range(5):
                r.pytanie("podman build .")
        self.rozmowy(p, *rozmowy)
        w = self.ocen(p)
        self.assertEqual((w["stan"], w["napis"]), ("do-przejrzenia", "do przejrzenia"))
        self.assertIsNone(w["naprawa"])
        self.assertIn("podman", w["powod"])
        self.assertIn("15", w["powod"])
        self.assertIn("/fewer-permission-prompts", w["powod"])

    def test_do_przejrzenia_podaje_trzy_najczestsze_komendy_z_pytaniem(self):
        p = self.projekt(poziom="pytania")
        rozmowy = [duzo(Rozmowa()) for _ in range(A.MIN_ROZMOW)]
        for r in rozmowy:
            for komenda in ("pytest -q", "pytest tests/", "git status", "podman ps", "ruff check ."):
                r.pytanie(komenda)
            r.pytanie("pytest -x")
        rozmowy[0].narzedzie("Edit", {"file_path": "/x/a.txt"},
                             decyzja={"decision": "accept", "source": "user_temporary"})
        self.rozmowy(p, *rozmowy)
        s = self.sygnaly(p)
        self.assertEqual(s["komendy_pytan"]["pytest"], 9)
        w = self.ocen(p)
        self.assertEqual(w["stan"], "do-przejrzenia")
        self.assertIn("pytest (9)", w["powod"])
        self.assertIn("git (3)", w["powod"])
        self.assertNotIn("Edit", w["powod"])  # tylko trzy najczęstsze; Edit ma 1, git/podman/ruff po 3
        self.assertEqual(w["powod"].count(" (3)"), 2)

    def test_pytania_z_potrzebami_poza_ale_malo_pytan_w_porzadku(self):
        p = self.projekt(poziom="pytania")
        rozmowy = [duzo(Rozmowa()) for _ in range(A.MIN_ROZMOW)]
        rozmowy[0].pytanie("podman build .")
        self.rozmowy(p, *rozmowy)
        w = self.ocen(p)
        self.assertEqual(w["stan"], "w-porzadku")
        self.assertNotIn("fewer-permission-prompts", w["powod"])

    def test_swobodnie_z_potrzebami_poza_i_wieloma_pytaniami_do_przejrzenia(self):
        p = self.projekt(poziom="swobodnie")
        rozmowy = [duzo(Rozmowa()) for _ in range(A.MIN_ROZMOW)]
        for r in rozmowy:
            r.bash("cat ~/Dokumenty/notatki.txt")
            for _ in range(5):
                r.pytanie("npm run build")
        self.rozmowy(p, *rozmowy)
        w = self.ocen(p)
        self.assertEqual(w["stan"], "do-przejrzenia")
        self.assertIn("npm (15)", w["powod"])

    def test_pytania_bez_siegania_poza_za_luzny(self):
        p = self.projekt(poziom="pytania")
        self.rozmowy(p, *[duzo(Rozmowa()) for _ in range(A.MIN_ROZMOW)])
        w = self.ocen(p)
        self.assertEqual(w["stan"], "za-luzny")
        self.assertEqual((w["naprawa"]["rodzaj"], w["naprawa"]["poziom"]), ("poziom", "izolacja"))

    def test_swobodnie_z_siegnieciem_poza_w_porzadku(self):
        p = self.projekt(poziom="swobodnie")
        rozmowy = [duzo(Rozmowa()) for _ in range(A.MIN_ROZMOW)]
        rozmowy[0].bash("cat ~/Dokumenty/notatki.txt")
        self.rozmowy(p, *rozmowy)
        w = self.ocen(p)
        self.assertEqual(w["stan"], "w-porzadku")
        self.assertIn("~/Dokumenty/notatki.txt", w["powod"])

    def test_swobodnie_z_domena_spoza_listy_w_porzadku(self):
        p = self.projekt(poziom="swobodnie")
        rozmowy = [duzo(Rozmowa()) for _ in range(A.MIN_ROZMOW)]
        rozmowy[0].bash("curl https://api.openverse.org/v1")
        self.rozmowy(p, *rozmowy)
        w = self.ocen(p)
        self.assertEqual(w["stan"], "w-porzadku")
        self.assertIn("api.openverse.org", w["powod"])

    def test_izolacja_z_blokada_domeny_za_ciasny_z_wyjatkiem(self):
        p = self.projekt(poziom="izolacja")
        rozmowy = [duzo(Rozmowa()) for _ in range(A.MIN_ROZMOW)]
        blok = [{"kind": "network", "host": "commons.wikimedia.org", "port": 443}]
        for r in rozmowy[:A.PROG_BLOKAD]:
            r.bash("curl https://commons.wikimedia.org/x", blad=True, sandboxed=True, naruszenia=blok)
        self.rozmowy(p, *rozmowy)
        w = self.ocen(p)
        self.assertEqual(w["stan"], "za-ciasny")
        self.assertEqual(w["naprawa"]["rodzaj"], "wyjatki")
        self.assertEqual([(x["lista"], x["wpis"]) for x in w["naprawa"]["wpisy"]],
                         [("sandbox.network.allowedDomains", "commons.wikimedia.org")])
        self.assertIn("commons.wikimedia.org", w["naprawa"]["wpisy"][0]["opis"])
        self.assertIn(f"{A.PROG_BLOKAD}", w["powod"])

    def test_izolacja_pojedyncza_blokada_nie_wystarcza(self):
        p = self.projekt(poziom="izolacja")
        rozmowy = [duzo(Rozmowa()) for _ in range(A.MIN_ROZMOW)]
        rozmowy[0].bash("curl https://example.com", blad=True, sandboxed=True,
                        naruszenia=[{"kind": "network", "host": "example.com", "port": 443}])
        self.rozmowy(p, *rozmowy)
        self.assertEqual(self.ocen(p)["stan"], "w-porzadku")

    def test_izolacja_program_poza_sandboksem_i_wyjatek_juz_jest(self):
        ustawienia = json.loads((CENTRALA / "wzor" / PLIK).read_text(encoding="utf-8"))
        p = self.projekt(poziom="izolacja", ustawienia=ustawienia)
        rozmowy = [duzo(Rozmowa()) for _ in range(A.MIN_ROZMOW)]
        for r in rozmowy[:2]:
            r.narzedzie("Bash", {"command": "podman ps", "dangerouslyDisableSandbox": True})
            r.narzedzie("Bash", {"command": "adb devices", "dangerouslyDisableSandbox": True})
        self.rozmowy(p, *rozmowy)
        w = self.ocen(p)
        self.assertEqual(w["stan"], "za-ciasny")
        # „adb *” jest już w excludedCommands wzoru: zostaje tylko podman
        self.assertEqual([(x["lista"], x["wpis"]) for x in w["naprawa"]["wpisy"]],
                         [("sandbox.excludedCommands", "podman ps *")])

    def test_izolacja_wyjatek_programu_tylko_dla_zablokowanej_podkomendy(self):
        p = self.projekt(poziom="izolacja")
        rozmowy = [duzo(Rozmowa()) for _ in range(A.MIN_ROZMOW)]
        for r in rozmowy[:A.PROG_BLOKAD]:
            r.bash("systemctl list-unit-files --state=enabled --no-pager", blad=True, sandboxed=True,
                   wynik="Failed to connect to bus: Operation not permitted")
            r.narzedzie("Bash", {"command": "sudo pacman -Qi git", "dangerouslyDisableSandbox": True})
            r.narzedzie("Bash", {"command": "notify-send Gotowe", "dangerouslyDisableSandbox": True})
        self.rozmowy(p, *rozmowy)
        wpisy = sorted(x["wpis"] for x in self.ocen(p)["naprawa"]["wpisy"])
        self.assertEqual(wpisy, ["notify-send *", "sudo pacman *", "systemctl list-unit-files *"])

    def test_izolacja_wyjatek_calego_programu_obejmuje_podkomende(self):
        ustawienia = json.loads((CENTRALA / "wzor" / PLIK).read_text(encoding="utf-8"))
        ustawienia["sandbox"]["excludedCommands"] = ["systemctl *"]
        p = self.projekt(poziom="izolacja", ustawienia=ustawienia)
        rozmowy = [duzo(Rozmowa()) for _ in range(A.MIN_ROZMOW)]
        for r in rozmowy[:A.PROG_BLOKAD]:
            r.narzedzie("Bash", {"command": "systemctl status x", "dangerouslyDisableSandbox": True})
        self.rozmowy(p, *rozmowy)
        self.assertEqual(self.ocen(p)["stan"], "w-porzadku")

    def test_izolacja_wiele_domen_z_jednej_komendy_do_przejrzenia_bez_wyjatkow(self):
        p = self.projekt(poziom="izolacja")
        rozmowy = [duzo(Rozmowa()) for _ in range(A.MIN_ROZMOW)]
        blok = [{"kind": "network", "host": f"mirror{i}.archlinux.org", "port": 443}
                for i in range(A.PROG_ROZPROSZENIA)]
        for r in rozmowy[:A.PROG_BLOKAD]:
            r.bash("fakeroot -- pacman -Sy", blad=True, sandboxed=True, naruszenia=blok)
        self.rozmowy(p, *rozmowy)
        s = self.sygnaly(p)
        self.assertEqual(s["domeny"], {})
        w = self.ocen(p)
        self.assertEqual((w["stan"], w["naprawa"]), ("do-przejrzenia", None))
        self.assertIn("pacman -Sy", w["powod"])
        self.assertIn(f"{A.PROG_ROZPROSZENIA} domen", w["powod"])

    def test_izolacja_kilka_domen_z_jednej_komendy_to_zwykle_blokady(self):
        p = self.projekt(poziom="izolacja")
        rozmowy = [duzo(Rozmowa()) for _ in range(A.MIN_ROZMOW)]
        blok = [{"kind": "network", "host": h, "port": 443} for h in ("api.openverse.org", "codeberg.org")]
        for r in rozmowy[:A.PROG_BLOKAD]:
            r.bash("npm install", blad=True, sandboxed=True, naruszenia=blok)
        self.rozmowy(p, *rozmowy)
        w = self.ocen(p)
        self.assertEqual(sorted(x["wpis"] for x in w["naprawa"]["wpisy"]), ["api.openverse.org", "codeberg.org"])

    def test_izolacja_bez_blokad_w_porzadku(self):
        p = self.projekt(poziom="izolacja")
        self.rozmowy(p, *[duzo(Rozmowa()) for _ in range(A.MIN_ROZMOW)])
        self.assertEqual(self.ocen(p)["stan"], "w-porzadku")

    def test_kontener_z_wlasnym_kodem_za_ciasny_bez_rozmow(self):
        p = self.projekt(poziom="kontener")
        for i in range(A.MIN_KOMMITOW - 1):
            git(p, "commit", "-q", "--allow-empty", "-m", f"zmiana {i}")
        w = self.ocen(p)
        self.assertEqual(w["stan"], "za-ciasny")
        self.assertEqual(w["naprawa"]["poziom"], "izolacja")

    def test_kontener_swiezy_z_wlasnym_kodem_za_malo_danych(self):
        p = self.projekt(poziom="kontener")
        w = self.ocen(p)
        self.assertEqual(w["stan"], "za-malo-danych")
        self.assertIsNone(w["naprawa"])
        self.assertIn("1 commit", w["powod"])

    def test_kontener_z_cudzym_kodem_bez_zmian(self):
        p = self.projekt(poziom="kontener", email="obcy@example.org")
        git(p, "config", "user.email", "ja@example.com")
        self.assertNotEqual(self.ocen(p)["stan"], "za-ciasny")

    def test_odcisk_zmienia_sie_z_naprawa(self):
        p = self.projekt(poziom="pytania")
        self.rozmowy(p, *[duzo(Rozmowa()) for _ in range(A.MIN_ROZMOW)])
        przed = self.ocen(p)
        self.assertEqual(self.ocen(p)["odcisk"], przed["odcisk"])
        r = duzo(Rozmowa())
        for _ in range(30):
            r.pytanie()
        r.zapisz(self.katalog(p) / "pytania.jsonl")
        po = self.ocen(p)
        self.assertEqual((przed["stan"], po["stan"]), ("za-luzny", "za-ciasny"))
        self.assertNotEqual(po["odcisk"], przed["odcisk"])


class TestPamiec(Srodowisko):
    def test_stare_podsumowanie_bez_komend_pytan_sie_wczytuje(self):
        s = {k: v for k, v in A._puste().items() if k != "komendy_pytan"}
        wynik = {**A._puste(), "rozmowy": 0}
        A._dodaj(wynik, s)
        self.assertEqual(wynik["komendy_pytan"], {})

    def test_tylko_zmienione_pliki_czytane_od_nowa(self):
        p = self.projekt(poziom="pytania")
        self.rozmowy(p, Rozmowa().zwykle(3), Rozmowa().zwykle(4))
        miejsce = M.Miejsce(p.name, p.name, p, p)
        audyt = A.Audyt(CENTRALA, self.dom, self.pamiec)
        audyt.przelicz([miejsce])
        self.assertEqual(audyt.sygnaly_miejsca(miejsce)["narzedzia"], 7)
        prawdziwe = A.przejrzyj_plik
        with mock.patch.object(A, "przejrzyj_plik", side_effect=prawdziwe) as czytane:
            A.Audyt(CENTRALA, self.dom, self.pamiec).przelicz([miejsce])  # nowy obiekt: z pliku pamięci
            self.assertEqual(czytane.call_count, 0)
            Rozmowa().zwykle(10).zapisz(self.katalog(p) / "sesja-1.jsonl")
            nowy = A.Audyt(CENTRALA, self.dom, self.pamiec)
            nowy.przelicz([miejsce])
            self.assertEqual(czytane.call_count, 1)
        self.assertEqual(nowy.sygnaly_miejsca(miejsce)["narzedzia"], 13)

    def test_zepsuty_plik_pamieci_to_brak_pamieci(self):
        p = self.projekt()
        self.rozmowy(p, Rozmowa().zwykle(3))
        self.pamiec.write_text("{zepsute")
        miejsce = M.Miejsce(p.name, p.name, p, p)
        audyt = A.Audyt(CENTRALA, self.dom, self.pamiec)
        audyt.przelicz([miejsce])
        self.assertEqual(audyt.sygnaly_miejsca(miejsce)["narzedzia"], 3)

    def test_pamiec_poza_gitem_centrali(self):
        self.assertIn(A.PLIK_PAMIECI, (CENTRALA / ".gitignore").read_text(encoding="utf-8").splitlines())


class TestApi(Srodowisko):
    def setUp(self):
        super().setUp()
        gitconfig = self.tmp / "gitconfig"
        gitconfig.write_text("[user]\n\tname = Test\n\temail = test@example.com\n", encoding="utf-8")
        srodowisko = mock.patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": str(gitconfig), "GIT_CONFIG_NOSYSTEM": "1"})
        srodowisko.start()
        self.addCleanup(srodowisko.stop)
        # Centrala: kopia (Pomiń zapisuje plik w centrali, zmiana poziomu uruchamia jej ./zabezpiecz-projekt).
        self.centrala = self.tmp / "centrala"
        subprocess.run(["git", "clone", "-q", str(CENTRALA), str(self.centrala)], check=True, capture_output=True)
        for sciezka in ("skrypty", "wzor", "zabezpiecz-projekt"):  # niezacommitowane zmiany tej pracy
            zrodlo, cel = CENTRALA / sciezka, self.centrala / sciezka
            if zrodlo.is_dir():
                shutil.copytree(zrodlo, cel, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
            else:
                shutil.copy2(zrodlo, cel)
        self.edytor = serwer.Edytor(self.centrala, self.baza, self.tmp / "lista", self.dom)

    def wywolaj(self, metoda, sciezka, dane=None):
        try:
            return self.edytor.obsluz(metoda, sciezka, {}, dane or {})
        except M.BladUzytkownika as blad:
            return 409, {"blad": str(blad)}

    def stan(self):
        kod, w = self.wywolaj("GET", "/api/audyt")
        self.assertEqual(kod, 200)
        if not w["gotowe"] or w["liczy"]:
            self.edytor.audyt.czekaj()
            kod, w = self.wywolaj("GET", "/api/audyt")
        self.assertTrue(w["gotowe"])
        return w

    def test_liczy_w_tle_i_pokazuje_wynik(self):
        p = self.projekt(poziom="pytania")
        self.rozmowy(p, *[duzo(Rozmowa()) for _ in range(A.MIN_ROZMOW)])
        w = self.stan()
        self.assertEqual(w["projekty"][p.name]["stan"], "za-luzny")
        self.assertFalse(w["projekty"][p.name]["pominiety"])
        self.assertTrue((self.centrala / A.PLIK_PAMIECI).is_file())

    def test_pomin_do_zmiany_werdyktu(self):
        p = self.projekt(poziom="pytania")
        self.rozmowy(p, *[duzo(Rozmowa()) for _ in range(A.MIN_ROZMOW)])
        odcisk = self.stan()["projekty"][p.name]["odcisk"]
        kod, _ = self.wywolaj("POST", "/api/audyt/pomin", {"miejsce": p.name, "odcisk": odcisk})
        self.assertEqual(kod, 200)
        self.assertTrue(self.stan()["projekty"][p.name]["pominiety"])

    def test_napraw_wyjatkiem_z_commitem(self):
        p = self.projekt(poziom="izolacja", pliki={".claude/MOJA-KONFIGURACJA.md": "# Mapa\n"})
        rozmowy = [duzo(Rozmowa()) for _ in range(A.MIN_ROZMOW)]
        for r in rozmowy:
            r.narzedzie("Bash", {"command": "podman ps", "dangerouslyDisableSandbox": True})
        self.rozmowy(p, *rozmowy)
        w = self.stan()["projekty"][p.name]
        kod, wynik = self.wywolaj("POST", "/api/audyt/napraw", {"miejsce": p.name, "odcisk": w["odcisk"]})
        self.assertEqual(kod, 200, wynik)
        self.assertTrue(wynik["commit"])
        ustawienia = json.loads((p / PLIK).read_text(encoding="utf-8"))
        self.assertIn("podman ps *", ustawienia["sandbox"]["excludedCommands"])
        self.assertEqual(git(p, "status", "--porcelain"), "")
        self.assertIn("podman", git(p, "log", "-1", "--format=%s"))
        self.assertIn("ponownym uruchomieniu", wynik["restart"])

    def test_napraw_przy_odmowie_bramki_zostaje_na_dysku_poza_indeksem(self):
        p = self.projekt(poziom="izolacja", pliki={".claude/MOJA-KONFIGURACJA.md": "# Mapa\n"})
        rozmowy = [duzo(Rozmowa()) for _ in range(A.MIN_ROZMOW)]
        for r in rozmowy:
            r.narzedzie("Bash", {"command": "podman ps", "dangerouslyDisableSandbox": True})
        self.rozmowy(p, *rozmowy)
        (p / ".claude/MOJA-KONFIGURACJA.md").write_text("# Mapa\nwiersz agenta\n")
        hook = p / ".git/hooks/pre-commit"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text("#!/bin/sh\necho 'Bramka: nie.' >&2\nexit 1\n")
        hook.chmod(0o755)
        w = self.stan()["projekty"][p.name]
        kod, wynik = self.wywolaj("POST", "/api/audyt/napraw", {"miejsce": p.name, "odcisk": w["odcisk"]})
        self.assertEqual(kod, 200, wynik)
        self.assertIsNone(wynik["commit"])
        self.assertIn("Bramka: nie.", wynik["powod"])
        self.assertIn("podman ps *", (p / PLIK).read_text(encoding="utf-8"))
        self.assertEqual(git(p, "diff", "--cached", "--name-only"), "")

    def test_napraw_zmiana_poziomu_przez_zabezpiecz_projekt(self):
        p = self.projekt(poziom="pytania", pliki={".claude/MOJA-KONFIGURACJA.md": "# Mapa\n"})
        self.rozmowy(p, *[duzo(Rozmowa()) for _ in range(A.MIN_ROZMOW)])
        w = self.stan()["projekty"][p.name]
        kod, wynik = self.wywolaj("POST", "/api/audyt/napraw", {"miejsce": p.name, "odcisk": w["odcisk"]})
        self.assertEqual(kod, 200, wynik)
        self.assertEqual(P.poziom_projektu(p), ("izolacja", "zapisany"))
        self.assertTrue(wynik["commit"])
        self.assertEqual(wynik["poziom"]["id"], "izolacja")

    def test_napraw_nieaktualny_odcisk_odmawia(self):
        p = self.projekt(poziom="pytania")
        self.rozmowy(p, *[duzo(Rozmowa()) for _ in range(A.MIN_ROZMOW)])
        self.stan()
        kod, wynik = self.wywolaj("POST", "/api/audyt/napraw", {"miejsce": p.name, "odcisk": "stary"})
        self.assertEqual(kod, 409)
        self.assertIn("Odśwież", wynik["blad"])
        self.assertEqual(P.poziom_projektu(p)[0], "pytania")


if __name__ == "__main__":
    unittest.main()
