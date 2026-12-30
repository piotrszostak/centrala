"""Polecane ustawienia formularza startu z odpowiedzi projektów (.claude/odpowiedzi-startu.json): propozycje i przyjęcie."""
import http.client
import json
import os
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
import polecane as PL  # noqa: E402
import serwer  # noqa: E402


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout


def pytania(katalog):
    return [q for r in katalog["chapters"] for q in r["questions"]]


# Stały przykład pliku odpowiedzi sprzed rozdziałów (katalog 2026-12-20.1): część pytań już nie istnieje.
STARE_ODPOWIEDZI = """{"catalogVersion": "2026-12-20.1", "source": "czat", "date": "2026-12-21",
 "answers": {"experience": "none", "understanding": "result", "explanationStyle": "example", "checkIns": "often",
             "commits": "ask", "expectations": "bez żargonu", "rulesLanguage": "en", "surface": ["desktop"]},
 "practiceModes": {"grilling": "skip", "dawna-praktyka": "skip"}}"""


class Polecane(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.centrala = self.tmp / "centrala"
        (self.centrala / "formularz").mkdir(parents=True)
        shutil.copy(CENTRALA / PL.KATALOG, self.centrala / PL.KATALOG)
        (self.centrala / "wzor").mkdir()
        (self.centrala / "wzor/CLAUDE.md").write_text("# wzór\n")
        git(self.centrala, "init", "-q", "-b", "main")
        git(self.centrala, "config", "user.name", "Test")
        git(self.centrala, "config", "user.email", "test@example.com")
        git(self.centrala, "add", "-A")
        git(self.centrala, "commit", "-qm", "start")
        self.baza = self.tmp / "sandbox"
        self.katalog = PL.czytaj_katalog(self.centrala)[1]
        self.praktyka = self.katalog["practiceGroups"][0]["practices"][0]
        self.inny_tryb = next(m["id"] for m in self.katalog["modes"] if m["id"] != self.praktyka["recommended"])
        self.pytanie = next(q for q in pytania(self.katalog) if q["type"] == "single"
                            and any(o.get("recommended") for o in q["options"]))
        self.inna_opcja = next(o["value"] for o in self.pytanie["options"] if not o.get("recommended"))

    def projekt(self, nazwa, tryb=None, odpowiedz=None, tresc=None):
        d = self.baza / nazwa / ".claude"
        d.mkdir(parents=True)
        (self.baza / nazwa / ".git").mkdir()  # edytor widzi tylko projekty z gitem
        dane = {"catalogVersion": self.katalog["version"], "source": "czat", "date": "2026-12-10",
                "answers": {self.pytanie["id"]: odpowiedz} if odpowiedz else {},
                "practiceModes": {self.praktyka["id"]: tryb} if tryb else {}}
        (d / "odpowiedzi-startu.json").write_text(tresc if tresc is not None else json.dumps(dane), encoding="utf-8")

    def opcje(self, id_):
        return next(q for q in pytania(PL.czytaj_katalog(self.centrala)[1]) if q["id"] == id_)["options"]

    def miejsca(self):
        return M.znajdz(self.centrala, self.baza, self.tmp / "brak.lista")

    def test_wiekszosc_z_co_najmniej_dwoch_projektow_daje_propozycje(self):
        self.projekt("a", self.inny_tryb, self.inna_opcja)
        self.projekt("b", self.inny_tryb, self.inna_opcja)
        self.projekt("c", self.praktyka["recommended"])
        self.projekt("zepsuty", tresc="{nie json")
        self.projekt("lista", tresc=json.dumps({"answers": {self.pytanie["id"]: [self.inna_opcja]},
                                                "practiceModes": {self.praktyka["id"]: ["x"]}}))
        p = {x["id"]: x for x in PL.propozycje(self.centrala, self.miejsca())}
        prak = p[f"praktyka:{self.praktyka['id']}"]
        self.assertEqual((prak["wartosc"], prak["glosy"], prak["z"]), (self.inny_tryb, 2, 3))
        self.assertEqual(prak["tytul"], self.praktyka["title"])
        pyt = p[f"pytanie:{self.pytanie['id']}"]
        self.assertEqual((pyt["wartosc"], pyt["glosy"], pyt["z"]), (self.inna_opcja, 2, 2))

    def test_jeden_projekt_albo_brak_wiekszosci_to_brak_propozycji(self):
        self.projekt("a", self.inny_tryb)
        self.assertEqual(PL.propozycje(self.centrala, self.miejsca()), [])
        self.projekt("b", self.praktyka["recommended"])
        self.projekt("c", self.inny_tryb)
        self.projekt("d", self.praktyka["recommended"])
        self.assertEqual(PL.propozycje(self.centrala, self.miejsca()), [])

    def test_przyjecie_zmienia_polecane_w_katalogu_i_robi_commit(self):
        self.projekt("a", self.inny_tryb, self.inna_opcja)
        self.projekt("b", self.inny_tryb, self.inna_opcja)
        przed = (self.centrala / PL.KATALOG).read_text(encoding="utf-8")
        w = PL.przyjmij(self.centrala, self.miejsca(), f"praktyka:{self.praktyka['id']}", self.inny_tryb)
        self.assertTrue(w["commit"])
        self.assertEqual(git(self.centrala, "status", "--porcelain"), "")
        self.assertIn("polecane", git(self.centrala, "log", "-1", "--format=%s"))
        po = PL.czytaj_katalog(self.centrala)[1]
        self.assertEqual(po["practiceGroups"][0]["practices"][0]["recommended"], self.inny_tryb)
        self.assertEqual(po["practiceGroups"][0]["practices"][0]["recommendedReason"], "Tak wybrała większość projektów (2 z 2).")
        po_tekst = (self.centrala / PL.KATALOG).read_text(encoding="utf-8")
        self.assertEqual(len(po_tekst.splitlines()), len(przed.splitlines()), "format pliku bez zmian poza wartością")
        PL.przyjmij(self.centrala, self.miejsca(), f"pytanie:{self.pytanie['id']}", self.inna_opcja)
        opcje = self.opcje(self.pytanie["id"])
        self.assertEqual([o["value"] for o in opcje if o.get("recommended")], [self.inna_opcja])
        self.assertEqual([o["recommendedReason"] for o in opcje if "recommendedReason" in o],
                         ["Tak wybrała większość projektów (2 z 2)."], "dawny powód dotyczył innej opcji")
        self.assertEqual(PL.propozycje(self.centrala, self.miejsca()), [])

    def test_pytanie_bez_polecanej_opcji_dostaje_ja_z_odpowiedzi(self):
        self.pytanie = next(q for q in pytania(self.katalog) if q["type"] == "single"
                            and not any(o.get("recommended") for o in q["options"]))
        wartosc = self.pytanie["options"][0]["value"]
        self.projekt("a", odpowiedz=wartosc)
        self.projekt("b", odpowiedz=wartosc)
        [p] = PL.propozycje(self.centrala, self.miejsca())
        self.assertEqual((p["id"], p["obecne"], p["wartosc"]), (f"pytanie:{self.pytanie['id']}", "brak", wartosc))
        PL.przyjmij(self.centrala, self.miejsca(), p["id"], wartosc)
        self.assertEqual([o["value"] for o in self.opcje(self.pytanie["id"]) if o.get("recommended")], [wartosc])

    def test_stare_odpowiedzi_licza_sie_dla_pytan_ktore_zostaly(self):
        poczatek, katalog = PL.czytaj_katalog(self.centrala)
        for q in pytania(katalog):  # polecane wpisane wprost: w prawdziwym katalogu może je zmienić edytor
            if q["id"] in ("checkIns", "commits"):
                PL._polec_opcje(q, {"checkIns": "product", "commits": "agent"}[q["id"]], "powód")
        for g in katalog["practiceGroups"]:
            for p in g["practices"]:
                if p["id"] == "grilling":
                    p["recommended"] = "always"
        PL._zapisz_katalog(self.centrala, poczatek, katalog)
        self.projekt("a", tresc=STARE_ODPOWIEDZI)
        self.projekt("b", tresc=STARE_ODPOWIEDZI)
        p = {x["id"]: (x["wartosc"], x["glosy"], x["z"]) for x in PL.propozycje(self.centrala, self.miejsca())}
        self.assertEqual(p, {"praktyka:grilling": ("skip", 2, 2), "pytanie:checkIns": ("often", 2, 2),
                             "pytanie:commits": ("ask", 2, 2)})

    def test_nieaktualna_propozycja_i_obce_zmiany_katalogu_to_odmowa(self):
        self.projekt("a", self.inny_tryb)
        self.projekt("b", self.inny_tryb)
        with self.assertRaisesRegex(M.BladUzytkownika, "nieaktualna"):
            PL.przyjmij(self.centrala, self.miejsca(), f"praktyka:{self.praktyka['id']}", "cos-innego")
        with open(self.centrala / PL.KATALOG, "a", encoding="utf-8") as f:
            f.write("\n")
        with self.assertRaisesRegex(M.BladUzytkownika, "niezacommitowane"):
            PL.przyjmij(self.centrala, self.miejsca(), f"praktyka:{self.praktyka['id']}", self.inny_tryb)

    def odrzucone(self):
        return json.loads((self.centrala / PL.ODRZUCONE).read_text(encoding="utf-8"))

    def test_odrzucenie_ukrywa_i_robi_commit_w_centrali(self):
        self.projekt("a", self.inny_tryb)
        self.projekt("b", self.inny_tryb)
        self.projekt("c", self.praktyka["recommended"])
        id_ = f"praktyka:{self.praktyka['id']}"
        w = PL.odrzuc(self.centrala, self.miejsca(), id_, self.inny_tryb)
        self.assertTrue(w["commit"])
        self.assertEqual(git(self.centrala, "status", "--porcelain"), "")
        self.assertEqual(git(self.centrala, "show", "--name-only", "--format=", "HEAD").split(), [PL.ODRZUCONE])
        self.assertEqual(self.odrzucone(), {id_: {"wartosc": self.inny_tryb, "glosy": 2}})
        self.assertEqual(PL.propozycje(self.centrala, self.miejsca()), [])
        with self.assertRaisesRegex(M.BladUzytkownika, "nieaktualna"):
            PL.odrzuc(self.centrala, self.miejsca(), id_, self.inny_tryb)

    def test_odrzucona_wraca_dopiero_przy_wiekszej_liczbie_glosow(self):
        self.projekt("a", self.inny_tryb)
        self.projekt("b", self.inny_tryb)
        self.projekt("c", self.praktyka["recommended"])
        PL.odrzuc(self.centrala, self.miejsca(), f"praktyka:{self.praktyka['id']}", self.inny_tryb)
        self.projekt("d")  # więcej projektów, ale bez głosu za tą wartością
        self.assertEqual(PL.propozycje(self.centrala, self.miejsca()), [])
        self.projekt("e", self.inny_tryb)
        p = PL.propozycje(self.centrala, self.miejsca())
        self.assertEqual([(x["wartosc"], x["glosy"]) for x in p], [(self.inny_tryb, 3)])

    def test_inna_wartosc_po_odrzuceniu_widoczna(self):
        tryby = [m["id"] for m in self.katalog["modes"] if m["id"] != self.praktyka["recommended"]]
        self.assertGreaterEqual(len(tryby), 2, "katalog ma co najmniej trzy tryby")
        id_ = f"praktyka:{self.praktyka['id']}"
        (self.centrala / PL.ODRZUCONE).write_text(json.dumps({id_: {"wartosc": tryby[0], "glosy": 5}}), encoding="utf-8")
        self.projekt("a", tryby[1])
        self.projekt("b", tryby[1])
        self.assertEqual([x["wartosc"] for x in PL.propozycje(self.centrala, self.miejsca())], [tryby[1]])

    def test_zepsuty_plik_odrzuconych_nie_ukrywa_niczego(self):
        self.projekt("a", self.inny_tryb)
        self.projekt("b", self.inny_tryb)
        for tresc in ("{nie json", "[1, 2]", json.dumps({f"praktyka:{self.praktyka['id']}": "x"}),
                      json.dumps({f"praktyka:{self.praktyka['id']}": {"wartosc": self.inny_tryb, "glosy": "2"}})):
            (self.centrala / PL.ODRZUCONE).write_text(tresc, encoding="utf-8")
            self.assertEqual(len(PL.propozycje(self.centrala, self.miejsca())), 1, tresc)
        git(self.centrala, "add", "-A")
        git(self.centrala, "commit", "-qm", "zepsuty")
        PL.odrzuc(self.centrala, self.miejsca(), f"praktyka:{self.praktyka['id']}", self.inny_tryb)
        self.assertEqual(list(self.odrzucone()), [f"praktyka:{self.praktyka['id']}"])

    def test_odrzucenie_odmawia_przy_niezacommitowanym_pliku(self):
        self.projekt("a", self.inny_tryb)
        self.projekt("b", self.inny_tryb)
        (self.centrala / PL.ODRZUCONE).write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(M.BladUzytkownika, "niezacommitowane"):
            PL.odrzuc(self.centrala, self.miejsca(), f"praktyka:{self.praktyka['id']}", self.inny_tryb)

    def test_katalog_z_nowym_i_dawnym_poczatkiem(self):
        """Katalog sprzed zmiany nazwy (window.STARTER_CATALOG) też się wczytuje, a zapis zostawia jego początek."""
        for poczatek in ("window.CENTRALA_CATALOG =", "window.STARTER_CATALOG ="):
            (self.centrala / PL.KATALOG).write_text(f"// katalog\n{poczatek} {json.dumps(self.katalog)};\n",
                                                    encoding="utf-8")
            git(self.centrala, "commit", "-qam", poczatek)
            self.assertEqual(PL.czytaj_katalog(self.centrala), (f"// katalog\n{poczatek}", self.katalog))
        self.projekt("a", self.inny_tryb)
        self.projekt("b", self.inny_tryb)
        PL.przyjmij(self.centrala, self.miejsca(), f"praktyka:{self.praktyka['id']}", self.inny_tryb)
        self.assertTrue((self.centrala / PL.KATALOG).read_text(encoding="utf-8").startswith(
            "// katalog\nwindow.STARTER_CATALOG = {"))

    def test_przez_serwer(self):
        self.projekt("a", self.inny_tryb)
        self.projekt("b", self.inny_tryb)
        e = serwer.Edytor(self.centrala, self.baza, self.tmp / "brak.lista", self.tmp / "dom")
        kod, w = e.obsluz("GET", "/api/polecane", {}, {})
        self.assertEqual((kod, [p["id"] for p in w["propozycje"]]), (200, [f"praktyka:{self.praktyka['id']}"]))
        kod, w = e.obsluz("POST", "/api/polecane/przyjmij", {}, {"id": f"praktyka:{self.praktyka['id']}",
                                                                  "wartosc": self.inny_tryb})
        self.assertEqual(kod, 200)
        self.assertTrue(w["commit"])

    def test_odrzucenie_przez_serwer(self):
        self.projekt("a", self.inny_tryb)
        self.projekt("b", self.inny_tryb)
        e = serwer.Edytor(self.centrala, self.baza, self.tmp / "brak.lista", self.tmp / "dom")
        kod, w = e.obsluz("POST", "/api/polecane/odrzuc", {}, {"id": f"praktyka:{self.praktyka['id']}",
                                                               "wartosc": self.inny_tryb})
        self.assertEqual(kod, 200)
        self.assertTrue(w["commit"])
        self.assertEqual(e.obsluz("GET", "/api/polecane", {}, {})[1]["propozycje"], [])

    @unittest.skipIf(os.geteuid() == 0, "root zapisze mimo braku uprawnień")
    def test_odrzucenie_bez_prawa_zapisu_daje_komunikat_przez_http(self):
        self.projekt("a", self.inny_tryb)
        self.projekt("b", self.inny_tryb)
        s, e, _ = serwer.uruchom(self.centrala, self.baza, srodowisko={}, lista=self.tmp / "brak.lista", dom=self.tmp / "dom")
        threading.Thread(target=s.serve_forever, daemon=True).start()
        self.addCleanup(s.server_close)
        self.addCleanup(s.shutdown)
        (self.centrala / "formularz").chmod(0o555)
        self.addCleanup((self.centrala / "formularz").chmod, 0o755)
        port = s.server_address[1]
        c = http.client.HTTPConnection("127.0.0.1", port)
        c.request("POST", "/api/polecane/odrzuc",
                  body=json.dumps({"id": f"praktyka:{self.praktyka['id']}", "wartosc": self.inny_tryb}),
                  headers={"Host": f"127.0.0.1:{port}", "X-Edytor": e.haslo, "Content-Type": "application/json"})
        r = c.getresponse()
        blad = json.loads(r.read())["blad"]
        self.assertEqual(r.status, 500)
        self.assertIn(PL.ODRZUCONE, blad)
        self.assertIn("brak uprawnień", blad)
        self.assertEqual(git(self.centrala, "status", "--porcelain"), "")


if __name__ == "__main__":
    unittest.main()
