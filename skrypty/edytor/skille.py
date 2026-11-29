"""Skille w macierzy edytora: .claude/skills/<nazwa>/ (wyłączone w .claude/skille-wylaczone/<nazwa>/)."""
import re

from miejsca import BladUzytkownika, Plan, po_id

NAZWA = "skille"
WLACZONE = ".claude/skills"
WYLACZONE = ".claude/skille-wylaczone"


def _pliki(miejsce, folder, nazwa):
    """Pliki tekstowe skilla jako słownik ścieżka względna w skillu → treść."""
    korzen = miejsce.plik(f"{folder}/{nazwa}")
    wynik = {}
    if korzen.is_dir():
        for p in sorted(korzen.rglob("*")):
            if p.is_file() and not p.is_symlink() and "__pycache__" not in p.parts:
                try:
                    wynik[str(p.relative_to(korzen))] = p.read_text(encoding="utf-8")
                except UnicodeDecodeError:
                    continue
    return wynik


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
    from miejsca import przenies_tekst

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
    wl = _pliki(m, WLACZONE, el_id)
    pliki = wl or _pliki(m, WYLACZONE, el_id)
    return {"pliki": pliki, "wlaczony": bool(wl), "istnieje": bool(pliki)}


def plan(miejsca, miejsce_id, akcja, dane):
    raise BladUzytkownika("Zmiany skilli dochodzą w następnym kroku.")
