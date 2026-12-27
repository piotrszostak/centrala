"""Audyt poziomu projektów: czy poziom wpływu Claude'a na komputer pasuje do tego, jak projekt naprawdę pracuje.

Podstawa: poziom i ustawienia projektu oraz rozmowy Claude Code z ~/.claude/projects/<folder projektu ze znakami
spoza liter i cyfr zamienionymi na „-”>/**/*.jsonl (także worktree projektu i subagenci) zmienione w ostatnich
OKNO_DNI dniach. Pliki czytane strumieniowo, tylko lokalnie; podsumowanie każdego pliku zostaje w PLIK_PAMIECI
(w centrali, poza gitem) i jest liczone od nowa tylko po zmianie pliku (czas i rozmiar).

Sygnały z rozmów: pytania o zgodę (permissionDecision.source „user_*”), blokady sandboksa (sandboxViolations,
„Operation not permitted” i „Read-only file system” poza projektem), prośby Claude'a o wyłączenie sandboksa
(dangerouslyDisableSandbox), ścieżki poza folderem projektu, domeny i programy spoza sandboksa w komendach.
Werdykt: za ciasny (dużo pytań, blokady sandboksa → wyjątek, kontener przy własnym kodzie), za luźny (poziom daje
więcej, niż projekt używa), w porządku albo za mało danych. Progi to założenia (docs/decyzje.md)."""
import hashlib
import json
import os
import re
import shlex
import threading
import time
import traceback
from pathlib import Path

import centrala as C
import miejsca as M
import poziom as P
import uprawnienia as U

PLIK_PAMIECI = ".edytor-audyt.json"  # w centrali, poza gitem
WERSJA_PAMIECI = 4  # zmiana sposobu liczenia podsumowań: wyższa wersja unieważnia pamięć

# Progi (założenia, docs/decyzje.md).
OKNO_DNI = 30  # rozmowy zmienione w tylu ostatnich dniach
MIN_ROZMOW = 3  # mniej rozmów z użyciem narzędzi: za mało danych
MIN_NARZEDZI = 50  # mniej użyć narzędzi łącznie: za mało danych
PROG_PYTAN = 10  # tyle pytań o zgodę w oknie to „dużo”…
PROG_PYTAN_NA_ROZMOWE = 1.0  # …o ile wypada co najmniej tyle na rozmowę
PROG_BLOKAD = 2  # tyle blokad tej samej domeny, programu albo folderu uzasadnia wyjątek
# Tyle domen zablokowanych w jednej komendzie to obchodzenie listy serwerów (np. lustra pakietów): przy następnej
# próbie będą inne, więc audyt nie proponuje ich jako wyjątków.
PROG_ROZPROSZENIA = 5
PROBKA_KOMMITOW = 500  # kontener: tyle ostatnich commitów sprawdza „własny kod”
MIN_KOMMITOW = 10  # kontener z własnym kodem i mniejszą liczbą commitów: za mało danych

NIE_PYTANIA = {"AskUserQuestion", "ExitPlanMode", "EnterPlanMode"}  # pytania Claude'a do Ciebie, nie o zgodę
NARZEDZIA_PLIKOW = {"Read": "file_path", "Edit": "file_path", "Write": "file_path", "MultiEdit": "file_path",
                    "NotebookEdit": "notebook_path", "Glob": "path", "Grep": "path"}
# Programy, które w sandboksie nie działają (kontenery, urządzenia, usługi systemu): w izolacji potrzebują wyjątku.
PROGRAMY_POZA = {"podman", "docker", "adb", "fastboot", "systemctl", "busctl", "systemd-run", "journalctl",
                 "flatpak", "sudo", "pkexec", "xdg-open", "notify-send", "gdbus", "dbus-send"}
# Programy z podkomendą (systemctl list-unit-files, sudo pacman): wyjątek obejmuje tylko zablokowaną podkomendę,
# bo cały program poza sandboksem (np. systemctl stop) to znacznie więcej, niż projekt potrzebował.
Z_PODKOMENDA = {"podman", "docker", "adb", "fastboot", "systemctl", "busctl", "flatpak", "gdbus", "sudo", "pkexec"}
# Komendy plikowe: ich „Operation not permitted” to zablokowany plik, nie program do wyjątku.
PLIKOWE = {"rm", "cp", "mv", "touch", "mkdir", "rmdir", "ln", "chmod", "chown", "sed", "cat", "tee", "git", "echo",
           "printf", "install", "truncate", "unlink", "python3", "python", "node", "bash", "sh"}
POMIJANE = {"cd", "export", "set", "source", ".", "true", "false", "exit", "unset", "local", "read", "wait",
            "then", "do", "done", "else", "fi", "esac", "{", "}", "(", ")", "!", "time", "env", "nohup", "exec"}
# Folderów domowych z kluczami i ustawieniami Claude'a audyt nie proponuje otwierać.
WRAZLIWE = (".claude", ".ssh", ".gnupg", ".aws", ".config/gh", ".config/Claude", ".password-store", ".local/share/keyrings")
POZA_DOMEM = ("/mnt", "/media", "/run/media", "/run/user")
# Domeny przykładowe i zastrzeżone (RFC 2606, RFC 6761): w komendach to przykłady albo próby blokady, nie potrzeba.
PRZYKLADOWE = ("example.com", "example.org", "example.net", ".example", ".test", ".invalid", ".localhost", "localhost")
# Rozmowa z /sprawdz-izolacje celowo uderza w blokady sandboksa: jej blokady nie liczą się jako potrzeby.
TEST_IZOLACJI = (b"<command-name>/sprawdz-izolacje<", b'"skill":"sprawdz-izolacje"')
_HOST = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}")


