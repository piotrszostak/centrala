"""Aktualizacja projektu z centrali w edytorze: co zmieniło się we wzorze (i w plikach poziomu projektu) od wersji
centrali zapisanej w projekcie, podział na proste (projekt ich nie ruszał) i konflikty oraz naniesienie prostych
z commitem. Dla konfliktów i ustawień edytor sam uruchamia ./aktualizuj-projekt (materiał w .centrala-aktualizacja/),
a nanosi je skill /aktualizuj-projekt w projekcie."""
import difflib
import re
import shlex
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import miejsca as M
import poziom as P

PLIK_WERSJI = ".claude/centrala-wersja"
DAWNY_PLIK_WERSJI = ".claude/starter-wersja"  # projekty sprzed zmiany nazwy: czytany, gdy brak nowego
MATERIAL = ".centrala-aktualizacja"  # kładzie go ./aktualizuj-projekt, usuwa skill /aktualizuj-projekt
DAWNY_MATERIAL = ".starter-aktualizacja"  # ze starszego ./aktualizuj-projekt: też się liczy
USTAWIENIA = ".claude/settings.json"
USTAWIENIA_WZORU = "wzor/" + USTAWIENIA
# Pliki poziomu kontener: źródło w centrali → ścieżka w projekcie (jak w ./zaloz-projekt i ./zabezpiecz-projekt).
PLIKI_POZIOMU = {"kontener": {"skrypty/kontener/claude-w-kontenerze": "claude-w-kontenerze",
                              "skrypty/kontener/Containerfile": ".claude/kontener/Containerfile"}}
# Lista starych miejsc w stylach (jak w ./aktualizuj-projekt): przy pierwszym wgraniu narzędzia powstaje z obecnego
# stanu projektu, a gdy projekt już ją ma, zostaje jego.
WYJATKI_STYLOW = "narzedzia/style-wyjatki.txt"
NARZEDZIE_STYLOW = "wzor/narzedzia/style-zmienne.js"
# Bez znanej wersji ./aktualizuj-projekt odmawia: wersję zapisuje raz ./zaloz-projekt <ścieżka> z promptem z formularza.
BEZ_ZMIAN = "więc edytor nie policzy zmian wzoru"
POWOD_USTAWIEN = ("ustawienia projektu powstają scaleniem ustawień poziomu z ustawieniami projektu, więc zmianę "
                  "nanosi agent (/aktualizuj-projekt)")


@dataclass
class Plik:
    sciezka: str  # względem projektu
    rodzaj: str  # dodany | zmieniony | usuniety
    stara: "str | None"  # treść we wzorze z wersji projektu (ze znacznikami projektu)
    nowa: "str | None"  # treść w obecnym wzorze
    wykonywalny: bool = False  # w obecnym wzorze
    powod: str = ""  # przy konflikcie
    roznica: str = ""  # stary wzór → nowy wzór


@dataclass
class Wynik:
    stan: str  # zmiany | aktualny | brak-wersji | spoza-historii
    komunikat: str = ""
    stara: str = ""
    nowa: str = ""
    poziom: str = ""
    proste: list = field(default_factory=list)
    konflikty: list = field(default_factory=list)

    @property
    def liczba(self):
        return len(self.proste) + len(self.konflikty)


def _git(repo, *args, wejscie=None):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, input=wejscie)


def _roznica(stara, nowa, sciezka):
    return "".join(difflib.unified_diff((stara or "").splitlines(True), (nowa or "").splitlines(True),
                                        f"{sciezka} (wzór w wersji projektu)", f"{sciezka} (wzór teraz)", n=2))


def _pominiety(sciezka):
    """Pliki wzoru, których ./zaloz-projekt nie kładzie w projekcie."""
    czesci = Path(sciezka).parts
    return (sciezka.startswith(".claude/skille-wylaczone/") or sciezka == ".claude/zasady-wylaczone.md"
            or "__pycache__" in czesci)


