"""Zasady w edytorze: rozbiór CLAUDE.md na sekcje i punkty, macierz, szczegóły i plany zmian."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

CENTRALA = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(CENTRALA / "skrypty" / "edytor"))

import miejsca as M  # noqa: E402
import serwer  # noqa: E402
import zasady as Z  # noqa: E402
from test_szkielet import repo  # noqa: E402

WZOR = """# __NAZWA__

@HANDOVER.md

## Ten projekt

Opis projektu __NAZWA__.

# Jak ze mną pracować

- Po polsku, prosto i krótko: najpierw wynik.
- Opisuj decyzje i kształt rozwiązania w projekcie __NAZWA__; kod pokazuj tylko, gdy poproszę.
- Karta decyzji: pytaj
  przy każdej decyzji.

# Praca z kodem

- Małe kroki: każdy kończy się commitem.
- Sekrety nigdy w kodzie.
"""

ALFA = """# alfa

@HANDOVER.md

## Ten projekt

- Komenda testów: make test.

# Jak ze mną pracować

- Po polsku, prosto i krótko: najpierw wynik.
- Opisuj decyzje i kształt rozwiązania w projekcie alfa; kod pokazuj tylko, gdy poproszę.
- Karta decyzji: pytaj zawsze.
- Własna zasada alfy: tylko tu.

# Praca z kodem

- Małe kroki: każdy kończy się commitem.
"""

NIETYPOWY = """Wstęp bez nagłówka.
- Punkt we wstępie
# Sekcja A
Akapit tuż pod nagłówkiem.
- Pierwszy: z kontynuacją
    wciętą czterema spacjami
\ti tabulatorem
- Drugi

  wcięty akapit po pustej linii
