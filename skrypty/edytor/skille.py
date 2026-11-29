"""Skille w macierzy edytora: .claude/skills/<nazwa>/ (wyłączone w .claude/skille-wylaczone/<nazwa>/)."""
import json
import re

from miejsca import BladUzytkownika, Plan, Zmiana, po_id, przenies_tekst

NAZWA = "skille"
WLACZONE = ".claude/skills"
WYLACZONE = ".claude/skille-wylaczone"
DOZWOLONA_NAZWA = re.compile(r"[a-z0-9-]+")
USTAWIENIA = (".claude/settings.json", ".claude/settings.local.json")
SKRYPT_W_SKILLU = re.compile(r"\.claude/skills/[^\s\"'*]+\.(?:py|sh)")


def _przegladaj(miejsce, folder, nazwa):
    """Pliki skilla bez __pycache__: (tekstowe: ścieżka w skillu → treść, pominięte: binarne i dowiązania)."""
    korzen = miejsce.plik(f"{folder}/{nazwa}")
    tekstowe, pominiete = {}, []
    if korzen.is_dir():
        for p in sorted(korzen.rglob("*")):
            wzgledna = str(p.relative_to(korzen))
            if "__pycache__" in p.relative_to(korzen).parts or p.is_dir() and not p.is_symlink():
                continue
            if p.is_symlink() or not p.is_file():
                pominiete.append(wzgledna)
                continue
            try:
                tekstowe[wzgledna] = p.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                pominiete.append(wzgledna)
    return tekstowe, pominiete


def _pliki(miejsce, folder, nazwa):
    """Pliki tekstowe skilla jako słownik ścieżka względna w skillu → treść."""
    return _przegladaj(miejsce, folder, nazwa)[0]


def _nazwy(miejsce, folder):
    korzen = miejsce.plik(folder)
    return {p.name for p in korzen.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()} if korzen.is_dir() else set()


def opis(tekst):
    """Pole description z nagłówka SKILL.md (pierwsze zdanie, skrócone)."""
    m = re.search(r"^description:\s*(.+)$", tekst or "", re.M)
    if not m:
        return ""
    zdanie = m.group(1).strip().strip("\"'").split(". ")[0]
    return zdanie if len(zdanie) <= 110 else zdanie[:107] + "…"


def stan(miejsca, nazwa):
    """Stan skilla w każdym miejscu, względem wzoru (porównanie po zamianie znaczników)."""
    wzor = miejsca[0]
    pliki_wzoru = _pliki(wzor, WLACZONE, nazwa)
    wynik = {}
    for m in miejsca:
        wl, wyl = _pliki(m, WLACZONE, nazwa), _pliki(m, WYLACZONE, nazwa)
        if m.wzor:
            wynik[m.id] = "jest" if wl else ("wylaczony" if wyl else "brak")
        elif wyl and not wl:
            wynik[m.id] = "wylaczony"
        elif not wl:
            wynik[m.id] = "brak"
        elif not pliki_wzoru:
            wynik[m.id] = "tylko-tutaj"
        else:
            z_wzoru = {k: przenies_tekst(v, wzor, m) for k, v in pliki_wzoru.items()}
            wynik[m.id] = "jak-wzor" if z_wzoru == wl else "inny"
    return wynik


def macierz(miejsca):
    nazwy = set()
    for m in miejsca:
        nazwy |= _nazwy(m, WLACZONE) | _nazwy(m, WYLACZONE)
    wiersze = []
    for n in sorted(nazwy):
        zrodlo = next((m for m in miejsca if (m.plik(f"{WLACZONE}/{n}/SKILL.md")).is_file()), None)
        tekst = zrodlo.czytaj(f"{WLACZONE}/{n}/SKILL.md") if zrodlo else ""
        wiersze.append({"id": n, "nazwa": n, "opis": opis(tekst), "komorki": stan(miejsca, n)})
    return {"wiersze": wiersze}




