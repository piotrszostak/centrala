"""Poziom wpływu Claude'a na komputer w projekcie. Teksty i przewodnik są w skrypty/poziomy.sh;
tu odczyt poziomu projektu, plik ustawień poziomu (to samo przypisanie co poziom_plik_ustawien)
i zmiana poziomu w edytorze przez ./zabezpiecz-projekt."""
import json
import re
import subprocess
from pathlib import Path

import miejsca as M

POZIOMY = ("izolacja", "pytania", "swobodnie", "kontener")
NAZWY = {"izolacja": "Izolacja", "pytania": "Projekt i pytania", "swobodnie": "Swobodnie", "kontener": "Kontener"}
PLIK = ".claude/poziom"  # zapisują go ./zaloz-projekt i ./zabezpiecz-projekt
_USTAWIENIA = {
    "izolacja": "wzor/.claude/settings.json",
    "pytania": "skrypty/ustawienia-bez-izolacji.json",
    "swobodnie": "skrypty/ustawienia-swobodnie.json",
    "kontener": "skrypty/ustawienia-kontener.json",
}
# Dawne źródło ustawień poziomu (jak poziom_dawny_plik_ustawien): w wersjach startera bez pliku z _USTAWIENIA.
DAWNE_USTAWIENIA = {"kontener": "skrypty/ustawienia-bez-izolacji.json"}


def plik_ustawien(starter, poziom):
    return Path(starter) / _USTAWIENIA[poziom]


def _zapisany(tresc):
    p = Path(tresc) / PLIK
    if not p.is_file():
        return None
    for linia in p.read_text(encoding="utf-8").splitlines():
        linia = linia.strip()
        if linia and not linia.startswith("#"):
            return linia if linia in POZIOMY else None
    return None


