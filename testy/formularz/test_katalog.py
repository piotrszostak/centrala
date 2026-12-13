"""Katalog formularza: każdy skill centrali (wzoru i globalny) i każda zasada wzoru należy do dokładnie jednej praktyki."""
import json
import sys
import unittest
from collections import Counter
from pathlib import Path

CENTRALA = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(CENTRALA / "skrypty" / "edytor"))

import zasady as Z  # noqa: E402

WZOR = CENTRALA / "wzor"
GLOBALNE = CENTRALA / "skrypty" / "globalne" / "skills"
POMIJANE = {"__nazwa__", "ten projekt"}


def wczytaj_katalog():
    tekst = (CENTRALA / "formularz" / "katalog.js").read_text(encoding="utf-8")
    poczatek = tekst.index("\nwindow.CENTRALA_CATALOG = ") + 1 + len("window.CENTRALA_CATALOG = ")
    return json.loads(tekst[poczatek: tekst.rindex(";")])


def zasady_wzoru():
    sekcja, wynik = None, []
    for e in Z.rozbierz((WZOR / "CLAUDE.md").read_text(encoding="utf-8")):
        if e.rodzaj == "naglowek":
            sekcja = Z.klucz_sekcji(e.tekst)
        elif e.rodzaj == "punkt" and sekcja not in POMIJANE:
            wynik.append(f"{sekcja}/{Z.klucz(e.tekst)}")
    return wynik


def skille_centrali():
    """Skille kopiowane do projektu (wzór) i do ~/.claude/skills (globalne); nazwy nie mogą się powtarzać."""
    wzor = [p.parent.name for p in (WZOR / ".claude" / "skills").glob("*/SKILL.md")]
    globalne = [p.parent.name for p in GLOBALNE.glob("*/SKILL.md")]
    assert not set(wzor) & set(globalne), set(wzor) & set(globalne)
    return sorted(wzor + globalne)


def odwolania(katalog, rodzaj):
    """Wszystkie odwołania katalogu do skilli albo zasad wzoru, z powtórzeniami."""
    wynik = list(katalog["always"][rodzaj]) + list(katalog["isolation"][rodzaj])
    for g in katalog["practiceGroups"]:
        for p in g["practices"]:
            if p["centrala"]:
                wynik += p["centrala"][rodzaj]
    return wynik


class TestKatalog(unittest.TestCase):
    def setUp(self):
        self.k = wczytaj_katalog()

    def test_kazdy_skill_wzoru_raz(self):
        licznik = Counter(odwolania(self.k, "skills"))
        self.assertEqual(sorted(licznik), skille_centrali())
        self.assertEqual([s for s, n in licznik.items() if n > 1], [])

    def test_kazda_zasada_wzoru_raz(self):
        licznik = Counter(odwolania(self.k, "rules"))
        self.assertEqual(sorted(licznik), sorted(zasady_wzoru()))
        self.assertEqual([s for s, n in licznik.items() if n > 1], [])

    def test_praktyki_kompletne(self):
        tryby = {m["id"] for m in self.k["modes"]}
        warstwy = {w["id"] for w in self.k["layers"]}
        idy = []
        for g in self.k["practiceGroups"]:
            for pole in ("id", "title", "intro", "recommendedReason"):
                self.assertTrue(g.get(pole), (g.get("id"), pole))
            for p in g["practices"]:
                idy.append(p["id"])
                for pole in ("title", "summary", "benefit", "cost", "recommendedReason"):
                    self.assertTrue(p.get(pole), (p["id"], pole))
                self.assertIn(p["recommended"], tryby, p["id"])
                self.assertIn(p["layer"], warstwy, p["id"])
                if p["centrala"] is None:
                    self.assertTrue(p.get("agentNotes"), f"{p['id']}: praktyka spoza wzoru potrzebuje agentNotes")
                else:
                    self.assertTrue(p["centrala"]["skills"] or p["centrala"]["rules"], p["id"])
        self.assertEqual([i for i, n in Counter(idy).items() if n > 1], [])

    def test_pytania_profilu(self):
        idy = [q["id"] for q in self.k["profileQuestions"]]
        self.assertEqual(len(idy), len(set(idy)))
        for q in self.k["profileQuestions"]:
            self.assertIn(q["type"], {"single", "multi", "text"})
            if q["type"] != "text":
                self.assertGreaterEqual(len(q["options"]), 2, q["id"])


if __name__ == "__main__":
    unittest.main()
