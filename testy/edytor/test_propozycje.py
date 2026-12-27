"""Propozycje do centrali zapisane przez Claude'a w projekcie (.claude/do-centrali/<nazwa>.md): pozycje w kroku
„1 Przejmij do centrali” z celem (wzór albo ogólne), przejęcie zasady, skilla i ustawień, pliki nieczytelne."""
import hashlib
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skrypty" / "edytor"))

import miejsca as M  # noqa: E402
from test_globalne import PELNA  # noqa: E402
from test_centrala import Baza  # noqa: E402
from test_szkielet import SKILL, git  # noqa: E402


class Pomocnicze(Baza):
    def propozycje(self):
        return self.pozycje("propozycja:")

    def propozycja(self, nazwa, naglowek, tresc="", folder=".claude/do-centrali"):
        p = self.a / folder / f"{nazwa}.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("---\n" + "".join(f"{k}: {v}\n" for k, v in naglowek.items()) + "---\n\n" + tresc)

    def przejmij(self, id_, cel=None):
        kod, w = self.ed.obsluz("POST", "/api/centrala/przejmij", {}, {"id": id_, **({"cel": cel} if cel else {})})
        self.assertEqual(kod, 200)
        return w


class Propozycje(Pomocnicze):
    def test_zasada_ogolna(self):
        self.propozycja("testy", {"rodzaj": "zasada", "cel": "ogólne", "dlaczego": "dotyczy każdego projektu"},
                        "- Wynik testów sprawdzaj kodem wyjścia.\n")
        p = self.propozycje()["propozycja:alfa:testy"]
        self.assertEqual((p["rodzaj"], p["cel"], p["skad"], p["dlaczego"], p["kierunek"]),
                         ("zasada", "ogolne", "alfa", "dotyczy każdego projektu", "do-centrali"))
        self.assertIn("+- Wynik testów sprawdzaj kodem wyjścia.", p["roznica"])
        w = self.przejmij("propozycja:alfa:testy")
        self.assertTrue(w["commit"])
        oczekiwane = PELNA + "- Wynik testów sprawdzaj kodem wyjścia.\n"
        self.assertEqual(self.w_centrali("osobiste/CLAUDE.md").read_text(), oczekiwane)
        self.assertEqual(self.w_domu("CLAUDE.md").read_text(), oczekiwane, "ogólne od razu w ~/.claude")
        self.assertTrue(self.czysta_centrala())
        self.assertEqual(self.propozycje(), {})

    def test_zasada_do_wzoru_w_sekcji_ze_znacznikiem_nazwy(self):
        (self.centrala / "wzor/CLAUDE.md").write_text("# __NAZWA__\n\n# Praca\n\n- Jedna.\n\n# Granice\n\n- Druga.\n")
        git(self.centrala, "commit", "-qam", "sekcje")
        self.propozycja("nazwa", {"rodzaj": "zasada", "cel": "wzór", "dlaczego": "x", "sekcja": "# Praca"},
                        "- Projekt alfa ma krótkie commity.\n")
        self.przejmij("propozycja:alfa:nazwa")
        self.assertEqual((self.centrala / "wzor/CLAUDE.md").read_text(),
                         "# __NAZWA__\n\n# Praca\n\n- Jedna.\n- Projekt __NAZWA__ ma krótkie commity.\n\n# Granice\n\n- Druga.\n")
        self.assertTrue(self.czysta_centrala())

    def test_przelacznik_celu(self):
        self.propozycja("testy", {"rodzaj": "zasada", "cel": "ogolne", "dlaczego": "x"}, "- Nowa zasada.\n")
        self.przejmij("propozycja:alfa:testy", cel="wzor")
        self.assertIn("- Nowa zasada.", (self.centrala / "wzor/CLAUDE.md").read_text())
        self.assertNotIn("Nowa zasada", self.w_centrali("osobiste/CLAUDE.md").read_text())

    def test_zasada_do_wzoru_uwaga_o_katalogu_tylko_gdy_brak_wpisu(self):
        (self.centrala / "formularz").mkdir()
        (self.centrala / "formularz/katalog.js").write_text('window.CENTRALA_CATALOG = {"rules": []};\n')
        (self.centrala / "wzor/CLAUDE.md").write_text("# __NAZWA__\n\n# Praca\n\n- Pierwsza zasada: jest.\n")
        git(self.centrala, "add", "-A")
        git(self.centrala, "commit", "-qm", "katalog")
        self.propozycja("testy", {"rodzaj": "zasada", "cel": "wzór", "dlaczego": "x", "sekcja": "Praca"}, "- Nowa zasada: sprawdzaj.\n")
        w = self.przejmij("propozycja:alfa:testy")
        self.assertIn("katalog", w["uwaga"])
        self.assertIn("nowa zasada", w["uwaga"])
        self.propozycja("drugi", {"rodzaj": "zasada", "cel": "wzór", "dlaczego": "x", "sekcja": "Praca"}, "- Druga zasada: też.\n")
        (self.centrala / "formularz/katalog.js").write_text(
            'window.CENTRALA_CATALOG = {"rules": ["praca/druga zasada"]};\n')
        git(self.centrala, "commit", "-qam", "wpis w katalogu")
        self.assertNotIn("uwaga", self.przejmij("propozycja:alfa:drugi"))

    def test_zasada_do_wzoru_zmienia_poczatek_i_katalog_w_jednym_commicie(self):
        (self.centrala / "formularz").mkdir()
        (self.centrala / "formularz/katalog.js").write_text(
            'window.CENTRALA_CATALOG = {"rules": ["praca/zadanie skończone"]};\n')
        reszta = "sam piszesz notatkę przekazania i mówisz o tym w raporcie jednym zdaniem, bez czekania na prośbę."
        (self.centrala / "wzor/CLAUDE.md").write_text(f"# __NAZWA__\n\n# Praca\n\n- Zadanie skończone: {reszta}\n")
        git(self.centrala, "add", "-A")
        git(self.centrala, "commit", "-qm", "katalog")
        self.propozycja("koniec", {"rodzaj": "zasada", "cel": "wzór", "dlaczego": "x", "sekcja": "Praca"},
                        f"- Zadanie skończone albo przerwane: {reszta}\n")
        self.assertIn("formularz/katalog.js", self.propozycje()["propozycja:alfa:koniec"]["roznica"])
        self.assertNotIn("uwaga", self.przejmij("propozycja:alfa:koniec"))
        self.assertEqual((self.centrala / "formularz/katalog.js").read_text(),
                         'window.CENTRALA_CATALOG = {"rules": ["praca/zadanie skończone albo przerwane"]};\n')
        self.assertTrue(self.czysta_centrala())
        self.assertFalse((self.centrala / "wzor/formularz").exists())

    def test_opis_zadania_to_nie_zasada(self):
        przed = (self.centrala / "wzor/CLAUDE.md").read_text()
        for nazwa, tresc in (("akapit", "Rozdzielić propozycje w edytorze. Możliwości:\n\n1. Osobny folder.\n2. Sekcja.\n"),
                             ("numery", "1. Osobny folder.\n2. Sekcja.\n"),
                             ("mieszane", "- Zasada: jest.\nLuźny wiersz bez wcięcia.\n")):
            for cel in ("wzór", "ogólne"):
                with self.subTest(nazwa=nazwa, cel=cel):
                    self.propozycja("zadanie", {"rodzaj": "zasada", "cel": cel, "dlaczego": "x"}, tresc)
                    p = self.propozycje()["propozycja:alfa:zadanie"]
                    self.assertIn("a nie zasadę", p["blad"])
                    self.assertIn(tresc.splitlines()[0], p["zlecenie"])
                    with self.assertRaises(M.BladUzytkownika):
                        self.przejmij("propozycja:alfa:zadanie")
        self.assertEqual((self.centrala / "wzor/CLAUDE.md").read_text(), przed)

    def test_zasada_juz_jest_to_nie_pozycja(self):
        self.propozycja("testy", {"rodzaj": "zasada", "cel": "ogolne", "dlaczego": "x"}, "- Po polsku: krótko.\n")
        self.assertEqual(self.propozycje(), {})

    def test_skill_do_wzoru_i_do_ogolnych(self):
        self.propozycja("wlasny", {"rodzaj": "skill", "cel": "wzór", "dlaczego": "x", "skill": "wlasny"})
        self.assertIn("propozycja:alfa:wlasny", self.propozycje())
        (self.centrala / "formularz").mkdir()
        (self.centrala / "formularz/katalog.js").write_text('window.CENTRALA_CATALOG = {"skills": ["naprawa"]};\n')
        git(self.centrala, "add", "-A")
        git(self.centrala, "commit", "-qm", "katalog")
        w = self.przejmij("propozycja:alfa:wlasny")
        self.assertIn("katalog", w["uwaga"])
        self.assertEqual((self.centrala / "wzor/.claude/skills/wlasny/SKILL.md").read_text(), SKILL.format(n="wlasny"))
        self.assertEqual(self.propozycje(), {})
        self.propozycja("ogolny", {"rodzaj": "skill", "cel": "ogólne", "dlaczego": "x", "skill": "naprawa"})
        self.assertNotIn("uwaga", self.przejmij("propozycja:alfa:ogolny"))
        self.assertTrue(self.w_centrali("skills/naprawa/SKILL.md").is_file())
        self.assertTrue(self.w_domu("skills/naprawa/SKILL.md").is_file(), "ogólne od razu w ~/.claude")

    def test_ustawienie_do_wzoru(self):
        self.propozycja("npm", {"rodzaj": "ustawienie", "cel": "wzór", "dlaczego": "x"},
                        '```json\n{"permissions": {"allow": ["Bash(npm test)"]}}\n```\n')
        p = self.propozycje()["propozycja:alfa:npm"]
        self.assertEqual(p["cel"], "wzor")
        self.przejmij("propozycja:alfa:npm")
        dane = json.loads((self.centrala / "wzor/.claude/settings.json").read_text())
        self.assertEqual(dane["permissions"]["allow"], ["Bash(npm test)"])
        self.assertEqual(self.propozycje(), {}, "ustawienie już jest we wzorze")

    def test_ustawienie_dopisuje_do_listy(self):
        (self.centrala / "wzor/.claude/settings.json").write_text('{"permissions": {"allow": ["Read"]}}\n')
        git(self.centrala, "add", "-A")
        git(self.centrala, "commit", "-qm", "ustawienia")
        self.propozycja("npm", {"rodzaj": "ustawienie", "cel": "wzór", "dlaczego": "x"},
                        '{"permissions": {"allow": ["Read", "Bash(npm test)"]}}\n')
        self.przejmij("propozycja:alfa:npm")
        dane = json.loads((self.centrala / "wzor/.claude/settings.json").read_text())
        self.assertEqual(dane["permissions"]["allow"], ["Read", "Bash(npm test)"])

    def test_plik_nieczytelny(self):
        self.propozycja("zly", {"cel": "wzór"}, "treść\n")
        p = self.propozycje()["propozycja:alfa:zly"]
        self.assertIn("rodzaj", p["blad"])
        with self.assertRaisesRegex(M.BladUzytkownika, "rodzaj"):
            self.przejmij("propozycja:alfa:zly")
        self.akcja("pomin", "propozycja:alfa:zly")
        self.assertEqual(self.propozycje(), {})

    def test_skill_ktorego_nie_ma_w_projekcie_to_opis_do_zbudowania(self):
        """Opis skilla bez skilla w projekcie: czytelna pozycja z treścią i „Pomiń”, bez błędu i bez „Przejmij”."""
        self.propozycja("brak", {"rodzaj": "skill", "cel": "wzór", "dlaczego": "powtarzam to", "skill": "nie-ma"},
                        "Nowy skill `nie-ma`: robi coś.\n")
        p = self.propozycje()["propozycja:alfa:brak"]
        self.assertNotIn("blad", p)
        self.assertEqual((p["rodzaj"], p["nazwa"], p["dlaczego"]), ("skill", "nie-ma", "powtarzam to"))
        self.assertTrue(p["opis_skilla"])
        self.assertIn("zbudowanie", p["opis"])
        self.assertEqual(p["tresc"], "Nowy skill `nie-ma`: robi coś.\n")
        with self.assertRaisesRegex(M.BladUzytkownika, "Opis skilla"):
            self.przejmij("propozycja:alfa:brak")
        self.akcja("pomin", "propozycja:alfa:brak")
        self.assertEqual(self.propozycje(), {})

    def test_skill_opisany_ktory_centrala_juz_ma_dalej_opis(self):
        """Skill jest w ogólnych centrali, a nie w projekcie: nie da się stwierdzić, że opis naniesiony."""
        self.propozycja("ogolny", {"rodzaj": "skill", "cel": "ogólne", "dlaczego": "x", "skill": "budget"}, "Dopisać krok.\n")
        p = self.propozycje()["propozycja:alfa:ogolny"]
        self.assertTrue(p["opis_skilla"])
        self.assertNotIn("blad", p)

    def test_sekcja_po_nazwie_bez_krzyzykow(self):
        (self.centrala / "wzor/CLAUDE.md").write_text("# __NAZWA__\n\n## Jak ze mną pracować\n\n- Jedna.\n\n# Praca z kodem\n\n- Druga.\n")
        git(self.centrala, "commit", "-qam", "sekcje")
        self.propozycja("s", {"rodzaj": "zasada", "cel": "wzór", "dlaczego": "x", "sekcja": "Jak ze mną pracować"},
                        "- Trzecia.\n")
        self.przejmij("propozycja:alfa:s")
        self.assertEqual((self.centrala / "wzor/CLAUDE.md").read_text(),
                         "# __NAZWA__\n\n## Jak ze mną pracować\n\n- Jedna.\n- Trzecia.\n\n# Praca z kodem\n\n- Druga.\n")

    def test_sekcja_z_innym_poziomem_krzyzykow(self):
        (self.centrala / "wzor/CLAUDE.md").write_text("# Praca\n\n- Jedna.\n\n# Granice\n\n- Druga.\n")
        git(self.centrala, "commit", "-qam", "sekcje")
        self.propozycja("s", {"rodzaj": "zasada", "cel": "wzór", "dlaczego": "x", "sekcja": "## Praca"}, "- Trzecia.\n")
        self.przejmij("propozycja:alfa:s")
        self.assertEqual((self.centrala / "wzor/CLAUDE.md").read_text(),
                         "# Praca\n\n- Jedna.\n- Trzecia.\n\n# Granice\n\n- Druga.\n")

    def test_uwaga_dla_edytora_nie_trafia_do_zasad(self):
        self.propozycja("u", {"rodzaj": "zasada", "cel": "ogólne", "dlaczego": "x"},
                        "- Nowa zasada.\n\nUwaga dla edytora: w projektach z sandboxem\nto i tak działa.\n")
        p = self.propozycje()["propozycja:alfa:u"]
        self.assertEqual(p["notatka"], "Uwaga dla edytora: w projektach z sandboxem\nto i tak działa.")
        self.assertNotIn("Uwaga", p["roznica"])
        self.przejmij("propozycja:alfa:u")
        self.assertEqual(self.w_centrali("osobiste/CLAUDE.md").read_text(), PELNA + "- Nowa zasada.\n")

    def test_akapit_po_liscie_zasad_to_notatka(self):
        self.propozycja("u", {"rodzaj": "zasada", "cel": "ogólne", "dlaczego": "x"},
                        "- Pierwsza.\n  ciąg dalszy pierwszej.\n\n- Druga.\n\nSprawdzone w projekcie na próbie.\n")
        p = self.propozycje()["propozycja:alfa:u"]
        self.assertEqual(p["notatka"], "Sprawdzone w projekcie na próbie.")
        self.przejmij("propozycja:alfa:u")
        self.assertEqual(self.w_centrali("osobiste/CLAUDE.md").read_text(),
                         PELNA + "- Pierwsza.\n  ciąg dalszy pierwszej.\n- Druga.\n")

    def test_bez_notatki_brak_pola(self):
        self.propozycja("u", {"rodzaj": "zasada", "cel": "ogólne", "dlaczego": "x"}, "- Nowa zasada.\n")
        self.assertNotIn("notatka", self.propozycje()["propozycja:alfa:u"])

    def test_rozszerzona_linia_zastepuje_stara_w_miejscu(self):
        (self.centrala / "wzor/CLAUDE.md").write_text(
            "# Praca\n\n- „Dalej” / „kontynuuj” (także na starcie sesji): bierzesz następny krok planu i działasz bez karty.\n"
            "- Inna zasada: coś innego.\n")
        git(self.centrala, "commit", "-qam", "zasady")
        self.propozycja("d", {"rodzaj": "zasada", "cel": "wzór", "dlaczego": "x", "sekcja": "Praca"},
                        "- „Dalej”, „kontynuuj”, „działaj” (także na starcie sesji): bierzesz następny krok planu i działasz bez karty.\n")
        p = self.propozycje()["propozycja:alfa:d"]
        self.assertIn("-- „Dalej” / „kontynuuj”", p["roznica"])
        self.przejmij("propozycja:alfa:d")
        self.assertEqual((self.centrala / "wzor/CLAUDE.md").read_text(),
                         "# Praca\n\n- „Dalej”, „kontynuuj”, „działaj” (także na starcie sesji): bierzesz następny krok planu i działasz bez karty.\n"
                         "- Inna zasada: coś innego.\n")

    def test_podobna_linia_z_poprawka_zastepuje(self):
        (self.centrala / "wzor/CLAUDE.md").write_text("# Praca\n\n- Wynik testów sprawdzaj kodem wyjścia, nie przez tail.\n")
        git(self.centrala, "commit", "-qam", "zasady")
        self.propozycja("d", {"rodzaj": "zasada", "cel": "wzór", "dlaczego": "x"},
                        "- Wynik testów sprawdzaj kodem wyjścia, nie przez tail ani grep.\n")
        self.przejmij("propozycja:alfa:d")
        self.assertEqual((self.centrala / "wzor/CLAUDE.md").read_text(),
                         "# Praca\n\n- Wynik testów sprawdzaj kodem wyjścia, nie przez tail ani grep.\n")

    def test_inna_zasada_nie_zastepuje(self):
        (self.centrala / "wzor/CLAUDE.md").write_text("# Praca\n\n- Tokeny: szukaj grep i czytaj fragmenty.\n")
        git(self.centrala, "commit", "-qam", "zasady")
        self.propozycja("d", {"rodzaj": "zasada", "cel": "wzór", "dlaczego": "x"}, "- Tokeny: krótkie raporty z subagentów.\n")
        self.przejmij("propozycja:alfa:d")
        self.assertEqual((self.centrala / "wzor/CLAUDE.md").read_text(),
                         "# Praca\n\n- Tokeny: szukaj grep i czytaj fragmenty.\n- Tokeny: krótkie raporty z subagentów.\n")


    def test_dawny_folder_do_startera_przejmij_i_pomin(self):
        """Projekty sprzed zmiany nazwy: propozycje w .claude/do-startera/ działają jak w nowym folderze."""
        dawny = ".claude/do-startera"
        self.propozycja("testy", {"rodzaj": "zasada", "cel": "ogólne", "dlaczego": "x"},
                        "- Wynik testów sprawdzaj kodem wyjścia.\n", folder=dawny)
        self.propozycja("zly", {"cel": "wzór"}, "treść\n", folder=dawny)
        p = self.propozycje()
        self.assertEqual(sorted(p), ["propozycja:alfa:testy", "propozycja:alfa:zly"])
        self.assertIn(".claude/do-startera/zly.md", p["propozycja:alfa:zly"]["blad"])
        self.assertTrue(self.przejmij("propozycja:alfa:testy")["commit"])
        self.assertIn("- Wynik testów sprawdzaj kodem wyjścia.", self.w_centrali("osobiste/CLAUDE.md").read_text())
        self.akcja("pomin", "propozycja:alfa:zly")
        self.assertEqual(self.propozycje(), {})

    def test_pominiecie_zapisane_przed_zmiana_nazwy_dalej_dziala(self):
        """Stały przykład .edytor-pominiete.json sprzed zmiany nazwy: id i odcisk (sha256 treści pliku) bez zmian."""
        tresc = "---\nrodzaj: zasada\ncel: ogólne\ndlaczego: x\n---\n\n- Stara propozycja.\n"
        p = self.a / ".claude/do-startera/testy.md"
        p.parent.mkdir(parents=True)
        p.write_text(tresc)
        (self.centrala / ".edytor-pominiete.json").write_text(
            '{\n "propozycja:alfa:testy": "' + hashlib.sha256(tresc.encode()).hexdigest() + '"\n}\n')
        self.assertEqual(self.propozycje(), {})
        self.assertEqual(self.ed.obsluz("GET", "/api/centrala", {}, {})[1]["pominiete"], 1)

    def test_ta_sama_nazwa_w_obu_folderach_bierze_nowy(self):
        self.propozycja("testy", {"rodzaj": "zasada", "cel": "ogólne", "dlaczego": "x"}, "- Stara.\n",
                        folder=".claude/do-startera")
        self.propozycja("testy", {"rodzaj": "zasada", "cel": "ogólne", "dlaczego": "x"}, "- Nowa.\n")
        p = self.propozycje()
        self.assertEqual(list(p), ["propozycja:alfa:testy"])
        self.assertIn("+- Nowa.", p["propozycja:alfa:testy"]["roznica"])


