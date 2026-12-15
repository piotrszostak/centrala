"""Scalanie ustawień projektu z wzorem (skrypty/scal_ustawienia.py): konflikty, poluzowania, stare pliki."""
import copy
import importlib.util
import json
import unittest
from pathlib import Path

CENTRALA = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("scal_ustawienia", CENTRALA / "skrypty" / "scal_ustawienia.py")
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)

WZOR = json.loads((CENTRALA / "wzor" / ".claude" / "settings.json").read_text(encoding="utf-8"))
PYTANIA = json.loads((CENTRALA / "skrypty" / "ustawienia-bez-izolacji.json").read_text(encoding="utf-8"))
SWOBODNIE = json.loads((CENTRALA / "skrypty" / "ustawienia-swobodnie.json").read_text(encoding="utf-8"))
ISTNIEJACE = {"./narzedzia"}  # jak w ./zabezpiecz-projekt: sprawdza tylko ./zbuduj i ./narzedzia


def izolacja(projekt):
    return S.scal(WZOR, copy.deepcopy(projekt) if projekt is not None else None, "./.githooks", ISTNIEJACE)


def zmienna(out, nazwa):
    return next(w for w in out["sandbox"]["credentials"]["envVars"] if w["name"] == nazwa)


class Izolacja(unittest.TestCase):
    def test_konflikt_wartosci_wygrywa_wzor_z_raportem(self):
        projekt = {
            "permissions": {"blockReadsOutsideWorkingDirectories": False, "deny": ["Read(./.env)"],
                            "defaultMode": "bypassPermissions"},
            "sandbox": {"enabled": False, "failIfUnavailable": False,
                        "credentials": {"envVars": [{"name": "GITHUB_TOKEN", "mode": "allow"},
                                                    {"name": "WLASNA", "mode": "allow"}]}},
        }
        out, raport = izolacja(projekt)
        self.assertIs(out["permissions"]["blockReadsOutsideWorkingDirectories"], True)
        self.assertEqual(out["permissions"]["disableBypassPermissionsMode"], "disable")
        self.assertNotIn("defaultMode", out["permissions"])
        self.assertIs(out["sandbox"]["enabled"], True)
        self.assertIs(out["sandbox"]["failIfUnavailable"], True)
        self.assertEqual(zmienna(out, "GITHUB_TOKEN")["mode"], "deny")
        self.assertEqual(zmienna(out, "WLASNA")["mode"], "allow", "zmienna spoza wzoru zostaje")
        self.assertEqual(out["permissions"]["deny"][0], "Read(./.env)", "własne odmowy zostają na początku")
        tekst = "\n".join(raport)
        for slowo in ("bypassPermissions", "sandbox.enabled", "sandbox.failIfUnavailable", "GITHUB_TOKEN"):
            self.assertIn(slowo, tekst)
        self.assertNotIn("WLASNA", tekst)

    def test_poluzowania_usuniete_z_raportem_wlasne_w_projekcie_zostaja(self):
        projekt = {
            "disableAllHooks": True,
            "enableAllProjectMcpServers": True,
            "sandbox": {
                "allowUnsandboxedCommands": True,
                "excludedCommands": ["docker *", "git merge *"],
                "filesystem": {"allowRead": ["./dane", "../inny", "/etc", "$HOME/x", "dane/../../wyjscie"],
                               "allowWrite": ["~/x", "./wynik"]},
                "network": {"allowUnixSockets": ["/run/docker.sock"], "allowAllUnixSockets": True,
                            "allowedDomains": ["*", "example.com"]},
            },
        }
        out, raport = izolacja(projekt)
        sb = out["sandbox"]
        self.assertNotIn("disableAllHooks", out)
        self.assertNotIn("enableAllProjectMcpServers", out)
        self.assertIs(sb["allowUnsandboxedCommands"], False)
        self.assertEqual(sb["excludedCommands"], WZOR["sandbox"]["excludedCommands"])
        self.assertEqual(sb["filesystem"]["allowRead"], WZOR["sandbox"]["filesystem"]["allowRead"] + ["./dane"])
        self.assertEqual(sb["filesystem"]["allowWrite"], ["./wynik"])
        self.assertNotIn("allowUnixSockets", sb["network"])
        self.assertNotIn("allowAllUnixSockets", sb["network"])
        self.assertNotIn("*", sb["network"]["allowedDomains"])
        self.assertEqual(sb["network"]["allowedDomains"][0], "example.com")
        tekst = "\n".join(raport)
        for slowo in ("disableAllHooks", "enableAllProjectMcpServers", "allowUnsandboxedCommands", "docker *",
                      "../inny", "/etc", "$HOME/x", "dane/../../wyjscie", "~/x", "allowUnixSockets",
                      "allowAllUnixSockets", '"*"'):
            self.assertIn(slowo, tekst)
        for slowo in ("./dane", "./wynik", "example.com", "git merge *", "~/.claude/skills"):
            self.assertNotIn(slowo, tekst, "rzeczy dozwolone nie trafiają do raportu")

    def test_stary_plik_bez_sandboksa_i_schematu(self):
        stary = {"model": "opus", "permissions": {"allow": ["Bash(npm test)"]},
                 "hooks": {"PostToolUse": [{"matcher": "Edit", "hooks": [{"type": "command", "command": "x"}]}]}}
        out, raport = izolacja(stary)
        self.assertEqual(next(iter(out)), "$schema")
        self.assertEqual(out["model"], "opus")
        self.assertEqual(out["permissions"]["allow"], ["Bash(npm test)"])
        self.assertIn("PostToolUse", out["hooks"])
        self.assertIn(S.HOOK, json.dumps(out["hooks"]["PreToolUse"]))
        self.assertEqual(out["sandbox"]["filesystem"]["denyWrite"], ["./narzedzia", "./.githooks"],
                         "chronione tylko istniejące ścieżki wzoru i folder hooków")
        self.assertEqual(raport, [], "dopisanie brakujących wpisów to nie poluzowanie")

    def test_stary_wyjatek_post_mortem_wskazuje_ogolny_skill(self):
        stary = {"sandbox": {"excludedCommands": ["python3 .claude/skills/post-mortem/scripts/session_digest.py *"]}}
        out, raport = izolacja(stary)
        self.assertEqual(out["sandbox"]["excludedCommands"], WZOR["sandbox"]["excludedCommands"])
        self.assertEqual(len(raport), 1)
        self.assertIn("~/.claude/skills", raport[0])

    def test_bez_pliku_projektu_wynik_wzoru_bez_raportu(self):
        out, raport = izolacja(None)
        self.assertEqual(raport, [])
        self.assertEqual(out["permissions"]["deny"], WZOR["permissions"]["deny"])

    def test_drugie_scalenie_niczego_nie_zmienia(self):
        raz, _ = izolacja({"sandbox": {"network": {"allowedDomains": ["*"]}}, "permissions": {"deny": ["X"]}})
        dwa, raport = izolacja(raz)
        self.assertEqual(dwa, raz)
        self.assertEqual(raport, [])
        self.assertEqual(json.dumps(dwa["hooks"]["PreToolUse"]).count(S.HOOK), 1)


