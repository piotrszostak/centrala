"""Katalog formularza: każdy skill i każda zasada wzoru należy do dokładnie jednej praktyki, a odwołania istnieją."""
import json
import sys
import unittest
from collections import Counter
from pathlib import Path

STARTER = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(STARTER / "skrypty" / "edytor"))

import zasady as Z  # noqa: E402

WZOR = STARTER / "wzor"
POMIJANE = {"__nazwa__", "ten projekt"}


def wczytaj_katalog():
    tekst = (STARTER / "formularz" / "katalog.js").read_text(encoding="utf-8")
    poczatek = tekst.index("\nwindow.STARTER_CATALOG = ") + 1 + len("window.STARTER_CATALOG = ")
    return json.loads(tekst[poczatek: tekst.rindex(";")])


def zasady_wzoru():
    sekcja, wynik = None, []
    for e in Z.rozbierz((WZOR / "CLAUDE.md").read_text(encoding="utf-8")):
        if e.rodzaj == "naglowek":
            sekcja = Z.klucz_sekcji(e.tekst)
        elif e.rodzaj == "punkt" and sekcja not in POMIJANE:
            wynik.append(f"{sekcja}/{Z.klucz(e.tekst)}")
    return wynik


def skille_wzoru():
    return sorted(p.parent.name for p in (WZOR / ".claude" / "skills").glob("*/SKILL.md"))


def odwolania(katalog, rodzaj):
    """Wszystkie odwołania katalogu do skilli albo zasad wzoru, z powtórzeniami."""
    wynik = list(katalog["always"][rodzaj]) + list(katalog["isolation"][rodzaj])
    for g in katalog["practiceGroups"]:
        for p in g["practices"]:
            if p["starter"]:
                wynik += p["starter"][rodzaj]
    return wynik


class TestKatalog(unittest.TestCase):
    def setUp(self):
        self.k = wczytaj_katalog()

    def test_kazdy_skill_wzoru_raz(self):
        licznik = Counter(odwolania(self.k, "skills"))
        self.assertEqual(sorted(licznik), skille_wzoru())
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
                if p["starter"] is None:
                    self.assertTrue(p.get("agentNotes"), f"{p['id']}: praktyka spoza wzoru potrzebuje agentNotes")
                else:
                    self.assertTrue(p["starter"]["skills"] or p["starter"]["rules"], p["id"])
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