def _plik_wersji(miejsce):
    """Ścieżka (względem tresc) zapisanej wersji centrali: nowa nazwa, a bez niej dawna; None bez żadnej."""
    return next((s for s in (PLIK_WERSJI, DAWNY_PLIK_WERSJI) if miejsce.plik(s).is_file()), None)


def _wersja_projektu(miejsce):
    sciezka = _plik_wersji(miejsce)
    if sciezka is None:
        return None
    p = miejsce.plik(sciezka)
    linie = p.read_text(encoding="utf-8").splitlines()
    return linie[0].strip() if linie else ""


@lru_cache(maxsize=64)
def _zmiany_centrali(centrala, stara, nowa, poziom):
    """Pliki zmienione w centrali od wersji stara do nowa, w ścieżkach projektu: krotki
    (ścieżka, stare bajty|None, nowe bajty|None, nowy wykonywalny); osobno: zmienione źródła ustawień projektu
    (plik poziomu, a przy poziomach 2–4 także ustawienia wzoru, z których scalanie bierze wspólne wpisy).
    Źródło liczy się po treści, nie po liście gita: nowa nazwa pliku poziomu przy tej samej treści to nie zmiana."""
    zrodlo_ustawien = _zrodlo_ustawien(centrala, poziom)
    pliki_poziomu = PLIKI_POZIOMU.get(poziom, {})
    r = _git(centrala, "diff", "--name-only", "--no-renames", "-z", stara, nowa, "--", "wzor", *pliki_poziomu,
             zrodlo_ustawien, USTAWIENIA_WZORU)
    if r.returncode != 0:
        raise M.BladUzytkownika("Nie udało się policzyć zmian centrali: " + r.stderr.decode(errors="replace").strip())
    zmienione = [s for s in r.stdout.decode().split("\0") if s]
    ustawienia = tuple(z for z in dict.fromkeys((zrodlo_ustawien, USTAWIENIA_WZORU))
                       if _ustawienia_w_wersji(centrala, stara, z, poziom) != _ustawienia_w_wersji(centrala, nowa, z, poziom))
    pary = []
    for s in zmienione:
        if s in pliki_poziomu:
            pary.append((s, pliki_poziomu[s]))
        elif s.startswith("wzor/"):
            cel = s[len("wzor/"):]
            if cel != USTAWIENIA and not _pominiety(cel):
                pary.append((s, cel))
    wynik = []
    for s, cel in pary:
        (stare, _), (nowe, tryb) = _blob(centrala, stara, s), _blob(centrala, nowa, s)
        wynik.append((cel, stare, nowe, tryb == "100755"))
    return tuple(sorted(wynik)), ustawienia


def _zrodlo_ustawien(centrala, poziom):
    return P.plik_ustawien(centrala, poziom).relative_to(Path(centrala)).as_posix()


def _ustawienia_w_wersji(centrala, commit, zrodlo, poziom):
    """Treść źródła ustawień w wersji centrali; w wersji sprzed obecnego pliku poziomu – dawny plik
    (jak w ./aktualizuj-projekt), bo z niego projekt dostał ustawienia."""
    tresc = _blob(centrala, commit, zrodlo)[0]
    dawny = P.DAWNE_USTAWIENIA.get(poziom)
    if tresc is None and dawny and zrodlo == _zrodlo_ustawien(centrala, poziom):
        tresc = _blob(centrala, commit, dawny)[0]
    return tresc


def _blob(centrala, commit, sciezka):
    """(bajty, tryb) pliku w commicie albo (None, None), gdy go tam nie ma."""
    r = _git(centrala, "ls-tree", "-z", commit, "--", sciezka)
    wpis = r.stdout.decode().split("\0")[0]
    if r.returncode != 0 or not wpis:
        return None, None
    tryb, _, reszta = wpis.split(" ", 2)
    return _git(centrala, "cat-file", "blob", reszta.split("\t", 1)[0]).stdout, tryb


