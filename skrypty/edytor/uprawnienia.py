"""Ustawienia izolacji (.claude/settings.json) w macierzy edytora: przełączniki, wpisy list i reszta do podglądu.
Ogólne: ~/.claude/settings.json (ta sama ścieżka względem folderu domowego); klucze spoza izolacji zostają przy zapisie."""
import copy
import importlib.util
import json
import re
from pathlib import Path

import poziom as P
from miejsca import BladUzytkownika, Plan, Zmiana, bez_znacznikow, po_id, przenies_tekst

NAZWA = "uprawnienia"
PLIK = ".claude/settings.json"
SCHEMAT = "https://json.schemastore.org/claude-code-settings.json"
UWAGA_OGOLNE = ("~/.claude/settings.json nie ma wersji w centrali: ./wgraj-ogolne tylko dopisuje w nim odczyt "
                "~/.claude/skills i ~/.claude/projects dla sandboxa (allowRead), a resztę zostawia, więc ta zmiana zostanie.")


def _wczytaj_scal():
    """Reguły i format ./zabezpiecz-projekt (skrypty/scal_ustawienia.py), bez dopisywania do sys.path."""
    sciezka = Path(__file__).resolve().parents[1] / "scal_ustawienia.py"
    spec = importlib.util.spec_from_file_location("scal_ustawienia", sciezka)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


SCAL = _wczytaj_scal()


def _ochrona(v):  # true chroni, brak = wyłączone
    return 0 if v is True else 1


def _otwiera(v):  # true otwiera, brak = wyłączone
    return 1 if v is True else 0


def _domyslnie_otwiera(v):  # brak = true (domyślne Claude Code)
    return 0 if v is False else 1


TRYBY = ["default", "acceptEdits", "plan", "auto", "dontAsk", "bypassPermissions"]

# klucz: (nazwa, opis, możliwe wartości, domyślnie, otwartość(wartość), zdanie o poluzowaniu)
PRZELACZNIKI = {
    "sandbox.enabled": (
        "Sandbox dla Basha", "komendy Basha w izolacji: bez plików spoza projektu i sieci spoza listy",
        [True, False], "wyłączony", _ochrona, "wyłączenie sandboxa: komendy Basha mają dostęp do całego systemu"),
    "permissions.defaultMode": (
        "Tryb uprawnień na start", "tryb bez pytań (bypass) wyłącza wszystkie pytania; plan tylko planuje",
        TRYBY, "default (pyta o zgodę)", lambda v: 1 if v == "bypassPermissions" else 0,
        "tryb bez żadnych pytań: każda akcja Claude'a bez Twojej zgody, sieć sandboxa bez pytania"),
    "permissions.disableBypassPermissionsMode": (
        "Zakaz trybu bez pytań", "„disable” blokuje tryb bez pytań, który przepuszczałby każdą domenę",
        ["disable"], "tryb bez pytań dostępny", lambda v: 0 if v == "disable" else 1,
        "tryb bez pytań (bypassPermissions) znów do włączenia: wtedy żadnych pytań, także o sieć"),
    "permissions.blockReadsOutsideWorkingDirectories": (
        "Odczyt tylko w projekcie", "Claude nie czyta plików poza folderem projektu",
        [True, False], "wyłączone", _ochrona, "Claude będzie mógł czytać pliki poza folderem projektu"),
    "permissions.blockWritesOutsideWorkingDirectories": (
        "Zapis tylko w projekcie", "Claude nie zmienia plików poza folderem projektu",
        [True, False], "wyłączone", _ochrona, "Claude będzie mógł zmieniać pliki poza folderem projektu"),
    "sandbox.failIfUnavailable": (
        "Bez sandboxa nie ruszaj", "gdy sandbox nie wystartuje, komendy nie pójdą bez niego",
        [True, False], "wyłączone", _ochrona, "gdy sandbox nie wystartuje, komendy pójdą bez izolacji"),
    "sandbox.allowUnsandboxedCommands": (
        "Komendy poza sandboxem", "true (domyślnie): Claude może poprosić o komendę bez sandboxa",
        [True, False], "true", _domyslnie_otwiera,
        "Claude będzie mógł uruchomić komendę poza sandboxem, z pełnym dostępem do komputera (po pytaniu)"),
    "sandbox.autoAllowBashIfSandboxed": (
        "Bash w sandboxie bez pytania", "komendy w sandboxie nie pytają o zgodę (domyślnie true)",
        [True, False], "true", _domyslnie_otwiera, "komendy Basha w sandboxie będą działać bez pytania"),
    "enableAllProjectMcpServers": (
        "Serwery MCP z .mcp.json bez pytania", "true uruchamia każdy serwer z pliku projektu bez zgody",
        [True, False], "false", _otwiera, "serwery MCP z .mcp.json ruszą bez pytania (kod spoza sandboxa)"),
    "disableAllHooks": (
        "Wyłączenie hooków", "true wyłącza wszystkie hooki, także blokadę gita",
        [True, False], "false", _otwiera, "wyłączenie wszystkich hooków, także blokady groźnych komend gita"),
    "sandbox.network.allowAllUnixSockets": (
        "Wszystkie gniazda Unix", "true: z sandboxa do każdego gniazda (np. Docker, pulpit)",
        [True, False], "false", _otwiera,
        "wszystkie gniazda Unix dostępne z sandboxa: przez nie da się uruchamiać programy poza sandboxem"),
}

ENV = "sandbox.credentials.envVars"
HOOKI = "hooks.PreToolUse"


def _zdanie_domeny(w):
    if w == "*":
        return "każda domena bez pytania: pliki projektu mogą wyjść do całego internetu"
    return f"domena {w} bez pytania: pliki projektu mogą tam wyjść"


