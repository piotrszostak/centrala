"""Krok „1. Starter” na ekranie głównym: zmiany do przejęcia do startera, każda z kierunkiem.
Ogólne: skille i zasady z ~/.claude różne od startera. Z projektów: skille wzoru z liniami, których wzór nie miał,
oraz propozycje zapisane przez Claude'a w projekcie (propozycje.py). Kierunek z historii startera: gdy treść w ~/.claude to
same dawne linie startera, nowszy jest starter („do-claude”, akcja „Wgraj”); nowe linie tylko w ~/.claude –
„do-startera” („Przejmij”); nowe po obu stronach – „obie” (obie akcje, wybiera użytkownik).
„Pomiń” pamięta odcisk obu stron w pliku startera poza gitem; pozycja wraca, gdy któraś strona się zmieni."""
import hashlib
import json
import subprocess
from pathlib import Path

import globalne as G
import miejsca as M
import propozycje as PR
import skille as SK

POMINIETE = ".edytor-pominiete.json"  # w starterze, poza gitem: {id: odcisk}
DO_STARTERA, DO_CLAUDE, OBIE = "do-startera", "do-claude", "obie"
PUSTY_BLOB = "0" * 40


def _bloby_w_historii(repo, sciezka):
    """Hashe wszystkich wersji pliku w historii startera (git log --raw)."""
    r = subprocess.run(["git", "-C", str(repo), "log", "--format=", "--raw", "--no-abbrev", "--", sciezka],
                       capture_output=True, text=True)
    bloby = set()
    for linia in r.stdout.splitlines():
        czesci = linia.split()
        if len(czesci) >= 4 and linia.startswith(":"):
            bloby.update(czesci[2:4])
    return bloby - {PUSTY_BLOB}


def _linie_w_historii(repo, bloby):
    """Wszystkie linie, które kiedykolwiek były w tych wersjach pliku."""
    if not bloby:
        return set()
    r = subprocess.run(["git", "-C", str(repo), "cat-file", "--batch"], input="\n".join(bloby).encode() + b"\n",
                       capture_output=True)
    return set(r.stdout.splitlines())


def _linie(bajty):
    return set(bajty.splitlines()) if bajty is not None else set()


def _kierunek(repo, pliki):
    """pliki: ścieżka względna w starterze → (bajty w starterze teraz, bajty w ~/.claude), tylko różne.
    Nowe linie w ~/.claude to te, których żadna wersja pliku w starterze nie miała; brakujące – linie startera,
    których nie ma w ~/.claude. Bez nowych w ~/.claude nowszy jest starter (wgranie odkłada starą wersję, więc
    niczego nie traci); nowe tylko w ~/.claude – do startera; nowe i brakujące – „obie” (wybiera użytkownik)."""
    nowe = brakujace = False
    for sciezka, (w_starterze, w_claude) in pliki.items():
        if w_claude is not None:
            bloby = _bloby_w_historii(repo, sciezka)
            if _hash_bloba(w_claude) not in bloby and _linie(w_claude) - _linie_w_historii(repo, bloby):
                nowe = True
        if _linie(w_starterze) - _linie(w_claude):
            brakujace = True
    if not nowe:
        return DO_CLAUDE
    return OBIE if brakujace else DO_STARTERA


def _hash_bloba(bajty):
    return hashlib.sha1(b"blob %d\0" % len(bajty) + bajty).hexdigest()


OPISY = {DO_STARTERA: "{0} w ~/.claude", DO_CLAUDE: "{1} w starterze",
         OBIE: "{0} w obu miejscach: zobacz różnicę i wybierz"}


def _bajty(tekst):
    return tekst.encode("utf-8") if tekst is not None else None


def _roznica(pliki, kierunek, nazwa_claude):
    """pliki: ścieżka w starterze → (bajty w starterze, bajty w ~/.claude). Różnica pokazuje to, co zrobi przycisk:
    przy „Wgraj” z ~/.claude do startera (zielone dochodzi w ~/.claude), inaczej odwrotnie."""
    wynik = []
    for sciezka, (st, cl) in sorted(pliki.items()):
        try:
            st, cl = (b.decode("utf-8") if b is not None else None for b in (st, cl))
        except UnicodeDecodeError:
            wynik.append(f"Plik binarny {sciezka} różni się.\n")
            continue
        claude = nazwa_claude(sciezka)
        a, b, na, nb = (cl, st, claude, f"starter/{sciezka}") if kierunek == DO_CLAUDE else (st, cl, f"starter/{sciezka}", claude)
        wynik.append(M.roznica_wzgledem(a, b, sciezka).replace(f"{sciezka} (odniesienie)", na).replace(f"{sciezka} (tutaj)", nb))
    return "".join(wynik)


def _odcisk(*czesci):
    h = hashlib.sha256()
    for c in czesci:
        h.update(json.dumps(c, sort_keys=True, default=lambda b: _hash_bloba(b)).encode())
    return h.hexdigest()