def szczegoly(miejsca, miejsce_id, el_id):
    m = po_id(miejsca, miejsce_id)
    wl, pominiete = _przegladaj(m, WLACZONE, el_id)
    if not wl:
        wl_wyl, pominiete = _przegladaj(m, WYLACZONE, el_id)
        return {"pliki": wl_wyl, "wlaczony": False, "istnieje": bool(wl_wyl), "pominiete": pominiete}
    return {"pliki": wl, "wlaczony": True, "istnieje": True, "pominiete": pominiete}


def _nazwa_miejsca(miejsce, przyimek):
    if miejsce.wzor:
        return "ze wzoru" if przyimek == "z" else "do wzoru"
    return f"{przyimek} {miejsce.nazwa}"


def _sprawdz_naglowek(tekst):
    """SKILL.md zaczyna się nagłówkiem --- z niepustymi polami name i description."""
    m = re.match(r"---\n(.*?)\n---(\n|$)", tekst, re.S)
    pola = dict(re.findall(r"^([A-Za-z_-]+):[ \t]*(\S.*)$", m.group(1), re.M)) if m else {}
    if not pola.get("name") or not pola.get("description"):
        raise BladUzytkownika("SKILL.md musi zaczynać się nagłówkiem z polami name i description, np.:\n"
                              "---\nname: nazwa-skilla\ndescription: Co robi i kiedy go użyć.\n---")


def _skrypty_poza_sandboxem(miejsce):
    """Ścieżki skryptów skilli wpisanych w sandbox.excludedCommands ustawień miejsca."""
    wynik = set()
    for plik in USTAWIENIA:
        try:
            komendy = json.loads(miejsce.czytaj(plik) or "{}").get("sandbox", {}).get("excludedCommands", [])
        except (ValueError, AttributeError):
            continue
        for komenda in komendy if isinstance(komendy, list) else []:
            if isinstance(komenda, str):
                wynik |= set(SKRYPT_W_SKILLU.findall(komenda))
    return wynik


def _poluzowania(miejsce, zmiany):
    poza = _skrypty_poza_sandboxem(miejsce)
    return [f"skrypt {z.sciezka} działa poza sandboxem z pełnym dostępem: zmiana jego treści zmienia to, "
            "co uruchamia się bez ograniczeń"
            for z in zmiany if z.nowa is not None and z.sciezka in poza and z.nowa != miejsce.czytaj(z.sciezka)]


def _przenies(miejsce, nazwa, z_folderu, do_folderu):
    pliki, pominiete = _przegladaj(miejsce, z_folderu, nazwa)
    if pominiete:
        raise BladUzytkownika(f"Skill {nazwa} ma pliki, których edytor nie przenosi ani nie usuwa (binarne albo "
                              f"dowiązania): {', '.join(pominiete)}. Zrób to ręcznie w terminalu.")
    return ([Zmiana(f"{z_folderu}/{nazwa}/{s}", None) for s in pliki]
            + [Zmiana(f"{do_folderu}/{nazwa}/{s}", t) for s, t in pliki.items()])


def _usun(miejsce, nazwa, folder):
    pliki, pominiete = _przegladaj(miejsce, folder, nazwa)
    if pominiete:
        raise BladUzytkownika(f"Skill {nazwa} ma pliki, których edytor nie usuwa (binarne albo dowiązania): "
                              f"{', '.join(pominiete)}. Zrób to ręcznie w terminalu.")
    return [Zmiana(f"{folder}/{nazwa}/{s}", None) for s in pliki]