def _zdanie_hooka(w):
    if "blokada-gita" in w:
        return "zniknie blokada groźnych komend gita (hook przed każdym narzędziem)"
    return f"hook `{w}` przestanie sprawdzać narzędzia przed użyciem"


def _poza(w, tekst):
    return tekst + (" (poza projektem)" if SCAL.poza_projektem(w) else "")


# lista: (zakaz = wpis zaostrza / otwarcie = wpis luzuje, nazwa wpisu, opis listy, zdanie o poluzowaniu)
LISTY = {
    "permissions.deny": ("zakaz", "Zakaz narzędzia", "narzędzie niedostępne dla Claude'a",
                         lambda w: f"narzędzie `{w}` przestanie być zakazane"),
    "permissions.ask": ("zakaz", "Za zgodą", "Claude zawsze pyta przed użyciem",
                        lambda w: f"`{w}` przestanie zawsze pytać o zgodę"),
    "permissions.allow": ("otwarcie", "Bez pytania", "Claude używa bez pytania o zgodę",
                          lambda w: f"`{w}` będzie działać bez pytania o zgodę"),
    "permissions.additionalDirectories": ("otwarcie", "Dodatkowy folder", "Claude pracuje też w tym folderze",
                                          lambda w: f"Claude dostanie dostęp do folderu {w}"),
    HOOKI: ("zakaz", "Hook przed narzędziem", "komenda sprawdzająca każde użycie narzędzia", _zdanie_hooka),
    "sandbox.excludedCommands": (
        "otwarcie", "Poza sandboxem", "komenda działa bez sandboxa, z pełnym dostępem do komputera",
        lambda w: f"komenda `{w}` będzie działać poza sandboxem z pełnym dostępem do komputera"),
    ENV: ("zakaz", "Ukryta zmienna", "zmienna (token, klucz) niewidoczna dla komend w sandboxie",
          lambda w: f"zmienna {w} (np. token) będzie widoczna dla komend w sandboxie"),
    "sandbox.filesystem.denyRead": ("zakaz", "Zakaz odczytu", "komendy w sandboxie nie czytają tego miejsca",
                                    lambda w: f"komendy w sandboxie będą mogły czytać {w}"),
    "sandbox.filesystem.denyWrite": ("zakaz", "Zakaz zapisu", "komendy w sandboxie nie zmieniają tego miejsca",
                                     lambda w: f"komendy w sandboxie będą mogły zmieniać {w}"),
    "sandbox.filesystem.allowRead": ("otwarcie", "Odczyt dozwolony", "wyjątek od zakazów odczytu",
                                     lambda w: _poza(w, f"komendy w sandboxie będą mogły czytać {w}")),
    "sandbox.filesystem.allowWrite": ("otwarcie", "Zapis dozwolony", "komendy w sandboxie mogą tu zapisywać",
                                      lambda w: _poza(w, f"komendy w sandboxie będą mogły zapisywać w {w}")),
    "sandbox.network.allowedDomains": ("otwarcie", "Domena bez pytania",
                                       "sieć z sandboxa do tej domeny bez pytania", _zdanie_domeny),
    "sandbox.network.allowUnixSockets": (
        "otwarcie", "Gniazdo Unix", "gniazdo dostępne z sandboxa",
        lambda w: f"gniazdo {w} dostępne z sandboxa: przez nie da się uruchamiać programy poza sandboxem"),
}

OPISY = {
    "mcp__terminal__*": "panel terminala (pełny dostęp do komputera)",
    "mcp__claude-in-chrome__*": "Chrome z Twoimi kontami",
    "mcp__computer-use__*": "sterowanie pulpitem",
    "mcp__remote-devices__*": "urządzenia zdalne",
    "mcp__ccd_directory__change_directory": "zmiana folderu sesji",
    "mcp__ccd_directory__request_directory": "dostęp do innego folderu",
    "SendMessage": "wiadomość do innej sesji",
    "mcp__ccd_session__start_session": "start nowej sesji (każdej, także karty)",
    "mcp__ccd_session__start_session(cwd:*)": "start sesji w innym folderze",
    "mcp__ccd_session__start_session(target:cloud)": "start sesji w chmurze",
    "mcp__ccd_session__start_session(target:ssh)": "start sesji przez SSH",
    "mcp__ccd_session__start_session(host:*)": "start sesji na innym komputerze",
    "mcp__ccd_session__start_session(preset:*)": "start sesji w zapisanym środowisku",
    "mcp__ccd_session__start_session(environment:*)": "start sesji w środowisku chmury",
    "mcp__ccd_session__start_session(repository:*)": "start sesji w innym repozytorium",
    "mcp__ccd_session__hand_off_to_session": "przekazanie pracy do innej sesji",
    "mcp__ccd_session__move_to_cloud": "przeniesienie sesji do chmury",
    "mcp__ccd_session_mgmt__*": "zarządzanie sesjami (całe, ze zmianą modelu)",
    "mcp__ccd_session_mgmt__archive_session": "archiwizacja sesji",
    "mcp__ccd_session_mgmt__clear_session": "wyczyszczenie rozmowy sesji",
    "mcp__ccd_session_mgmt__delete_session": "usunięcie sesji",
    "mcp__ccd_session_mgmt__detach_session": "odłączenie sesji od nadrzędnej",
    "mcp__ccd_session_mgmt__export_transcript": "eksport zapisu rozmowy",
    "mcp__ccd_session_mgmt__get_session": "odczyt danych sesji",
    "mcp__ccd_session_mgmt__get_usage": "odczyt zużycia",
    "mcp__ccd_session_mgmt__list_events": "odczyt przebiegu innej sesji",
    "mcp__ccd_session_mgmt__list_sessions": "lista sesji",
    "mcp__ccd_session_mgmt__search_session_transcripts": "szukanie w zapisach rozmów",
    "mcp__ccd_session_mgmt__send_message": "wiadomość do sesji",
    "mcp__ccd_session_mgmt__set_remote_control": "zdalne sterowanie sesją",
    "mcp__ccd_session_mgmt__set_session_fast_mode": "tryb szybki sesji (droższy)",
    "mcp__ccd_session_mgmt__set_session_output_style": "styl odpowiedzi sesji",
    "mcp__ccd_session_mgmt__set_session_permission_mode": "zmiana trybu uprawnień sesji",
    "mcp__ccd_session_mgmt__set_session_title": "zmiana nazwy sesji",
    "mcp__ccd_session_mgmt__stop_session": "zatrzymanie sesji",
    "mcp__ccd_session_mgmt__unarchive_session": "przywrócenie sesji z archiwum",
    "mcp__scheduled-tasks__*": "zadania cykliczne",
    "mcp__Claude_Browser__find": "szukanie na stronie w panelu podglądu",
    "mcp__Claude_Browser__read_console_messages": "odczyt konsoli panelu podglądu",
    "mcp__Claude_Browser__tabs_context": "lista kart panelu podglądu",
    "mcp__Claude_Browser__preview_logs": "odczyt logów serwera podglądu",
    "mcp__claude-artifacts__get_artifact": "odczyt danych artefaktu",
    "mcp__claude-artifacts__read_artifact": "odczyt treści artefaktu",
    "*": "cały internet",
}