def _domena(host):
    """Prawdziwa nazwa domeny (nie adres IP, nie słowo z przykładu, nie domena przykładowa)."""
    return bool(_HOST.fullmatch(host)) and not any(host == p.lstrip(".") or host.endswith(p if p.startswith(".")
                                                                                         else "." + p) for p in PRZYKLADOWE)

_SEGMENT = re.compile(r"&&|\|\||[;|\n]|\$\(|`")
_PRZYPISANIE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_SCIEZKA = re.compile(r"""(?<![\w.:/~$-])((?:~|\$HOME|\$\{HOME\})(?=/|\s|$|["'])[^\s'"`|;&<>(){}$,]*"""
                      r"""|/(?:home|mnt|media|run/media|run/user)/[^\s'"`|;&<>(){}$,]*)""")
_URL = re.compile(r"\bhttps?://([A-Za-z0-9.-]+)")
_BLAD_PLIKU = re.compile(r"""['"`‘]([^'"`’\n]+)['"`’]:? *(Read-only file system|Operation not permitted)"""
                         r"""|(Read-only file system|Operation not permitted): *['"`‘]([^'"`’\n]+)""")

RESTART = "Zmiana działa dopiero po ponownym uruchomieniu Claude Code w tym projekcie."
NAPISY = {"za-ciasny": "za ciasny", "za-luzny": "za luźny", "w-porzadku": "w porządku", "do-przejrzenia": "do przejrzenia", "za-malo-danych": "za mało danych"}
# Co otwiera i co zamyka przejście na izolację (jedyny poziom, który audyt proponuje).
DO_IZOLACJI = {
    "pytania": {"otwiera": ["komendy w sandboksie idą bez pytania o zgodę"],
                "zamyka": ["czytanie i zapis poza folderem projektu, także przez komendy",
                           "sieć z komend poza npm, PyPI, crates.io i GitHubem (inne domeny – jako wyjątki)",
                           "programy, które nie działają w sandboksie (np. podman, adb) – jako wyjątki"]},
    "swobodnie": {"otwiera": ["nic nowego: komendy w sandboksie nadal idą bez pytania"],
                  "zamyka": ["czytanie i zapis poza folderem projektu, także przez komendy (zamiast oceny automatu)",
                             "sieć z komend poza npm, PyPI, crates.io i GitHubem (inne domeny – jako wyjątki)",
                             "programy, które nie działają w sandboksie (np. podman, adb) – jako wyjątki"]},
    "kontener": {"otwiera": ["praca także w aplikacji desktop, nie tylko w terminalu",
                             "narzędzia z komputera bez dopisywania ich do obrazu kontenera",
                             "czytanie skilli ogólnych z ~/.claude/skills"],
                 "zamyka": ["pełna sieć z komend: zostają npm, PyPI, crates.io i GitHub (inne – jako wyjątki)"]},
}


# --- pliki rozmów --------------------------------------------------------------------------------------

def nazwa_katalogu(tresc):
    """Folder rozmów projektu w ~/.claude/projects: ścieżka ze znakami spoza liter i cyfr zamienionymi na „-”."""
    return re.sub(r"[^A-Za-z0-9]", "-", str(tresc))


def katalogi_rozmow(dom, tresc):
    """Folder rozmów projektu i folderów jego worktree (<projekt>/.claude/worktrees/…)."""
    baza, nazwa = Path(dom) / ".claude" / "projects", nazwa_katalogu(tresc)
    try:
        inne = sorted(d for d in baza.iterdir() if d.name.startswith(nazwa + "--claude-worktrees-") and d.is_dir())
    except OSError:
        return []
    return [d for d in [baza / nazwa] if d.is_dir()] + inne


def pliki_rozmow(dom, tresc, teraz=None):
    """[(ścieżka, czas zmiany w ns, rozmiar, czy główna rozmowa)] zmienione w ostatnich OKNO_DNI dniach;
    główna rozmowa leży wprost w folderze, subagenci w <rozmowa>/subagents/."""
    granica = (time.time() if teraz is None else teraz) - OKNO_DNI * 86400
    wynik = []
    for katalog in katalogi_rozmow(dom, tresc):
        for plik in sorted(katalog.rglob("*.jsonl")):
            try:
                st = plik.stat()
            except OSError:
                continue
            if st.st_mtime >= granica:
                wynik.append((plik, st.st_mtime_ns, st.st_size, plik.parent == katalog))
    return wynik


# --- jeden plik rozmowy --------------------------------------------------------------------------------

def _puste():
    return {"narzedzia": 0, "pytania": 0, "przyklad_pytania": None, "komendy_pytan": {}, "domeny": {}, "programy": {}, "foldery": {},
            "poza": {"ile": 0, "przyklad": None}, "siec": {}, "wymagajace": {},
            "rozproszone": {"ile": 0, "domeny": 0, "przyklad": None}}


def _dolicz(slownik, klucz, przyklad=None, **inne):
    if isinstance(slownik.get(klucz), dict) or przyklad is not None or inne:
        w = slownik.setdefault(klucz, {"ile": 0, "przyklad": przyklad, **inne})
        w["ile"] += 1
    else:
        slownik[klucz] = slownik.get(klucz, 0) + 1


