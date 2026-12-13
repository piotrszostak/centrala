"""Szkielet edytora: miejsca, znaczniki, macierz skilli, zabezpieczenia serwera, zapis i zbiorczy commit."""
import http.client
import json
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

CENTRALA = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(CENTRALA / "skrypty" / "edytor"))

import miejsca as M  # noqa: E402
import serwer  # noqa: E402
import skille  # noqa: E402


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout


def repo(sciezka, pliki):
    sciezka.mkdir(parents=True)
    git(sciezka, "init", "-q", "-b", "main")
    git(sciezka, "config", "user.name", "Test")
    git(sciezka, "config", "user.email", "test@example.com")
    for nazwa, tresc in pliki.items():
        (sciezka / nazwa).parent.mkdir(parents=True, exist_ok=True)
        (sciezka / nazwa).write_text(tresc)
    git(sciezka, "add", "-A")
    git(sciezka, "commit", "-q", "-m", "start")
    return sciezka


SKILL = "---\nname: {n}\ndescription: Opis {n}. Dalsze zdanie.\n---\n\nTreść {n} w __NAZWA__.\n"


class Srodowisko(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.centrala = repo(self.tmp / "centrala", {
            "wzor/CLAUDE.md": "# __NAZWA__\n",
            "wzor/.claude/skills/naprawa/SKILL.md": SKILL.format(n="naprawa"),
            "wzor/.claude/skills/prototyp/SKILL.md": SKILL.format(n="prototyp"),
        })
        self.baza = self.tmp / "sandbox"
        self.a = repo(self.baza / "alfa", {
            ".claude/skills/naprawa/SKILL.md": SKILL.format(n="naprawa").replace("__NAZWA__", "alfa"),
            ".claude/skills/prototyp/SKILL.md": "inna treść\n",
            ".claude/skills/wlasny/SKILL.md": SKILL.format(n="wlasny"),
            ".claude/MOJA-KONFIGURACJA.md": "# Mapa\n",
        })
        self.b = repo(self.baza / "beta", {".claude/skille-wylaczone/naprawa/SKILL.md": SKILL.format(n="naprawa")})
        (self.baza / "bez-gita").mkdir()
        self.miejsca = M.znajdz(self.centrala, self.baza)


class TestMiejsca(Srodowisko):
    def test_kolejnosc_i_pomijanie(self):
        self.assertEqual([m.id for m in self.miejsca], ["wzor", "alfa", "beta"])
        self.assertTrue(self.miejsca[0].wzor)
        self.assertEqual(self.miejsca[0].tresc, self.centrala.resolve() / "wzor")

    def test_znaczniki_w_obie_strony(self):
        wzor, alfa, beta = self.miejsca
        self.assertEqual(M.przenies_tekst("x __NAZWA__ __FOLDER_PROJEKTU__", wzor, alfa), f"x alfa {alfa.tresc}")
        self.assertEqual(M.przenies_tekst(f"# alfa\n{alfa.tresc}/a alfa-2", alfa, wzor),
                         "# __NAZWA__\n__FOLDER_PROJEKTU__/a alfa-2")
        self.assertEqual(M.przenies_tekst("projekt alfa", alfa, beta), "projekt beta")


class TestSkille(Srodowisko):
    def test_macierz(self):
        w = {r["id"]: r for r in skille.macierz(self.miejsca)["wiersze"]}
        self.assertEqual(w["naprawa"]["komorki"], {"wzor": "jest", "alfa": "jak-wzor", "beta": "wylaczony"})
        self.assertEqual(w["prototyp"]["komorki"], {"wzor": "jest", "alfa": "inny", "beta": "brak"})
        self.assertEqual(w["wlasny"]["komorki"], {"wzor": "brak", "alfa": "tylko-tutaj", "beta": "brak"})
        self.assertEqual(w["naprawa"]["opis"], "Opis naprawa")

    def test_porownanie_ze_wzorem_w_szczegolach(self):
        p = skille.szczegoly(self.miejsca, "alfa", "prototyp")["odniesienie"]
        self.assertEqual(p["z"], "wzor")
        self.assertIn("+inna treść\n", p["roznica"])
        self.assertIn("-name: prototyp\n", p["roznica"])
        self.assertIn("SKILL.md", p["roznica"])
        self.assertNotIn("odniesienie", skille.szczegoly(self.miejsca, "alfa", "naprawa"), "jak we wzorze: bez różnic")
        self.assertNotIn("odniesienie", skille.szczegoly(self.miejsca, "wzor", "prototyp"))

    def test_porownanie_po_zamianie_znacznikow(self):
        (self.miejsca[1].tresc / ".claude/skills/naprawa/SKILL.md").write_text(
            SKILL.format(n="naprawa").replace("__NAZWA__", "alfa") + "dopisek\n")
        r = skille.szczegoly(self.miejsca, "alfa", "naprawa")["odniesienie"]["roznica"]
        self.assertIn("+dopisek\n", r)
        self.assertNotIn("__NAZWA__", r, "nazwa projektu to nie różnica")

    def test_szczegoly(self):
        s = skille.szczegoly(self.miejsca, "beta", "naprawa")
        self.assertFalse(s["wlaczony"])
        self.assertIn("SKILL.md", s["pliki"])


class TestZapis(Srodowisko):
    def plan(self, tresc="nowa\n", sciezka=".claude/skills/wlasny/SKILL.md"):
        return M.Plan("zmiana wlasny", [M.Zmiana(sciezka, tresc)])

    def test_zapis_bez_commita_potem_zbiorczy_commit(self):
        alfa, d = self.miejsca[1], M.Dziennik()
        p1 = self.plan()
        M.zapisz(alfa, p1, M.znacznik(alfa, p1), d)
        p2 = M.Plan("usunięcie prototyp", [M.Zmiana(".claude/skills/prototyp/SKILL.md", None)])
        M.zapisz(alfa, p2, M.znacznik(alfa, p2), d)
        self.assertEqual(git(alfa.repo, "log", "--oneline").count("\n"), 1, "zapis nie robi commita")
        self.assertIn("Zmiany z edytora", (alfa.tresc / M.MAPA).read_text())
        (alfa.tresc / "obcy.txt").write_text("nie mój")
        M.zacommituj(alfa, d)
        wzor = self.miejsca[0]
        (wzor.tresc / ".claude").mkdir(parents=True, exist_ok=True)
        (wzor.tresc / M.MAPA).write_text("# Mapa wzoru\n")
        git(wzor.repo, "add", "-A"); git(wzor.repo, "commit", "-qm", "mapa")
        pw = M.Plan("wzór", [M.Zmiana("CLAUDE.md", "# x\n")])
        M.zapisz(wzor, pw, M.znacznik(wzor, pw), d)
        self.assertEqual((wzor.tresc / M.MAPA).read_text(), "# Mapa wzoru\n", "mapa wzoru bez wpisów edytora")
        log = git(alfa.repo, "log", "-1", "--format=%B")
        self.assertIn("2 zmian", log)
        self.assertIn("- usunięcie prototyp", log)
        self.assertEqual(git(alfa.repo, "status", "--porcelain").strip(), "?? obcy.txt", "commit tylko plików edytora")
        self.assertFalse((alfa.tresc / ".claude/skills/prototyp").exists())
        with self.assertRaises(M.BladUzytkownika):
            M.zacommituj(alfa, d)

    def test_commit_po_utworzeniu_i_usunieciu_pliku(self):
        alfa, d = self.miejsca[1], M.Dziennik()
        for plan in (M.Plan("nowy", [M.Zmiana(".claude/skills/nowy/SKILL.md", "x\n")]),
                     M.Plan("usunięcie nowy", [M.Zmiana(".claude/skills/nowy/SKILL.md", None)])):
            M.zapisz(alfa, plan, M.znacznik(alfa, plan), d)
        M.zacommituj(alfa, d)
        self.assertEqual(git(alfa.repo, "status", "--porcelain"), "")
        self.assertIn("usunięcie nowy", git(alfa.repo, "log", "-1", "--format=%B"))

    def test_zmiana_nazwy_w_statusie(self):
        alfa = self.miejsca[1]
        git(alfa.repo, "mv", ".claude/skills/wlasny/SKILL.md", ".claude/skills/wlasny/INNY.md")
        self.assertEqual(M._zmienione(alfa.repo), {".claude/skills/wlasny/INNY.md", ".claude/skills/wlasny/SKILL.md"})

    def test_odmowa_przy_obcych_zmianach_w_tym_pliku(self):
        alfa = self.miejsca[1]
        (alfa.tresc / ".claude/skills/wlasny/SKILL.md").write_text("zmiana z sesji\n")
        p = self.plan()
        with self.assertRaisesRegex(M.BladUzytkownika, "spoza edytora"):
            M.zapisz(alfa, p, M.znacznik(alfa, p), M.Dziennik())

    def test_odmowa_gdy_plik_zmienil_sie_od_podgladu(self):
        alfa = self.miejsca[1]
        p = self.plan()
        z = M.znacznik(alfa, p)
        (alfa.tresc / ".claude/skills/wlasny/SKILL.md").write_text("w międzyczasie\n")
        git(alfa.repo, "commit", "-qam", "inna sesja")
        with self.assertRaisesRegex(M.BladUzytkownika, "od podglądu"):
            M.zapisz(alfa, p, z, M.Dziennik())

    def test_sciezka_poza_miejscem(self):
        alfa = self.miejsca[1]
        for zla in ("../beta/x", ".git/config"):
            p = self.plan(sciezka=zla)
            with self.assertRaises(M.BladUzytkownika):
                M.zapisz(alfa, p, M.znacznik(alfa, p), M.Dziennik())


class TestSerwer(Srodowisko):
    def setUp(self):
        super().setUp()
        self.serwer, self.edytor, self.adres = serwer.uruchom(self.centrala, self.baza, srodowisko={}, dom=self.tmp / "dom")
        self.port = self.serwer.server_address[1]
        threading.Thread(target=self.serwer.serve_forever, daemon=True).start()
        self.addCleanup(self.serwer.server_close)
        self.addCleanup(self.serwer.shutdown)

    def zapytaj(self, sciezka, haslo=None, host=None, metoda="GET", dane=None, typ="application/json"):
        c = http.client.HTTPConnection("127.0.0.1", self.port)
        naglowki = {"Host": host or f"127.0.0.1:{self.port}"}
        if haslo is not None:
            naglowki["X-Edytor"] = haslo
        cialo = None
        if dane is not None:
            cialo = json.dumps(dane)
            naglowki["Content-Type"] = typ
        c.request(metoda, sciezka, body=cialo, headers=naglowki)
        r = c.getresponse()
        return r.status, r.read()

    def test_haslo_w_adresie_po_krzyzyku(self):
        self.assertIn("#" + self.edytor.haslo, self.adres)

    def test_api_wymaga_hasla_i_hosta(self):
        self.assertEqual(self.zapytaj("/api/miejsca")[0], 403)
        self.assertEqual(self.zapytaj("/api/miejsca", "zle")[0], 403)
        self.assertEqual(self.zapytaj("/api/miejsca", self.edytor.haslo, host="evil.example:80")[0], 403)
        kod, tresc = self.zapytaj("/api/miejsca", self.edytor.haslo)
        self.assertEqual(kod, 200)
        self.assertEqual([m["id"] for m in json.loads(tresc)["miejsca"]], ["wzor", "alfa", "beta"])

    def test_post_tylko_json(self):
        kod, _ = self.zapytaj("/api/commit", self.edytor.haslo, metoda="POST", dane={"miejsce": "alfa"}, typ="text/plain")
        self.assertEqual(kod, 415)

    def test_strona_i_brak_wyjscia_poza_folder(self):
        kod, tresc = self.zapytaj("/")
        self.assertEqual(kod, 200)
        self.assertIn("<title>Centrala – edytor</title>".encode(), tresc)
        self.assertEqual(self.zapytaj("/../serwer.py")[0], 404)
        self.assertEqual(self.zapytaj("/", host="evil.example:80")[0], 403)

    def blad_z_api(self, wyjatek):
        def rzuc(*_):
            raise wyjatek
        self.edytor.obsluz = rzuc
        kod, tresc = self.zapytaj("/api/polecane/odrzuc", self.edytor.haslo, metoda="POST", dane={})
        return kod, json.loads(tresc)["blad"]

    def test_blad_pliku_to_odpowiedz_z_komunikatem_po_polsku(self):
        plik = self.centrala.resolve() / "formularz/polecane-odrzucone.json"
        kod, blad = self.blad_z_api(PermissionError(13, "Permission denied", str(plik)))
        self.assertEqual(kod, 500)
        self.assertIn("Nie dokończono", blad)
        self.assertIn("formularz/polecane-odrzucone.json", blad)
        self.assertNotIn(str(self.centrala.resolve()), blad, "plik centrali ścieżką względną")
        self.assertIn("brak uprawnień", blad)
        self.assertIn("spróbuj jeszcze raz", blad)
        _, blad = self.blad_z_api(OSError(28, "No space left on device", "/inny/plik"))
        self.assertIn("/inny/plik", blad)
        self.assertIn("brak miejsca na dysku", blad)

    def test_nieoczekiwany_blad_to_odpowiedz_zamiast_zerwanego_polaczenia(self):
        kod, blad = self.blad_z_api(RuntimeError("coś pękło"))
        self.assertEqual(kod, 500)
        self.assertIn("Nie dokończono", blad)
        self.assertIn("coś pękło", blad)
        self.assertIn("terminal", blad)

    def test_macierz_przez_api(self):
        kod, tresc = self.zapytaj("/api/skille/macierz", self.edytor.haslo)
        self.assertEqual(kod, 200)
        self.assertTrue(json.loads(tresc)["wiersze"])


class TestStart(unittest.TestCase):
    def test_odmowa_pod_claude_code_poza_folderem_tymczasowym(self):
        with self.assertRaises(SystemExit):
            serwer.sprawdz_start(CENTRALA, Path.home() / "sandbox", {"CLAUDE_CODE_ENTRYPOINT": "cli"})
        with self.assertRaises(SystemExit):
            serwer.sprawdz_start(tempfile.gettempdir(), Path.home() / "sandbox", {"CLAUDECODE": "1"})

    def test_kopie_w_tmp_pod_claude_code_i_zwykly_start(self):
        tmp = tempfile.gettempdir()
        serwer.sprawdz_start(tmp, tmp, {"CLAUDECODE": "1"}, dom=tmp)
        serwer.sprawdz_start(CENTRALA, Path.home() / "sandbox", {})


if __name__ == "__main__":
    unittest.main()