def poziom_projektu(tresc):
    """(poziom, "zapisany" | "rozpoznany"). Bez zapisu: sandbox → izolacja, skrypt kontenera → kontener,
    reszta → pytania (projekty sprzed poziomów „bez izolacji”; swobodnie rozpoznać się nie da)."""
    zapisany = _zapisany(tresc)
    if zapisany:
        return zapisany, "zapisany"
    try:
        dane = json.loads((Path(tresc) / ".claude" / "settings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        dane = {}
    sandbox = dane.get("sandbox") if isinstance(dane, dict) else None
    if isinstance(sandbox, dict) and sandbox.get("enabled"):
        return "izolacja", "rozpoznany"
    if (Path(tresc) / "claude-w-kontenerze").is_file():
        return "kontener", "rozpoznany"
    return "pytania", "rozpoznany"


def tresc_pliku(poziom):
    return ("# Poziom wpływu Claude'a na komputer (izolacja|pytania|swobodnie|kontener).\n"
            "# Zmieniasz go ./zabezpiecz-projekt albo w edytorze startera, nie ręcznie.\n"
            f"{poziom}\n")


# --- w edytorze: plakietka, opcje panelu i zmiana przez ./zabezpiecz-projekt -----------------------

OGOLNE = ("starter-krotkie", "starter-pelne", "komputer", "brak")  # jak OGOLNE w skrypty/poziomy.sh
OGOLNE_KROTKO = {"starter-krotkie": "ze startera, krótka wersja", "starter-pelne": "ze startera, pełna wersja",
                 "komputer": "z komputera", "brak": "bez ogólnych"}  # skrót ogolne_opis do tytułu commita
KOPIA = ".przed-zabezpieczeniem"  # przyrostek kopii, które zostawia ./zabezpiecz-projekt
_TEKSTY = r'''
. "$1/skrypty/poziomy.sh"
for p in "${POZIOMY[@]}"; do printf '@poziom %s\n@zdanie %s\n' "$p" "$(poziom_zdanie "$p")"; poziom_szczegoly "$p"; done
for o in "${OGOLNE[@]}"; do printf '@ogolne %s %s\n' "$o" "$(ogolne_opis "$o")"; done
'''


def opis(tresc):
    """Plakietka poziomu projektu: {id, numer, nazwa, zrodlo}."""
    p, zrodlo = poziom_projektu(tresc)
    return {"id": p, "numer": POZIOMY.index(p) + 1, "nazwa": NAZWY[p], "zrodlo": zrodlo}


def _teksty(starter):
    """Zdania, zalety, wady i ograniczenia poziomów oraz opisy źródeł ogólnych prosto ze skrypty/poziomy.sh."""
    r = subprocess.run(["bash", "-c", _TEKSTY, "bash", str(starter)], capture_output=True, text=True, timeout=30)
    if r.returncode != 0:
        raise M.BladUzytkownika(f"Nie udało się wczytać opisów poziomów (skrypty/poziomy.sh):\n{r.stderr.strip()}")
    poziomy, ogolne = [], []
    for linia in r.stdout.splitlines():
        punkt = linia.strip()
        if linia.startswith("@poziom "):
            p = linia.split(" ", 1)[1]
            poziomy.append({"id": p, "numer": POZIOMY.index(p) + 1, "nazwa": NAZWY[p], "zdanie": "", "szczegoly": []})
        elif linia.startswith("@zdanie "):
            poziomy[-1]["zdanie"] = linia.split(" ", 1)[1]
        elif linia.startswith("@ogolne "):
            _, o, tekst = linia.split(" ", 2)
            ogolne.append({"id": o, "opis": tekst})
        elif punkt[:1] in ("+", "−", "!"):  # „+ zaleta”, „− wada”, „! ograniczenie albo wymaganie”
            poziomy[-1]["szczegoly"].append({"rodzaj": punkt[0], "tekst": punkt[1:].strip()})
        elif punkt and poziomy and poziomy[-1]["szczegoly"]:  # dalszy ciąg punktu w następnej linii
            poziomy[-1]["szczegoly"][-1]["tekst"] += " " + punkt
    return poziomy, ogolne


def _projekt(miejsce):
    if miejsce.wzor or miejsce.ogolne:
        raise M.BladUzytkownika("Poziom wpływu Claude'a na komputer ma tylko projekt, nie wzór ani ogólne.")
    return miejsce


def _znacznik(miejsce):
    """Stan projektu przy otwarciu panelu: zmiana wymaga czystego gita, więc wystarczy ostatni commit."""
    return M._git(miejsce.repo, "rev-parse", "HEAD").stdout.strip()


def _obecne_ogolne(tresc):
    try:
        tekst = (Path(tresc) / ".claude/kontener/ogolne").read_text(encoding="utf-8")
    except OSError:
        return None
    for linia in tekst.splitlines():
        if linia.startswith("ZRODLO="):
            wartosc = linia.split("=", 1)[1].strip()
            return wartosc if wartosc in OGOLNE else None
    return None


def opcje(starter, miejsce):
    """Dane panelu zmiany poziomu: cztery poziomy z opisami, źródła ogólnych dla kontenera, stan projektu."""
    _projekt(miejsce)
    poziomy, ogolne = _teksty(starter)
    return {"poziomy": poziomy, "ogolne": ogolne, "obecny": opis(miejsce.tresc),
            "obecne_ogolne": _obecne_ogolne(miejsce.tresc), "znacznik": _znacznik(miejsce),
            "czysty": M.czysty(miejsce.repo)}


def _sledzony(repo, sciezka):
    return M._git(repo, "cat-file", "-e", f"HEAD:{sciezka}").returncode == 0


def _bez_usunietych_kopii(tekst, usuniete):
    """Wynik ./zabezpiecz-projekt bez odesłań do kopii, które edytor usunął (poprzednia wersja jest w gicie)."""
    w_gicie = "poprzednia wersja w poprzednim commicie"
    for kopia in usuniete:
        tekst = tekst.replace(f"(poprzednie w {kopia})", f"({w_gicie})")
        tekst = tekst.replace(f"(poprzednia wersja w {kopia})", f"({w_gicie})")
        if kopia == ".claude/settings.json" + KOPIA:  # raport scalania ustawień (skrypty/scal_ustawienia.py)
            tekst = tekst.replace("poprzednia wersja w kopii obok", w_gicie)
    return tekst


def _kroki_po_commicie(tekst):
    """Wynik ./zabezpiecz-projekt do okna edytora: bez kroku 1 („przejrzyj, zacommituj, usuń kopie”), który
    edytor już zrobił; dalsze kroki (ponowne uruchomienie Claude Code itd.) zostają z nowymi numerami."""
    poczatek, znalezione, kroki = tekst.partition("\nNastępne kroki:\n")
    if not znalezione:
        return tekst
    linie = kroki.splitlines()
    drugi = next((i for i, linia in enumerate(linie) if re.match(r"  2\. ", linia)), len(linie))
    reszta = [re.sub(r"^  (\d+)\. ", lambda m: f"  {int(m.group(1)) - 1}. ", linia) for linia in linie[drugi:]]
    return poczatek + ("\nNastępne kroki:\n" + "\n".join(reszta) + "\n" if reszta else "\n")


def _co_zmienione(przed, po, ogolne_przed, ogolne_po):
    """Dopisek do tytułu commita: poprzedni poziom, zmiana samego źródła ogólnych kontenera albo odświeżenie."""
    if przed["id"] != po["id"]:
        return f"było: {przed['numer']}. {przed['nazwa']}"
    if ogolne_po and ogolne_przed != ogolne_po:
        bylo = f", było: {OGOLNE_KROTKO[ogolne_przed]}" if ogolne_przed else ""
        return f"zasady ogólne: {OGOLNE_KROTKO[ogolne_po]}{bylo}"
    if przed.get("zrodlo") == "rozpoznany":
        return "poziom zapisany, był rozpoznany z ustawień"
    return "ustawienia poziomu odświeżone"


def zmien(starter, miejsce, dane, dziennik):
    """Uruchamia ./zabezpiecz-projekt --poziom … na projekcie i commituje wynik („Poziom: …”).
    Kopie *.przed-zabezpieczeniem plików z gita znikają: poprzednia wersja jest w poprzednim commicie."""
    _projekt(miejsce)
    poziom, ogolne = dane.get("poziom"), dane.get("ogolne")
    if poziom not in POZIOMY:
        raise M.BladUzytkownika(f"Nie znam poziomu „{poziom}”.")
    if poziom != "kontener":
        ogolne = None
    elif ogolne not in OGOLNE:
        raise M.BladUzytkownika("Przy kontenerze wybierz, skąd Claude ma brać zasady i skille ogólne.")
    if dziennik.stan(miejsce):
        raise M.BladUzytkownika("W tym projekcie są niezacommitowane zmiany z edytora: zacommituj je przyciskiem "
                                "na dole strony, potem zmień poziom.")
    if _znacznik(miejsce) != dane.get("znacznik"):
        raise M.BladUzytkownika("Projekt zmienił się od otwarcia okna (nowy commit): zamknij okno i otwórz je ponownie.")
    if not M.czysty(miejsce.repo):
        raise M.BladUzytkownika("Projekt ma niezacommitowane zmiany. Zacommituj je albo odłóż (git stash -u): "
                                "zmiana poziomu ma być osobnym, czytelnym commitem.")
    przed, ogolne_przed = opis(miejsce.tresc), _obecne_ogolne(miejsce.tresc)
    komenda = [str(Path(starter) / "zabezpiecz-projekt"), "--poziom", poziom]
    komenda += ["--ogolne", ogolne] if ogolne else []
    r = subprocess.run(komenda + [str(miejsce.tresc)], stdin=subprocess.DEVNULL, capture_output=True, text=True,
                       timeout=300)
    if r.returncode != 0:
        raise M.BladUzytkownika("./zabezpiecz-projekt się nie udał:\n" + (r.stderr or r.stdout).strip())
    uwagi, zostaja, usuniete = [], set(), []
    for sciezka in sorted(M._zmienione(miejsce.repo)):
        if sciezka.endswith(KOPIA):
            if _sledzony(miejsce.repo, sciezka[:-len(KOPIA)]):
                (miejsce.repo / sciezka).unlink()
                usuniete.append((miejsce.repo / sciezka).relative_to(miejsce.tresc).as_posix())
            else:
                zostaja.add(sciezka)
                uwagi.append(f"Kopia {sciezka} zostaje poza commitem: oryginału nie było w gicie.")
    po = opis(miejsce.tresc)
    tekst = _bez_usunietych_kopii(r.stdout, usuniete)
    wynik = {"wynik": _kroki_po_commicie(tekst), "uwagi": uwagi, "commit": None, "poziom": po}
    if not M._zmienione(miejsce.repo) - zostaja:
        return wynik
    zmiana = f"{po['numer']}. {po['nazwa']} ({_co_zmienione(przed, po, ogolne_przed, ogolne)})"
    mapa = M._wpis_w_mapie(miejsce, f"poziom wpływu Claude'a na komputer: {zmiana}")
    if mapa is not None:
        M._zapisz_pliki(miejsce, [M.Zmiana(M.MAPA, mapa)])
    sciezki = sorted(M._zmienione(miejsce.repo) - zostaja)
    tresc = tekst.split("\nNastępne kroki:")[0].strip()
    c = M._git(miejsce.repo, "add", "-A", "--", *sciezki)
    if c.returncode == 0:
        c = M._git(miejsce.repo, "commit", "-q", "-m", f"Poziom: {zmiana}", "-m", tresc, "--", *sciezki)
    if c.returncode != 0:
        raise M.BladUzytkownika("Poziom zmieniony, ale commit się nie udał (zmiany są w plikach, sprawdź git status):\n"
                                + (c.stderr or c.stdout).strip())
    wynik["commit"] = M._git(miejsce.repo, "rev-parse", "--short", "HEAD").stdout.strip()
    return wynik