def programy_komendy(komenda):
    """Nazwy programów uruchamianych przez komendę powłoki (pierwsze słowo każdego członu, bez przypisań)."""
    wynik = []
    for czlon in _SEGMENT.split(komenda):
        try:
            slowa = shlex.split(czlon, comments=True)
        except ValueError:
            slowa = czlon.split()
        while slowa and (_PRZYPISANIE.match(slowa[0]) or slowa[0] in POMIJANE):
            slowa.pop(0)
        if slowa and re.fullmatch(r"[\w./+-]+", slowa[0]):
            wynik.append(os.path.basename(slowa[0]))
    return wynik


def _program_do_wyjatku(komenda):
    """Program (albo program z podkomendą, np. „systemctl list-unit-files”), dla którego wyjątek otworzy komendę."""
    programy = programy_komendy(komenda)
    program = next((p for p in programy if p in PROGRAMY_POZA), programy[0] if programy else None)
    if program not in Z_PODKOMENDA:
        return program
    for czlon in _SEGMENT.split(komenda):
        try:
            slowa = shlex.split(czlon, comments=True)
        except ValueError:
            slowa = czlon.split()
        nazwy = [os.path.basename(s) for s in slowa]
        if program in nazwy:  # słowa jak w komendzie (z opcjami przed podkomendą), bo wyjątek to jej początek
            dalej = slowa[nazwy.index(program):]
            i = next((i for i, s in enumerate(dalej) if i and not s.startswith("-")), None)
            if i is None or not all(re.fullmatch(r"[\w./=:@+-]+", s) for s in dalej[:i + 1]):
                return program
            return " ".join([program] + dalej[1:i + 1])
    return program


class _Granice:
    """Co jest „w projekcie” (albo dozwolone w izolacji), a co poza nim; ścieżki do pokazania w postaci ~/…"""

    def __init__(self, tresc, dom):
        self.dom = os.path.normpath(str(dom))
        self.wewnatrz = [os.path.normpath(str(tresc))]
        claude = os.path.join(self.dom, ".claude")
        self.wewnatrz += [os.path.join(claude, "skills"), os.path.join(claude, "plans"),
                          os.path.join(claude, "projects", nazwa_katalogu(tresc))]

    @staticmethod
    def _pod(sciezka, korzen):
        return sciezka == korzen or sciezka.startswith(korzen.rstrip("/") + "/")

    def rozwin(self, tekst):
        for dom in ("${HOME}", "$HOME", "~"):
            if tekst == dom or tekst.startswith(dom + "/"):
                return self.dom + tekst[len(dom):]
        return tekst

    def krotko(self, sciezka):
        return "~" + sciezka[len(self.dom):] if self._pod(sciezka, self.dom) else sciezka

    def poza(self, tekst):
        """Ścieżka spoza projektu w postaci do pokazania (~/…) albo None: w projekcie, dozwolona w izolacji,
        względna (folder projektu) albo systemowa (/usr, /tmp – czytelna także w sandboksie)."""
        tekst = self.rozwin(tekst.strip())
        if not tekst.startswith("/"):
            return None
        sciezka = os.path.normpath(tekst)
        if any(self._pod(sciezka, w) for w in self.wewnatrz):
            return None
        if self._pod(sciezka, self.dom) or any(self._pod(sciezka, k) for k in POZA_DOMEM):
            return self.krotko(sciezka)
        return None

    def folder_wyjatku(self, tekst):
        """Folder do wyjątku zapisu dla zablokowanej ścieżki: tylko poza projektem i poza miejscami wrażliwymi."""
        sciezka = self.poza(tekst)
        if sciezka is None or not sciezka.startswith("~/"):
            return None
        if any(self._pod(sciezka[2:], w) for w in WRAZLIWE):
            return None
        folder = os.path.dirname(sciezka)
        return folder if folder not in ("~", "") else None


def _tekst_wyniku(d):
    t = d.get("toolUseResult")
    if isinstance(t, str):
        return t
    if isinstance(t, dict):
        return f"{t.get('stdout') or ''}\n{t.get('stderr') or ''}"
    tresc = (d.get("message") or {}).get("content")
    if isinstance(tresc, list) and tresc and isinstance(tresc[0], dict):
        c = tresc[0].get("content")
        return c if isinstance(c, str) else json.dumps(c, ensure_ascii=False)
    return ""


def _wynik_narzedzia(d):
    tresc = (d.get("message") or {}).get("content")
    if isinstance(tresc, list):
        for c in tresc:
            if isinstance(c, dict) and c.get("type") == "tool_result":
                return c.get("tool_use_id"), bool(c.get("is_error"))
    return None, False


def _uzycie(s, granice, nazwa, wejscie):
    s["narzedzia"] += 1
    if nazwa in NARZEDZIA_PLIKOW:
        sciezka = wejscie.get(NARZEDZIA_PLIKOW[nazwa])
        poza = granice.poza(sciezka) if isinstance(sciezka, str) else None
        if poza:
            s["poza"]["ile"] += 1
            s["poza"]["przyklad"] = s["poza"]["przyklad"] or poza
        return
    if nazwa != "Bash" or not isinstance(wejscie.get("command"), str):
        return
    komenda = wejscie["command"]
    for dopasowanie in _SCIEZKA.finditer(komenda):
        poza = granice.poza(dopasowanie.group(1))
        if poza:
            s["poza"]["ile"] += 1
            s["poza"]["przyklad"] = s["poza"]["przyklad"] or poza
    for host in sorted({h.lower().rstrip(".") for h in _URL.findall(komenda)}):
        if _domena(host):
            _dolicz(s["siec"], host)
    for program in sorted(set(programy_komendy(komenda)) & PROGRAMY_POZA):
        _dolicz(s["wymagajace"], program)
    if wejscie.get("dangerouslyDisableSandbox"):
        program = _program_do_wyjatku(komenda)
        if program:
            _dolicz(s["programy"], program, _skrot(komenda), powod="prosba")


