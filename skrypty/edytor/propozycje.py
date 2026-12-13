"""Propozycje do centrali, które Claude zapisuje w projekcie: .claude/do-centrali/<nazwa>.md, nagłówek jak w skillach
(rodzaj: zasada | skill | ustawienie, cel: wzór | ogólne, dlaczego, opcjonalnie sekcja albo skill), pod nim treść.
Zasada trafia na koniec sekcji (albo pliku) w CLAUDE.md wzoru albo w zasadach ogólnych centrali; skill projektu –
do wzoru albo do skilli ogólnych; ustawienie (fragment JSON) – do ustawień wzoru (scalenie, listy bez powtórzeń).
Pozycja znika, gdy cel już ma tę treść, a po przejęciu albo „Pomiń” – do kolejnej zmiany pliku propozycji."""
import copy
import hashlib
import json
import re

import globalne as G
import miejsca as M
import skille as SK
import uprawnienia as U

FOLDER = ".claude/do-centrali"
DAWNY_FOLDER = ".claude/do-startera"  # projekty sprzed zmiany nazwy: czytany obok nowego, nowy ma pierwszeństwo
KATALOG = "formularz/katalog.js"  # każdy skill centrali musi mieć tu wpis (testy/formularz/test_katalog.py)
WZOR, OGOLNE = "wzor", "ogolne"
CELE = {"wzor": WZOR, "wzór": WZOR, "ogolne": OGOLNE, "ogólne": OGOLNE}
RODZAJE = ("zasada", "skill", "ustawienie")
NAZWY_CELU = {WZOR: "wzór", OGOLNE: "ogólne (~/.claude)"}


def czytaj(tekst):
    """(nagłówek, treść); nagłówek bez wymaganych pól → BladUzytkownika z opisem."""
    m = re.match(r"---\n(.*?)\n---\n?(.*)", tekst, re.S)
    if not m:
        raise M.BladUzytkownika("brak nagłówka między liniami „---”")
    naglowek = {}
    for linia in m.group(1).splitlines():
        if ":" in linia:
            k, v = linia.split(":", 1)
            naglowek[k.strip().lower()] = v.strip()
    rodzaj = naglowek.get("rodzaj", "")
    if rodzaj not in RODZAJE:
        raise M.BladUzytkownika(f"pole „rodzaj” musi być jednym z: {', '.join(RODZAJE)}")
    if rodzaj == "skill" and not naglowek.get("skill"):
        raise M.BladUzytkownika("skill bez pola „skill” (nazwa skilla w projekcie)")
    naglowek["cel"] = WZOR if rodzaj == "ustawienie" else CELE.get(naglowek.get("cel", "").lower(), WZOR)
    return naglowek, m.group(2).strip("\n") + "\n"


def _dopisz(tekst, linie, sekcja):
    """Linie na końcu sekcji (nagłówek dokładnie jak w pliku, do następnego nagłówka) albo na końcu pliku."""
    wiersze = tekst.splitlines()
    koniec = len(wiersze)
    if sekcja and sekcja in wiersze:
        start = wiersze.index(sekcja)
        poziom = len(sekcja) - len(sekcja.lstrip("#"))
        for i in range(start + 1, len(wiersze)):
            w = wiersze[i]
            if w.startswith("#") and len(w) - len(w.lstrip("#")) <= poziom:
                koniec = i
                break
    while koniec > 0 and not wiersze[koniec - 1].strip():
        koniec -= 1
    return "\n".join(wiersze[:koniec] + linie + wiersze[koniec:]).rstrip("\n") + "\n"


def _scal(cel, fragment):
    for k, v in fragment.items():
        if isinstance(v, dict) and isinstance(cel.get(k), dict):
            _scal(cel[k], v)
        elif isinstance(v, list) and isinstance(cel.get(k), list):
            cel[k] += [x for x in v if x not in cel[k]]
        else:
            cel[k] = copy.deepcopy(v)


def _json(tresc):
    tekst = re.sub(r"^```\w*\n|\n?```\s*$", "", tresc.strip())
    try:
        dane = json.loads(tekst)
    except ValueError as e:
        raise M.BladUzytkownika(f"ustawienie to nie poprawny JSON ({e})")
    if not isinstance(dane, dict):
        raise M.BladUzytkownika("ustawienie musi być obiektem JSON")
    return dane


def plan(miejsca, og, m, naglowek, tresc, cel):
    """(miejsce docelowe, plan) albo (miejsce, None), gdy cel już ma tę treść."""
    wzor = next(x for x in miejsca if x.wzor)
    rodzaj = naglowek["rodzaj"]
    cel = WZOR if rodzaj == "ustawienie" else cel
    docel = wzor if cel == WZOR else og
    if rodzaj == "zasada":
        sciezka = "CLAUDE.md" if cel == WZOR else G.ZASADY
        tekst = M.przenies_tekst(tresc, m, wzor) if cel == WZOR else tresc
        linie = [x for x in tekst.splitlines() if x.strip()]
        obecny = docel.czytaj(sciezka) or ""
        if set(linie) <= set(obecny.splitlines()):
            return docel, None
        return docel, M.Plan(f"zasada z {m.nazwa} ({NAZWY_CELU[cel]})",
                             [M.Zmiana(sciezka, _dopisz(obecny, linie, naglowek.get("sekcja")))])
    if rodzaj == "skill":
        nazwa = naglowek["skill"]
        if not SK._pliki(m, SK.WLACZONE, nazwa):
            raise M.BladUzytkownika(f"w {m.nazwa} nie ma skilla „{nazwa}”")
        lista = miejsca if cel == WZOR else M.z_ogolnymi(miejsca, og)
        p = SK.plan(lista, docel.id, "kopiuj", {"id": nazwa, "z": m.id})
        return docel, (p if p.zmiany else None)
    obecny = docel.czytaj(U.PLIK)
    stare = json.loads(obecny) if obecny else {"$schema": U.SCHEMAT}
    nowe = copy.deepcopy(stare)
    _scal(nowe, _json(tresc))
    if nowe == stare:
        return docel, None
    return docel, M.Plan(f"ustawienie z {m.nazwa} (wzór)", [M.Zmiana(U.PLIK, U._format(obecny, stare, nowe))])