def _skill(og, nazwa, stan):
    w_starterze = G._bajty(og.plik(f"{G.SKILLE}/{nazwa}"))
    w_claude = G._bajty(G._w_claude(og, f"{G.SKILLE}/{nazwa}"))
    repo = og.repo.resolve()
    folder = og.plik(f"{G.SKILLE}/{nazwa}").resolve().relative_to(repo)
    rozne = {str(folder / s): (w_starterze.get(s), w_claude.get(s)) for s in set(w_starterze) | set(w_claude)
             if w_starterze.get(s) != w_claude.get(s)}
    kierunek = DO_CLAUDE if stan == "nie-wgrany" else _kierunek(repo, rozne)
    opis = {"nie-wgrany": "jest w starterze, brak w ~/.claude",
            "tylko-w-claude": "nowy w ~/.claude" if kierunek != DO_CLAUDE else "usunięty ze startera"}.get(
        stan, OPISY[kierunek].format("zmieniony", "nowszy"))
    return {"id": f"ogolne:skill:{nazwa}", "rodzaj": "skill", "nazwa": nazwa, "skad": "~/.claude", "kierunek": kierunek,
            "opis": opis, "roznica": _roznica(rozne, kierunek, lambda s: f"~/.claude/skills/{nazwa}/{Path(s).relative_to(folder)}"),
            "odcisk": _odcisk(w_starterze, w_claude)}


def _zasady(og, z):
    w_claude = G._tekst(G._w_claude(og, G.ZASADY))
    w_starterze = G._tekst(og.repo / z["plik"])
    pliki = {z["plik"]: (_bajty(w_starterze), _bajty(w_claude))}
    if z["stan"] == "nie-wgrane":
        kierunek = DO_CLAUDE
    elif z["stan"] == "rozjazd":
        kierunek = _kierunek(og.repo.resolve(), pliki)
    else:
        kierunek = DO_STARTERA  # wersja nieznana: wgrać się nie da, zostaje przejęcie (jako pełna)
    opis = {"nie-wgrane": "brak ~/.claude/CLAUDE.md", "nieznana-wersja": "zmienione w ~/.claude (wersja nieznana)"}.get(
        z["stan"], OPISY[kierunek].format("zmienione", "nowsze"))
    return {"id": "ogolne:zasady", "rodzaj": "zasady", "nazwa": "Zasady ogólne", "skad": "~/.claude",
            "kierunek": kierunek, "opis": opis, "roznica": _roznica(pliki, kierunek, lambda s: "~/.claude/CLAUDE.md"), "odcisk": _odcisk(w_starterze, w_claude)}


def _skill_projektu(wzor, m, nazwa):
    """Skill wzoru zmieniony w projekcie m: pozycja, gdy projekt ma linie, których żadna wersja wzoru nie miała
    (sama stara wersja to sprawa „Aktualizuj” w kroku 2). Treść projektu po zamianie wartości na znaczniki wzoru."""
    w_projekcie = SK._pliki(m, SK.WLACZONE, nazwa)
    if not w_projekcie:
        return None
    jako_wzor = {s: M.przenies_tekst(t, m, wzor) for s, t in w_projekcie.items()}
    we_wzorze = SK._pliki(wzor, SK.WLACZONE, nazwa)
    if jako_wzor == we_wzorze:
        return None
    repo = wzor.repo.resolve()
    folder = wzor.plik(f"{SK.WLACZONE}/{nazwa}").resolve().relative_to(repo)
    rozne = {str(folder / s): (_bajty(we_wzorze.get(s)), _bajty(jako_wzor.get(s)))
             for s in set(we_wzorze) | set(jako_wzor) if we_wzorze.get(s) != jako_wzor.get(s)}
    kierunek = _kierunek(repo, rozne)
    if kierunek == DO_CLAUDE:
        return None
    opis = (f"zmieniony w {m.nazwa}" if kierunek == DO_STARTERA
            else f"zmieniony w {m.nazwa}, ale bez nowszych linii wzoru: różnicę scali /aktualizuj-projekt w {m.nazwa}")
    return {"id": f"projekt:{m.id}:skill:{nazwa}", "rodzaj": "skill", "nazwa": nazwa, "skad": m.nazwa,
            "kierunek": kierunek, "opis": opis, "miejsce": m.id,
            "roznica": _roznica(rozne, DO_STARTERA, lambda s: f"{m.nazwa}/{SK.WLACZONE}/{nazwa}/{Path(s).relative_to(folder)}"),
            "odcisk": _odcisk(we_wzorze, jako_wzor)}


def _z_projektow(miejsca):
    wzor = next((m for m in miejsca if m.wzor), None)
    if wzor is None:
        return []
    nazwy = sorted(SK._nazwy(wzor, SK.WLACZONE))
    return [p for m in miejsca if not m.wzor and not m.ogolne for n in nazwy if (p := _skill_projektu(wzor, m, n))]


def _wszystkie(og, miejsca=()):
    r = G.rozjazd(og)
    wynik = [_skill(og, n, st) for n, st in r["skille"].items()]
    if r["zasady"]:
        wynik.append(_zasady(og, r["zasady"]))
    return wynik + _z_projektow(miejsca) + (PR.pozycje(miejsca, og) if miejsca else [])