def _skrot(tekst, ile=80):
    tekst = " ".join(tekst.split())
    return tekst if len(tekst) <= ile else tekst[:ile - 1] + "…"


def _nazwa_pytania(nazwa, wejscie):
    """Czego dotyczyło pytanie o zgodę: program komendy (Bash) albo nazwa narzędzia (Edit, Write…)."""
    if nazwa == "Bash" and isinstance(wejscie.get("command"), str):
        return next(iter(programy_komendy(wejscie["command"])), "Bash")
    return nazwa or "?"


def _wynik(s, granice, d, uzycia):
    id_, blad = _wynik_narzedzia(d)
    nazwa, wejscie = uzycia.get(id_, (None, {}))
    decyzja = d.get("permissionDecision")
    if isinstance(decyzja, dict) and str(decyzja.get("source", "")).startswith("user") and nazwa not in NIE_PYTANIA:
        s["pytania"] += 1
        _dolicz(s["komendy_pytan"], _nazwa_pytania(nazwa, wejscie))
        if s["przyklad_pytania"] is None and nazwa:
            plik = wejscie.get("file_path")
            plik = granice.krotko(os.path.normpath(plik)) if isinstance(plik, str) and plik.startswith("/") else plik
            s["przyklad_pytania"] = _skrot(wejscie.get("command") or plik or nazwa)
    naruszenia = [n for n in d.get("sandboxViolations") or [] if isinstance(n, dict)]
    hosty = {str(n.get("host", "")).lower() for n in naruszenia if n.get("kind") == "network"}
    hosty = sorted(h for h in hosty if _domena(h))
    if len(hosty) >= PROG_ROZPROSZENIA:
        r = s["rozproszone"]
        r["ile"] += 1
        r["domeny"] = max(r["domeny"], len(hosty))
        r["przyklad"] = r["przyklad"] or _skrot(wejscie.get("command") or nazwa or "?")
    else:
        for host in hosty:
            _dolicz(s["domeny"], host)
    for naruszenie in naruszenia:
        if naruszenie.get("kind") == "network":
            continue
        if isinstance(naruszenie.get("path"), str):
            folder = granice.folder_wyjatku(naruszenie["path"])
            if folder:
                lista = "sandbox.filesystem.allowRead" if "read" in str(naruszenie.get("kind")) else "sandbox.filesystem.allowWrite"
                _dolicz(s["foldery"], folder, naruszenie["path"], lista=lista)
    if d.get("sandboxed") is not True or nazwa != "Bash":
        return
    tekst = _tekst_wyniku(d)
    if "Read-only file system" not in tekst and "Operation not permitted" not in tekst:
        return
    komenda = wejscie.get("command") or ""
    sciezki = [m.group(1) or m.group(4) for m in _BLAD_PLIKU.finditer(tekst)]
    if sciezki:
        for sciezka in dict.fromkeys(sciezki):
            folder = granice.folder_wyjatku(sciezka)
            if folder:
                _dolicz(s["foldery"], folder, _skrot(komenda), lista="sandbox.filesystem.allowWrite")
    elif blad and "Operation not permitted" in tekst:
        program = _program_do_wyjatku(komenda)
        if program and program not in PLIKOWE:
            _dolicz(s["programy"], program, _skrot(komenda), powod="blokada")


def przejrzyj_plik(sciezka, tresc, dom):
    """Podsumowanie jednego pliku rozmowy (słownik do zapisania w pamięci jako JSON)."""
    s, granice, uzycia, test_izolacji = _puste(), _Granice(tresc, dom), {}, False
    with open(sciezka, "rb") as f:
        for linia in f:
            test_izolacji = test_izolacji or any(z in linia for z in TEST_IZOLACJI)
            if linia.startswith(b'{"type":"api-request') or not (
                    b'"tool_use"' in linia or b'"permissionDecision"' in linia or b'"sandbox' in linia):
                continue
            try:
                d = json.loads(linia)
            except ValueError:
                continue
            if not isinstance(d, dict):
                continue
            if d.get("type") == "assistant":
                for c in (d.get("message") or {}).get("content") or []:
                    if isinstance(c, dict) and c.get("type") == "tool_use" and isinstance(c.get("input"), dict):
                        uzycia[c.get("id")] = (c.get("name"), c["input"])
                        _uzycie(s, granice, c.get("name"), c["input"])
            elif d.get("type") == "user":
                _wynik(s, granice, d, uzycia)
    if test_izolacji:  # celowe próby blokad (example.com, busctl…) to nie potrzeby projektu
        s["domeny"], s["programy"], s["foldery"], s["rozproszone"] = {}, {}, {}, _puste()["rozproszone"]
    return s