def _odcisk(tekst):
    return hashlib.sha256(tekst.encode()).hexdigest()


def _pliki(m):
    """(folder względem projektu, plik) z obu folderów propozycji; nazwa z nowego zasłania tę samą z dawnego."""
    wynik, nazwy = [], set()
    for folder in (FOLDER, DAWNY_FOLDER):
        sciezka = m.plik(folder)
        for plik in sorted(sciezka.glob("*.md")) if sciezka.is_dir() else []:
            if plik.stem not in nazwy:
                nazwy.add(plik.stem)
                wynik.append((folder, plik))
    return wynik


def _tytul(naglowek, tresc, plik):
    if naglowek.get("rodzaj") == "skill":
        return naglowek.get("skill", plik.stem)
    pierwsza = next((x.strip("- ").strip() for x in tresc.splitlines() if x.strip()), plik.stem)
    return pierwsza if len(pierwsza) <= 70 else pierwsza[:67] + "…"


def pozycje(miejsca, og):
    wynik = []
    for m in miejsca:
        if m.wzor or m.ogolne:
            continue
        for folder, plik in _pliki(m):
            tekst = plik.read_text(encoding="utf-8", errors="replace")
            p = {"id": f"propozycja:{m.id}:{plik.stem}", "propozycja": True, "miejsce": m.id, "skad": m.nazwa,
                 "kierunek": "do-centrali", "odcisk": _odcisk(tekst), "nazwa": plik.stem, "rodzaj": "propozycja",
                 "folder": folder}
            try:
                naglowek, tresc = czytaj(tekst)
                docel, pl = plan(miejsca, og, m, naglowek, tresc, naglowek["cel"])
            except M.BladUzytkownika as blad:
                wynik.append({**p, "blad": f"Plik {folder}/{plik.name}: {blad}.", "opis": "propozycja nieczytelna"})
                continue
            if pl is None:
                continue
            wynik.append({**p, "rodzaj": naglowek["rodzaj"], "nazwa": _tytul(naglowek, tresc, plik), "cel": naglowek["cel"],
                          "dlaczego": naglowek.get("dlaczego", ""), "opis": f"propozycja z {m.nazwa}",
                          "zmiana_celu": naglowek["rodzaj"] != "ustawienie",
                          "roznica": "".join(M.roznica_wzgledem(docel.czytaj(z.sciezka), z.nowa, M.pokaz(docel, z.sciezka))
                                             for z in pl.zmiany)})
    return wynik


def przejmij(miejsca, og, pozycja, cel=None):
    """Zapis w centrali z commitem (ogólne od razu wgrane do ~/.claude). Zwraca wynik dla strony."""
    if pozycja.get("blad"):
        raise M.BladUzytkownika(pozycja["blad"])
    m = M.po_id(miejsca, pozycja["miejsce"])
    plik = m.plik(f"{pozycja.get('folder', FOLDER)}/{pozycja['id'].split(':', 2)[2]}.md")
    naglowek, tresc = czytaj(plik.read_text(encoding="utf-8"))
    cel = CELE.get(cel or "", naglowek["cel"])
    docel, pl = plan(miejsca, og, m, naglowek, tresc, cel)
    if pl is None:
        raise M.BladUzytkownika("Cel ma już tę treść: nie ma czego przejmować.")
    if docel.ogolne:
        _, skrot, wgrane = G.zapisz(docel, pl, M.znacznik(docel, pl))
        wynik = {"commit": skrot, "wgrane": wgrane, "opis": pl.opis}
    else:
        dziennik = M.Dziennik()
        M.zapisz(docel, pl, M.znacznik(docel, pl), dziennik)
        wynik = {"commit": M.zacommituj(docel, dziennik), "wgrane": [], "opis": pl.opis}
    if naglowek["rodzaj"] == "skill" and not _w_katalogu(docel.repo, naglowek["skill"]):
        wynik["uwaga"] = (f"Nowy skill {naglowek['skill']}: dopisz go do formularz/katalog.js i KATALOG.md "
                          "(np. w sesji centrali) – pilnuje tego test katalogu.")
    return wynik


def _w_katalogu(centrala, nazwa):
    try:
        return f'"{nazwa}"' in (centrala / KATALOG).read_text(encoding="utf-8")
    except OSError:
        return True  # bez katalogu (np. w testach) nie ma czego pilnować