def _pominiete(starter):
    try:
        dane = json.loads((Path(starter) / POMINIETE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return dane if isinstance(dane, dict) else {}


def pozycje(starter, og, miejsca=()):
    """(pozycje do pokazania, liczba pominiętych)."""
    pom, wszystkie = _pominiete(starter), _wszystkie(og, miejsca)
    widoczne = [p for p in wszystkie if pom.get(p["id"]) != p["odcisk"]]
    return widoczne, len(wszystkie) - len(widoczne)


def _pozycja(og, id_, miejsca=()):
    for p in _wszystkie(og, miejsca):
        if p["id"] == id_:
            return p
    raise M.BladUzytkownika("Nie ma takiej zmiany do przejęcia (może już przejęta?). Odśwież.")


def _rodzaj_i_id(p):
    return ("skille", p["nazwa"]) if p["rodzaj"] == "skill" else ("zasady", None)


def _zapisz_pominiete(starter, pom):
    (Path(starter) / POMINIETE).write_text(json.dumps(pom, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def przejmij(starter, og, miejsca, id_, cel=None):
    p = _pozycja(og, id_, miejsca)
    if p.get("propozycja"):
        # Po przejęciu (także do innego celu niż w pliku) propozycja znika do kolejnej zmiany pliku.
        wynik = PR.przejmij(miejsca, og, p, cel)
        pom = _pominiete(starter)
        pom[id_] = p["odcisk"]
        _zapisz_pominiete(starter, pom)
        return wynik
    if p["kierunek"] == DO_CLAUDE:
        raise M.BladUzytkownika("Starter ma nowszą wersję: przejęcie cofnęłoby ją. Użyj „Wgraj do ~/.claude”.")
    if "miejsce" not in p:
        plan = G.plan_przejecia(og, *_rodzaj_i_id(p))
        _, skrot, wgrane = G.zapisz(og, plan, M.znacznik(og, plan))
        return {"commit": skrot, "wgrane": wgrane, "opis": plan.opis}
    if p["kierunek"] == OBIE:
        # Przejęcie usunęłoby nowsze linie wzoru; scalenie należy do /aktualizuj-projekt w projekcie.
        raise M.BladUzytkownika(f"Projekt {p['skad']} nie ma nowszych linii wzoru: przejęcie by je usunęło. "
                                f"Różnicę scali /aktualizuj-projekt w {p['skad']}.")
    # Skill z projektu do wzoru: osobny dziennik, więc commit obejmuje tylko ten skill.
    wzor = next(m for m in miejsca if m.wzor)
    plan = SK.plan(miejsca, wzor.id, "kopiuj", {"id": p["nazwa"], "z": p["miejsce"]})
    dziennik = M.Dziennik()
    M.zapisz(wzor, plan, M.znacznik(wzor, plan), dziennik)
    skrot = M.zacommituj(wzor, dziennik)
    # Inne wersje tego skilla z projektów: „użyta inna wersja” – pominięte do kolejnej zmiany.
    pom = _pominiete(starter)
    for inna in _wszystkie(og, miejsca):
        if inna.get("miejsce") and inna["nazwa"] == p["nazwa"] and inna["rodzaj"] == p["rodzaj"]:
            pom[inna["id"]] = inna["odcisk"]
    _zapisz_pominiete(starter, pom)
    return {"commit": skrot, "wgrane": [], "opis": plan.opis}


def wgraj(og, miejsca, id_):
    p = _pozycja(og, id_, miejsca)
    if p.get("propozycja"):
        raise M.BladUzytkownika("Propozycję z projektu przejmuje się do startera, nie wgrywa.")
    if "miejsce" in p:
        raise M.BladUzytkownika("Do projektu zmiany ze startera nanosi „Aktualizuj” w kroku „2. Projekty”.")
    return {"wgrane": G.przywroc(og, *_rodzaj_i_id(p))}


def pomin(starter, og, miejsca, id_):
    p = _pozycja(og, id_, miejsca)
    pom = _pominiete(starter)
    pom[id_] = p["odcisk"]
    _zapisz_pominiete(starter, pom)
    return {"pominiete": id_}


def obsluz(edytor, metoda, czesci, dane, miejsca):
    """API pod /api/starter[/przejmij|/wgraj|/pomin]. Zwraca (kod, obiekt JSON)."""
    og = edytor.ogolne()
    if czesci == [] and metoda == "GET":
        widoczne, pominiete = pozycje(edytor.starter, og, miejsca)
        return 200, {"pozycje": widoczne, "pominiete": pominiete}
    id_ = (dane or {}).get("id", "")
    if metoda == "POST" and czesci in (["przejmij"], ["wgraj"], ["pomin"]):
        with edytor.blokada:
            if czesci == ["przejmij"]:
                return 200, przejmij(edytor.starter, og, miejsca, id_, (dane or {}).get("cel"))
            if czesci == ["wgraj"]:
                return 200, wgraj(og, miejsca, id_)
            return 200, pomin(edytor.starter, og, miejsca, id_)
    return 404, {"blad": "Nie ma takiego adresu."}
