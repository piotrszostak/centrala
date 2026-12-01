# Scala .claude/settings.json projektu z warstwą uprawnień wzoru; wywołuje go ./zabezpiecz-projekt.
"""Użycie: scal_ustawienia.py WZOR PROJEKT_JSON|- WYNIK FOLDER_HOOKOW ISTNIEJACE_SCIEZKI...

Wypisuje raport (po jednym zdaniu w linii) na standardowe wyjście. Kod 2: zepsuty JSON projektu.
"""
import copy
import json
import os
import sys

HOOK = "blokada-gita.js"
# Wyjątki przewidziane przez starter dla projektu z ./zbuduj (chronionym przez denyWrite); zostają, gdy już są.
KONTENER = ("./zbuduj *", "git commit *")


def unia(stare, nowe):
    wynik = list(stare)
    wynik += [x for x in nowe if x not in wynik]
    return wynik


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
    if HOOK not in json.dumps(pre):
        pre += copy.deepcopy(wzor["hooks"]["PreToolUse"])

    if "$schema" not in out:
        out = {"$schema": wzor["$schema"], **out}
    return out, raport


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
    projekt = None
    if sciezka_projektu != "-":
        try:
            with open(sciezka_projektu, encoding="utf-8") as plik:
                projekt = json.load(plik)
        except json.JSONDecodeError as blad:
            print(f"{sciezka_projektu} to niepoprawny JSON: {blad}", file=sys.stderr)
            return 2
        if not isinstance(projekt, dict):
            print(f"{sciezka_projektu} nie zawiera obiektu JSON.", file=sys.stderr)
            return 2
    out, raport = scal(wzor, projekt, folder_hookow, set(istniejace))
    with open(wynik, "w", encoding="utf-8") as plik:
        plik.write(zwiezle(out) + "\n")
    for linia in raport:
        print(linia)
    return 0


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--lokalne":
        with open(sys.argv[2], encoding="utf-8") as plik:
            print(", ".join(ostrzezenia_lokalne(json.load(plik))))
        sys.exit(0)
    sys.exit(main(sys.argv[1:]))