def plan(miejsca, miejsce_id, akcja, dane):
    """Plan zmiany skilla dane["id"] w miejscu: edytuj, wylacz, wlacz, kopiuj (dane["z"]) albo usun."""
    m = po_id(miejsca, miejsce_id)
    n = dane.get("id", "")
    if not isinstance(n, str) or not DOZWOLONA_NAZWA.fullmatch(n):
        raise BladUzytkownika(f"Nazwa skilla może mieć tylko małe litery, cyfry i myślniki: „{n}”.")
    wl, wyl = _pliki(m, WLACZONE, n), _pliki(m, WYLACZONE, n)
    gdzie = "we wzorze" if m.wzor else f"w {m.nazwa}"

    if akcja == "edytuj":
        folder, obecne = (WLACZONE, wl) if wl else (WYLACZONE, wyl)
        if not obecne:
            raise BladUzytkownika(f"Skilla {n} nie ma {gdzie}. Najpierw go skopiuj z innego miejsca.")
        pliki = dane.get("pliki")
        if not isinstance(pliki, dict) or not pliki:
            raise BladUzytkownika("Nie wybrano plików do zapisu.")
        zmiany = []
        for sciezka, tresc in sorted(pliki.items()):
            if sciezka not in obecne and sciezka != "SKILL.md":
                raise BladUzytkownika(f"Edytor zmienia tylko istniejące pliki tekstowe skilla, a nie ma: {sciezka}.")
            if not isinstance(tresc, str):
                raise BladUzytkownika(f"Treść pliku {sciezka} musi być tekstem.")
            if sciezka == "SKILL.md":
                _sprawdz_naglowek(tresc)
            if tresc != obecne.get(sciezka):
                zmiany.append(Zmiana(f"{folder}/{n}/{sciezka}", tresc))
        opis_ = f"skill {n}: edycja ({', '.join(sorted(pliki))}) {gdzie}"
    elif akcja == "wylacz":
        if not wl:
            raise BladUzytkownika(f"Skill {n} jest już wyłączony {gdzie}." if wyl else f"Skilla {n} nie ma {gdzie}.")
        if wyl:
            raise BladUzytkownika(f"{gdzie.capitalize()} jest już wyłączona kopia skilla {n}. Usuń ją albo włącz.")
        zmiany, opis_ = _przenies(m, n, WLACZONE, WYLACZONE), f"skill {n}: wyłączenie {gdzie}"
    elif akcja == "wlacz":
        if wl:
            raise BladUzytkownika(f"Skill {n} jest już włączony {gdzie}.")
        if not wyl:
            raise BladUzytkownika(f"Skilla {n} nie ma {gdzie}.")
        zmiany, opis_ = _przenies(m, n, WYLACZONE, WLACZONE), f"skill {n}: włączenie {gdzie}"
    elif akcja == "kopiuj":
        zrodlo = po_id(miejsca, dane.get("z", ""))
        if zrodlo.id == m.id:
            raise BladUzytkownika("Źródło i cel kopiowania to to samo miejsce.")
        pliki = _pliki(zrodlo, WLACZONE, n) or _pliki(zrodlo, WYLACZONE, n)
        if not pliki:
            raise BladUzytkownika(f"Skilla {n} nie ma w miejscu {zrodlo.nazwa}.")
        nowe = {s: przenies_tekst(t, zrodlo, m) for s, t in pliki.items()}
        zmiany = [Zmiana(f"{WLACZONE}/{n}/{s}", t) for s, t in nowe.items() if wl.get(s) != t]
        zmiany += [Zmiana(f"{WLACZONE}/{n}/{s}", None) for s in wl if s not in nowe]
        zmiany += [Zmiana(f"{WYLACZONE}/{n}/{s}", None) for s in wyl]
        opis_ = f"skill {n}: {_nazwa_miejsca(zrodlo, 'z')} {_nazwa_miejsca(m, 'do')}"
    elif akcja == "usun":
        zmiany = _usun(m, n, WLACZONE) + _usun(m, n, WYLACZONE)
        if not zmiany:
            raise BladUzytkownika(f"Skilla {n} nie ma {gdzie}.")
        opis_ = f"skill {n}: usunięcie {gdzie}"
    else:
        raise BladUzytkownika(f"Nieznana akcja dla skilli: „{akcja}”.")

    if not zmiany:
        raise BladUzytkownika("Ta zmiana niczego nie zmienia: treść jest taka sama.")
    return Plan(opis_, zmiany, _poluzowania(m, zmiany))