class UstawieniaProjektu(Pomocnicze):
    """„rodzaj: ustawienie”, „cel: projekt”: fragment JSON do .claude/settings.json samego projektu, wgrywany
    jednym przyciskiem z commitem w projekcie; plik propozycji znika."""

    NPM = '```json\n{"permissions": {"allow": ["Bash(npm test)"]}, "sandbox": {"network": {"allowedDomains": ["registry.npmjs.org"]}}}\n```\n'

    DO_PROJEKTU = ".claude/do-projektu"

    def ustawienia(self):
        return json.loads((self.a / ".claude/settings.json").read_text())

    def test_pozycja_z_roznica_i_skutkami(self):
        self.propozycja("npm", {"rodzaj": "ustawienie", "cel": "projekt", "dlaczego": "testy bez pytania"}, self.NPM)
        p = self.propozycje()["propozycja:alfa:npm"]
        self.assertEqual((p["rodzaj"], p["cel"], p["skad"], p["zmiana_celu"]), ("ustawienie", "projekt", "alfa", False))
        self.assertIn("+++ alfa/.claude/settings.json", p["roznica"])
        self.assertIn("Bash(npm test)", p["roznica"])
        self.assertIn("`Bash(npm test)` będzie działać bez pytania o zgodę", p["otwiera"])
        self.assertIn("domena registry.npmjs.org bez pytania: pliki projektu mogą tam wyjść", p["otwiera"])
        self.assertEqual(p["zamyka"], [])

    def test_wgraj_do_projektu_commit_w_projekcie_i_plik_znika(self):
        self.propozycja("npm", {"rodzaj": "ustawienie", "cel": "projekt", "dlaczego": "x"}, self.NPM)
        w = self.przejmij("propozycja:alfa:npm")
        self.assertTrue(w["commit"])
        self.assertEqual(w["gdzie"], "alfa")
        self.assertIn("restart", w["uwaga"].lower())
        self.assertEqual(self.ustawienia()["permissions"]["allow"], ["Bash(npm test)"])
        self.assertFalse((self.a / ".claude/do-centrali/npm.md").exists())
        self.assertEqual(git(self.a, "status", "--porcelain"), "", "zmiana i mapa w commicie projektu")
        self.assertIn("Edytor:", git(self.a, "log", "-1", "--format=%s"))
        self.assertTrue(self.czysta_centrala(), "centrala bez zmian")
        self.assertFalse((self.centrala / "wzor/.claude/settings.json").exists())
        self.assertEqual(self.propozycje(), {})

    def test_zacommitowana_propozycja_usunieta_w_tym_samym_commicie(self):
        self.propozycja("npm", {"rodzaj": "ustawienie", "cel": "projekt", "dlaczego": "x"}, self.NPM)
        git(self.a, "add", "-A")
        git(self.a, "commit", "-qm", "propozycja")
        self.przejmij("propozycja:alfa:npm")
        self.assertFalse((self.a / ".claude/do-centrali/npm.md").exists())
        self.assertEqual(git(self.a, "status", "--porcelain"), "")
        self.assertIn(".claude/do-centrali/npm.md", git(self.a, "show", "--name-only", "--format=", "HEAD"))

    def test_scala_z_istniejacymi_i_pokazuje_co_zamyka(self):
        (self.a / ".claude/settings.json").write_text('{"permissions": {"allow": ["Read"]}}\n')
        git(self.a, "add", "-A")
        git(self.a, "commit", "-qm", "ustawienia")
        self.propozycja("ostrzej", {"rodzaj": "ustawienie", "cel": "projekt", "dlaczego": "x"},
                        '{"sandbox": {"enabled": true}, "permissions": {"deny": ["Bash(curl *)"]}}\n')
        p = self.propozycje()["propozycja:alfa:ostrzej"]
        self.assertEqual(p["otwiera"], [])
        self.assertIn("Sandbox dla Basha", p["zamyka"])
        self.assertIn("Zakaz narzędzia: Bash(curl *)", p["zamyka"])
        self.przejmij("propozycja:alfa:ostrzej")
        d = self.ustawienia()
        self.assertEqual((d["permissions"]["allow"], d["permissions"]["deny"], d["sandbox"]["enabled"]),
                         (["Read"], ["Bash(curl *)"], True))

    def test_juz_jest_to_nie_pozycja(self):
        (self.a / ".claude/settings.json").write_text('{"permissions": {"allow": ["Bash(npm test)"]}}\n')
        self.propozycja("npm", {"rodzaj": "ustawienie", "cel": "projekt", "dlaczego": "x"},
                        '{"permissions": {"allow": ["Bash(npm test)"]}}\n')
        self.assertEqual(self.propozycje(), {})

    def test_obce_zmiany_w_ustawieniach_odmowa(self):
        (self.a / ".claude/settings.json").write_text('{"permissions": {"allow": ["Read"]}}\n')
        git(self.a, "add", "-A")
        git(self.a, "commit", "-qm", "ustawienia")
        (self.a / ".claude/settings.json").write_text('{"permissions": {"allow": ["Read", "Edit"]}}\n')
        self.propozycja("npm", {"rodzaj": "ustawienie", "cel": "projekt", "dlaczego": "x"}, self.NPM)
        with self.assertRaisesRegex(M.BladUzytkownika, "niezacommitowane"):
            self.przejmij("propozycja:alfa:npm")
        self.assertTrue((self.a / ".claude/do-centrali/npm.md").exists(), "propozycja zostaje")

    def test_zmieniona_mapa_nie_blokuje_i_zostaje_poza_commitem(self):
        mapa = self.a / M.MAPA
        mapa.write_text(mapa.read_text() + "wiersz agenta\n")
        self.propozycja("npm", {"rodzaj": "ustawienie", "cel": "projekt", "dlaczego": "x"}, self.NPM)
        w = self.przejmij("propozycja:alfa:npm")
        self.assertTrue(w["commit"])
        self.assertEqual(git(self.a, "show", "--name-only", "--format=", "HEAD").split(), [".claude/settings.json"])
        self.assertIn("wiersz agenta", mapa.read_text())
        self.assertIn("propozycja Claude'a", mapa.read_text(), "wpis edytora czeka w mapie na commit agenta")
        self.assertEqual(git(self.a, "status", "--porcelain").strip(), f"M {M.MAPA}")

    def test_bramka_zatrzymuje_commit_ustawienia_zostaja_na_dysku(self):
        """Nowy projekt z kontenerem: bramka nie przejdzie bez ustawień, więc odmowa zapisu byłaby zakleszczeniem."""
        hook = self.a / ".git/hooks/pre-commit"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text("#!/bin/sh\necho 'Bramka: kod nie jest w commicie.' >&2\nexit 1\n")
        hook.chmod(0o755)
        self.propozycja("npm", {"rodzaj": "ustawienie", "cel": "projekt", "dlaczego": "x"}, self.NPM)
        przed = git(self.a, "rev-parse", "HEAD")
        w = self.przejmij("propozycja:alfa:npm")
        self.assertIsNone(w["commit"])
        self.assertIn("Bramka: kod nie jest w commicie.", w["uwaga"])
        self.assertIn("restart", w["uwaga"].lower())
        self.assertEqual(self.ustawienia()["permissions"]["allow"], ["Bash(npm test)"])
        self.assertEqual(git(self.a, "rev-parse", "HEAD"), przed)
        self.assertEqual(git(self.a, "diff", "--cached", "--name-only"), "", "nic nie zostaje w indeksie")
        self.assertFalse((self.a / ".claude/do-centrali/npm.md").exists())
        self.assertEqual(self.propozycje(), {})

    def test_folder_do_projektu_wystarcza_dlaczego(self):
        self.propozycja("npm", {"dlaczego": "testy bez pytania"}, self.NPM, folder=self.DO_PROJEKTU)
        p = self.propozycje()["propozycja:alfa:do-projektu/npm"]
        self.assertEqual((p["rodzaj"], p["cel"], p["nazwa"], p["dlaczego"]),
                         ("ustawienie", "projekt", "npm", "testy bez pytania"))
        w = self.przejmij("propozycja:alfa:do-projektu/npm")
        self.assertEqual((bool(w["commit"]), w["gdzie"]), (True, "alfa"))
        self.assertEqual(self.ustawienia()["permissions"]["allow"], ["Bash(npm test)"])
        self.assertFalse((self.a / self.DO_PROJEKTU / "npm.md").exists())
        self.assertTrue(self.czysta_centrala(), "centrala bez zmian")
        self.assertEqual(self.propozycje(), {})

    def test_folder_do_projektu_z_pelnym_naglowkiem_i_pomin(self):
        self.propozycja("npm", {"rodzaj": "ustawienie", "cel": "projekt", "dlaczego": "x"}, self.NPM, folder=self.DO_PROJEKTU)
        self.assertNotIn("blad", self.propozycje()["propozycja:alfa:do-projektu/npm"])
        self.akcja("pomin", "propozycja:alfa:do-projektu/npm")
        self.assertEqual(self.propozycje(), {})

    def test_ta_sama_nazwa_do_projektu_i_do_centrali_to_dwie_pozycje(self):
        self.propozycja("npm", {"dlaczego": "x"}, self.NPM, folder=self.DO_PROJEKTU)
        self.propozycja("npm", {"rodzaj": "zasada", "cel": "wzór", "dlaczego": "x"}, "- Testy przez npm.\n")
        self.assertEqual(sorted(self.propozycje()), ["propozycja:alfa:do-projektu/npm", "propozycja:alfa:npm"])
        self.przejmij("propozycja:alfa:do-projektu/npm")
        self.assertEqual(list(self.propozycje()), ["propozycja:alfa:npm"])
        self.assertTrue((self.a / ".claude/do-centrali/npm.md").exists())

    def test_folder_do_projektu_ze_sprzecznym_naglowkiem_to_blad(self):
        for naglowek in ({"rodzaj": "zasada", "dlaczego": "x"}, {"rodzaj": "ustawienie", "cel": "wzór", "dlaczego": "x"}):
            with self.subTest(naglowek=naglowek):
                self.propozycja("npm", naglowek, self.NPM, folder=self.DO_PROJEKTU)
                p = self.propozycje()["propozycja:alfa:do-projektu/npm"]
                self.assertIn(".claude/do-projektu/npm.md", p["blad"])
                self.assertIn("do-centrali", p["blad"])

    def test_cel_projekt_tylko_dla_ustawien(self):
        self.propozycja("z", {"rodzaj": "zasada", "cel": "projekt", "dlaczego": "x"}, "- Coś.\n")
        self.assertIn("projekt", self.propozycje()["propozycja:alfa:z"]["blad"])

    def test_stary_plik_ustawienia_bez_celu_dalej_do_wzoru(self):
        self.propozycja("npm", {"rodzaj": "ustawienie", "dlaczego": "x"}, '{"permissions": {"allow": ["Bash(npm test)"]}}\n')
        self.assertEqual(self.propozycje()["propozycja:alfa:npm"]["cel"], "wzor")

    def test_opis_wokol_bloku_json(self):
        """Agenci w projektach dopisują zdanie nad blokiem (dlad, 2026-12-17): edytor bierze sam blok,
        a opis pokazuje jako notatkę."""
        tresc = "Do `.claude/settings.json` projektu, `permissions.allow`:\n\n" + self.NPM + "\nPo wgraniu restart.\n"
        self.propozycja("npm", {"rodzaj": "ustawienie", "cel": "projekt", "dlaczego": "x"}, tresc)
        p = self.propozycje()["propozycja:alfa:npm"]
        self.assertNotIn("blad", p)
        self.assertIn("`Bash(npm test)` będzie działać bez pytania o zgodę", p["otwiera"])
        self.assertIn("permissions.allow", p["notatka"])
        self.assertIn("Po wgraniu restart.", p["notatka"])
        self.assertNotIn("Bash(npm test)", p["notatka"])
        self.przejmij("propozycja:alfa:npm")
        self.assertEqual(self.ustawienia()["permissions"]["allow"], ["Bash(npm test)"])

    def test_dwa_bloki_json_nieczytelne(self):
        tresc = "Najpierw:\n\n" + self.NPM + "\nAlbo:\n\n" + self.NPM
        self.propozycja("npm", {"rodzaj": "ustawienie", "cel": "projekt", "dlaczego": "x"}, tresc)
        self.assertIn("JSON", self.propozycje()["propozycja:alfa:npm"]["blad"])