def _lista_wyjatkow_stylow(centrala, nowa, miejsce):
    """Lista wyjątków z obecnych miejsc projektu, z narzędzia stylów w nowej wersji centrali."""
    narzedzie = _blob(centrala, nowa, NARZEDZIE_STYLOW)[0]
    if narzedzie is None:
        raise M.BladUzytkownika(f"Centrala ma {WYJATKI_STYLOW} bez {NARZEDZIE_STYLOW}, więc nie da się zapisać starych miejsc w stylach.")
    if shutil.which("node") is None:
        raise M.BladUzytkownika(f"Brak programu node, potrzebnego do zapisania starych miejsc w stylach ({WYJATKI_STYLOW}).")
    with tempfile.TemporaryDirectory() as tmp:
        skrypt = Path(tmp) / "style-zmienne.js"
        skrypt.write_bytes(narzedzie)
        r = subprocess.run(["node", str(skrypt), "--wyjatki", str(Path(miejsce.repo).resolve())],
                           capture_output=True, timeout=120)
    if r.returncode != 0:
        raise M.BladUzytkownika("Nie udało się zapisać starych miejsc w stylach: " + r.stderr.decode(errors="replace").strip())
    return r.stdout


def _znaczniki(tresc, miejsce):
    """Jak skrypty/wstaw_znaczniki.py: nazwa i ścieżki projektu w plikach tekstowych."""
    if tresc is None or b"\0" in tresc:
        return tresc
    folder = str(Path(miejsce.tresc).resolve())
    for znak, wartosc in {"__NAZWA__": Path(folder).name, "__FOLDER_PROJEKTU__": folder,
                          "__KATALOG_ROZMOW__": re.sub(r"[^A-Za-z0-9]", "-", folder)}.items():
        tresc = tresc.replace(znak.encode(), wartosc.encode())
    return tresc


def _tekst(tresc):
    if tresc is None:
        return None
    try:
        return tresc.decode("utf-8")
    except UnicodeDecodeError:
        return False


def _w_projekcie(miejsce, sciezka):
    p = miejsce.plik(sciezka)
    if p.is_symlink():
        return False  # dowiązanie: nie porównujemy, zostaje dla agenta
    return p.read_bytes() if p.is_file() else None


def _powod(miejsce, sciezka, stara, nowa, projekt):
    if projekt is False:
        return "w projekcie to dowiązanie, nie plik"
    if projekt is None:
        if sciezka.startswith(".claude/skills/") and miejsce.plik(".claude/skille-wylaczone/" + sciezka[len(".claude/skills/"):]).exists():
            return "skill jest w projekcie wyłączony"
        return "projekt usunął ten plik"
    if stara is None:
        return "projekt ma już własny plik o tej nazwie"
    if nowa is None:
        return "wzór usunął ten plik, a projekt go zmienił"
    return "projekt zmienił ten plik"


