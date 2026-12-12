"""Propozycje do startera zapisane przez Claude'a w projekcie (.claude/do-startera/<nazwa>.md): pozycje w kroku
„1. Starter” z celem (wzór albo ogólne), przejęcie zasady, skilla i ustawień, pliki nieczytelne."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skrypty" / "edytor"))

import miejsca as M  # noqa: E402
from test_globalne import PELNA  # noqa: E402
from test_starter import Baza  # noqa: E402
from test_szkielet import SKILL, git  # noqa: E402


class Propozycje(Baza):
    def propozycje(self):
        return self.pozycje("propozycja:")

    def propozycja(self, nazwa, naglowek, tresc=""):
        p = self.a / ".claude/do-startera" / f"{nazwa}.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("---\n" + "".join(f"{k}: {v}\n" for k, v in naglowek.items()) + "---\n\n" + tresc)

    def przejmij(self, id_, cel=None):
        kod, w = self.ed.obsluz("POST", "/api/starter/przejmij", {}, {"id": id_, **({"cel": cel} if cel else {})})
        self.assertEqual(kod, 200)
        return w

    def test_zasada_ogolna(self):
        self.propozycja("testy", {"rodzaj": "zasada", "cel": "ogólne", "dlaczego": "dotyczy każdego projektu"},
                        "- Wynik testów sprawdzaj kodem wyjścia.\n")
        p = self.propozycje()["propozycja:alfa:testy"]
        self.assertEqual((p["rodzaj"], p["cel"], p["skad"], p["dlaczego"], p["kierunek"]),
                         ("zasada", "ogolne", "alfa", "dotyczy każdego projektu", "do-startera"))
        self.assertIn("+- Wynik testów sprawdzaj kodem wyjścia.", p["roznica"])
        w = self.przejmij("propozycja:alfa:testy")
        self.assertTrue(w["commit"])
        oczekiwane = PELNA + "- Wynik testów sprawdzaj kodem wyjścia.\n"
        self.assertEqual(self.w_starterze("osobiste/CLAUDE.md").read_text(), oczekiwane)
        self.assertEqual(self.w_domu("CLAUDE.md").read_text(), oczekiwane, "ogólne od razu w ~/.claude")
        self.assertTrue(self.czysty_starter())
        self.assertEqual(self.propozycje(), {})

    def test_zasada_do_wzoru_w_sekcji_ze_znacznikiem_nazwy(self):
        (self.starter / "wzor/CLAUDE.md").write_text("# __NAZWA__\n\n# Praca\n\n- Jedna.\n\n# Granice\n\n- Druga.\n")
        git(self.starter, "commit", "-qam", "sekcje")
        self.propozycja("nazwa", {"rodzaj": "zasada", "cel": "wzór", "dlaczego": "x", "sekcja": "# Praca"},
                        "- Projekt alfa ma krótkie commity.\n")
        self.przejmij("propozycja:alfa:nazwa")
        self.assertEqual((self.starter / "wzor/CLAUDE.md").read_text(),
                         "# __NAZWA__\n\n# Praca\n\n- Jedna.\n- Projekt __NAZWA__ ma krótkie commity.\n\n# Granice\n\n- Druga.\n")
        self.assertTrue(self.czysty_starter())

    def test_przelacznik_celu(self):
        self.propozycja("testy", {"rodzaj": "zasada", "cel": "ogolne", "dlaczego": "x"}, "- Nowa zasada.\n")
        self.przejmij("propozycja:alfa:testy", cel="wzor")
        self.assertIn("- Nowa zasada.", (self.starter / "wzor/CLAUDE.md").read_text())
        self.assertNotIn("Nowa zasada", self.w_starterze("osobiste/CLAUDE.md").read_text())

    def test_zasada_juz_jest_to_nie_pozycja(self):
        self.propozycja("testy", {"rodzaj": "zasada", "cel": "ogolne", "dlaczego": "x"}, "- Po polsku: krótko.\n")
        self.assertEqual(self.propozycje(), {})

    def test_skill_do_wzoru_i_do_ogolnych(self):
        self.propozycja("wlasny", {"rodzaj": "skill", "cel": "wzór", "dlaczego": "x", "skill": "wlasny"})
        self.assertIn("propozycja:alfa:wlasny", self.propozycje())
        (self.starter / "formularz").mkdir()
        (self.starter / "formularz/katalog.js").write_text('window.STARTER_CATALOG = {"skills": ["naprawa"]};\n')
        git(self.starter, "add", "-A")
        git(self.starter, "commit", "-qm", "katalog")
        w = self.przejmij("propozycja:alfa:wlasny")
        self.assertIn("katalog", w["uwaga"])
        self.assertEqual((self.starter / "wzor/.claude/skills/wlasny/SKILL.md").read_text(), SKILL.format(n="wlasny"))
        self.assertEqual(self.propozycje(), {})
        self.propozycja("ogolny", {"rodzaj": "skill", "cel": "ogólne", "dlaczego": "x", "skill": "naprawa"})
        self.assertNotIn("uwaga", self.przejmij("propozycja:alfa:ogolny"))
        self.assertTrue(self.w_starterze("skills/naprawa/SKILL.md").is_file())
        self.assertTrue(self.w_domu("skills/naprawa/SKILL.md").is_file(), "ogólne od razu w ~/.claude")

    def test_ustawienie_do_wzoru(self):
        self.propozycja("npm", {"rodzaj": "ustawienie", "cel": "wzór", "dlaczego": "x"},
                        '```json\n{"permissions": {"allow": ["Bash(npm test)"]}}\n```\n')
        p = self.propozycje()["propozycja:alfa:npm"]
        self.assertEqual(p["cel"], "wzor")
        self.przejmij("propozycja:alfa:npm")
        dane = json.loads((self.starter / "wzor/.claude/settings.json").read_text())
        self.assertEqual(dane["permissions"]["allow"], ["Bash(npm test)"])
        self.assertEqual(self.propozycje(), {}, "ustawienie już jest we wzorze")

    def test_ustawienie_dopisuje_do_listy(self):
        (self.starter / "wzor/.claude/settings.json").write_text('{"permissions": {"allow": ["Read"]}}\n')
        git(self.starter, "add", "-A")
        git(self.starter, "commit", "-qm", "ustawienia")
        self.propozycja("npm", {"rodzaj": "ustawienie", "cel": "wzór", "dlaczego": "x"},
                        '{"permissions": {"allow": ["Read", "Bash(npm test)"]}}\n')
        self.przejmij("propozycja:alfa:npm")
        dane = json.loads((self.starter / "wzor/.claude/settings.json").read_text())
        self.assertEqual(dane["permissions"]["allow"], ["Read", "Bash(npm test)"])

    def test_plik_nieczytelny(self):
        self.propozycja("zly", {"cel": "wzór"}, "treść\n")
        p = self.propozycje()["propozycja:alfa:zly"]
        self.assertIn("rodzaj", p["blad"])
        with self.assertRaisesRegex(M.BladUzytkownika, "rodzaj"):
            self.przejmij("propozycja:alfa:zly")
        self.akcja("pomin", "propozycja:alfa:zly")
        self.assertEqual(self.propozycje(), {})

    def test_skill_ktorego_nie_ma_w_projekcie(self):
        self.propozycja("brak", {"rodzaj": "skill", "cel": "wzór", "dlaczego": "x", "skill": "nie-ma"})
        self.assertIn("nie-ma", self.propozycje()["propozycja:alfa:brak"]["blad"])


if __name__ == "__main__":
    unittest.main()