class Nieczytelne(Pomocnicze):
    """Propozycja, której edytor nie naniesie sam: treść do podejrzenia, powód i zlecenie dla sesji centrali."""

    PROZA = "Zasada: kolory tylko ze zmiennych.\n\nNowy plik `narzedzia/style.js`:\n\n```js\nexport const x = 1;\n```\n"

    def test_tresc_i_zlecenie(self):
        self.propozycja("style", {"rodzaj": "ustawienie", "cel": "wzór", "dlaczego": "pilnuje stylów"}, self.PROZA)
        p = self.propozycje()["propozycja:alfa:style"]
        self.assertIn("JSON", p["blad"])
        self.assertIn("export const x = 1;", p["tresc"])
        self.assertTrue(p["tresc"].startswith("---\nrodzaj: ustawienie"), "cały plik, z nagłówkiem")
        z = p["zlecenie"]
        for fragment in ("alfa", str(self.a / ".claude/do-centrali/style.md"), "export const x = 1;", "JSON",
                         "wzor/", "skrypty/globalne/", "Pomiń"):
            self.assertIn(fragment, z)
        with self.assertRaises(M.BladUzytkownika):
            self.przejmij("propozycja:alfa:style")
        self.akcja("pomin", "propozycja:alfa:style")
        self.assertEqual(self.propozycje(), {})

    def test_bez_naglowka_tez_ze_zleceniem(self):
        p = self.a / ".claude/do-centrali/luzem.md"
        p.parent.mkdir(parents=True)
        p.write_text("Luźna notatka bez nagłówka.\n")
        poz = self.propozycje()["propozycja:alfa:luzem"]
        self.assertIn("nagłówka", poz["blad"])
        self.assertIn("Luźna notatka bez nagłówka.", poz["zlecenie"])


if __name__ == "__main__":
    unittest.main()
