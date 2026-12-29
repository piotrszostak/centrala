"""Rodzaj „uprawnienia”: macierz ustawień .claude/settings.json, stany względem wzoru, plany zmian i poluzowania."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CENTRALA = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(CENTRALA / "skrypty" / "edytor"))

import miejsca as M  # noqa: E402
import serwer  # noqa: E402
import uprawnienia as U  # noqa: E402

PLIK = ".claude/settings.json"
WZOR = json.loads((CENTRALA / "wzor" / PLIK).read_text(encoding="utf-8"))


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


def kopia(**zmiany):
    """Ustawienia wzoru z podmienionymi wartościami: klucz kropkowy → wartość (None usuwa)."""
    s = json.loads(json.dumps(WZOR))
    for klucz, wartosc in zmiany.items():
        *droga, ostatni = klucz.split(".")
        d = s
        for k in droga:
            d = d.setdefault(k, {})
        if wartosc is None:
            d.pop(ostatni, None)
        else:
            d[ostatni] = wartosc
    return s


class Srodowisko(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.centrala = repo(self.tmp / "centrala", {"wzor/" + PLIK: (CENTRALA / "wzor" / PLIK).read_text()})
        self.baza = self.tmp / "sandbox"
        self.baza.mkdir()

    def projekt(self, nazwa, ustawienia=None, pliki=None):
        p = dict(pliki or {})
        if ustawienia is not None:
            p[PLIK] = ustawienia
        return repo(self.baza / nazwa, p)

    def miejsca(self):
        return M.znajdz(self.centrala, self.baza)

    def wiersze(self):
        return {w["id"]: w for w in U.macierz(self.miejsca())["wiersze"]}

    def nowe(self, plan):
        self.assertEqual(len(plan.zmiany), 1)
        self.assertEqual(plan.zmiany[0].sciezka, PLIK)
        return json.loads(plan.zmiany[0].nowa)


class TestMacierz(Srodowisko):
    def test_projekt_po_zabezpiecz_projekt_jak_wzor(self):
        p = self.projekt("alfa", pliki={"zbuduj": "#!/bin/sh\n", "narzedzia/x": "x\n",
                                        ".claude/skills/post-mortem/scripts/session_digest.py": "#\n"})
        r = subprocess.run([str(CENTRALA / "zabezpiecz-projekt"), "--poziom", "izolacja", str(p)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        for w in self.wiersze().values():
            oczekiwany = "jak-wzor" if w["komorki"]["wzor"] == "jest" else "brak"
            self.assertEqual(w["komorki"]["alfa"], oczekiwany, w["id"])

    def test_wiersze_nazwy_i_kolejnosc(self):
        self.projekt("alfa", WZOR)
        w = U.macierz(self.miejsca())["wiersze"]
        ids = [x["id"] for x in w]
        self.assertEqual(ids[0], "sandbox.enabled", "najpierw najważniejsze przełączniki")
        self.assertIn("permissions.defaultMode", ids)
        self.assertIn("sandbox.network.allowedDomains|registry.npmjs.org", ids)
        self.assertIn("sandbox.credentials.envVars|GITHUB_TOKEN", ids)
        self.assertIn("inne|attribution", ids)
        self.assertNotIn("inne|$schema", ids)
        terminal = next(x for x in w if x["id"] == "permissions.deny|mcp__terminal__*")
        self.assertIn("mcp__terminal__*", terminal["nazwa"])
        self.assertIn("terminal", terminal["opis"])
        hook = next(x for x in w if x["id"].startswith("hooks.PreToolUse|"))
        self.assertIn("blokada-gita.js", hook["id"])
        self.assertLess(ids.index("permissions.deny|mcp__terminal__*"), ids.index("inne|attribution"))

    def test_wartosci_przelacznikow_i_innych_w_komorkach(self):
        s = kopia(**{"permissions.defaultMode": "plan", "sandbox.enabled": False})
        s["nowy"] = {"bardzo": "długa wartość, która nie zmieści się w komórce tabeli"}
        self.projekt("alfa", s)
        w = self.wiersze()
        self.assertEqual(w["permissions.defaultMode"]["wartosci"], {"alfa": "plan"}, "wzór bez klucza: bez wartości")
        self.assertEqual(w["sandbox.enabled"]["wartosci"], {"wzor": "true", "alfa": "false"})
        self.assertEqual(w["inne|attribution"]["wartosci"]["wzor"][0], "{")
        dluga = w["inne|nowy"]["wartosci"]["alfa"]
        self.assertLessEqual(len(dluga), 18)
        self.assertTrue(dluga.endswith("…"))
        self.assertNotIn("wartosci", w["permissions.deny|mcp__terminal__*"], "wpis listy: sam znacznik")

    def test_grupy_wierszy_po_kluczach(self):
        self.projekt("alfa", WZOR)
        m = U.macierz(self.miejsca())
        grupa = {w["id"]: w["grupa"] for w in m["wiersze"]}
        self.assertEqual(grupa["permissions.defaultMode"], "ogolne")
        self.assertEqual(grupa["sandbox.enabled"], "ogolne")
        self.assertEqual(grupa["permissions.deny|mcp__terminal__*"], "narzedzia")
        self.assertEqual(grupa["sandbox.filesystem.denyRead|/mnt"], "pliki")
        self.assertEqual(grupa["sandbox.network.allowedDomains|registry.npmjs.org"], "siec")
        self.assertEqual(grupa["sandbox.credentials.envVars|GITHUB_TOKEN"], "komendy")
        self.assertTrue(next(i for i, g in grupa.items() if i.startswith("hooks.PreToolUse|") and g == "hooki"))
        self.assertEqual(grupa["inne|attribution"], "inne")
        kolejnosc = [w["grupa"] for w in m["wiersze"]]
        ids = [g["id"] for g in m["grupy"]]
        self.assertEqual(kolejnosc, sorted(kolejnosc, key=ids.index), "wiersze grupy obok siebie, w kolejności grup")
        g = {x["id"]: x for x in m["grupy"]}
        self.assertEqual(g["ogolne"]["ile"], kolejnosc.count("ogolne"))
        self.assertFalse(g["ogolne"]["zwinieta"], "krótka grupa rozwinięta")
        self.assertTrue(g["pliki"]["zwinieta"], "długa lista wpisów zwinięta")
        self.assertTrue(all(x["nazwa"] for x in m["grupy"]))
        self.assertTrue(all(x["ile"] > 0 for x in m["grupy"]), "grupa bez wierszy nie trafia do listy")

    def test_grupa_z_poluzowaniem_rozwinieta(self):
        s = kopia()
        s["sandbox"]["filesystem"]["denyRead"] = []
        self.projekt("alfa", s)
        g = {x["id"]: x for x in U.macierz(self.miejsca())["grupy"]}
        self.assertGreater(g["pliki"]["luz"], 0)
        self.assertFalse(g["pliki"]["zwinieta"], "poluzowań nie chowamy")

    def test_bypass_i_cala_siec_to_luz(self):
        s = kopia(**{"permissions.defaultMode": "bypassPermissions"})
        s["sandbox"]["network"]["allowedDomains"].append("*")
        self.projekt("alfa", s)
        w = self.wiersze()
        self.assertEqual(w["permissions.defaultMode"]["komorki"], {"wzor": "brak", "alfa": "luz"})
        self.assertEqual(w["sandbox.network.allowedDomains|*"]["komorki"], {"wzor": "brak", "alfa": "luz"})
        self.assertEqual(w["sandbox.network.allowedDomains|pypi.org"]["komorki"]["alfa"], "jak-wzor")

    def test_przelaczniki_i_listy_luz_inny_tylko_tutaj(self):
        s = kopia(**{"sandbox.enabled": False, "sandbox.allowUnsandboxedCommands": True,
                     "sandbox.autoAllowBashIfSandboxed": False, "permissions.disableBypassPermissionsMode": None,
                     "permissions.defaultMode": "plan", "disableAllHooks": True})
        s["permissions"]["deny"].remove("mcp__terminal__*")
        s["permissions"]["deny"].append("WebFetch")
        s["permissions"]["allow"] = ["Bash(npm test)"]
        s["sandbox"].setdefault("excludedCommands", []).append("docker *")
        s["sandbox"]["credentials"]["envVars"][0]["mode"] = "allow"
        s["hooks"]["PreToolUse"] = []
        s["nowy"] = {"x": 1}
        self.projekt("alfa", s)
        k = {i: w["komorki"]["alfa"] for i, w in self.wiersze().items()}
        for luz in ("sandbox.enabled", "sandbox.allowUnsandboxedCommands", "permissions.disableBypassPermissionsMode",
                    "disableAllHooks", "permissions.deny|mcp__terminal__*", "permissions.allow|Bash(npm test)",
                    "sandbox.excludedCommands|docker *", "sandbox.credentials.envVars|CLAUDE_CODE_MESSAGING_TOKEN"):
            self.assertEqual(k[luz], "luz", luz)
        self.assertEqual(k["sandbox.autoAllowBashIfSandboxed"], "inny")
        self.assertEqual(k["permissions.defaultMode"], "tylko-tutaj")
        self.assertEqual(k["permissions.deny|WebFetch"], "tylko-tutaj")
        self.assertEqual(k["inne|nowy"], "tylko-tutaj")
        hook = next(i for i in k if i.startswith("hooks.PreToolUse|"))
        self.assertEqual(k[hook], "luz")

    def test_brak_pliku_to_luz_dla_zabezpieczen(self):
        self.projekt("alfa")
        w = self.wiersze()
        self.assertEqual(w["permissions.deny|mcp__terminal__*"]["komorki"]["alfa"], "luz")
        self.assertEqual(w["sandbox.enabled"]["komorki"]["alfa"], "luz")
        self.assertEqual(w["permissions.defaultMode"]["komorki"]["alfa"], "brak")
        self.assertEqual(w["sandbox.network.allowedDomains|pypi.org"]["komorki"]["alfa"], "brak")
        self.assertEqual(w["sandbox.filesystem.allowRead|~/.claude/skills"]["komorki"]["alfa"], "brak")

    def test_denywrite_dla_nieistniejacej_sciezki_to_brak(self):
        s = kopia()
        s["sandbox"]["filesystem"]["denyWrite"] = ["./.githooks"]
        self.projekt("alfa", s, {"narzedzia/x": "x\n"})
        w = self.wiersze()
        self.assertEqual(w["sandbox.filesystem.denyWrite|./zbuduj"]["komorki"]["alfa"], "brak")
        self.assertEqual(w["sandbox.filesystem.denyWrite|./narzedzia"]["komorki"]["alfa"], "luz")

    def test_zakaz_read_pokryty_blokada_domu(self):
        s = kopia(**{"sandbox.filesystem.allowRead": ["."]})
        s["permissions"]["deny"] = [w for w in s["permissions"]["deny"] if not w.startswith("Read(")]
        self.projekt("alfa", s)
        w = self.wiersze()
        self.assertEqual(w["permissions.deny|Read(~/.claude/sessions/**)"]["komorki"]["alfa"], "pokryty")
        self.assertEqual(w["permissions.deny|Read(~/.claude.json)"]["komorki"]["alfa"], "pokryty")
        self.assertEqual(w["permissions.deny|mcp__terminal__*"]["komorki"]["alfa"], "jak-wzor")

    def test_zakaz_read_niepokryty(self):
        bez_read = lambda s: [w for w in s["permissions"]["deny"] if not w.startswith("Read(")]  # noqa: E731
        przypadki = {
            "otwarty-wyjatkiem": kopia(**{"sandbox.filesystem.allowRead": [".", "~/.claude"]}),
            "otwarty-caly-dom": kopia(**{"sandbox.filesystem.allowRead": [".", "~/"]}),
            "otwarty-poza-domem": kopia(**{"sandbox.filesystem.allowRead": [".", "/home"]}),
            "bez-denyread-domu": kopia(**{"sandbox.filesystem.allowRead": ["."],
                                          "sandbox.filesystem.denyRead": ["/mnt"]}),
            "bez-blokady-read": kopia(**{"sandbox.filesystem.allowRead": ["."],
                                         "permissions.blockReadsOutsideWorkingDirectories": None}),
        }
        for nazwa, s in przypadki.items():
            s["permissions"]["deny"] = bez_read(s)
            self.projekt(nazwa, s)
        w = self.wiersze()["permissions.deny|Read(~/.claude/sessions/**)"]["komorki"]
        for nazwa in przypadki:
            self.assertEqual(w[nazwa], "luz", nazwa)

    def test_wyjatek_obok_zakazu_nie_odkrywa_go(self):
        s = kopia(**{"sandbox.filesystem.allowRead": [".", "~/.claude/skills"]})
        s["permissions"]["deny"] = [w for w in s["permissions"]["deny"] if not w.startswith("Read(")]
        self.projekt("alfa", s)
        self.assertEqual(self.wiersze()["permissions.deny|Read(~/.claude/sessions/**)"]["komorki"]["alfa"], "pokryty")

    def test_usuniecie_pokrytego_zakazu_bez_poluzowania(self):
        s = kopia(**{"sandbox.filesystem.allowRead": ["."]})
        self.projekt("alfa", s)
        p = U.plan(self.miejsca(), "alfa", "usun", {"lista": "permissions.deny", "wpis": "Read(~/.claude/sessions/**)"})
        self.assertNotIn("Read(~/.claude/sessions/**)", self.nowe(p)["permissions"]["deny"])
        self.assertEqual(p.poluzowania, [])
        self.projekt("beta", kopia(**{"sandbox.filesystem.allowRead": [".", "~/.claude"]}))
        p = U.plan(self.miejsca(), "beta", "usun", {"lista": "permissions.deny", "wpis": "Read(~/.claude/sessions/**)"})
        self.assertEqual(len(p.poluzowania), 1)

    def test_znaczniki_wzoru(self):
        s = json.loads(json.dumps(WZOR))
        s["sandbox"]["filesystem"]["denyWrite"].append("./__NAZWA__-dane")
        (self.centrala / "wzor" / PLIK).write_text(json.dumps(s))
        p = kopia()
        p["sandbox"]["filesystem"]["denyWrite"].append("./alfa-dane")
        self.projekt("alfa", p)
        w = self.wiersze()
        self.assertEqual(w["sandbox.filesystem.denyWrite|./__NAZWA__-dane"]["komorki"]["alfa"], "jak-wzor")
        self.assertNotIn("sandbox.filesystem.denyWrite|./alfa-dane", w)

    def test_zepsuty_json_nie_psuje_macierzy(self):
        self.projekt("alfa", "{ zepsute")
        self.projekt("beta", WZOR)
        w = self.wiersze()
        self.assertEqual(w["sandbox.enabled"]["komorki"]["beta"], "jak-wzor")
        self.assertEqual(w["sandbox.enabled"]["komorki"]["alfa"], "inny")
        self.assertIn("blad|json", w)
        self.assertEqual(w["blad|json"]["komorki"]["alfa"], "luz")
        with self.assertRaisesRegex(M.BladUzytkownika, "JSON"):
            U.plan(self.miejsca(), "alfa", "ustaw", {"klucz": "sandbox.enabled", "wartosc": True})
        self.assertIn("blad", U.szczegoly(self.miejsca(), "alfa", "sandbox.enabled"))


class TestSzczegoly(Srodowisko):
    def test_wartosc_i_porownanie(self):
        self.projekt("alfa", kopia(**{"sandbox.enabled": False}))
        s = U.szczegoly(self.miejsca(), "alfa", "sandbox.enabled")
        self.assertEqual(s["typ"], "przelacznik")
        self.assertIs(s["wartosc"], False)
        self.assertIn(True, s["mozliwe"])
        self.assertNotEqual(s["porownanie"]["wzor"], s["porownanie"]["alfa"])
        s = U.szczegoly(self.miejsca(), "alfa", "permissions.deny|mcp__terminal__*")
        self.assertEqual(s["typ"], "lista")
        self.assertEqual(s["lista"], "permissions.deny")
        self.assertTrue(s["obecny"])
        self.assertTrue(s["dodawanie"])


class TestPlan(Srodowisko):
    def test_dodanie_excluded_commands_to_poluzowanie(self):
        self.projekt("alfa", WZOR)
        p = U.plan(self.miejsca(), "alfa", "dodaj", {"lista": "sandbox.excludedCommands", "wpis": "docker *"})
        self.assertIn("docker *", self.nowe(p)["sandbox"]["excludedCommands"])
        self.assertEqual(len(p.poluzowania), 1)
        self.assertIn("poza sandboxem", p.poluzowania[0])

    def test_zakazy_dodanie_bez_poluzowania_usuniecie_z(self):
        self.projekt("alfa", WZOR)
        p = U.plan(self.miejsca(), "alfa", "dodaj", {"lista": "permissions.deny", "wpis": "WebFetch"})
        self.assertEqual(p.poluzowania, [])
        self.assertEqual(self.nowe(p)["permissions"]["deny"][-1], "WebFetch")
        p = U.plan(self.miejsca(), "alfa", "usun", {"lista": "permissions.deny", "wpis": "mcp__terminal__*"})
        self.assertNotIn("mcp__terminal__*", self.nowe(p)["permissions"]["deny"])
        self.assertEqual(len(p.poluzowania), 1)

    def test_domena_i_gwiazdka(self):
        self.projekt("alfa", WZOR)
        p = U.plan(self.miejsca(), "alfa", "dodaj", {"lista": "sandbox.network.allowedDomains", "wpis": "example.com"})
        self.assertIn("example.com", p.poluzowania[0])
        p = U.plan(self.miejsca(), "alfa", "dodaj", {"lista": "sandbox.network.allowedDomains", "wpis": "*"})
        self.assertIn("internet", p.poluzowania[0])

    def test_zapis_zachowuje_nieznane_klucze_i_kolejnosc(self):
        s = {"zzz": {"a": [1, 2]}, "permissions": {"deny": ["X"], "nieznane": True}, "aaa": "b"}
        self.projekt("alfa", s)
        p = U.plan(self.miejsca(), "alfa", "ustaw", {"klucz": "sandbox.enabled", "wartosc": True})
        nowe = self.nowe(p)
        self.assertEqual(list(nowe), ["zzz", "permissions", "aaa", "sandbox"])
        self.assertEqual(nowe["zzz"], {"a": [1, 2]})
        self.assertIs(nowe["permissions"]["nieznane"], True)
        self.assertTrue(p.zmiany[0].nowa.endswith("}\n"))

    def test_format_jak_we_wzorze(self):
        self.projekt("alfa", (CENTRALA / "wzor" / PLIK).read_text())  # plik w formacie wzoru
        sys.path.insert(0, str(CENTRALA / "skrypty"))
        import scal_ustawienia
        p = U.plan(self.miejsca(), "alfa", "ustaw", {"klucz": "permissions.defaultMode", "wartosc": "plan"})
        self.assertEqual(p.zmiany[0].nowa, scal_ustawienia.zwiezle(self.nowe(p)) + "\n")
        self.assertEqual(p.poluzowania, [])

    def test_plik_z_wcieciem_zostaje_w_swoim_formacie(self):
        self.projekt("alfa", {"permissions": {"deny": ["X"]}})  # json.dumps z indent=2
        p = U.plan(self.miejsca(), "alfa", "dodaj", {"lista": "permissions.deny", "wpis": "Y"})
        self.assertEqual(p.zmiany[0].nowa, json.dumps({"permissions": {"deny": ["X", "Y"]}}, indent=2) + "\n")

    def test_przelaczniki_poluzowania_i_walidacja(self):
        self.projekt("alfa", WZOR)
        m = self.miejsca()
        p = U.plan(m, "alfa", "ustaw", {"klucz": "sandbox.enabled", "wartosc": False})
        self.assertIs(self.nowe(p)["sandbox"]["enabled"], False)
        self.assertIn("sandbox", p.poluzowania[0])
        p = U.plan(m, "alfa", "ustaw", {"klucz": "permissions.defaultMode", "wartosc": "bypassPermissions"})
        self.assertTrue(p.poluzowania)
        p = U.plan(m, "alfa", "ustaw", {"klucz": "sandbox.allowUnsandboxedCommands", "wartosc": None})
        self.assertNotIn("allowUnsandboxedCommands", self.nowe(p)["sandbox"])
        self.assertTrue(p.poluzowania, "brak wartości = domyślne true, czyli luźniej")
        for zle in ({"klucz": "sandbox.enabled", "wartosc": "tak"},
                    {"klucz": "permissions.defaultMode", "wartosc": "cokolwiek"},
                    {"klucz": "nieznany", "wartosc": True}):
            with self.assertRaises(M.BladUzytkownika):
                U.plan(m, "alfa", "ustaw", zle)
        for zle in ({"lista": "sandbox.excludedCommands", "wpis": ""},
                    {"lista": "sandbox.excludedCommands", "wpis": "a\nb"},
                    {"lista": "nie.ma", "wpis": "x"}):
            with self.assertRaises(M.BladUzytkownika):
                U.plan(m, "alfa", "dodaj", zle)
        with self.assertRaises(M.BladUzytkownika):
            U.plan(m, "alfa", "skasuj", {})

    def test_bez_zmian_pusty_plan(self):
        self.projekt("alfa", WZOR)
        p = U.plan(self.miejsca(), "alfa", "ustaw", {"klucz": "sandbox.enabled", "wartosc": True})
        self.assertEqual(p.zmiany, [])

    def test_kopiuj_z_wzoru_i_do_wzoru(self):
        s = kopia(**{"sandbox.enabled": False})
        s["sandbox"]["network"]["allowedDomains"].append("example.com")
        s["permissions"]["deny"].remove("mcp__terminal__*")
        self.projekt("alfa", s)
        m = self.miejsca()
        p = U.plan(m, "alfa", "kopiuj", {"z": "wzor", "id": "sandbox.enabled"})
        self.assertIs(self.nowe(p)["sandbox"]["enabled"], True)
        self.assertEqual(p.poluzowania, [])
        p = U.plan(m, "alfa", "kopiuj", {"z": "wzor", "id": "sandbox.network.allowedDomains|example.com"})
        self.assertNotIn("example.com", self.nowe(p)["sandbox"]["network"]["allowedDomains"])
        p = U.plan(m, "alfa", "kopiuj", {"z": "wzor", "id": "permissions.deny|mcp__terminal__*"})
        self.assertIn("mcp__terminal__*", self.nowe(p)["permissions"]["deny"])
        p = U.plan(m, "wzor", "kopiuj", {"z": "alfa", "id": "sandbox.network.allowedDomains|example.com"})
        self.assertIn("example.com", self.nowe(p)["sandbox"]["network"]["allowedDomains"])
        self.assertTrue(p.poluzowania)
        p = U.plan(m, "wzor", "kopiuj", {"z": "alfa", "id": "permissions.deny|mcp__terminal__*"})
        self.assertNotIn("mcp__terminal__*", self.nowe(p)["permissions"]["deny"])
        self.assertTrue(p.poluzowania)

    def test_wszystkie_poluzowania_jak_we_wzorze(self):
        s = kopia(**{"sandbox.enabled": False, "sandbox.autoAllowBashIfSandboxed": False})
        s["sandbox"]["network"]["allowedDomains"].append("*")
        s["permissions"]["deny"].remove("mcp__terminal__*")
        s["permissions"]["deny"].append("WebFetch")
        self.projekt("alfa", s)
        p = U.plan(self.miejsca(), "alfa", "poluzowania-jak-wzor", {})
        nowe = self.nowe(p)
        self.assertIs(nowe["sandbox"]["enabled"], True)
        self.assertNotIn("*", nowe["sandbox"]["network"]["allowedDomains"])
        self.assertIn("mcp__terminal__*", nowe["permissions"]["deny"])
        self.assertIs(nowe["sandbox"]["autoAllowBashIfSandboxed"], False)  # „inny”, nie poluzowanie: zostaje
        self.assertIn("WebFetch", nowe["permissions"]["deny"])  # „tylko tutaj”: zostaje
        self.assertEqual(p.poluzowania, [])
        self.assertIn("3", p.opis)
        self.projekt("beta", WZOR)
        with self.assertRaises(M.BladUzytkownika):
            U.plan(self.miejsca(), "beta", "poluzowania-jak-wzor", {})
        with self.assertRaises(M.BladUzytkownika):
            U.plan(self.miejsca(), "wzor", "poluzowania-jak-wzor", {})

    def test_kopiuj_ze_znacznikami(self):
        s = json.loads(json.dumps(WZOR))
        s["sandbox"]["filesystem"]["denyWrite"].append("./__NAZWA__-dane")
        (self.centrala / "wzor" / PLIK).write_text(json.dumps(s))
        self.projekt("alfa", WZOR)
        p = U.plan(self.miejsca(), "alfa", "kopiuj", {"z": "wzor", "id": "sandbox.filesystem.denyWrite|./__NAZWA__-dane"})
        self.assertIn("./alfa-dane", self.nowe(p)["sandbox"]["filesystem"]["denyWrite"])

    def test_zmienne_i_hooki(self):
        self.projekt("alfa", WZOR)
        m = self.miejsca()
        p = U.plan(m, "alfa", "usun", {"lista": "sandbox.credentials.envVars", "wpis": "GITHUB_TOKEN"})
        nazwy = [w["name"] for w in self.nowe(p)["sandbox"]["credentials"]["envVars"]]
        self.assertNotIn("GITHUB_TOKEN", nazwy)
        self.assertIn("GITHUB_TOKEN", p.poluzowania[0])
        p = U.plan(m, "alfa", "dodaj", {"lista": "sandbox.credentials.envVars", "wpis": "MOJ_TOKEN"})
        self.assertIn({"name": "MOJ_TOKEN", "mode": "deny"}, self.nowe(p)["sandbox"]["credentials"]["envVars"])
        self.assertEqual(p.poluzowania, [])
        hook, adb = [w["id"] for w in U.macierz(m)["wiersze"] if w["id"].startswith("hooks.PreToolUse|")]
        z_gita, z_adb = [{"PreToolUse": [{"matcher": "Bash", "hooks": [h]}]} for h in WZOR["hooks"]["PreToolUse"][0]["hooks"]]
        p = U.plan(m, "alfa", "usun", {"lista": "hooks.PreToolUse", "wpis": hook.split("|", 1)[1]})
        self.assertEqual(self.nowe(p)["hooks"], z_adb, "drugi hook zostaje")
        self.assertIn("gita", p.poluzowania[0])
        (self.baza / "alfa" / PLIK).write_text(json.dumps(kopia(hooks=z_gita)))
        p = U.plan(self.miejsca(), "alfa", "usun", {"lista": "hooks.PreToolUse", "wpis": hook.split("|", 1)[1]})
        self.assertNotIn("PreToolUse", self.nowe(p).get("hooks", {}))
        p = U.plan(self.miejsca(), "alfa", "kopiuj", {"z": "wzor", "id": adb})
        self.assertEqual(self.nowe(p)["hooks"], WZOR["hooks"])
        (self.baza / "alfa" / PLIK).write_text(json.dumps(kopia(hooks=None)))
        p = U.plan(self.miejsca(), "alfa", "kopiuj", {"z": "wzor", "id": hook})
        self.assertEqual(self.nowe(p)["hooks"], z_gita)

    def test_hook_bez_pliku_w_projekcie_daje_uwage(self):
        hook = next(i for i in self.wiersze() if i.startswith("hooks.PreToolUse|"))
        self.projekt("alfa", kopia(hooks=None))
        self.projekt("beta", kopia(hooks=None), {".claude/hooks/blokada-gita.js": "// blokada\n"})
        m = self.miejsca()
        p = U.plan(m, "alfa", "kopiuj", {"z": "wzor", "id": hook})
        self.assertEqual(len(p.uwagi), 1)
        self.assertIn(".claude/hooks/blokada-gita.js", p.uwagi[0])
        p = U.plan(m, "alfa", "poluzowania-jak-wzor", {})
        self.assertEqual(len(p.uwagi), 2, "po jednej uwadze na każdy hook wzoru")
        self.assertIn(".claude/hooks/adb-poza-sandboksem.js", p.uwagi[1])
        self.assertEqual(U.plan(m, "beta", "kopiuj", {"z": "wzor", "id": hook}).uwagi, [])
        ed = serwer.Edytor(self.centrala, self.baza, dom=self.tmp / "dom")
        kod, w = ed.obsluz("POST", "/api/uprawnienia/podglad", {}, {"miejsce": "alfa", "akcja": "kopiuj",
                                                                   "dane": {"z": "wzor", "id": hook}})
        self.assertEqual(kod, 200)
        self.assertIn("blokada-gita.js", w["uwagi"][0])

    def test_podglad_i_zapis_przez_serwer(self):
        self.projekt("alfa", WZOR)
        ed = serwer.Edytor(self.centrala, self.baza, dom=self.tmp / "dom")
        dane = {"miejsce": "alfa", "akcja": "dodaj",
                "dane": {"lista": "sandbox.network.allowedDomains", "wpis": "example.com"}}
        kod, w = ed.obsluz("POST", "/api/uprawnienia/podglad", {}, dane)
        self.assertEqual(kod, 200)
        self.assertTrue(w["poluzowania"])
        kod, _ = ed.obsluz("POST", "/api/uprawnienia/zapisz", {}, {**dane, "znacznik": w["znacznik"]})
        self.assertEqual(kod, 200)
        zapisane = json.loads((self.baza / "alfa" / PLIK).read_text())
        self.assertIn("example.com", zapisane["sandbox"]["network"]["allowedDomains"])
        kod, x = ed.obsluz("GET", "/api/uprawnienia/macierz", {}, {})
        komorki = {r["id"]: r["komorki"] for r in x["wiersze"]}
        self.assertEqual(komorki["sandbox.network.allowedDomains|example.com"]["alfa"], "luz")


if __name__ == "__main__":
    unittest.main()