class Poziom(unittest.TestCase):
    def poziom(self, projekt, szablon=PYTANIA, nazwa="pytania"):
        return S.zdejmij_izolacje(WZOR, szablon, copy.deepcopy(projekt), nazwa, "./.githooks")

    def test_z_izolacji_na_pytania_zostaja_wlasne_dodatki(self):
        po_izolacji, _ = izolacja({"model": "opus", "permissions": {"deny": ["Read(./tajne)"]}})
        out, raport = self.poziom(po_izolacji)
        self.assertNotIn("sandbox", out)
        for klucz in ("blockReadsOutsideWorkingDirectories", "disableBypassPermissionsMode"):
            self.assertNotIn(klucz, out["permissions"])
        self.assertEqual(out["permissions"]["deny"], ["Read(./tajne)"])
        self.assertEqual(out["model"], "opus")
        self.assertEqual(out["permissions"]["defaultMode"], "default")
        self.assertIn(S.HOOK, json.dumps(out["hooks"]["PreToolUse"]))
        self.assertTrue(any("sandbox" in z for z in raport))

    def test_konflikt_trybu_startowego(self):
        out, raport = self.poziom({"permissions": {"defaultMode": "acceptEdits"}})
        self.assertEqual(out["permissions"]["defaultMode"], "default")
        self.assertTrue(any("acceptEdits" in z for z in raport))

    def test_swobodnie_zdejmuje_tryb_i_wylaczenie_trybu_auto(self):
        out, raport = self.poziom({"permissions": {"defaultMode": "default", "disableAutoMode": "disable"}},
                                  SWOBODNIE, "swobodnie")
        self.assertNotIn("defaultMode", out["permissions"])
        self.assertNotIn("disableAutoMode", out["permissions"])
        self.assertEqual(len(raport), 2)

    def test_poluzowania_usuniete_takze_bez_izolacji(self):
        out, raport = self.poziom({"disableAllHooks": True, "enableAllProjectMcpServers": True})
        self.assertNotIn("disableAllHooks", out)
        self.assertNotIn("enableAllProjectMcpServers", out)
        self.assertEqual(len(raport), 2)


class Lokalne(unittest.TestCase):
    def test_ostrzezenia_o_ustawieniach_lokalnych(self):
        self.assertEqual(S.ostrzezenia_lokalne({}), [])
        uwagi = S.ostrzezenia_lokalne({"sandbox": {"enabled": False},
                                       "permissions": {"defaultMode": "bypassPermissions", "allow": ["Bash(*)"]}})
        self.assertEqual(len(uwagi), 3)


if __name__ == "__main__":
    unittest.main()
