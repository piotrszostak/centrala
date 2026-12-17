"""Poziom w edytorze: plakietka nad kolumną projektu, uprawnienia względem ustawień poziomu, zmiana poziomu
przez ./zabezpiecz-projekt z commitem."""
import json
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
import poziom as P  # noqa: E402
import serwer  # noqa: E402
import uprawnienia as U  # noqa: E402

PLIK = ".claude/settings.json"
WZOR = json.loads((CENTRALA / "wzor" / PLIK).read_text(encoding="utf-8"))
SZABLON = {p: json.loads(P.plik_ustawien(CENTRALA, p).read_text(encoding="utf-8")) for p in P.POZIOMY}


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout


def repo(sciezka, pliki):
    sciezka.mkdir(parents=True)
    git(sciezka, "init", "-q", "-b", "main")
    git(sciezka, "config", "user.name", "Test")
    git(sciezka, "config", "user.email", "test@example.com")
    for nazwa, tresc in {"README.md": "x\n", **pliki}.items():
        (sciezka / nazwa).parent.mkdir(parents=True, exist_ok=True)
        (sciezka / nazwa).write_text(tresc if isinstance(tresc, str) else json.dumps(tresc, indent=2))
    git(sciezka, "add", "-A")
    git(sciezka, "commit", "-q", "-m", "start")
    return sciezka


def po_zmianie_poziomu(poziom, projekt=None):
    """Ustawienia projektu po ./zabezpiecz-projekt --poziom (2–4): ta sama funkcja scalania co skrypt."""
    return U.SCAL.zdejmij_izolacje(WZOR, SZABLON[poziom], projekt, poziom, "./.githooks")[0]