# Rozpoznawane klucze w każdym obiekcie; reszta to wiersze „inne: …” (tylko podgląd).
ZNANE = {
    (): {"$schema", "permissions", "sandbox", "hooks", "enableAllProjectMcpServers", "disableAllHooks"},
    ("permissions",): {"deny", "ask", "allow", "additionalDirectories", "defaultMode",
                       "blockReadsOutsideWorkingDirectories", "blockWritesOutsideWorkingDirectories",
                       "disableBypassPermissionsMode"},
    ("sandbox",): {"enabled", "failIfUnavailable", "autoAllowBashIfSandboxed", "allowUnsandboxedCommands",
                   "excludedCommands", "credentials", "filesystem", "network"},
    ("sandbox", "credentials"): {"envVars"},
    ("sandbox", "filesystem"): {"denyRead", "denyWrite", "allowRead", "allowWrite"},
    ("sandbox", "network"): {"allowedDomains", "allowUnixSockets", "allowAllUnixSockets"},
    ("hooks",): {"PreToolUse"},
}


# --- odczyt -----------------------------------------------------------------------------------

def _wczytaj(m):
    """(ustawienia, błąd): brak pliku to pusty obiekt; zepsuty JSON to komunikat błędu."""
    tekst = m.czytaj(PLIK)
    if tekst is None:
        return {}, None
    try:
        d = json.loads(tekst)
    except json.JSONDecodeError as blad:
        return None, f"{PLIK} w „{m.nazwa}” to niepoprawny JSON ({blad}). Popraw plik ręcznie."
    if not isinstance(d, dict):
        return None, f"{PLIK} w „{m.nazwa}” nie zawiera obiektu JSON. Popraw plik ręcznie."
    return d, None


def _pobierz(d, sciezka):
    for k in sciezka.split("."):
        if not isinstance(d, dict) or k not in d:
            return None
        d = d[k]
    return d


def _przenies(obj, z, do):
    if isinstance(obj, str):
        return przenies_tekst(obj, z, do)
    if isinstance(obj, list):
        return [_przenies(x, z, do) for x in obj]
    if isinstance(obj, dict):
        return {k: _przenies(v, z, do) for k, v in obj.items()}
    return obj


def _klucz_hooka(h):
    c = h.get("command")
    return c if isinstance(c, str) else json.dumps(h, sort_keys=True, ensure_ascii=False)


def _elementy(d, lista):
    """[(klucz, wartość do porównania)] wpisów listy w ustawieniach."""
    v = _pobierz(d, lista)
    if not isinstance(v, list):
        return []
    if lista == HOOKI:
        wynik = []
        for g in v:
            if isinstance(g, dict) and isinstance(g.get("hooks"), list):
                wynik += [(_klucz_hooka(h), {"matcher": g.get("matcher"), "hook": h})
                          for h in g["hooks"] if isinstance(h, dict)]
        return wynik
    if lista == ENV:
        return [(e["name"], e.get("mode")) for e in v if isinstance(e, dict) and isinstance(e.get("name"), str)]
    return [(e, e) for e in v if isinstance(e, str)]


def _mapa(lista, m, d, wzor, wd):
    """Klucz wiersza → (klucz w miejscu, wartość). Wpis projektu równy wpisowi wzoru po znacznikach trafia do jego wiersza."""
    przod = {} if m.wzor else {przenies_tekst(k, wzor, m): k for k, _ in _elementy(wd, lista)}
    return {przod.get(k, k): (k, v) for k, v in _elementy(d, lista)}


def _inne(d, sciezka=()):
    wynik = []
    for k, v in d.items():
        p = sciezka + (k,)
        if p == ("$schema",):
            continue
        if k not in ZNANE[sciezka]:
            wynik.append(".".join(p))
        elif p in ZNANE:
            wynik += _inne(v, p) if isinstance(v, dict) else [".".join(p)]
        elif ".".join(p) in LISTY and not isinstance(v, list):
            wynik.append(".".join(p))
    return wynik


