# Scala .claude/settings.json projektu z warstwą uprawnień wzoru; wywołuje go ./zabezpiecz-projekt.
"""Użycie: scal_ustawienia.py WZOR PROJEKT_JSON|- WYNIK FOLDER_HOOKOW ISTNIEJACE_SCIEZKI...
       scal_ustawienia.py --poziom POZIOM WZOR SZABLON PROJEKT_JSON|- WYNIK FOLDER_HOOKOW

Pierwsza postać nakłada izolację (WZOR to ustawienia izolacji). Druga ustawia poziom bez sandboksa
(pytania, swobodnie, kontener): zdejmuje wpisy izolacji z WZORU i dokłada SZABLON poziomu.

Wypisuje raport (po jednym zdaniu w linii) na standardowe wyjście. Kod 2: zepsuty JSON projektu.
"""
import copy
import json
import os
import sys

HOOK = "blokada-gita.js"
HOOK_ADB = "adb-poza-sandboksem.js"  # tylko izolacja: pilnuje wyjątku „adb *” z excludedCommands
# Wyjątki przewidziane przez centralę dla projektu z ./zbuduj (chronionym przez denyWrite); zostają, gdy już są.
KONTENER = ("./zbuduj *", "git commit *")


def unia(stare, nowe):
    wynik = list(stare)
    wynik += [x for x in nowe if x not in wynik]
    return wynik


def dodaj_hooki(pre, wzorcowe):
    """Dopisuje do PreToolUse hooki centrali, których projekt jeszcze nie ma."""
    for grupa in wzorcowe:
        for hook in grupa["hooks"]:
            if not any(nazwa in hook["command"] and nazwa in json.dumps(pre) for nazwa in (HOOK, HOOK_ADB)):
                pre.append({**grupa, "hooks": [copy.deepcopy(hook)]})


def zdejmij_hook(pre, nazwa):
    for grupa in pre:
        grupa["hooks"] = [h for h in grupa.get("hooks", []) if nazwa not in h.get("command", "")]
    pre[:] = [grupa for grupa in pre if grupa["hooks"]]


def poza_projektem(sciezka):
    if sciezka.startswith(("~", "/")) or "$" in sciezka:
        return True
    return os.path.normpath(sciezka).split(os.sep)[0] == ".."


def scal(wzor, projekt, folder_hookow, istniejace):
    raport = []
    zglos = raport.append if projekt is not None else (lambda _: None)
    out = copy.deepcopy(projekt if projekt is not None else wzor)

    perm = out.setdefault("permissions", {})
    for klucz in ("blockReadsOutsideWorkingDirectories", "blockWritesOutsideWorkingDirectories"):
        perm[klucz] = True
    perm["disableBypassPermissionsMode"] = "disable"
    if perm.get("defaultMode") == "bypassPermissions":
        del perm["defaultMode"]
        zglos("Usunięte permissions.defaultMode = bypassPermissions (tryb bez żadnych pytań).")
    for lista in ("deny", "ask"):
        perm[lista] = unia(perm.get(lista, []), wzor["permissions"][lista])

    for klucz, opis in (("enableAllProjectMcpServers", "serwery MCP z .mcp.json bez pytania"),
                        ("disableAllHooks", "wyłączało blokadę gita")):
        if out.pop(klucz, None):
            zglos(f"Usunięte {klucz} ({opis}).")

    sb = out.setdefault("sandbox", {})
    wsb = wzor["sandbox"]
    for klucz in ("enabled", "failIfUnavailable"):
        if sb.get(klucz) is False:
            zglos(f"sandbox.{klucz} zmienione z false na true.")
        sb[klucz] = True
    if sb.get("allowUnsandboxedCommands"):
        zglos("sandbox.allowUnsandboxedCommands zmienione na false (komendy nie wyjdą poza sandbox).")
    sb["allowUnsandboxedCommands"] = False
    sb.setdefault("autoAllowBashIfSandboxed", wsb["autoAllowBashIfSandboxed"])

    domyslne = wsb.get("excludedCommands", [])  # wzór: scalanie i sprzątanie gałęzi roboczych, adb
    kontener = KONTENER if "./zbuduj" in istniejace else ()  # Podman i bramka z kontenerem nie działają w sandboxie
    dozwolone = [k for k in sb.get("excludedCommands", []) if k in kontener or k in domyslne]
    dozwolone = unia(dozwolone, domyslne)
    for komenda in sb.get("excludedCommands", []):
        if "post-mortem/scripts/session_digest.py" in komenda:
            zglos(f"Usunięty wyjątek od sandboxa: {komenda} (/post-mortem jest w ~/.claude/skills "
                  "i działa w sandboxie, który czyta ~/.claude/projects).")
        elif komenda not in dozwolone:
            zglos(f"Usunięty wyjątek od sandboxa: {komenda} (działał poza sandboxem z pełnym dostępem; "
                  "dopisz go świadomie, jeśli jest potrzebny).")
    if dozwolone:
        sb["excludedCommands"] = list(dozwolone)
    else:
        sb.pop("excludedCommands", None)

    cred = sb.setdefault("credentials", {})
    zmienne = cred.setdefault("envVars", [])
    for wpis in zmienne:
        if any(w["name"] == wpis.get("name") for w in wsb["credentials"]["envVars"]) and wpis.get("mode") != "deny":
            zglos(f"Zmienna {wpis.get('name')} ukryta przed sandboxem (było: {wpis.get('mode')}).")
            wpis["mode"] = "deny"
    nazwy = {w.get("name") for w in zmienne}
    zmienne += [copy.deepcopy(w) for w in wsb["credentials"]["envVars"] if w["name"] not in nazwy]

    fs = sb.setdefault("filesystem", {})
    wfs = wsb["filesystem"]
    fs["denyRead"] = unia(fs.get("denyRead", []), wfs["denyRead"])
    chronione = [s for s in wfs["denyWrite"] if s in istniejace] + [folder_hookow]
    fs["denyWrite"] = unia(fs.get("denyWrite", []), chronione)
    for klucz in ("allowRead", "allowWrite"):
        zostaja = []
        for sciezka in fs.get(klucz, []):
            if poza_projektem(sciezka) and sciezka not in wfs.get(klucz, []):
                zglos(f"Usunięte sandbox.filesystem.{klucz}: {sciezka} (poza projektem).")
            else:
                zostaja.append(sciezka)
        if klucz == "allowRead":  # projekt oraz skille i rozmowy z ~/.claude (wzór)
            zostaja = unia(wfs["allowRead"], zostaja)
        if zostaja:
            fs[klucz] = zostaja
        else:
            fs.pop(klucz, None)

    net = sb.setdefault("network", {})
    for klucz in ("allowUnixSockets", "allowAllUnixSockets"):
        if net.pop(klucz, None):
            zglos(f"Usunięte sandbox.network.{klucz} (gniazda pozwalają uruchamiać programy poza sandboxem).")
    if "*" in net.get("allowedDomains", []):
        zglos('Usunięta domena "*" z sandbox.network.allowedDomains (cały internet bez pytania).')
    net["allowedDomains"] = unia([d for d in net.get("allowedDomains", []) if d != "*"],
                                 wsb["network"]["allowedDomains"])

    pre = out.setdefault("hooks", {}).setdefault("PreToolUse", [])
    dodaj_hooki(pre, wzor["hooks"]["PreToolUse"])

    if "$schema" not in out:
        out = {"$schema": wzor["$schema"], **out}
    return out, raport