def _dodaj(wynik, s):
    for klucz in ("narzedzia", "pytania"):
        wynik[klucz] += s[klucz]
    wynik["przyklad_pytania"] = wynik["przyklad_pytania"] or s["przyklad_pytania"]
    wynik["poza"]["ile"] += s["poza"]["ile"]
    wynik["poza"]["przyklad"] = wynik["poza"]["przyklad"] or s["poza"]["przyklad"]
    if "rozproszone" in s:
        r, z = wynik["rozproszone"], s["rozproszone"]
        r["ile"] += z["ile"]
        r["domeny"] = max(r["domeny"], z["domeny"])
        r["przyklad"] = r["przyklad"] or z["przyklad"]
    for klucz in ("domeny", "siec", "wymagajace", "komendy_pytan"):  # stare podsumowania nie mają „komendy_pytan”
        for k, v in s.get(klucz, {}).items():
            wynik[klucz][k] = wynik[klucz].get(k, 0) + v
    for klucz in ("programy", "foldery"):
        for k, v in s[klucz].items():
            if k in wynik[klucz]:
                wynik[klucz][k]["ile"] += v["ile"]
            else:
                wynik[klucz][k] = dict(v)


def sygnaly(dom, tresc, pamiec=None, teraz=None):
    """Sygnały ze wszystkich rozmów projektu w oknie; pamiec: {klucz: {mtime, rozmiar, dane}} – pliki bez zmian
    nie są czytane od nowa, przeczytane dopisują się do pamięci."""
    wynik = {**_puste(), "rozmowy": 0}
    for plik, mtime, rozmiar, glowna in pliki_rozmow(dom, tresc, teraz):
        klucz = f"{tresc}\n{plik}"
        wpis = (pamiec or {}).get(klucz)
        if not (isinstance(wpis, dict) and wpis.get("mtime") == mtime and wpis.get("rozmiar") == rozmiar):
            try:
                wpis = {"mtime": mtime, "rozmiar": rozmiar, "dane": przejrzyj_plik(plik, tresc, dom)}
            except OSError:
                continue
            if pamiec is not None:
                pamiec[klucz] = wpis
        _dodaj(wynik, wpis["dane"])
        if glowna and wpis["dane"]["narzedzia"]:
            wynik["rozmowy"] += 1
    return wynik


# --- werdykt ---------------------------------------------------------------------------------------------

def _odmiana(n, jedna, kilka, wiele):
    if n == 1:
        return f"{n} {jedna}"
    return f"{n} {kilka if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else wiele}"


def _razy(n):
    return "1 raz" if n == 1 else f"{n} razy"