def _lista_tekstow(d, sciezka):
    v = _pobierz(d, sciezka)
    return [x for x in v if isinstance(x, str)] if isinstance(v, list) else []


def _rdzen(sciezka):
    """Ścieżka bez końcowych /** i /: „~/.claude/sessions/**” → „~/.claude/sessions”."""
    while sciezka.endswith(("/**", "/*", "/")) and sciezka not in ("~/", "/"):
        sciezka = sciezka.rsplit("/", 1)[0] if not sciezka.endswith("/") else sciezka[:-1]
    return sciezka


class _Stan:
    """Ustawienia wszystkich miejsc wczytane raz na zapytanie."""

    def __init__(self, miejsca):
        self.miejsca = miejsca
        self.wzor = miejsca[0]
        self.dane, self.bledy = {}, {}
        for m in miejsca:
            self.dane[m.id], blad = _wczytaj(m)
            if blad:
                self.bledy[m.id] = blad
        self.wd = self.dane[self.wzor.id] or {}
        self._poziomy = {}  # id miejsca → (poziom bez sandboksa albo None, ustawienia odniesienia)

    def odniesienie(self, m):
        """Projekt na poziomie 2–4 porównujemy z plikiem ustawień poziomu (zabezpiecz-projekt scala go klucz
        po kluczu, więc zamierzone różnice nie są poluzowaniami); izolację, wzór i ogólne – ze wzorem."""
        if m.wzor or m.ogolne:
            return None, self.wd
        if m.id not in self._poziomy:
            poziom, ustawienia = P.poziom_projektu(m.tresc)[0], self.wd
            if poziom != "izolacja":
                try:
                    ustawienia = json.loads(P.plik_ustawien(self.wzor.repo, poziom).read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    poziom, ustawienia = None, self.wd  # centrala bez pliku poziomu: jak dotąd, ze wzorem
            self._poziomy[m.id] = (poziom if poziom != "izolacja" else None, ustawienia)
        return self._poziomy[m.id]

    def wartosci(self, id_, m, d=None):
        """(wartość w miejscu, wartość wzoru przeniesiona do miejsca, otwartość, klucz w miejscu) dla wiersza."""
        d = self.dane[m.id] if d is None else d
        odn = self.odniesienie(m)[1]
        if id_ in PRZELACZNIKI:
            otw = PRZELACZNIKI[id_][4]
            return _pobierz(d, id_), _przenies(_pobierz(odn, id_), self.wzor, m), otw, None
        rodzaj, klucz = id_.split("|", 1)
        if rodzaj == "inne":
            return _pobierz(d, klucz), _przenies(_pobierz(odn, klucz), self.wzor, m), lambda v: 0, None
        if rodzaj not in LISTY:
            raise BladUzytkownika(f"Nie znam ustawienia „{id_}”.")
        w = _mapa(rodzaj, self.wzor, odn, self.wzor, self.wd).get(klucz)
        u = _mapa(rodzaj, m, d, self.wzor, self.wd).get(klucz)
        if rodzaj == ENV:
            otw = lambda v: 0 if v == "deny" else 1  # noqa: E731
        elif LISTY[rodzaj][0] == "zakaz":
            otw = lambda v: 0 if v is not None else 1  # noqa: E731
        else:
            otw = lambda v: 1 if v is not None else 0  # noqa: E731
        w_val = _przenies(w[1], self.wzor, m) if w else None
        return (u[1] if u else None), w_val, otw, (u[0] if u else None)

    def pokryty(self, id_, d):
        """Brakujący zakaz Read(~/…) objęty blokadą odczytu poza projektem i sandboxa dla całego ~/, jeśli żaden
        wyjątek odczytu (projektu ani ogólny) nie otwiera ścieżki pod nim ani nad nim."""
        r = re.fullmatch(r"permissions\.deny\|Read\((~/[^)]*)\)", id_)
        if not r or _pobierz(d, "permissions.blockReadsOutsideWorkingDirectories") is not True \
                or _pobierz(d, "permissions.additionalDirectories"):
            return False
        if not {"~", "~/"} & set(_lista_tekstow(d, "sandbox.filesystem.denyRead")):
            return False
        zakaz = _rdzen(r.group(1))
        wyjatki = _lista_tekstow(d, "sandbox.filesystem.allowRead")
        for og in self.miejsca:
            if og.ogolne and og.id not in self.bledy:
                wyjatki += _lista_tekstow(self.dane[og.id], "sandbox.filesystem.allowRead")
        for a in wyjatki:
            if a.startswith("."):
                continue  # folder projektu
            a = _rdzen(a)
            if not a.startswith("~") or a in ("~", "~/", zakaz) or zakaz.startswith(a + "/") or a.startswith(zakaz + "/"):
                return False
        return True

    def stan(self, id_, m, d=None):
        if m.id in self.bledy and d is None:
            return "inny"
        v, w, otw, _ = self.wartosci(id_, m, d)
        if m.wzor or m.ogolne:  # ~/.claude to inny plik niż ustawienia projektu: bez oceny względem wzoru
            return "jest" if v is not None else "brak"
        if v == w:
            return "brak" if v is None else "jak-wzor"
        if otw(v) > otw(w):
            if v is None and self.pokryty(id_, self.dane[m.id] if d is None else d):
                return "pokryty"
            if id_.startswith("sandbox.filesystem.denyWrite|") and v is None and not SCAL.poza_projektem(w) \
                    and not m.plik(w).exists():
                return "brak"  # jak ./zabezpiecz-projekt: nie chroni ścieżki, której w projekcie nie ma
            return "luz"
        if v is None:
            return "brak"
        return "tylko-tutaj" if w is None else "inny"


def _wiersze_id(st):
    ids = list(PRZELACZNIKI)
    for lista in LISTY:
        klucze = []
        for m in st.miejsca:
            if m.id not in st.bledy:
                klucze += [k for k in _mapa(lista, m, st.dane[m.id], st.wzor, st.wd) if k not in klucze]
                if st.odniesienie(m)[0]:  # wpis poziomu, którego projekt nie ma: też wiersz
                    klucze += [k for k in _mapa(lista, st.wzor, st.odniesienie(m)[1], st.wzor, st.wd) if k not in klucze]
        ids += [f"{lista}|{k}" for k in klucze]
    inne = []
    for m in st.miejsca:
        if m.id not in st.bledy:
            inne += [k for k in _inne(st.dane[m.id]) if k not in inne]
    return ids + [f"inne|{k}" for k in inne]


def _skrot(tekst, ile=70):
    return tekst if len(tekst) <= ile else tekst[:ile - 1] + "…"


def _nazwa(id_):
    if id_ in PRZELACZNIKI:
        return PRZELACZNIKI[id_][0], PRZELACZNIKI[id_][1]
    rodzaj, klucz = id_.split("|", 1)
    if rodzaj == "inne":
        return f"inne: {klucz}", "ustawienie spoza listy edytora: tylko podgląd"
    _, etykieta, opis, _ = LISTY[rodzaj]
    if rodzaj == HOOKI:
        plik = re.search(r"([\w.-]+\.(?:js|py|sh))", klucz)
        opis = "blokada groźnych komend gita" if "blokada-gita" in klucz else opis
        return f"{etykieta}: {plik.group(1) if plik else _skrot(klucz, 50)}", opis
    if rodzaj == "permissions.ask" and klucz.startswith("Edit("):
        opis = "zmiana tych plików tylko za Twoją zgodą"
    return f"{etykieta}: {klucz}", OPISY.get(klucz, opis)


# Grupy wierszy tabeli (zwijane na stronie): id, nazwa; wiersze trafiają do grup po kluczu ustawienia.
GRUPY = [
    ("ogolne", "Ustawienia ogólne"),
    ("narzedzia", "Narzędzia: zakazy i zgody"),
    ("hooki", "Hooki"),
    ("komendy", "Sandbox: komendy i zmienne"),
    ("pliki", "Sandbox: odczyt i zapis"),
    ("siec", "Sieć: domeny i gniazda"),
    ("inne", "Inne ustawienia (tylko podgląd)"),
]
GRUPA_LISTY = {
    "permissions.deny": "narzedzia", "permissions.ask": "narzedzia", "permissions.allow": "narzedzia",
    "permissions.additionalDirectories": "narzedzia", HOOKI: "hooki",
    "sandbox.excludedCommands": "komendy", ENV: "komendy",
    "sandbox.filesystem.denyRead": "pliki", "sandbox.filesystem.denyWrite": "pliki",
    "sandbox.filesystem.allowRead": "pliki", "sandbox.filesystem.allowWrite": "pliki",
    "sandbox.network.allowedDomains": "siec", "sandbox.network.allowUnixSockets": "siec",
}
KROTKA_GRUPA = 8  # tyle wierszy grupa pokazuje od razu; dłuższa lista wpisów startuje zwinięta


def _grupa(id_):
    if id_ in PRZELACZNIKI or id_ == "blad|json":
        return "ogolne"
    rodzaj = id_.split("|", 1)[0]
    return "inne" if rodzaj == "inne" else GRUPA_LISTY[rodzaj]


def grupy(wiersze):
    """Grupy w kolejności GRUPY (bez pustych): liczba wierszy, liczba wierszy z poluzowaniem i czy startuje zwinięta.
    Ustawienia ogólne i grupy z poluzowaniem są zawsze rozwinięte."""
    wynik = []
    for gid, nazwa in GRUPY:
        nalezace = [w for w in wiersze if w["grupa"] == gid]
        if not nalezace:
            continue
        luz = sum(1 for w in nalezace if "luz" in w["komorki"].values())
        wynik.append({"id": gid, "nazwa": nazwa, "ile": len(nalezace), "luz": luz,
                      "zwinieta": gid != "ogolne" and not luz and len(nalezace) > KROTKA_GRUPA})
    return wynik


def _krotko(v, ile=18):
    """Krótka wartość do komórki tabeli: tekst bez cudzysłowów, reszta jako zwarty JSON."""
    tekst = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    return _skrot(tekst, ile)


def macierz(miejsca):
    st = _Stan(miejsca)
    wiersze = []
    if st.bledy:
        wiersze.append({"id": "blad|json", "nazwa": "Plik settings.json",
                        "opis": "niepoprawny JSON: Claude Code nie wczyta z niego zabezpieczeń",
                        "komorki": {m.id: "luz" if m.id in st.bledy else "brak" for m in miejsca}})
    for id_ in _wiersze_id(st):
        nazwa, opis = _nazwa(id_)
        w = {"id": id_, "nazwa": nazwa, "opis": opis, "komorki": {m.id: st.stan(id_, m) for m in miejsca}}
        if id_ in PRZELACZNIKI or id_.startswith("inne|"):  # ustawienie z wartością: komórka pokazuje wartość
            klucz = id_.split("|", 1)[-1]
            w["wartosci"] = {m.id: _krotko(v) for m in miejsca if m.id not in st.bledy
                             for v in [_pobierz(st.dane[m.id], klucz)] if v is not None}
        wiersze.append(w)
    for w in wiersze:
        w["grupa"] = _grupa(w["id"])
    kolejnosc = [g for g, _ in GRUPY]
    wiersze.sort(key=lambda w: kolejnosc.index(w["grupa"]))  # stabilnie: w grupie kolejność jak dotąd
    return {"wiersze": wiersze, "grupy": grupy(wiersze)}


def _plik(m):
    return "~/" + PLIK if m.ogolne else PLIK


def szczegoly(miejsca, miejsce_id, el_id):
    st = _Stan(miejsca)
    m = po_id(miejsca, miejsce_id)
    if m.id in st.bledy:
        return {"blad": st.bledy[m.id], "plik": _plik(m)}
    if el_id == "blad|json":
        return {"typ": "inne", "plik": _plik(m), "obecny": True, "wartosc": "plik poprawny"}
    v, _, _, klucz = st.wartosci(el_id, m)
    porownanie = {}
    for x in miejsca:
        if x.id not in st.bledy:
            wx = st.wartosci(el_id, x)[0]
            porownanie[x.id] = json.dumps(_przenies(wx, x, st.wzor), sort_keys=True, ensure_ascii=False)
    sciezka = el_id if el_id in PRZELACZNIKI else el_id.split("|", 1)[el_id.startswith("inne|")]
    wynik = {"plik": _plik(m), "id": el_id, "sciezka": sciezka, "wartosc": v, "obecny": v is not None,
             "porownanie": porownanie}
    poziom = st.odniesienie(m)[0]
    if poziom:  # projekt na poziomie 2–4: odniesieniem są ustawienia poziomu, nie wzór
        wynik["poziom"] = {"id": poziom, "nazwa": P.NAZWY[poziom], "rowny": v == st.wartosci(el_id, m)[1]}
    if el_id in PRZELACZNIKI:
        return {**wynik, "typ": "przelacznik", "klucz": el_id, "mozliwe": PRZELACZNIKI[el_id][2] + [None],
                "domyslnie": PRZELACZNIKI[el_id][3]}
    rodzaj, wpis = el_id.split("|", 1)
    if rodzaj == "inne":
        return {**wynik, "typ": "inne"}
    if klucz is None:  # brak tutaj: wpis w postaci dla tego miejsca
        klucz = przenies_tekst(wpis, st.wzor, m) if wpis in dict(_elementy(st.wd, rodzaj)) else wpis
    return {**wynik, "typ": "lista", "lista": rodzaj, "wpis": klucz, "dodawanie": rodzaj != HOOKI,
            "zmienne": rodzaj == ENV}


# --- zmiany -----------------------------------------------------------------------------------

def _kontener(d, sciezka):
    """Obiekt pod ścieżką (z brakującymi po drodze); błąd, gdy po drodze jest coś innego niż obiekt."""
    for k in sciezka:
        d = d.setdefault(k, {})
        if not isinstance(d, dict):
            raise BladUzytkownika(f"W {PLIK} „{k}” nie jest obiektem JSON. Popraw plik ręcznie.")
    return d


def _przytnij(d, sciezka):
    """Usuwa pustą listę lub obiekt na końcu ścieżki i puste obiekty nad nią."""
    czesci = sciezka.split(".")
    for i in range(len(czesci), 0, -1):
        rodzic = _pobierz(d, ".".join(czesci[:i - 1])) if i > 1 else d
        if isinstance(rodzic, dict) and rodzic.get(czesci[i - 1]) in ([], {}):
            del rodzic[czesci[i - 1]]
        else:
            break


def _ustaw(d, klucz, wartosc):
    *droga, ostatni = klucz.split(".")
    if wartosc is None:
        rodzic = _pobierz(d, ".".join(droga)) if droga else d
        if isinstance(rodzic, dict):
            rodzic.pop(ostatni, None)
            if droga:
                _przytnij(d, ".".join(droga))
    else:
        _kontener(d, droga)[ostatni] = wartosc


def _lista(d, lista):
    *droga, ostatni = lista.split(".")
    v = _kontener(d, droga).setdefault(ostatni, [])
    if not isinstance(v, list):
        raise BladUzytkownika(f"W {PLIK} „{lista}” nie jest listą. Popraw plik ręcznie.")
    return v


def _usun_wpis(d, lista, klucz):
    v = _pobierz(d, lista)
    if not isinstance(v, list):
        return
    if lista == HOOKI:
        for g in v:
            if isinstance(g, dict) and isinstance(g.get("hooks"), list) and g["hooks"]:
                g["hooks"] = [h for h in g["hooks"] if not (isinstance(h, dict) and _klucz_hooka(h) == klucz)]
                if not g["hooks"]:
                    g["hooks"] = None
        v[:] = [g for g in v if not (isinstance(g, dict) and g.get("hooks") is None)]
    elif lista == ENV:
        v[:] = [e for e in v if not (isinstance(e, dict) and e.get("name") == klucz)]
    else:
        v[:] = [e for e in v if e != klucz]
    _przytnij(d, lista)


def _dodaj_wpis(d, lista, wartosc, klucz):
    """Dodaje wpis (tekst, tryb zmiennej albo {matcher, hook}); istniejący wpis zmiennej zmienia w miejscu."""
    v = _lista(d, lista)
    if lista == HOOKI:
        grupa = next((g for g in v if isinstance(g, dict) and g.get("matcher") == wartosc["matcher"]
                      and isinstance(g.get("hooks"), list)), None)
        if grupa is None:
            grupa = {"matcher": wartosc["matcher"], "hooks": []} if wartosc["matcher"] is not None else {"hooks": []}
            v.append(grupa)
        grupa["hooks"].append(copy.deepcopy(wartosc["hook"]))
    elif lista == ENV:
        istniejacy = next((e for e in v if isinstance(e, dict) and e.get("name") == klucz), None)
        if istniejacy is not None:
            istniejacy["mode"] = wartosc
        else:
            v.append({"name": klucz, "mode": wartosc})
    elif klucz not in v:
        v.append(klucz)


def _tekst(dane, pole):
    w = dane.get(pole)
    if not isinstance(w, str) or not w.strip():
        raise BladUzytkownika(f"Brak pola „{pole}”.")
    w = w.strip()
    if len(w) > 500 or any(ord(c) < 32 for c in w):
        raise BladUzytkownika(f"Pole „{pole}” musi być jedną linią tekstu (do 500 znaków).")
    return w


def _lista_z_danych(dane):
    lista = _tekst(dane, "lista")
    if lista not in LISTY:
        raise BladUzytkownika(f"Nie znam listy „{lista}”.")
    return lista


def _pokaz(w):
    return "brak (domyślne)" if w is None else json.dumps(w, ensure_ascii=False)


def _format(stary_tekst, stare, d):
    """Format jak we wzorze (scal_ustawienia.zwiezle); plik w zwykłym formacie json.dumps z wcięciem zostaje w nim,
    żeby podgląd pokazywał tylko prawdziwą zmianę."""
    if stary_tekst is not None:
        for wciecie in (2, 4):
            for ascii_ in (False, True):
                if stary_tekst.rstrip("\n") == json.dumps(stare, indent=wciecie, ensure_ascii=ascii_):
                    return json.dumps(d, indent=wciecie, ensure_ascii=ascii_) + "\n"
    return SCAL.zwiezle(d) + "\n"


def plan(miejsca, miejsce_id, akcja, dane):
    st = _Stan(miejsca)
    m = po_id(miejsca, miejsce_id)
    if m.id in st.bledy:
        raise BladUzytkownika(st.bledy[m.id])
    stary_tekst = m.czytaj(PLIK)
    d = copy.deepcopy(st.dane[m.id]) if stary_tekst is not None else {"$schema": SCHEMAT}

    if akcja == "ustaw":
        klucz = _tekst(dane, "klucz")
        if klucz not in PRZELACZNIKI:
            raise BladUzytkownika(f"Nie znam przełącznika „{klucz}”.")
        wartosc = dane.get("wartosc")
        if not any(type(wartosc) is type(x) and wartosc == x for x in PRZELACZNIKI[klucz][2] + [None]):
            raise BladUzytkownika(f"Niedozwolona wartość dla {klucz}: {_pokaz(wartosc)}.")
        _ustaw(d, klucz, wartosc)
        id_, opis = klucz, f"{klucz} = {_pokaz(wartosc)}"
    elif akcja in ("dodaj", "usun"):
        lista, wpis = _lista_z_danych(dane), _tekst(dane, "wpis")
        mapa = _mapa(lista, m, d, st.wzor, st.wd)
        id_klucz = next((k for k, (u, _) in mapa.items() if u == wpis), None)
        if akcja == "dodaj":
            if lista == HOOKI:
                raise BladUzytkownika("Hook dodasz, kopiując go z innego miejsca, albo w pliku.")
            if lista == ENV and not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", wpis):
                raise BladUzytkownika("Nazwa zmiennej: litery, cyfry i _, bez spacji.")
            if id_klucz is not None and (lista != ENV or mapa[id_klucz][1] == "deny"):
                raise BladUzytkownika(f"„{wpis}” już jest na liście {lista}.")
            _dodaj_wpis(d, lista, "deny", wpis)
            id_klucz = next(k for k, (u, _) in _mapa(lista, m, d, st.wzor, st.wd).items() if u == wpis)
            opis = f"dodane do {lista}: {wpis}"
        else:
            if id_klucz is None:
                raise BladUzytkownika(f"Na liście {lista} nie ma „{wpis}”.")
            _usun_wpis(d, lista, wpis)
            opis = f"usunięte z {lista}: {wpis}"
        id_ = f"{lista}|{id_klucz}"
    elif akcja == "kopiuj":
        z, id_ = po_id(miejsca, _tekst(dane, "z")), _tekst(dane, "id")
        if z.id in st.bledy:
            raise BladUzytkownika(st.bledy[z.id])
        if z.id == m.id:
            raise BladUzytkownika("Źródło i cel to to samo miejsce.")
        _kopiuj(st, m, z, id_, d)
        opis = f"{_nazwa(id_)[0]} jak w „{z.nazwa}”"
    elif akcja == "jak-poziom":
        poziom, odn = st.odniesienie(m)
        if not poziom:
            raise BladUzytkownika("Ten projekt jest na poziomie izolacja (albo to nie projekt): użyj „jak we wzorze”.")
        id_ = _tekst(dane, "id")
        _kopiuj(st, m, st.wzor, id_, d, odn)
        opis = f"{_nazwa(id_)[0]} jak w poziomie „{P.NAZWY[poziom]}”"
    elif akcja == "poluzowania-jak-wzor":
        if m.wzor or m.ogolne:
            raise BladUzytkownika("Zbiorcze „jak we wzorze” działa tylko w projekcie.")
        if st.wzor.id in st.bledy:
            raise BladUzytkownika(st.bledy[st.wzor.id])
        poziom, odn = st.odniesienie(m)
        gdzie = f"w poziomie „{P.NAZWY[poziom]}”" if poziom else "we wzorze"
        ids = [i for i in _wiersze_id(st) if st.stan(i, m) == "luz" and not i.startswith("inne|")]
        if not ids:
            raise BladUzytkownika(f"W tym projekcie nie ma poluzowań względem ustawień {'poziomu' if poziom else 'wzoru'}.")
        for i in ids:
            _kopiuj(st, m, st.wzor, i, d, odn)
        nazwy = [_nazwa(i)[0] for i in ids]
        opis = f"poluzowania jak {gdzie} ({len(ids)}): " + ", ".join(nazwy[:6]) + (f" i {len(ids) - 6} innych" if len(ids) > 6 else "")
    else:
        raise BladUzytkownika(f"Nie znam akcji „{akcja}”.")

    nowa = _format(stary_tekst, st.dane[m.id], d)
    if json.loads(nowa) != d:
        raise BladUzytkownika("Wynikowy plik nie jest poprawnym JSON-em: niczego nie zapisano.")
    p = Plan(f"uprawnienia: {opis}")
    # Sam format bez zmiany treści nie jest zmianą (plik nie jest przepisywany bez potrzeby).
    if d != (st.dane[m.id] if stary_tekst is not None else {"$schema": SCHEMAT}):
        p.zmiany.append(Zmiana(PLIK, nowa))
        if akcja == "poluzowania-jak-wzor":
            p.poluzowania = [z for i in ids for z in _poluzowania(st, m, i, st.dane[m.id], d)]
        else:
            p.poluzowania = _poluzowania(st, m, id_, st.dane[m.id], d)
        p.uwagi = _pliki_hookow_bez_pliku(m, st.dane[m.id] if stary_tekst is not None else {}, d)
    return p


def _kopiuj(st, m, z, id_, d, zrodlo=None):
    """Ustawia w d (ustawienia miejsca m) wartość id_ taką jak w miejscu z (albo w ustawieniach zrodlo zapisanych
    jak w z, np. pliku poziomu po stronie wzoru)."""
    zrodlo = st.dane[z.id] if zrodlo is None else zrodlo
    if m.ogolne:  # znacznik wzoru nie ma wartości w ~/.claude
        v, _, _, k = st.wartosci(id_, z)
        bez_znacznikow(json.dumps([k, v], ensure_ascii=False))
    if id_ in PRZELACZNIKI:
        _ustaw(d, id_, _przenies(_pobierz(zrodlo, id_), z, m))
    elif id_.startswith("inne|") or id_.split("|", 1)[0] not in LISTY:
        raise BladUzytkownika("Tego ustawienia edytor nie zmienia: popraw je w pliku.")
    else:
        lista, klucz = id_.split("|", 1)
        zrodlo = _mapa(lista, z, zrodlo, st.wzor, st.wd).get(klucz)
        cel = _mapa(lista, m, d, st.wzor, st.wd).get(klucz)
        if zrodlo is None:
            if cel is not None:
                _usun_wpis(d, lista, cel[0])
        else:
            nowy_klucz, wartosc = _przenies(zrodlo[0], z, m), _przenies(zrodlo[1], z, m)
            if cel is not None and lista != ENV and cel[1] != wartosc:
                _usun_wpis(d, lista, cel[0])
            _dodaj_wpis(d, lista, wartosc, nowy_klucz)


def _pliki_hookow_bez_pliku(m, przed, po):
    """Uwagi o hookach dodanych tą zmianą, które uruchamiają plik projektu, a tego pliku w projekcie nie ma."""
    if m.ogolne:
        return []
    stare = {k for k, _ in _elementy(przed, HOOKI)}
    uwagi = []
    for klucz, _ in _elementy(po, HOOKI):
        for sciezka in re.findall(r'\$CLAUDE_PROJECT_DIR"?/([^\s"\']+)', klucz):
            if klucz not in stare and m.czytaj(sciezka) is None:
                uwagi.append(f"Hook uruchamia {sciezka}, a tego pliku tu nie ma: bez niego hook nie zadziała, "
                             "a Claude Code pokaże błąd przy każdym użyciu narzędzia. Skopiuj plik ze wzoru "
                             "(albo zabezpiecz projekt skryptem ./zabezpiecz-projekt).")
    return uwagi


def skutki(miejsca, miejsce_id, przed, po):
    """(co otwiera, co zamyka) zmiana ustawień miejsca z przed na po: zdania o poluzowaniach jak przy zapisie
    w zakładce (względem poziomu projektu) i nazwy wierszy, które się zaostrzają."""
    st = _Stan(miejsca)
    m = po_id(miejsca, miejsce_id)
    ids = list(PRZELACZNIKI) + [f"{lista}|{k}" for lista in LISTY
                                for k in dict.fromkeys([*_mapa(lista, m, przed, st.wzor, st.wd), *_mapa(lista, m, po, st.wzor, st.wd)])]
    otwiera, zamyka = [], []
    for id_ in ids:
        otwiera += _poluzowania(st, m, id_, przed, po)
        v_przed, _, otw, _ = st.wartosci(id_, m, przed)
        v_po = st.wartosci(id_, m, po)[0]
        if v_przed != v_po and otw(v_po) < otw(v_przed):
            zamyka.append(_nazwa(id_)[0])
    return otwiera, zamyka


def _poluzowania(st, m, id_, przed, po):
    v_przed, _, otw, _ = st.wartosci(id_, m, przed)
    v_po, _, _, _ = st.wartosci(id_, m, po)
    if v_przed == v_po or m.ogolne or st.stan(id_, m, po) == "pokryty":
        return []
    if not (otw(v_po) > otw(v_przed) or st.stan(id_, m, po) == "luz"):
        return []
    if id_ in PRZELACZNIKI:
        return [PRZELACZNIKI[id_][5]]
    rodzaj, klucz = id_.split("|", 1)
    if rodzaj == "inne":
        return []
    return [LISTY[rodzaj][3](przenies_tekst(klucz, st.wzor, m) if not m.wzor else klucz)]