def zdejmij_izolacje(wzor, szablon, projekt, poziom, folder_hookow):
    """Poziom bez sandboksa: wpisy izolacji znikają, własne dodatki projektu i blokada gita zostają."""
    raport = []
    zglos = raport.append if projekt is not None else (lambda _: None)
    out = copy.deepcopy(projekt if projekt is not None else szablon)

    if out.pop("sandbox", None) is not None:
        zglos("Usunięta sekcja sandbox (poziom bez sandboksa; poprzednia wersja w kopii obok).")
    perm = out.setdefault("permissions", {})
    for klucz in ("blockReadsOutsideWorkingDirectories", "blockWritesOutsideWorkingDirectories",
                  "disableBypassPermissionsMode"):
        if klucz not in szablon["permissions"] and perm.pop(klucz, None) is not None:
            zglos(f"Usunięte permissions.{klucz} (wpis izolacji).")
    for lista in ("deny", "ask"):
        z_szablonu = szablon["permissions"].get(lista, [])
        tylko_izolacja = [x for x in wzor["permissions"].get(lista, []) if x not in z_szablonu]
        zostaja = [x for x in perm.get(lista, []) if x not in tylko_izolacja]
        usuniete = len(perm.get(lista, [])) - len(zostaja)
        if usuniete:
            zglos(f"Usunięte wpisy izolacji z permissions.{lista}: {usuniete}.")
        wlasne = [f"Edit(/{folder_hookow[2:]}/**)"] if lista == "ask" and folder_hookow.startswith("./") \
            and folder_hookow not in ("./.githooks", "./.git/hooks") else []
        zostaja = unia(zostaja, z_szablonu + wlasne)
        if zostaja:
            perm[lista] = zostaja
        else:
            perm.pop(lista, None)

    tryb = szablon["permissions"].get("defaultMode")
    stary = perm.get("defaultMode")
    if tryb and stary != tryb:
        perm["defaultMode"] = tryb
        if stary:
            zglos(f"permissions.defaultMode zmienione z {stary} na {tryb} (Claude Code pyta o zgodę).")
    elif not tryb and stary:
        del perm["defaultMode"]
        zglos(f"Usunięte permissions.defaultMode = {stary} (tryb auto włącza Claude Code, "
              "a plik projektu nie może go ustawić).")
    if poziom == "swobodnie" and perm.pop("disableAutoMode", None) is not None:
        zglos("Usunięte permissions.disableAutoMode (wyłączało tryb auto).")

    for klucz, opis in (("enableAllProjectMcpServers", "serwery MCP z .mcp.json bez pytania"),
                        ("disableAllHooks", "wyłączało blokadę gita")):
        if out.pop(klucz, None):
            zglos(f"Usunięte {klucz} ({opis}).")
    out.setdefault("attribution", copy.deepcopy(szablon["attribution"]))

    pre = out.setdefault("hooks", {}).setdefault("PreToolUse", [])
    if HOOK_ADB in json.dumps(pre):
        zdejmij_hook(pre, HOOK_ADB)
        zglos("Usunięty hook adb-poza-sandboksem.js (bez sandboksa adb zawsze widzi telefon).")
    dodaj_hooki(pre, szablon["hooks"]["PreToolUse"])

    if "$schema" not in out:
        out = {"$schema": szablon["$schema"], **out}
    return out, raport