def policz(centrala, miejsce):
    stara = _wersja_projektu(miejsce)
    if stara is None:
        return Wynik("brak-wersji", f"Projekt nie ma zapisanej wersji centrali ({PLIK_WERSJI}), {BEZ_ZMIAN}.")
    nowa = _git(centrala, "rev-parse", "--verify", "-q", "HEAD").stdout.decode().strip()
    znana = (re.fullmatch(r"[0-9a-f]{4,40}", stara)
             and _git(centrala, "cat-file", "-e", f"{stara}^{{commit}}").returncode == 0
             and nowa and _git(centrala, "merge-base", "--is-ancestor", stara, nowa).returncode == 0)
    if not znana:
        return Wynik("spoza-historii", f"Centrala nie zna wersji „{stara[:12]}” z projektu (inna kopia centrali?), "
                     f"{BEZ_ZMIAN}.", stara=stara, nowa=nowa)
    stara = _git(centrala, "rev-parse", f"{stara}^{{commit}}").stdout.decode().strip()
    poziom = P.poziom_projektu(miejsce.tresc)[0]
    zmiany, ustawienia = _zmiany_centrali(str(Path(centrala).resolve()), stara, nowa, poziom)
    proste, konflikty = [], []
    for sciezka, stare_b, nowe_b, wykonywalny in zmiany:
        stare_b, nowe_b = _znaczniki(stare_b, miejsce), _znaczniki(nowe_b, miejsce)
        projekt = _w_projekcie(miejsce, sciezka)
        if sciezka == WYJATKI_STYLOW and stare_b is None and nowe_b is not None:
            if projekt is not None:
                continue  # projekt ma już swoją listę
            nowe_b = _lista_wyjatkow_stylow(centrala, nowa, miejsce)
        if projekt == nowe_b:
            continue  # już jest
        rodzaj = "dodany" if stare_b is None else "usuniety" if nowe_b is None else "zmieniony"
        st, nw = _tekst(stare_b), _tekst(nowe_b)
        if st is False or nw is False:
            konflikty.append(Plik(sciezka, rodzaj, None, None, wykonywalny, "plik binarny"))
            continue
        plik = Plik(sciezka, rodzaj, st, nw, wykonywalny, roznica=_roznica(st, nw, sciezka))
        if projekt == stare_b:
            proste.append(plik)
        else:
            plik.powod = _powod(miejsce, sciezka, stare_b, nowe_b, projekt)
            konflikty.append(plik)
    for zrodlo in ustawienia:
        st = _tekst(_ustawienia_w_wersji(centrala, stara, zrodlo, poziom))
        nw = _tekst(_ustawienia_w_wersji(centrala, nowa, zrodlo, poziom))
        konflikty.append(Plik(USTAWIENIA, "zmieniony", st or None, nw or None,
                              powod=f"zmieniło się źródło ustawień ({zrodlo}); {POWOD_USTAWIEN}",
                              roznica=_roznica(st or None, nw or None, zrodlo)))
    stan = "zmiany" if proste or konflikty else "aktualny"
    return Wynik(stan, "", stara, nowa, poziom, proste, konflikty)


def komenda(centrala, miejsce):
    """Dalsza droga dla konfliktów: skill w projekcie (materiał przygotowuje edytor przez przygotuj())."""
    return {"folder": str(Path(miejsce.repo).resolve()), "projekt": "/aktualizuj-projekt"}


def _folder_materialu(miejsce):
    """Folder materiału w projekcie: nowa nazwa, a bez niej dawna; None, gdy nie ma żadnego."""
    return next((f for f in (Path(miejsce.repo) / n for n in (MATERIAL, DAWNY_MATERIAL)) if f.is_dir()), None)


def _przygotowane(miejsce, centrala=None):
    """Materiał dla agenta leży w projekcie (a przy podanej centrali: powstał z obecnej wersji centrali)."""
    if _folder_materialu(miejsce) is None:
        return False
    return centrala is None or not _material_stary(centrala, miejsce)


def _material_stary(centrala, miejsce):
    """Materiał z innej wersji centrali niż obecna (plik wersja zapisuje ./aktualizuj-projekt)."""
    try:
        wersja = (_folder_materialu(miejsce) / "wersja").read_text(encoding="utf-8").strip()
    except OSError:
        return True
    return wersja != _git(centrala, "rev-parse", "--verify", "-q", "HEAD").stdout.decode().strip()