def _ustawienia(sciezka):
    try:
        d = json.loads(Path(sciezka).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def _lista(d, sciezka):
    for czesc in sciezka.split("."):
        d = d.get(czesc) if isinstance(d, dict) else None
    return [w for w in d if isinstance(w, str)] if isinstance(d, list) else []


def _domena_na_liscie(host, wzorce):
    return any(w == "*" or host == w or (w.startswith("*.") and host.endswith(w[1:])) for w in wzorce)


def _program_na_liscie(program, wpisy):
    """Czy wyjątek już obejmuje program (np. „systemctl list-unit-files”): ten sam wpis, wpis z „ *” dla niego
    albo dla samego programu, albo węższy wpis zaczynający się od niego."""
    sam = program.split()[0]
    return any(w in (program, f"{program} *", f"{sam} *") or w.startswith(program + " ") for w in wpisy)


def _folder_na_liscie(folder, wpisy):
    return any(folder == w.rstrip("/") or folder.startswith(w.rstrip("/") + "/") for w in wpisy)


def _wlasny_kod(repo):
    """(czy wszystkie ostatnie commity mają autora z user.email projektu, liczba sprawdzonych commitów)."""
    email = M._git(repo, "config", "user.email").stdout.strip()
    r = M._git(repo, "log", f"-n{PROBKA_KOMMITOW}", "--format=%ae")
    autorzy = r.stdout.split() if r.returncode == 0 else []
    return bool(email) and all(a == email for a in autorzy), len(autorzy)


def _naprawa_poziomu(obecny):
    zmiana = DO_IZOLACJI[obecny]
    return {"rodzaj": "poziom", "poziom": "izolacja", "nazwa": f"1. {P.NAZWY['izolacja']}",
            "otwiera": zmiana["otwiera"], "zamyka": zmiana["zamyka"]}


def _wyjatki(s, projekt):
    """Wyjątki izolacji uzasadnione blokadami (co najmniej PROG_BLOKAD razy), bez tych, które projekt już ma:
    (wpisy do naprawy, opisy dowodów)."""
    wpisy, dowody = [], []
    domeny, wykluczone = _lista(projekt, "sandbox.network.allowedDomains"), _lista(projekt, "sandbox.excludedCommands")
    for host, ile in sorted(s["domeny"].items(), key=lambda x: (-x[1], x[0])):
        if ile >= PROG_BLOKAD and not _domena_na_liscie(host, domeny):
            wpisy.append(("sandbox.network.allowedDomains", host))
            dowody.append(f"domena {host} zablokowana {_razy(ile)}")
    for program, w in sorted(s["programy"].items(), key=lambda x: (-x[1]["ile"], x[0])):
        if w["ile"] >= PROG_BLOKAD and not _program_na_liscie(program, wykluczone):
            wpisy.append(("sandbox.excludedCommands", f"{program} *"))
            co = "Claude prosił o wyłączenie sandboksa" if w.get("powod") == "prosba" else "komenda padła w sandboksie"
            dowody.append(f"{program}: {co} {_razy(w['ile'])} (np. „{w['przyklad']}”)")
    for folder, w in sorted(s["foldery"].items(), key=lambda x: (-x[1]["ile"], x[0])):
        if w["ile"] >= PROG_BLOKAD and not _folder_na_liscie(folder, _lista(projekt, w["lista"])):
            wpisy.append((w["lista"], folder))
            co = "odczyt" if w["lista"].endswith("allowRead") else "zapis"
            dowody.append(f"{co} w {folder} zablokowany {_razy(w['ile'])} (np. „{w['przyklad']}”)")
    return [{"lista": lista, "wpis": wpis, "opis": U.LISTY[lista][3](wpis)} for lista, wpis in wpisy], dowody


def _co_poza(s, wzor, projekt):
    """Opisy tego, czego izolacja (wzór z wyjątkami projektu) by nie przepuściła: ścieżki poza projektem, domeny
    i programy spoza sandboksa."""
    dozwolone = _lista(wzor, "sandbox.network.allowedDomains") + _lista(projekt, "sandbox.network.allowedDomains")
    wykluczone = _lista(wzor, "sandbox.excludedCommands") + _lista(projekt, "sandbox.excludedCommands")
    powody = []
    if s["poza"]["ile"]:
        powody.append(f"sięgały poza folder projektu {_razy(s['poza']['ile'])} (np. {s['poza']['przyklad']})")
    domeny = sorted(h for h in s["siec"] if not _domena_na_liscie(h, dozwolone))
    if domeny:
        powody.append("łączyły się z domenami spoza listy izolacji (" + ", ".join(domeny[:3])
                      + (f" i {len(domeny) - 3} innymi" if len(domeny) > 3 else "") + ")")
    programy = sorted(p for p in s["wymagajace"] if not _program_na_liscie(p, wykluczone))
    if programy:
        powody.append("uruchamiały programy spoza sandboksa (" + ", ".join(programy) + ")")
    return powody


def _odcisk(stan, naprawa):
    return hashlib.sha256(json.dumps([stan, naprawa], ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]


def ocen(centrala, miejsce, s):
    """Werdykt dla projektu: {stan, napis, powod, naprawa (None | poziom | wyjątki), odcisk, rozmowy, narzedzia}."""
    poziom, _ = P.poziom_projektu(miejsce.tresc)
    projekt = _ustawienia(Path(miejsce.tresc) / ".claude" / "settings.json")
    wzor = _ustawienia(P.plik_ustawien(centrala, "izolacja"))
    stan, powod, naprawa = "w-porzadku", "", None
    rozmowy = _odmiana(s["rozmowy"], "rozmowie", "rozmowach", "rozmowach")
    zakres = f"W {rozmowy} z {OKNO_DNI} dni ({_odmiana(s['narzedzia'], 'użycie', 'użycia', 'użyć')} narzędzi)"
    malo = s["rozmowy"] < MIN_ROZMOW or s["narzedzia"] < MIN_NARZEDZI
    if poziom == "kontener":
        wlasny, commity = _wlasny_kod(miejsce.repo)
        if wlasny and commity < MIN_KOMMITOW:
            stan = "za-malo-danych"
            powod = (f"Za mało historii do oceny: {_odmiana(commity, 'commit', 'commity', 'commitów')} "
                     f"(potrzeba co najmniej {MIN_KOMMITOW}). Kontener ma sens przy cudzym kodzie, "
                     "a w tym projekcie jeszcze go nie widać.")
        elif wlasny:
            stan, naprawa = "za-ciasny", _naprawa_poziomu("kontener")
            powod = (f"Kod projektu jest Twój: {_odmiana(commity, 'commit', 'commity', 'commitów')} z autorem jak "
                     "w ustawieniach gita projektu. Kontener odcina od komputera obcy kod, a tu nie ma czego odcinać; "
                     "za to działa tylko w terminalu i wymaga narzędzi w obrazie. Izolacja chroni resztę komputera "
                     "i działa także w aplikacji.")
        else:
            powod = ("Poziom pasuje: w kodzie projektu są commity innych autorów, a kontener odcina obcy kod "
                     "od reszty komputera.")
    elif malo:
        stan = "za-malo-danych"
        powod = (f"Za mało rozmów do oceny: {_odmiana(s['rozmowy'], 'rozmowa', 'rozmowy', 'rozmów')} z ostatnich "
                 f"{OKNO_DNI} dni, {_odmiana(s['narzedzia'], 'użycie', 'użycia', 'użyć')} narzędzi (potrzeba co "
                 f"najmniej {MIN_ROZMOW} rozmów i {MIN_NARZEDZI} użyć).")
    elif poziom == "izolacja":
        wpisy, dowody = _wyjatki(s, projekt)
        r = s["rozproszone"]
        rozproszone = (f" Osobno: komenda łączyła się naraz z wieloma serwerami (do {r['domeny']} domen) "
                       f"{_razy(r['ile'])} (np. „{r['przyklad']}”). Za następnym razem trafi na inne serwery, więc "
                       "wyjątki dla domen tego nie naprawią: sprawdź w projekcie, czy ta komenda musi sięgać do sieci."
                       ) if r["ile"] >= PROG_BLOKAD else ""
        if wpisy:
            stan, naprawa = "za-ciasny", {"rodzaj": "wyjatki", "wpisy": wpisy}
            powod = (f"{zakres} sandbox powtarzalnie blokował pracę: " + "; ".join(dowody)
                     + f". Wyjątek otworzy tylko to (próg: {_razy(PROG_BLOKAD)})." + rozproszone)
        elif rozproszone:
            stan, powod = "do-przejrzenia", zakres + rozproszone.replace(" Osobno: k", " k", 1)
        else:
            powod = (f"Poziom pasuje. {zakres} sandbox nie blokował powtarzalnie tej samej domeny, programu ani "
                     f"folderu (próg: {_razy(PROG_BLOKAD)}).")
    else:
        poza = _co_poza(s, wzor, projekt)
        dluga = s["pytania"] >= PROG_PYTAN and s["pytania"] >= PROG_PYTAN_NA_ROZMOWE * s["rozmowy"]
        przyklad = f" (np. „{s['przyklad_pytania']}”)" if s["przyklad_pytania"] else ""
        if poziom == "pytania" and dluga and not poza:
            stan, naprawa = "za-ciasny", _naprawa_poziomu(poziom)
            powod = (f"{zakres} Claude Code pytał o zgodę {_razy(s['pytania'])}{przyklad}, a projekt nie sięga "
                     "poza swój folder. W izolacji komendy w sandboksie idą bez pytania.")
        elif poza:
            powod = "Poziom pasuje: rozmowy " + "; ".join(poza) + ", a izolacja by to zablokowała."
            if dluga:
                top = sorted(s.get("komendy_pytan", {}).items(), key=lambda x: (-x[1], x[0]))[:3]
                najczestsze = f" Najczęściej: {', '.join(f'{k} ({n})' for k, n in top)}." if top else ""
                stan = "do-przejrzenia"
                powod += (f" Pytań o zgodę było {s['pytania']}{przyklad}.{najczestsze} Zmniejszy je lista dozwolonych "
                          "komend (/fewer-permission-prompts w projekcie), nie zmiana poziomu.")
        else:
            stan, naprawa = "za-luzny", _naprawa_poziomu(poziom)
            powod = (f"{zakres} Claude nie sięgał poza folder projektu, nie łączył się z domenami spoza listy "
                     "izolacji ani nie uruchamiał programów spoza sandboksa. Izolacja wystarczy i odetnie resztę "
                     "komputera.")
    return {"stan": stan, "napis": NAPISY[stan], "powod": powod, "naprawa": naprawa, "odcisk": _odcisk(stan, naprawa),
            "rozmowy": s["rozmowy"], "narzedzia": s["narzedzia"], "z_centrali": M.z_centrali(miejsce)}


# --- w edytorze: liczenie w tle, pamięć, API --------------------------------------------------------------

def _projekty(miejsca):
    return [m for m in miejsca if not m.wzor and not m.ogolne]


class Audyt:
    """Sygnały projektów liczone w tle (wątek) i zapamiętane w pliku; liczone od nowa, gdy zmieni się zestaw
    albo czas lub rozmiar plików rozmów któregoś projektu (w tym wypadnięcie pliku z okna)."""

    def __init__(self, centrala, dom, plik=None):
        self.centrala, self.dom = Path(centrala), Path(dom)
        self.plik = Path(plik) if plik else self.centrala / PLIK_PAMIECI
        self._blokada = threading.Lock()
        self._sygnaly, self._podpisy = {}, {}  # folder projektu → sygnały / podpis plików, z których policzone
        self._watek, self._gotowe = None, False

    def _podpis(self, tresc):
        return [(str(p), mtime, rozmiar) for p, mtime, rozmiar, _ in pliki_rozmow(self.dom, tresc)]

    def _pamiec(self):
        try:
            dane = json.loads(self.plik.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        if not isinstance(dane, dict) or dane.get("wersja") != WERSJA_PAMIECI or not isinstance(dane.get("pliki"), dict):
            return {}
        return dane["pliki"]

    def _zapisz_pamiec(self, pliki):
        try:
            tymczasowy = self.plik.with_name(self.plik.name + ".tmp")
            tymczasowy.write_text(json.dumps({"wersja": WERSJA_PAMIECI, "pliki": pliki}, ensure_ascii=False),
                                  encoding="utf-8")
            os.replace(tymczasowy, self.plik)
        except OSError:
            traceback.print_exc()  # bez pamięci następne liczenie przeczyta wszystko od nowa

    def przelicz(self, miejsca):
        """Liczy sygnały projektów w wątku wywołującego i zapisuje pamięć (tylko pliki, które są jeszcze w oknie)."""
        stara, nowa, sygnaly_, podpisy = self._pamiec(), {}, {}, {}
        for m in _projekty(miejsca):
            tresc = str(m.tresc)
            podpisy[tresc] = self._podpis(tresc)
            pamiec = {k: v for k, v in stara.items() if k.startswith(tresc + "\n")}
            sygnaly_[tresc] = sygnaly(self.dom, tresc, pamiec)
            nowa.update({k: pamiec[k] for k in (f"{tresc}\n{p}" for p, _, _ in podpisy[tresc]) if k in pamiec})
        # Bez zmian nie zapisuje; bez rozmów nie powstaje nawet pusty plik.
        if nowa != stara or (not nowa and self.plik.exists()):
            self._zapisz_pamiec(nowa)
        with self._blokada:
            self._sygnaly, self._podpisy, self._gotowe = sygnaly_, podpisy, True

    def _w_tle(self, miejsca):
        try:
            self.przelicz(miejsca)
        except Exception:  # błąd w tle nie zatrzymuje edytora; strona zostaje przy poprzednim wyniku
            traceback.print_exc()
            with self._blokada:
                self._gotowe = True

    def start(self, miejsca):
        with self._blokada:
            if self._watek and self._watek.is_alive():
                return
            self._watek = threading.Thread(target=self._w_tle, args=(list(miejsca),), daemon=True, name="audyt")
            self._watek.start()

    def czekaj(self, limit=None):
        if self._watek:
            self._watek.join(limit)

    def liczy(self):
        return bool(self._watek and self._watek.is_alive())

    def sygnaly_miejsca(self, m):
        with self._blokada:
            return self._sygnaly.get(str(m.tresc))

    def stan(self, miejsca):
        """(gotowe, liczy). Gdy rozmowy któregoś projektu zmieniły się od ostatniego liczenia, liczy od nowa w tle."""
        if not self.liczy():
            with self._blokada:
                podpisy, gotowe = dict(self._podpisy), self._gotowe
            if not gotowe or any(podpisy.get(str(m.tresc)) != self._podpis(str(m.tresc)) for m in _projekty(miejsca)):
                self.start(miejsca)
        with self._blokada:
            return self._gotowe, self.liczy()


def _klucz_pominiecia(m):
    return f"audyt|{m.id}"


def wyniki(edytor, miejsca):
    """{gotowe, liczy, projekty: {id: werdykt + pominiety}}; projekt bez policzonych sygnałów (np. dopiero dodany)
    pojawia się po następnym liczeniu."""
    gotowe, liczy = edytor.audyt.stan(miejsca)
    pominiete, projekty = C._pominiete(edytor.centrala), {}
    for m in _projekty(miejsca):
        s = edytor.audyt.sygnaly_miejsca(m)
        if s is not None:
            w = ocen(edytor.centrala, m, s)
            w["pominiety"] = pominiete.get(_klucz_pominiecia(m)) == w["odcisk"]
            projekty[m.id] = w
    return {"gotowe": gotowe, "liczy": liczy, "projekty": projekty}


def _aktualny(edytor, miejsca, dane):
    m = M.po_id(miejsca, dane.get("miejsce", ""))
    if m.wzor or m.ogolne:
        raise M.BladUzytkownika("Audyt poziomu dotyczy tylko projektów.")
    s = edytor.audyt.sygnaly_miejsca(m)
    if s is None:
        raise M.BladUzytkownika("Audyt tego projektu jeszcze się liczy. Odśwież za chwilę.")
    w = ocen(edytor.centrala, m, s)
    if w["odcisk"] != dane.get("odcisk"):
        raise M.BladUzytkownika("Wynik audytu zmienił się od wyświetlenia (nowe rozmowy albo ustawienia). "
                                "Odśwież stronę i sprawdź go jeszcze raz.")
    return m, w


def napraw(edytor, miejsca, dane):
    """Naprawa jednym kliknięciem: zmiana poziomu przez ./zabezpiecz-projekt (poziom.zmien, commit w projekcie)
    albo wyjątki izolacji w .claude/settings.json projektu (uprawnienia.plan, commit w projekcie)."""
    m, w = _aktualny(edytor, miejsca, dane)
    n = w["naprawa"]
    if not n:
        raise M.BladUzytkownika("Tu nie ma czego naprawiać: poziom pasuje.")
    if n["rodzaj"] == "poziom":
        wynik = P.zmien(edytor.centrala, m, {"poziom": n["poziom"], "znacznik": P._znacznik(m)}, edytor.dziennik)
        return {**wynik, "restart": RESTART}
    if edytor.dziennik.stan(m):
        raise M.BladUzytkownika("W tym projekcie są niezacommitowane zmiany z edytora: zacommituj je przyciskiem "
                                "na dole strony, potem dodaj wyjątek.")
    dziennik = M.Dziennik()  # osobny: commit obejmuje tylko wyjątki z audytu
    for wpis in n["wpisy"]:
        plan = U.plan(miejsca, m.id, "dodaj", {"lista": wpis["lista"], "wpis": wpis["wpis"]})
        M.zapisz(m, plan, M.znacznik(m, plan), dziennik)
    skrot, powod = M.zacommituj_albo_zostaw(m, dziennik)
    return {"commit": skrot, "powod": powod, "wpisy": n["wpisy"], "restart": RESTART}


def pomin(edytor, miejsca, dane):
    """„Pomiń”: werdykt znika z „Do zrobienia” do swojej zmiany (pamięć pominięć jak w kroku „1 Przejmij”)."""
    m, w = _aktualny(edytor, miejsca, dane)
    pom = C._pominiete(edytor.centrala)
    pom[_klucz_pominiecia(m)] = w["odcisk"]
    C._zapisz_pominiete(edytor.centrala, pom)
    return {"pominiete": m.id}


def obsluz(edytor, metoda, czesci, dane, miejsca):
    """API pod /api/audyt[/napraw|/pomin]. Zwraca (kod, obiekt JSON)."""
    if czesci == [] and metoda == "GET":
        return 200, wyniki(edytor, miejsca)
    if czesci in (["napraw"], ["pomin"]) and metoda == "POST":
        with edytor.blokada:
            return 200, (napraw if czesci == ["napraw"] else pomin)(edytor, miejsca, dane or {})
    return 404, {"blad": "Nie ma takiego adresu."}