def wczytaj_projekt(sciezka_projektu):
    """Ustawienia projektu albo None dla „-”; przy zepsutym JSON kończy z kodem 2."""
    if sciezka_projektu == "-":
        return None
    try:
        with open(sciezka_projektu, encoding="utf-8") as plik:
            projekt = json.load(plik)
    except json.JSONDecodeError as blad:
        print(f"{sciezka_projektu} to niepoprawny JSON: {blad}", file=sys.stderr)
        raise SystemExit(2)
    if not isinstance(projekt, dict):
        print(f"{sciezka_projektu} nie zawiera obiektu JSON.", file=sys.stderr)
        raise SystemExit(2)
    return projekt


def zapisz(out, raport, wynik):
    with open(wynik, "w", encoding="utf-8") as plik:
        plik.write(zwiezle(out) + "\n")
    for linia in raport:
        print(linia)


def ostrzezenia_lokalne(lokalne):
    """Ustawienia lokalne (poza gitem) wygrywają z projektem poza zakazami: tylko je wskazujemy."""
    uwagi = []
    sb = lokalne.get("sandbox", {})
    if sb.get("enabled") is False or sb.get("allowUnsandboxedCommands") or sb.get("excludedCommands"):
        uwagi.append("sandbox (wyłączenie albo wyjątki)")
    if lokalne.get("permissions", {}).get("defaultMode") == "bypassPermissions":
        uwagi.append("tryb bypassPermissions")
    if lokalne.get("permissions", {}).get("allow"):
        uwagi.append("permissions.allow")
    return uwagi


def zwiezle(wartosc, wciecie=0):
    """JSON z krótkimi listami i obiektami w jednej linii, jak we wzorze."""
    jedna = json.dumps(wartosc, ensure_ascii=False, separators=(", ", ": "))
    if isinstance(wartosc, dict) and jedna != "{}":
        jedna = "{ " + jedna[1:-1] + " }"
    proste = not isinstance(wartosc, (dict, list)) or all(
        not isinstance(x, (dict, list)) for x in (wartosc.values() if isinstance(wartosc, dict) else wartosc))
    if len(jedna) + wciecie <= 100 and (proste or len(jedna) + wciecie <= 80 and isinstance(wartosc, list)):
        return jedna
    odstep = " " * (wciecie + 2)
    if isinstance(wartosc, dict):
        czesci = [f"{odstep}{json.dumps(k, ensure_ascii=False)}: {zwiezle(v, wciecie + 2)}" for k, v in wartosc.items()]
        return "{\n" + ",\n".join(czesci) + "\n" + " " * wciecie + "}"
    if isinstance(wartosc, list):
        czesci = [odstep + zwiezle(v, wciecie + 2) for v in wartosc]
        return "[\n" + ",\n".join(czesci) + "\n" + " " * wciecie + "]"
    return jedna


def main(argv):
    sciezka_wzoru, sciezka_projektu, wynik, folder_hookow, *istniejace = argv
    with open(sciezka_wzoru, encoding="utf-8") as plik:
        wzor = json.load(plik)
    projekt = wczytaj_projekt(sciezka_projektu)
    zapisz(*scal(wzor, projekt, folder_hookow, set(istniejace)), wynik)
    return 0


def main_poziom(argv):
    poziom, sciezka_wzoru, sciezka_szablonu, sciezka_projektu, wynik, folder_hookow = argv
    with open(sciezka_wzoru, encoding="utf-8") as plik:
        wzor = json.load(plik)
    with open(sciezka_szablonu, encoding="utf-8") as plik:
        szablon = json.load(plik)
    projekt = wczytaj_projekt(sciezka_projektu)
    zapisz(*zdejmij_izolacje(wzor, szablon, projekt, poziom, folder_hookow), wynik)
    return 0


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--lokalne":
        with open(sys.argv[2], encoding="utf-8") as plik:
            print(", ".join(ostrzezenia_lokalne(json.load(plik))))
        sys.exit(0)
    if len(sys.argv) >= 2 and sys.argv[1] == "--poziom":
        sys.exit(main_poziom(sys.argv[2:]))
    sys.exit(main(sys.argv[1:]))