class Srodowisko(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        pliki = {"wzor/" + PLIK: (CENTRALA / "wzor" / PLIK).read_text()}
        for p in P.POZIOMY:
            sciezka = P.plik_ustawien(CENTRALA, p).relative_to(CENTRALA)
            pliki[str(sciezka)] = P.plik_ustawien(CENTRALA, p).read_text()
        self.centrala = repo(self.tmp / "centrala", pliki)
        self.baza = self.tmp / "sandbox"
        self.baza.mkdir()

    def projekt(self, nazwa, ustawienia=None, poziom=None, pliki=None):
        p = dict(pliki or {})
        if ustawienia is not None:
            p[PLIK] = ustawienia
        if poziom is not None:
            p[P.PLIK] = P.tresc_pliku(poziom)
        return repo(self.baza / nazwa, p)

    def miejsca(self):
        return M.znajdz(self.centrala, self.baza)

    def komorki(self, id_miejsca):
        return {w["id"]: w["komorki"][id_miejsca] for w in U.macierz(self.miejsca())["wiersze"]}


class TestPlakietka(Srodowisko):
    def test_poziom_w_miejscach_projektu_bez_wzoru(self):
        self.projekt("alfa", po_zmianie_poziomu("pytania"), poziom="pytania")
        self.projekt("beta", WZOR)
        edytor = serwer.Edytor(self.centrala, self.baza, self.tmp / "lista", self.tmp / "dom")
        kod, wynik = edytor.obsluz("GET", "/api/miejsca", {}, {})
        self.assertEqual(kod, 200)
        poziomy = {m["id"]: m.get("poziom") for m in wynik["miejsca"]}
        self.assertIsNone(poziomy["wzor"])
        self.assertEqual(poziomy["alfa"], {"id": "pytania", "numer": 2, "nazwa": "Projekt i pytania",
                                           "zrodlo": "zapisany"})
        self.assertEqual(poziomy["beta"], {"id": "izolacja", "numer": 1, "nazwa": "Izolacja", "zrodlo": "rozpoznany"})
        self.assertNotIn("poziom", wynik["ogolne"])

    def test_czysty_git_projektu_w_miejscach(self):
        """Tabela poziomów ostrzega przed niezacommitowanymi zmianami, zanim panel odmówi zapisu poziomu."""
        self.projekt("alfa", po_zmianie_poziomu("pytania"), poziom="pytania")
        beta = self.projekt("beta", WZOR)
        (beta / "nowy.txt").write_text("x\n")
        edytor = serwer.Edytor(self.centrala, self.baza, self.tmp / "lista", self.tmp / "dom")
        kod, wynik = edytor.obsluz("GET", "/api/miejsca", {}, {})
        self.assertEqual(kod, 200)
        czyste = {m["id"]: m.get("czysty") for m in wynik["miejsca"]}
        self.assertEqual(czyste, {"wzor": None, "alfa": True, "beta": False})


class TestUprawnieniaWzgledemPoziomu(Srodowisko):
    def test_projekt_na_pytaniach_bez_falszywych_poluzowan(self):
        self.projekt("alfa", po_zmianie_poziomu("pytania"), poziom="pytania")
        komorki = self.komorki("alfa")
        self.assertEqual([i for i, s in komorki.items() if s == "luz"], [])
        self.assertEqual([i for i, s in komorki.items() if s == "inny"], [])
        self.assertEqual(komorki["sandbox.enabled"], "brak")
        self.assertEqual(komorki["permissions.defaultMode"], "jak-wzor")

    def test_projekt_rozpoznany_jak_zapisany(self):
        self.projekt("alfa", po_zmianie_poziomu("pytania"))  # bez .claude/poziom: rozpoznany z ustawień
        self.assertNotIn("luz", self.komorki("alfa").values())

    def test_swobodnie_i_kontener(self):
        self.projekt("alfa", po_zmianie_poziomu("swobodnie"), poziom="swobodnie")
        self.projekt("beta", po_zmianie_poziomu("kontener"), poziom="kontener")
        for nazwa in ("alfa", "beta"):
            self.assertNotIn("luz", self.komorki(nazwa).values(), nazwa)

    def test_wlasne_wpisy_projektu_zostaja_po_scaleniu(self):
        stare = json.loads(json.dumps(WZOR))
        stare["permissions"]["deny"].append("Bash(rm *)")
        self.projekt("alfa", po_zmianie_poziomu("pytania", stare), poziom="pytania")
        komorki = self.komorki("alfa")
        self.assertNotIn("luz", komorki.values())
        self.assertEqual(komorki["permissions.deny|Bash(rm *)"], "tylko-tutaj")

    def test_poluzowanie_wzgledem_poziomu_nadal_czerwone(self):
        u = po_zmianie_poziomu("pytania")
        u["permissions"]["allow"] = ["Bash(*)"]
        u["permissions"]["defaultMode"] = "bypassPermissions"
        u["enableAllProjectMcpServers"] = True
        self.projekt("alfa", u, poziom="pytania")
        komorki = self.komorki("alfa")
        self.assertEqual(komorki["permissions.allow|Bash(*)"], "luz")
        self.assertEqual(komorki["permissions.defaultMode"], "luz")
        self.assertEqual(komorki["enableAllProjectMcpServers"], "luz")
        self.assertEqual(komorki["sandbox.enabled"], "brak")

    def test_izolacja_porownana_ze_wzorem_jak_dotad(self):
        self.projekt("alfa", {"$schema": U.SCHEMAT}, poziom="izolacja")
        self.assertEqual(self.komorki("alfa")["sandbox.enabled"], "luz")

    def test_szczegoly_mowia_o_poziomie(self):
        self.projekt("alfa", po_zmianie_poziomu("pytania"), poziom="pytania")
        self.projekt("beta", WZOR)
        s = U.szczegoly(self.miejsca(), "alfa", "sandbox.enabled")
        self.assertEqual(s["poziom"], {"id": "pytania", "nazwa": "Projekt i pytania", "rowny": True})
        self.assertNotIn("poziom", U.szczegoly(self.miejsca(), "beta", "sandbox.enabled"))
        self.assertNotIn("poziom", U.szczegoly(self.miejsca(), "wzor", "sandbox.enabled"))

    def test_zbiorczo_jak_w_poziomie(self):
        u = po_zmianie_poziomu("pytania")
        u["permissions"].setdefault("allow", []).append("Bash(*)")
        u["enableAllProjectMcpServers"] = True
        self.projekt("alfa", u, poziom="pytania")
        plan = U.plan(self.miejsca(), "alfa", "poluzowania-jak-wzor", {})
        nowe = json.loads(plan.zmiany[0].nowa)
        self.assertEqual(nowe, po_zmianie_poziomu("pytania"))
        self.assertNotIn("sandbox", nowe)
        self.assertIn("poziomie", plan.opis)

    def test_jeden_wiersz_jak_w_poziomie(self):
        u = po_zmianie_poziomu("pytania")
        u["permissions"]["defaultMode"] = "acceptEdits"
        self.projekt("alfa", u, poziom="pytania")
        self.projekt("beta", WZOR)
        nowe = json.loads(U.plan(self.miejsca(), "alfa", "jak-poziom", {"id": "permissions.defaultMode"}).zmiany[0].nowa)
        self.assertEqual(nowe["permissions"]["defaultMode"], "default")
        with self.assertRaises(M.BladUzytkownika):  # projekt na izolacji: jak we wzorze, nie „jak w poziomie”
            U.plan(self.miejsca(), "beta", "jak-poziom", {"id": "sandbox.enabled"})


class TestZmianaPoziomu(unittest.TestCase):
    """Prawdziwy ./zabezpiecz-projekt z centrali na projekcie w folderze tymczasowym."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        gitconfig = self.tmp / "gitconfig"
        gitconfig.write_text("[user]\n\tname = Test\n\temail = test@example.com\n", encoding="utf-8")
        srodowisko = mock.patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": str(gitconfig), "GIT_CONFIG_NOSYSTEM": "1"})
        srodowisko.start()
        self.addCleanup(srodowisko.stop)
        self.baza = self.tmp / "sandbox"
        self.baza.mkdir()
        self.projekt = repo(self.baza / "alfa", {".claude/MOJA-KONFIGURACJA.md": "# Mapa\n"})
        self.edytor = serwer.Edytor(CENTRALA, self.baza, self.tmp / "lista", self.tmp / "dom")

    def wywolaj(self, metoda, sciezka, zapytanie, dane):
        """Jak serwer HTTP: błąd użytkownika to kod 409 z komunikatem."""
        try:
            return self.edytor.obsluz(metoda, sciezka, zapytanie, dane)
        except M.BladUzytkownika as blad:
            return 409, {"blad": str(blad)}

    def opcje(self):
        kod, wynik = self.wywolaj("GET", "/api/poziom/opcje", {"miejsce": "alfa"}, {})
        self.assertEqual(kod, 200)
        return wynik

    def zmien(self, poziom, **dodatkowe):
        dane = {"miejsce": "alfa", "poziom": poziom, "znacznik": self.opcje()["znacznik"], **dodatkowe}
        return self.wywolaj("POST", "/api/poziom/zmien", {}, dane)

    def test_opcje_mowia_czy_projekt_dolaczony_do_centrali(self):
        # Zabezpieczenie nie dołącza projektu: okno mówi to tylko projektowi bez zapisanej wersji centrali.
        self.assertFalse(self.opcje()["z_centrali"])
        (self.projekt / ".claude/starter-wersja").write_text("abc\n", encoding="utf-8")
        self.assertTrue(self.opcje()["z_centrali"])

    def test_opcje_z_tekstow_skryptu(self):
        wynik = self.opcje()
        self.assertEqual([p["id"] for p in wynik["poziomy"]], list(P.POZIOMY))
        zdanie = subprocess.run(["bash", "-c", f'. "{CENTRALA}/skrypty/poziomy.sh"; poziom_zdanie izolacja'],
                                capture_output=True, text=True, check=True).stdout.strip()
        izolacja = wynik["poziomy"][0]
        self.assertEqual((izolacja["numer"], izolacja["nazwa"], izolacja["zdanie"]), (1, "Izolacja", zdanie))
        self.assertTrue(any(s["rodzaj"] == "+" for s in izolacja["szczegoly"]))
        self.assertTrue(any(s["rodzaj"] == "!" for s in izolacja["szczegoly"]))
        swobodnie = wynik["poziomy"][2]["szczegoly"]  # zdanie w dwóch liniach skryptu to jeden punkt
        self.assertTrue(any("Shift+Tab" in s["tekst"] and "domyślny" in s["tekst"] for s in swobodnie))
        self.assertEqual([o["id"] for o in wynik["ogolne"]], ["centrala-krotkie", "centrala-pelne", "komputer", "brak"])
        self.assertEqual(wynik["obecny"], {"id": "pytania", "numer": 2, "nazwa": "Projekt i pytania",
                                           "zrodlo": "rozpoznany"})

    def test_zmiana_w_obie_strony_z_commitem(self):
        kod, wynik = self.zmien("izolacja")
        self.assertEqual(kod, 200, wynik)
        self.assertIn("Zmienione:", wynik["wynik"])
        self.assertTrue(wynik["commit"])
        self.assertEqual(git(self.projekt, "status", "--porcelain"), "")
        self.assertEqual(P.poziom_projektu(self.projekt), ("izolacja", "zapisany"))
        self.assertTrue(json.loads((self.projekt / PLIK).read_text())["sandbox"]["enabled"])
        self.assertEqual(git(self.projekt, "log", "-1", "--format=%s").strip(), "Poziom: 1. Izolacja (było: 2. Projekt i pytania)")
        self.assertIn("poziom", (self.projekt / ".claude/MOJA-KONFIGURACJA.md").read_text())

        kod, wynik = self.zmien("pytania")
        self.assertEqual(kod, 200, wynik)
        self.assertEqual(git(self.projekt, "status", "--porcelain"), "")
        self.assertEqual(P.poziom_projektu(self.projekt), ("pytania", "zapisany"))
        self.assertNotIn("sandbox", json.loads((self.projekt / PLIK).read_text()))
        self.assertEqual(list(self.projekt.rglob("*.przed-zabezpieczeniem")), [])  # poprzednia wersja jest w gicie
        self.assertIn("settings.json", git(self.projekt, "show", "--stat", "HEAD"))
        tresc = git(self.projekt, "log", "-1", "--format=%b")
        self.assertIn(".claude/settings.json: ustawiony poziom", tresc)
        self.assertNotIn("przed-zabezpieczeniem", tresc)  # kopię edytor usunął, commit do niej nie odsyła
        self.assertIn("poprzednim commicie", tresc)
        self.assertNotIn("kopii obok", tresc)
        self.assertNotIn("Bramka .githooks/pre-commit już jest", tresc)  # bramka taka jak we wzorze

    def test_kontener_wymaga_zrodla_ogolnych(self):
        kod, wynik = self.zmien("kontener")
        self.assertEqual(kod, 409)
        self.assertIn("ogóln", wynik["blad"])
        kod, wynik = self.zmien("kontener", ogolne="brak")
        self.assertEqual(kod, 200, wynik)
        self.assertTrue((self.projekt / "claude-w-kontenerze").is_file())
        self.assertIn("ZRODLO=brak", (self.projekt / ".claude/kontener/ogolne").read_text())
        self.assertEqual(self.opcje()["obecne_ogolne"], "brak")

    def test_dawne_zrodlo_ogolnych_czytane_pod_nowa_nazwa(self):
        """Stały przykład .claude/kontener/ogolne sprzed zmiany nazwy (ZRODLO=starter-…, klucz STARTER=)."""
        (self.projekt / ".claude/kontener").mkdir(parents=True)
        for dawne, nowe in (("starter-krotkie", "centrala-krotkie"), ("starter-pelne", "centrala-pelne")):
            (self.projekt / ".claude/kontener/ogolne").write_text(
                "# Skąd ./claude-w-kontenerze bierze zasady i skille ogólne (podpina je tylko do odczytu).\n"
                f"ZRODLO={dawne}\nSTARTER=~/sandbox/starter\n", encoding="utf-8")
            self.assertEqual(self.opcje()["obecne_ogolne"], nowe)

    def test_zejscie_z_kontenera_usuwa_pliki_kontenera_w_commicie(self):
        self.assertEqual(self.zmien("kontener", ogolne="brak")[0], 200)
        kod, wynik = self.zmien("pytania")
        self.assertEqual(kod, 200, wynik)
        self.assertEqual(git(self.projekt, "status", "--porcelain", "--ignored"), "")
        self.assertFalse((self.projekt / "claude-w-kontenerze").exists())
        self.assertFalse((self.projekt / ".claude/kontener").exists())
        usuniete = git(self.projekt, "show", "--name-status", "--format=", "HEAD")
        for sciezka in ("claude-w-kontenerze", ".claude/kontener/Containerfile", ".claude/kontener/ogolne"):
            self.assertIn(f"D\t{sciezka}\n", usuniete)
        self.assertTrue(git(self.projekt, "log", "-1", "--format=%s").startswith("Poziom: 2."))
        self.assertIn("pliki kontenera usunięte (poprzednia wersja jest w gicie)", git(self.projekt, "log", "-1", "--format=%b"))
        self.assertEqual(P.poziom_projektu(self.projekt), ("pytania", "zapisany"))

    def test_zapis_rozpoznanego_poziomu_w_tytule_commita(self):
        self.assertEqual(self.opcje()["obecny"]["zrodlo"], "rozpoznany")
        kod, wynik = self.zmien(self.opcje()["obecny"]["id"])
        self.assertEqual(kod, 200, wynik)
        self.assertTrue(git(self.projekt, "log", "-1", "--format=%s").strip().endswith(
            "(poziom zapisany, był rozpoznany z ustawień)"))

    def test_zmiana_samego_zrodla_ogolnych_w_tytule_commita(self):
        self.assertEqual(self.zmien("kontener", ogolne="brak")[0], 200)
        kod, wynik = self.zmien("kontener", ogolne="centrala-krotkie")
        self.assertEqual(kod, 200, wynik)
        self.assertTrue(wynik["commit"])
        self.assertEqual(git(self.projekt, "log", "-1", "--format=%s").strip(),
                         "Poziom: 4. Kontener (zasady ogólne: z centrali, krótka wersja, było: bez ogólnych)")
        self.assertIn("zasady ogólne: z centrali, krótka wersja", (self.projekt / ".claude/MOJA-KONFIGURACJA.md").read_text())

    def test_okno_bez_krokow_zrobionych_przez_edytor(self):
        kod, wynik = self.zmien("izolacja")
        self.assertEqual(kod, 200, wynik)
        self.assertNotIn("zacommituj", wynik["wynik"])  # commit edytor już zrobił
        self.assertNotIn("Kopie *.przed-zabezpieczeniem", wynik["wynik"])  # kopie z gita usunął
        self.assertIn("Następne kroki:\n  1. Uruchom Claude Code w tym folderze od nowa", wynik["wynik"])
        self.assertIn("  2. Wpisz /sprawdz-izolacje", wynik["wynik"])
        self.assertNotIn("Następne kroki", git(self.projekt, "log", "-1", "--format=%b"))

    def test_brudny_git_to_blad_bez_zmian(self):
        (self.projekt / "README.md").write_text("zmiana\n")
        kod, wynik = self.zmien("izolacja")
        self.assertEqual(kod, 409)
        self.assertIn("niezacommitowane", wynik["blad"])
        self.assertFalse((self.projekt / PLIK).exists())
        self.assertFalse((self.projekt / P.PLIK).exists())

    def test_nowy_plik_odradza_zwykly_stash(self):
        (self.projekt / "nowy.txt").write_text("x\n")  # git stash bez -u nie odłoży nieśledzonego pliku
        kod, wynik = self.zmien("izolacja")
        self.assertEqual(kod, 409)
        self.assertIn("git stash -u", wynik["blad"])

    def test_znacznik_i_poziom_sprawdzane(self):
        kod, wynik = self.wywolaj("POST", "/api/poziom/zmien", {},
                                        {"miejsce": "alfa", "poziom": "izolacja", "znacznik": "stary"})
        self.assertEqual(kod, 409)
        self.assertIn("zmienił", wynik["blad"])
        self.assertIn("otwórz je ponownie", wynik["blad"])
        self.assertEqual(self.zmien("cokolwiek")[0], 409)
        kod, _ = self.wywolaj("POST", "/api/poziom/zmien", {},
                                    {"miejsce": "wzor", "poziom": "izolacja", "znacznik": ""})
        self.assertEqual(kod, 409)
        self.assertFalse((self.projekt / P.PLIK).exists())


if __name__ == "__main__":
    unittest.main()