def przygotuj(centrala, miejsce):
    """Konflikty dla agenta: uruchamia ./aktualizuj-projekt na projekcie (projekt zostaje nietknięty, poza
    brakującym skillem). Gdy materiał już leży w projekcie, nie robi nic."""
    if _przygotowane(miejsce, centrala):
        return {**komenda(centrala, miejsce), "przygotowane": True, "wyjscie": ""}
    if _przygotowane(miejsce):  # ze starszej wersji centrali: od nowa (folder poza gitem, odtwarzalny)
        for nazwa in (MATERIAL, DAWNY_MATERIAL):
            shutil.rmtree(Path(miejsce.repo) / nazwa, ignore_errors=True)
    if not policz(centrala, miejsce).konflikty:
        raise M.BladUzytkownika("Nie ma zmian dla agenta: wszystko da się nanieść w edytorze.")
    r = subprocess.run([str(Path(centrala) / "aktualizuj-projekt"), str(Path(miejsce.repo).resolve())],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise M.BladUzytkownika("Nie udało się przygotować zmian dla agenta:\n" + (r.stderr or r.stdout).strip())
    return {**komenda(centrala, miejsce), "przygotowane": _przygotowane(miejsce, centrala), "wyjscie": r.stdout.strip()}


def komenda_zapisu_wersji(centrala, miejsce):
    """Projekt bez znanej wersji: raz przez ./zaloz-projekt (zapisze wersję), potem prompt z formularza w projekcie."""
    return {"folder": str(Path(centrala).resolve()),
            "terminal": f"./zaloz-projekt {shlex.quote(str(Path(miejsce.repo).resolve()))}"}


def podsumowanie(centrala, miejsca):
    """Plakietki: dla każdego projektu stan i liczba zmian (proste + konflikty)."""
    wynik = {}
    for m in miejsca:
        if m.wzor or m.ogolne:
            continue
        try:
            w = policz(centrala, m)
        except M.BladUzytkownika as blad:
            wynik[m.id] = {"stan": "blad", "liczba": 0, "komunikat": str(blad)}
            continue
        wynik[m.id] = {"stan": w.stan, "liczba": w.liczba, "proste": len(w.proste), "komunikat": w.komunikat,
                       "przygotowane": _przygotowane(m, centrala)}
    return wynik


def _plik_json(p):
    return {"sciezka": p.sciezka, "rodzaj": p.rodzaj, "powod": p.powod, "roznica": p.roznica,
            "wykonywalny": p.wykonywalny}


def szczegoly(centrala, miejsce):
    w = policz(centrala, miejsce)
    return {"stan": w.stan, "komunikat": w.komunikat, "stara": w.stara[:7], "nowa": w.nowa[:7], "poziom": w.poziom,
            "proste": [_plik_json(p) for p in w.proste], "konflikty": [_plik_json(p) for p in w.konflikty],
            "komenda": komenda(centrala, miejsce) if w.konflikty else None, "przygotowane": _przygotowane(miejsce, centrala),
            "zapis_wersji": komenda_zapisu_wersji(centrala, miejsce) if w.stan in ("brak-wersji", "spoza-historii") else None}


def _plan(centrala, miejsce):
    w = policz(centrala, miejsce)
    if not w.proste:
        raise M.BladUzytkownika("Nie ma prostych zmian do naniesienia." + (f" {w.komunikat}" if w.komunikat else ""))
    zmiany = [M.Zmiana(p.sciezka, p.nowa, p.wykonywalny if p.nowa is not None else None) for p in w.proste]
    if not w.konflikty:
        zmiany.append(M.Zmiana(PLIK_WERSJI, w.nowa + "\n"))
        if miejsce.plik(DAWNY_PLIK_WERSJI).is_file():  # zapis pod nową nazwą zastępuje dawny plik
            zmiany.append(M.Zmiana(DAWNY_PLIK_WERSJI, None))
    opis = f"aktualizacja z centrali {w.stara[:7]} → {w.nowa[:7]}, naniesione proste zmiany: {len(w.proste)}"
    if w.konflikty:
        opis += f" (dla agenta zostały: {len(w.konflikty)})"
    return M.Plan(opis, zmiany), w


def podglad(centrala, miejsce):
    plan, w = _plan(centrala, miejsce)
    return {"opis": plan.opis, "znacznik": M.znacznik(miejsce, plan), "wersja": not w.konflikty,
            "konflikty": len(w.konflikty),
            "zmiany": [{"sciezka": z.sciezka, "usuniecie": z.nowa is None, "wykonywalny": bool(z.wykonywalny),
                        "roznica": _roznica(miejsce.czytaj(z.sciezka), z.nowa, z.sciezka)} for z in plan.zmiany]}


def nanies(centrala, miejsce, oczekiwany, dziennik):
    """Zapis prostych zmian (i nowej wersji, gdy nie ma konfliktów) oraz commit w projekcie."""
    if dziennik.stan(miejsce):
        raise M.BladUzytkownika("W tym projekcie są niezacommitowane zmiany z edytora: najpierw je zacommituj.")
    if not M.czysty(miejsce.repo):
        raise M.BladUzytkownika("Projekt ma niezacommitowane zmiany. Zacommituj je albo odłóż, żeby aktualizacja "
                                "była osobnym commitem.")
    plan, w = _plan(centrala, miejsce)
    M.zapisz(miejsce, plan, oczekiwany, dziennik)
    skrot = M.zacommituj(miejsce, dziennik)
    return {"commit": skrot, "wersja_zapisana": not w.konflikty, "konflikty": len(w.konflikty),
            "komenda": komenda(centrala, miejsce) if w.konflikty else None}


def aktualizuj(centrala, miejsce, dziennik):
    """„Aktualizuj” bez podglądu: proste zmiany z commitem, potem konflikty przygotowane dla agenta."""
    w = policz(centrala, miejsce)
    if w.stan != "zmiany":
        raise M.BladUzytkownika(w.komunikat or "Projekt jest aktualny.")
    wynik = {"commit": None, "wersja_zapisana": False, "komenda": None, "przygotowane": False}
    if w.proste:
        plan, _ = _plan(centrala, miejsce)
        wynik.update(nanies(centrala, miejsce, M.znacznik(miejsce, plan), dziennik))
    if w.konflikty:
        wynik["przygotowane"] = przygotuj(centrala, miejsce)["przygotowane"]
        wynik["komenda"] = komenda(centrala, miejsce)
    return wynik


def obsluz(edytor, metoda, czesci, zapytanie, dane, miejsca):
    """API edytora pod /api/aktualizacja[/szczegoly|/podglad|/nanies|/aktualizuj|/przygotuj]. Zwraca (kod, obiekt JSON)."""
    if czesci == [] and metoda == "GET":
        return 200, {"miejsca": podsumowanie(edytor.centrala, miejsca)}
    if czesci == ["szczegoly"] and metoda == "GET":
        return 200, szczegoly(edytor.centrala, _projekt(miejsca, zapytanie.get("miejsce", "")))
    if czesci == ["podglad"] and metoda == "POST":
        return 200, podglad(edytor.centrala, _projekt(miejsca, dane.get("miejsce", "")))
    if czesci == ["nanies"] and metoda == "POST":
        with edytor.blokada:
            return 200, nanies(edytor.centrala, _projekt(miejsca, dane.get("miejsce", "")),
                               dane.get("znacznik", ""), edytor.dziennik)
    if czesci == ["aktualizuj"] and metoda == "POST":
        with edytor.blokada:
            return 200, aktualizuj(edytor.centrala, _projekt(miejsca, dane.get("miejsce", "")), edytor.dziennik)
    if czesci == ["przygotuj"] and metoda == "POST":
        with edytor.blokada:
            return 200, przygotuj(edytor.centrala, _projekt(miejsca, dane.get("miejsce", "")))
    return 404, {"blad": "Nie ma takiego adresu."}


def _projekt(miejsca, id_):
    m = M.po_id(miejsca, id_)
    if m.wzor or m.ogolne:
        raise M.BladUzytkownika("Aktualizacja z centrali dotyczy tylko projektów.")
    return m