Zwykły akapit między punktami.
- Trzeci
```
- to nie punkt, to blok kodu
# ani to nagłówek
```
## Sekcja B
-bez spacji to nie punkt
### Podsekcja zostaje tekstem
- Ostatni bez końca linii"""

POLSKU = "jak ze mną pracować/po polsku prosto i krótko"
KARTA = "jak ze mną pracować/karta decyzji"
MALE = "praca z kodem/małe kroki"
SEKRETY = "praca z kodem/sekrety nigdy w kodzie"
OPISUJ = "jak ze mną pracować/opisuj decyzje i kształt rozwiązania w projekcie kod"
WLASNA = "jak ze mną pracować/własna zasada alfy"
STARA = "praca z kodem/stara zasada"


class TestRozbior(unittest.TestCase):
    def test_wzor_centrali_skladany_bez_zmian(self):
        tekst = (CENTRALA / "wzor" / "CLAUDE.md").read_text(encoding="utf-8")
        elementy = Z.rozbierz(tekst)
        self.assertEqual(Z.zloz(elementy), tekst)
        self.assertGreater(sum(e.rodzaj == "punkt" for e in elementy), 20)

    def test_nietypowy_plik_skladany_bez_zmian(self):
        for tekst in (NIETYPOWY, NIETYPOWY.replace("\n", "\r\n"), "", "\n\n"):
            self.assertEqual(Z.zloz(Z.rozbierz(tekst)), tekst)

    def test_punkty_z_kontynuacja_bez_blokow_kodu(self):
        punkty = [e.tekst for e in Z.rozbierz(NIETYPOWY) if e.rodzaj == "punkt"]
        self.assertEqual(punkty, [
            "- Punkt we wstępie\n",
            "- Pierwszy: z kontynuacją\n    wciętą czterema spacjami\n\ti tabulatorem\n",
            "- Drugi\n",
            "- Trzeci\n",
            "- Ostatni bez końca linii",
        ])
        naglowki = [e.tekst.strip() for e in Z.rozbierz(NIETYPOWY) if e.rodzaj == "naglowek"]
        self.assertEqual(naglowki, ["# Sekcja A", "## Sekcja B"])

    def test_klucz(self):
        self.assertEqual(Z.klucz("- Małe kroki: każdy przechodzi"), "małe kroki")
        self.assertEqual(Z.klucz("- Opisuj decyzje i kształt rozwiązania w __NAZWA__; kod pokazuj tylko"),
                         "opisuj decyzje i kształt rozwiązania w kod pokazuj")
        self.assertEqual(Z.klucz("- Jeden dwa trzy cztery pięć sześć siedem osiem dziewięć: dalej"),
                         "jeden dwa trzy cztery pięć sześć siedem osiem")
        self.assertEqual(Z.klucz("- `Tokeny`: szukaj\n  dalej"), "tokeny")


class Srodowisko(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.centrala = repo(self.tmp / "centrala", {
            "wzor/CLAUDE.md": WZOR,
            "wzor/.claude/zasady-wylaczone.md": "# Praca z kodem\n\n- Stara zasada: wyłączona we wzorze.\n",
        })
        self.baza = self.tmp / "sandbox"
        repo(self.baza / "alfa", {"CLAUDE.md": ALFA})
        repo(self.baza / "beta", {
            "CLAUDE.md": "# beta\n\n# Praca z kodem\n\n- Małe kroki: każdy kończy się commitem.\n",
            ".claude/zasady-wylaczone.md": "# Jak ze mną pracować\n\n- Po polsku, prosto i krótko: najpierw wynik.\n",
        })
        repo(self.baza / "gamma", {"README.md": "bez CLAUDE.md\n"})
        self.miejsca = M.znajdz(self.centrala, self.baza)
        self.m = {m.id: m for m in self.miejsca}

    def plan(self, miejsce, akcja, **dane):
        return Z.plan(self.miejsca, miejsce, akcja, dane)

    def wykonaj(self, miejsce, akcja, **dane):
        plan = self.plan(miejsce, akcja, **dane)
        for z in plan.zmiany:
            p = self.m[miejsce].plik(z.sciezka)
            if z.nowa is None:
                p.unlink()
            else:
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(z.nowa, encoding="utf-8")
        return plan

    def czytaj(self, miejsce, sciezka="CLAUDE.md"):
        return self.m[miejsce].czytaj(sciezka)


class TestMacierz(Srodowisko):
    def test_stany(self):
        w = {r["id"]: r for r in Z.macierz(self.miejsca)["wiersze"]}
        self.assertEqual(w[POLSKU]["komorki"], {"wzor": "jest", "alfa": "jak-wzor", "beta": "wylaczony", "gamma": "brak"})
        self.assertEqual(w[OPISUJ]["komorki"]["alfa"], "jak-wzor", "porównanie po zamianie znaczników")
        self.assertEqual(w[KARTA]["komorki"], {"wzor": "jest", "alfa": "inny", "beta": "brak", "gamma": "brak"})
        self.assertEqual(w[WLASNA]["komorki"], {"wzor": "brak", "alfa": "tylko-tutaj", "beta": "brak", "gamma": "brak"})
        self.assertEqual(w[SEKRETY]["komorki"]["alfa"], "brak")
        self.assertEqual(w[MALE]["komorki"]["beta"], "jak-wzor")
        self.assertEqual(w[STARA]["komorki"]["wzor"], "wylaczony")

    def test_pomija_ten_projekt_i_opisuje_wiersze(self):
        wiersze = Z.macierz(self.miejsca)["wiersze"]
        self.assertFalse([r for r in wiersze if r["id"].startswith("ten projekt/")])
        w = {r["id"]: r for r in wiersze}
        self.assertEqual(w[MALE]["nazwa"], "Małe kroki: każdy kończy się commitem.")
        self.assertEqual(w[MALE]["opis"], "Praca z kodem")
        self.assertIn("__NAZWA__", w[OPISUJ]["nazwa"], "nazwa w formie wzoru")
        self.assertLessEqual(max(len(r["nazwa"]) for r in wiersze), 90)
        ids = [r["id"] for r in wiersze]
        self.assertLess(ids.index(WLASNA), ids.index(MALE), "wiersze pogrupowane po sekcjach")

    def test_powtorzony_poczatek_w_sekcji(self):
        (self.m["gamma"].tresc / "CLAUDE.md").write_text("# Praca z kodem\n\n- Małe kroki: raz.\n- Małe kroki: dwa.\n")
        ids = [r["id"] for r in Z.macierz(self.miejsca)["wiersze"]]
        self.assertIn(MALE + " #2", ids)

    def test_szczegoly(self):
        s = Z.szczegoly(self.miejsca, "alfa", KARTA)
        self.assertEqual(s["tekst"], "- Karta decyzji: pytaj zawsze.\n")
        self.assertTrue(s["wlaczony"])
        self.assertEqual(s["sekcja"], "Jak ze mną pracować")
        s = Z.szczegoly(self.miejsca, "beta", POLSKU)
        self.assertFalse(s["wlaczony"])
        self.assertTrue(s["istnieje"])
        self.assertFalse(Z.szczegoly(self.miejsca, "gamma", POLSKU)["istnieje"])

    def test_porownanie_ze_wzorem(self):
        p = Z.szczegoly(self.miejsca, "alfa", KARTA)["odniesienie"]
        self.assertEqual(p["z"], "wzor")
        self.assertIn("+- Karta decyzji: pytaj zawsze.\n", p["roznica"])
        self.assertTrue(any(l.startswith("-- Karta decyzji") for l in p["roznica"].splitlines()))
        self.assertNotIn("odniesienie", Z.szczegoly(self.miejsca, "alfa", POLSKU), "jak we wzorze")
        self.assertNotIn("odniesienie", Z.szczegoly(self.miejsca, "wzor", KARTA))


class TestPlany(Srodowisko):
    def test_edytuj_zmienia_tylko_punkt(self):
        p = self.wykonaj("wzor", "edytuj", id=KARTA, tekst="- Karta decyzji: zawsze\n  i wszędzie.\n\n")
        self.assertEqual(self.czytaj("wzor"), WZOR.replace("pytaj\n  przy każdej decyzji.", "zawsze\n  i wszędzie."))
        self.assertEqual([z.sciezka for z in p.zmiany], ["CLAUDE.md"])
        self.assertIn("Karta decyzji", p.opis)

    def test_edytuj_walidacja(self):
        for zly in ("Bez myślnika", "- dobra\n# nagłówek", "- dobra\n\n  po pustej", "- dobra\nniewcięta",
                    "- Małe kroki: duplikat"):
            with self.assertRaises(M.BladUzytkownika, msg=zly):
                self.plan("wzor", "edytuj", id=SEKRETY, tekst=zly)
        with self.assertRaises(M.BladUzytkownika):
            self.plan("wzor", "edytuj", id=KARTA, tekst=WZOR.split("\n")[12] + "\n  przy każdej decyzji.")

    def test_wylacz_i_wlacz(self):
        p = self.wykonaj("alfa", "wylacz", id=KARTA)
        self.assertNotIn("Karta decyzji", self.czytaj("alfa"))
        self.assertEqual(self.czytaj("alfa", Z.WYLACZONE), "# Jak ze mną pracować\n\n- Karta decyzji: pytaj zawsze.\n")
        self.assertEqual(len(p.zmiany), 2)
        w = {r["id"]: r for r in Z.macierz(self.miejsca)["wiersze"]}
        self.assertEqual(w[KARTA]["komorki"]["alfa"], "wylaczony")
        self.wykonaj("alfa", "wlacz", id=KARTA)
        self.assertIsNone(self.czytaj("alfa", Z.WYLACZONE), "pusty plik wyłączonych znika")
        self.assertIn("- Własna zasada alfy: tylko tu.\n- Karta decyzji: pytaj zawsze.\n\n# Praca", self.czytaj("alfa"))

    def test_wylacz_do_istniejacej_sekcji(self):
        self.wykonaj("wzor", "wylacz", id=SEKRETY)
        self.assertEqual(self.czytaj("wzor", Z.WYLACZONE),
                         "# Praca z kodem\n\n- Stara zasada: wyłączona we wzorze.\n- Sekrety nigdy w kodzie.\n")
        self.assertTrue(self.czytaj("wzor").endswith("- Małe kroki: każdy kończy się commitem.\n"))

    def test_wlacz_tworzy_sekcje_na_koncu(self):
        self.wykonaj("beta", "wlacz", id=POLSKU)
        self.assertEqual(self.czytaj("beta"), "# beta\n\n# Praca z kodem\n\n- Małe kroki: każdy kończy się commitem.\n"
                         "\n# Jak ze mną pracować\n\n- Po polsku, prosto i krótko: najpierw wynik.\n")

    def test_kopiuj_do_wzoru_ze_znacznikami(self):
        self.wykonaj("wzor", "edytuj", id=OPISUJ, tekst="- Opisuj decyzje i kształt rozwiązania w projekcie __NAZWA__; kod inaczej.")
        p = self.wykonaj("wzor", "kopiuj", id=OPISUJ, z="alfa")
        self.assertEqual(self.czytaj("wzor"), WZOR)
        self.assertEqual(p.opis, "zasada „Opisuj decyzje i kształt rozwiązania…”: z alfa do wzoru")
        p = self.wykonaj("wzor", "kopiuj", id=WLASNA, z="alfa")
        self.assertIn("- Karta decyzji: pytaj\n  przy każdej decyzji.\n- Własna zasada alfy: tylko tu.\n\n# Praca",
                      self.czytaj("wzor"))

    def test_kopiuj_tworzy_plik_i_sekcje(self):
        p = self.wykonaj("gamma", "kopiuj", id=OPISUJ, z="wzor")
        self.assertEqual(self.czytaj("gamma"), "# Jak ze mną pracować\n\n"
                         "- Opisuj decyzje i kształt rozwiązania w projekcie gamma; kod pokazuj tylko, gdy poproszę.\n")
        self.assertIn("ze wzoru do gamma", p.opis)
        self.wykonaj("beta", "kopiuj", id=SEKRETY, z="wzor")
        self.assertTrue(self.czytaj("beta").endswith("- Małe kroki: każdy kończy się commitem.\n- Sekrety nigdy w kodzie.\n"))

    def test_kopiuj_do_wylaczonego_wlacza(self):
        self.wykonaj("beta", "kopiuj", id=POLSKU, z="wzor")
        self.assertIn("- Po polsku", self.czytaj("beta"))
        self.assertIsNone(self.czytaj("beta", Z.WYLACZONE))

    def test_usun(self):
        self.wykonaj("alfa", "usun", id=WLASNA)
        self.assertEqual(self.czytaj("alfa"), ALFA.replace("- Własna zasada alfy: tylko tu.\n", ""))
        self.wykonaj("beta", "usun", id=MALE)
        self.assertEqual(self.czytaj("beta"), "# beta\n\n# Praca z kodem\n")
        self.wykonaj("beta", "usun", id=POLSKU)
        self.assertIsNone(self.czytaj("beta", Z.WYLACZONE))

    def test_bledy(self):
        for miejsce, akcja, dane in (("alfa", "usun", {"id": "nie ma/takiej"}), ("alfa", "dziwna", {"id": KARTA}),
                                     ("alfa", "kopiuj", {"id": KARTA, "z": "alfa"}),
                                     ("gamma", "kopiuj", {"id": WLASNA, "z": "beta"}),
                                     ("alfa", "wlacz", {"id": KARTA}), ("beta", "wylacz", {"id": POLSKU}),
                                     ("alfa", "usun", {})):
            with self.assertRaises(M.BladUzytkownika, msg=(miejsce, akcja)):
                Z.plan(self.miejsca, miejsce, akcja, dane)

    def katalog(self, *ids):
        (self.centrala / "formularz").mkdir(exist_ok=True)
        (self.centrala / "formularz/katalog.js").write_text("window.CENTRALA_CATALOG = " + json.dumps(
            {"rules": list(ids)}, ensure_ascii=False) + ";\n")

    def test_uwaga_o_katalogu_przy_nowej_zasadzie_wzoru(self):
        self.katalog(POLSKU, KARTA, MALE, SEKRETY, OPISUJ)
        p = self.wykonaj("wzor", "kopiuj", id=WLASNA, z="alfa")
        self.assertEqual(len(p.uwagi), 1)
        self.assertIn("formularz/katalog.js", p.uwagi[0])
        self.assertIn(WLASNA, p.uwagi[0])

    def test_uwaga_o_katalogu_przy_usunieciu_zasady_wzoru(self):
        self.katalog(POLSKU, KARTA, MALE, SEKRETY, OPISUJ)
        p = self.wykonaj("wzor", "usun", id=SEKRETY)
        self.assertIn("usuń odwołanie", p.uwagi[0])
        self.assertIn(SEKRETY, p.uwagi[0])

    def test_bez_uwagi_gdy_katalog_zgodny_albo_miejsce_nie_jest_wzorem(self):
        self.katalog(POLSKU, KARTA, MALE, SEKRETY, OPISUJ, WLASNA)
        self.assertEqual(self.wykonaj("wzor", "kopiuj", id=WLASNA, z="alfa").uwagi, [])
        self.assertEqual(self.wykonaj("wzor", "edytuj", id=MALE, tekst="- Małe kroki: inaczej.").uwagi, [])
        self.assertEqual(self.wykonaj("alfa", "usun", id=WLASNA).uwagi, [])
        self.assertEqual(self.wykonaj("beta", "kopiuj", id=SEKRETY, z="wzor").uwagi, [])

    def test_nowy_poczatek_zasady_wzoru_poprawia_katalog(self):
        self.katalog(POLSKU, KARTA, MALE, SEKRETY, OPISUJ)
        plik = self.centrala / "formularz/katalog.js"
        przed = plik.read_text()
        p = self.wykonaj("wzor", "edytuj", id=MALE, tekst="- Małe kroki i commity: inaczej.")
        self.assertEqual(p.uwagi, [])
        nowy = "praca z kodem/małe kroki i commity"
        self.assertEqual(plik.read_text(), przed.replace(json.dumps(MALE, ensure_ascii=False), json.dumps(nowy, ensure_ascii=False)))

    def test_nowy_poczatek_bez_wpisu_w_katalogu_zostaje_uwaga(self):
        self.katalog(POLSKU, KARTA, SEKRETY, OPISUJ)
        p = self.wykonaj("wzor", "edytuj", id=MALE, tekst="- Małe kroki i commity: inaczej.")
        self.assertIn("dopisz do praktyki", p.uwagi[0])

    def test_projekt_z_plikiem_katalogu_go_nie_zmienia(self):
        self.katalog(POLSKU, KARTA, MALE, SEKRETY, OPISUJ)
        przed = (self.centrala / "formularz/katalog.js").read_text()
        self.wykonaj("alfa", "edytuj", id=MALE, tekst="- Małe kroki i commity: inaczej.")
        self.assertEqual((self.centrala / "formularz/katalog.js").read_text(), przed)

    def test_bez_uwagi_gdy_brak_pliku_katalogu(self):
        self.assertEqual(self.wykonaj("wzor", "usun", id=SEKRETY).uwagi, [])

    def test_podglad_przez_serwer(self):
        edytor = serwer.Edytor(self.centrala, self.baza, dom=self.tmp / "dom")
        kod, wynik = edytor.obsluz("POST", "/api/zasady/podglad", {},
                                   {"miejsce": "alfa", "akcja": "usun", "dane": {"id": WLASNA}})
        self.assertEqual(kod, 200)
        self.assertIn("-- Własna zasada alfy", wynik["zmiany"][0]["roznica"])


if __name__ == "__main__":
    unittest.main()
