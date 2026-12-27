"""Propozycje do centrali, które Claude zapisuje w projekcie: .claude/do-centrali/<nazwa>.md, nagłówek jak w skillach
(rodzaj: zasada | skill | ustawienie, cel: wzór | ogólne, dlaczego, opcjonalnie sekcja albo skill), pod nim treść.
Zasada trafia na koniec sekcji (albo pliku) w CLAUDE.md wzoru albo w zasadach ogólnych centrali; skill projektu –
do wzoru albo do skilli ogólnych; ustawienie (fragment JSON) – do ustawień wzoru (scalenie, listy bez powtórzeń),
a z „cel: projekt” – do .claude/settings.json samego projektu („Wgraj do projektu”: commit w projekcie, plik
propozycji znika; agent w projekcie nie może sam zmienić swoich ustawień). Ustawienie bez celu albo z innym – wzór.
Ustawienia samego projektu leżą w osobnym folderze .claude/do-projektu/<nazwa>.md (nagłówek: samo „dlaczego”, rodzaj
i cel wynikają z folderu); „cel: projekt” w do-centrali to zapis sprzed 2026-12-27, dalej czytany.
Pozycja znika, gdy cel już ma tę treść, a po przejęciu albo „Pomiń” – do kolejnej zmiany pliku propozycji.

Zasada:
- Same punkty „- ” (z wciętymi wierszami). Akapit albo lista numerowana to opis zadania dla centrali, a nie zasada:
  pozycja ze zleceniem dla sesji centrali i samym „Pomiń”. Nowy początek zasady wzoru zmienia też formularz/katalog.js.
- „sekcja” to nazwa nagłówka markdown, z krzyżykami albo bez („Praca” = „# Praca” = „## Praca”); nagłówek tego samego
  poziomu ma pierwszeństwo. Brak takiego nagłówka – na koniec pliku.
- Notatka dla edytora (pokazana przy propozycji, nie trafia do zasad): od pierwszego akapitu zaczynającego się od
  „Uwaga dla edytora”, „Notatka dla edytora” albo „Sprawdzenie” do końca; a gdy treść zaczyna się od listy – także od
  pierwszego akapitu (po pustym wierszu), który nie jest punktem listy ani jego wcięciem.
- Punkt listy, który już jest w pliku, nie jest dopisywany drugi raz. Punkt podobny do istniejącego punktu listy
  (difflib, podobieństwo co najmniej PODOBNE) zastępuje go w miejscu, razem z jego wciętymi wierszami; reszta na koniec sekcji.

Skill, którego projekt nie ma (Claude opisał go, a nie zbudował), i plik, którego edytor nie naniesie sam (np. proza
z nowym plikiem zamiast JSON-a): pozycja z treścią do podejrzenia, zleceniem dla sesji centrali i samym „Pomiń”."""
import copy
import difflib
import hashlib
import json
import re

import globalne as G
import miejsca as M
import skille as SK
import uprawnienia as U
import zasady as Z

FOLDER = ".claude/do-centrali"
DAWNY_FOLDER = ".claude/do-startera"  # projekty sprzed zmiany nazwy: czytany obok nowego, nowy ma pierwszeństwo
DO_PROJEKTU = ".claude/do-projektu"  # ustawienia tylko dla tego projektu; nic stąd nie idzie do centrali
WZOR, OGOLNE, PROJEKT = "wzor", "ogolne", "projekt"
CELE = {"wzor": WZOR, "wzór": WZOR, "ogolne": OGOLNE, "ogólne": OGOLNE}
RODZAJE = ("zasada", "skill", "ustawienie")
NAZWY_CELU = {WZOR: "wzór", OGOLNE: "ogólne (~/.claude)"}
RESTART = "Zacznij w {0} nową sesję Claude Code (restart), bo ustawienia wczytuje ona przy starcie."
PODOBNE = 0.8  # od tego podobieństwa (difflib.SequenceMatcher.ratio) nowy punkt listy zastępuje istniejący
ZNACZNIKI_NOTATKI = ("uwaga dla edytora", "notatka dla edytora", "sprawdzenie")
OPIS_SKILLA = "opis skilla – poproś Claude'a w centrali o zbudowanie, potem Pomiń"


def czytaj(tekst, folder=FOLDER):
    """(nagłówek, treść); nagłówek bez wymaganych pól → BladUzytkownika z opisem."""
    m = re.match(r"---\n(.*?)\n---\n?(.*)", tekst, re.S)
    if not m:
        raise M.BladUzytkownika("brak nagłówka między liniami „---”")
    naglowek = {}
    for linia in m.group(1).splitlines():
        if ":" in linia:
            k, v = linia.split(":", 1)
            naglowek[k.strip().lower()] = v.strip()
    if folder == DO_PROJEKTU:
        if naglowek.get("rodzaj", "ustawienie") != "ustawienie" or naglowek.get("cel", PROJEKT).lower() != PROJEKT:
            raise M.BladUzytkownika(f"w {DO_PROJEKTU}/ są tylko ustawienia tego projektu; propozycja dla centrali "
                                    f"należy do {FOLDER}/")
        naglowek.update(rodzaj="ustawienie", cel=PROJEKT)
    rodzaj = naglowek.get("rodzaj", "")
    if rodzaj not in RODZAJE:
        raise M.BladUzytkownika(f"pole „rodzaj” musi być jednym z: {', '.join(RODZAJE)}")
    if rodzaj == "skill" and not naglowek.get("skill"):
        raise M.BladUzytkownika("skill bez pola „skill” (nazwa skilla w projekcie)")
    cel = naglowek.get("cel", "").lower()
    if cel == PROJEKT and rodzaj != "ustawienie":
        raise M.BladUzytkownika("cel „projekt” jest tylko dla ustawień (rodzaj: ustawienie)")
    if rodzaj == "ustawienie":
        naglowek["cel"] = PROJEKT if cel == PROJEKT else WZOR
    else:
        naglowek["cel"] = CELE.get(cel, WZOR)
    return naglowek, m.group(2).strip("\n") + "\n"


def _punkt_listy(wiersz):
    return bool(re.match(r"([-*+]|\d+[.)])\s", wiersz))


def rozdziel(tresc):
    """(zasada, notatka dla edytora albo "") – reguła w docstringu modułu."""
    akapity = re.split(r"\n[ \t]*\n", tresc.strip("\n"))
    lista = _punkt_listy(akapity[0])
    for i, akapit in enumerate(akapity):
        znacznik = akapit.lower().startswith(ZNACZNIKI_NOTATKI)
        poza_lista = i > 0 and lista and not _punkt_listy(akapit) and not akapit[:1].isspace()
        if znacznik or poza_lista:
            return "\n\n".join(akapity[:i]) + "\n", "\n\n".join(akapity[i:]).strip()
    return tresc, ""


def _same_punkty(tekst):
    return all(e.rodzaj == "punkt" or not e.tekst.strip() for e in Z.rozbierz(tekst))


def _sekcja(wiersze, sekcja):
    """Indeks nagłówka o nazwie z „sekcja” (krzyżyki opcjonalne) albo None."""
    nazwa = (sekcja or "").lstrip("#").strip()
    if not nazwa:
        return None
    poziom = len(sekcja.strip()) - len(sekcja.strip().lstrip("#"))
    trafione = [(i, len(m.group(1))) for i, w in enumerate(wiersze)
                if (m := re.match(r"(#+)\s+(.*?)\s*$", w)) and m.group(2) == nazwa]
    return next((i for i, p in trafione if p == poziom), trafione[0][0] if trafione else None)


def _punkty(linie):
    """Punkty listy razem z wierszami ciągu dalszego (bez znacznika punktu); inne wiersze osobno."""
    punkty = []
    for linia in linie:
        if punkty and not _punkt_listy(linia) and _punkt_listy(punkty[-1][0]):
            punkty[-1].append(linia)
        else:
            punkty.append([linia])
    return punkty


def _zastepowany(wiersze, punkt, nowe):
    """Indeks istniejącego punktu listy, który ten punkt zastępuje (najbardziej podobny, co najmniej PODOBNE)."""
    if not _punkt_listy(punkt[0]):
        return None
    oceny = [(difflib.SequenceMatcher(None, w, punkt[0], autojunk=False).ratio(), i)
             for i, w in enumerate(wiersze) if _punkt_listy(w) and w not in nowe]
    ocena, i = max(oceny, default=(0, None))
    return i if ocena >= PODOBNE else None


def _dopisz(tekst, linie, sekcja):
    """Punkty zastępujące podobne – w miejscu; nowe – na końcu sekcji (do następnego nagłówka) albo pliku."""
    wiersze = tekst.splitlines()
    nowe, na_koniec = set(linie), []
    for punkt in _punkty(linie):
        if all(x in wiersze for x in punkt):
            continue
        i = _zastepowany(wiersze, punkt, nowe)
        if i is None:
            na_koniec += punkt
            continue
        j = i + 1
        while j < len(wiersze) and wiersze[j][:1].isspace() and wiersze[j].strip():
            j += 1
        wiersze[i:j] = punkt
    koniec = len(wiersze)
    start = _sekcja(wiersze, sekcja)
    if start is not None:
        poziom = len(wiersze[start]) - len(wiersze[start].lstrip("#"))
        for i in range(start + 1, len(wiersze)):
            w = wiersze[i]
            if w.startswith("#") and len(w) - len(w.lstrip("#")) <= poziom:
                koniec = i
                break
    while koniec > 0 and not wiersze[koniec - 1].strip():
        koniec -= 1
    return "\n".join(wiersze[:koniec] + na_koniec + wiersze[koniec:]).rstrip("\n") + "\n"


def _scal(cel, fragment):
    for k, v in fragment.items():
        if isinstance(v, dict) and isinstance(cel.get(k), dict):
            _scal(cel[k], v)
        elif isinstance(v, list) and isinstance(cel.get(k), list):
            cel[k] += [x for x in v if x not in cel[k]]
        else:
            cel[k] = copy.deepcopy(v)


BLOK_JSON = re.compile(r"^```(?:json)?[ \t]*\n(.*?)\n```[ \t]*$", re.M | re.S)


def rozdziel_ustawienie(tresc):
    """(fragment JSON, notatka albo ""): przy jednym bloku ```json wśród opisu – blok i opis osobno
    (agenci w projektach dopisują zdanie nad blokiem); inaczej cała treść, a błąd pokaże _json."""
    bloki = BLOK_JSON.findall(tresc)
    if len(bloki) != 1 or not BLOK_JSON.sub("", tresc).strip():
        return tresc, ""
    return bloki[0], re.sub(r"\n{3,}", "\n\n", BLOK_JSON.sub("", tresc)).strip()


def _json(tresc):
    tekst = re.sub(r"^```\w*\n|\n?```\s*$", "", rozdziel_ustawienie(tresc)[0].strip())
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
    cel = naglowek["cel"] if rodzaj == "ustawienie" else cel
    if cel == PROJEKT:
        return m, _plan_projektu(m, naglowek, tresc)
    docel = wzor if cel == WZOR else og
    if rodzaj == "zasada":
        sciezka = "CLAUDE.md" if cel == WZOR else G.ZASADY
        tresc = rozdziel(tresc)[0]
        tekst = M.przenies_tekst(tresc, m, wzor) if cel == WZOR else tresc
        linie = [x for x in tekst.splitlines() if x.strip()]
        obecny = docel.czytaj(sciezka) or ""
        if set(linie) <= set(obecny.splitlines()):
            return docel, None
        if not _same_punkty(tekst):
            raise M.BladUzytkownika("treść to nie lista punktów „- ”, więc wygląda na opis zadania dla centrali, a nie zasadę")
        pl = M.Plan(f"zasada z {m.nazwa} ({NAZWY_CELU[cel]})",
                    [M.Zmiana(sciezka, _dopisz(obecny, linie, naglowek.get("sekcja")))])
        Z.dolacz_katalog(docel, pl)
        return docel, pl
    if rodzaj == "skill":
        nazwa = naglowek["skill"]
        if _opis_skilla(m, naglowek):
            raise M.BladUzytkownika(f"Opis skilla „{nazwa}” (w {m.nazwa} nie ma takiego skilla): poproś Claude'a "
                                    "w sesji centrali o zbudowanie go, potem „Pomiń”.")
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


def _ustawienia(m):
    """Ustawienia projektu przed zmianą (pusty obiekt bez pliku); zepsuty JSON – BladUzytkownika."""
    tekst = m.czytaj(U.PLIK)
    try:
        dane = json.loads(tekst) if tekst is not None else {}
    except ValueError as e:
        raise M.BladUzytkownika(f"{U.PLIK} w {m.nazwa} to niepoprawny JSON ({e}): popraw go najpierw")
    if not isinstance(dane, dict):
        raise M.BladUzytkownika(f"{U.PLIK} w {m.nazwa} nie zawiera obiektu JSON")
    return dane


def _plan_projektu(m, naglowek, tresc):
    obecny = m.czytaj(U.PLIK)
    stare = _ustawienia(m) if obecny is not None else {"$schema": U.SCHEMAT}
    nowe = copy.deepcopy(stare)
    _scal(nowe, _json(tresc))
    if nowe == stare:
        return None
    dlaczego = naglowek.get("dlaczego", "")
    return M.Plan(f"uprawnienia: propozycja Claude'a{' – ' + dlaczego if dlaczego else ''}",
                  [M.Zmiana(U.PLIK, U._format(obecny, stare, nowe))])


def _zlecenie(m, plik, tekst, powod):
    """Gotowe polecenie dla sesji centrali: propozycja, której edytor nie naniesie sam."""
    return (f"Propozycja z projektu {m.nazwa} czeka w edytorze centrali, ale edytor nie naniesie jej sam: {powod}\n\n"
            f"Plik: {plik}\n\nTreść pliku:\n\n````markdown\n{tekst.rstrip()}\n````\n\n"
            "Co zrobić:\n"
            "1. Oceń, czy propozycja przyda się innym projektom. Jeśli tak, nanieś ją w centrali: dla nowych projektów "
            "we wzorze (`wzor/`), dla wszystkich sesji w ogólnych (`skrypty/globalne/`); nowy plik albo narzędzie – "
            f"obok podobnych. Jeśli dotyczy tylko projektu {m.nazwa}, powiedz mi to i niczego nie zmieniaj.\n"
            "2. Trzymaj się zasad centrali (CLAUDE.md, katalog formularza, wpis w docs/decyzje.md), sprawdź testami "
            "i zacommituj.\n"
            "3. Pliku w projekcie nie zmieniaj. Na koniec przypomnij mi, żebym przy tej propozycji w edytorze "
            "kliknął „Pomiń”.\n")


def _opis_skilla(m, naglowek):
    return naglowek["rodzaj"] == "skill" and not SK._pliki(m, SK.WLACZONE, naglowek["skill"])


def _odcisk(tekst):
    return hashlib.sha256(tekst.encode()).hexdigest()


def _pliki(m):
    """(folder względem projektu, plik, klucz do id pozycji). Nazwa z do-centrali zasłania tę samą z dawnego
    do-startera; do-projektu ma własne klucze, bo ta sama nazwa to tam inna propozycja."""
    sciezka = m.plik(DO_PROJEKTU)
    wynik = [(DO_PROJEKTU, p, f"do-projektu/{p.stem}") for p in (sorted(sciezka.glob("*.md")) if sciezka.is_dir() else [])]
    nazwy = set()
    for folder in (FOLDER, DAWNY_FOLDER):
        sciezka = m.plik(folder)
        for plik in sorted(sciezka.glob("*.md")) if sciezka.is_dir() else []:
            if plik.stem not in nazwy:
                nazwy.add(plik.stem)
                wynik.append((folder, plik, plik.stem))
    return wynik


def _tytul(naglowek, tresc, plik):
    if naglowek.get("rodzaj") == "skill":
        return naglowek.get("skill", plik.stem)
    if naglowek.get("rodzaj") == "ustawienie":  # pierwsza linia to „```json” albo „{”
        return plik.stem
    pierwsza = next((x.strip("- ").strip() for x in tresc.splitlines() if x.strip()), plik.stem)
    return pierwsza if len(pierwsza) <= 70 else pierwsza[:67] + "…"


def _pokaz(docel, sciezka):
    """Ścieżka w różnicy; w projekcie z jego nazwą, żeby nie pomylić z plikiem centrali."""
    return M.pokaz(docel, sciezka) if docel.wzor or docel.ogolne else f"{docel.nazwa}/{sciezka}"


def pozycje(miejsca, og):
    wynik = []
    for m in miejsca:
        if m.wzor or m.ogolne:
            continue
        for folder, plik, klucz in _pliki(m):
            tekst = plik.read_text(encoding="utf-8", errors="replace")
            p = {"id": f"propozycja:{m.id}:{klucz}", "propozycja": True, "miejsce": m.id, "skad": m.nazwa,
                 "kierunek": "do-centrali", "odcisk": _odcisk(tekst), "nazwa": plik.stem, "rodzaj": "propozycja",
                 "plik": f"{folder}/{plik.name}", "folder": folder}
            try:
                naglowek, tresc = czytaj(tekst, folder)
                if _opis_skilla(m, naglowek):
                    wynik.append({**p, "rodzaj": "skill", "nazwa": naglowek["skill"], "cel": naglowek["cel"],
                                  "dlaczego": naglowek.get("dlaczego", ""), "opis": OPIS_SKILLA, "opis_skilla": True,
                                  "tresc": tresc, "zlecenie": _zlecenie(
                                      m, plik, tekst, f"to opis skilla „{naglowek['skill']}”, którego projekt nie ma – "
                                      "trzeba go zbudować.")})
                    continue
                docel, pl = plan(miejsca, og, m, naglowek, tresc, naglowek["cel"])
            except M.BladUzytkownika as blad:
                powod = f"Plik {folder}/{plik.name}: {blad}."
                wynik.append({**p, "blad": powod, "opis": "propozycja nieczytelna – zrób ją w sesji centrali",
                              "tresc": tekst, "zlecenie": _zlecenie(m, plik, tekst, powod)})
                continue
            if pl is None:
                continue
            notatka = ""
            if naglowek["rodzaj"] == "zasada":
                notatka = rozdziel(tresc)[1]
            elif naglowek["rodzaj"] == "ustawienie":
                notatka = rozdziel_ustawienie(tresc)[1]
            if notatka:
                p["notatka"] = notatka
            p["opis"] = f"propozycja z {m.nazwa}"
            if naglowek["cel"] == PROJEKT:
                p["otwiera"], p["zamyka"] = U.skutki(miejsca, m.id, _ustawienia(m), json.loads(pl.zmiany[0].nowa))
                p["opis"] = f"ustawienie tylko dla {m.nazwa}"
            wynik.append({**p, "rodzaj": naglowek["rodzaj"], "nazwa": _tytul(naglowek, tresc, plik), "cel": naglowek["cel"],
                          "dlaczego": naglowek.get("dlaczego", ""),
                          "zmiana_celu": naglowek["rodzaj"] != "ustawienie",
                          "roznica": "".join(M.roznica_wzgledem(docel.czytaj(z.sciezka), z.nowa, _pokaz(docel, z.sciezka))
                                             for z in pl.zmiany)})
    return wynik


def przejmij(miejsca, og, pozycja, cel=None):
    """Zapis w centrali z commitem (ogólne od razu wgrane do ~/.claude). Zwraca wynik dla strony."""
    if pozycja.get("blad"):
        raise M.BladUzytkownika(pozycja["blad"])
    m = M.po_id(miejsca, pozycja["miejsce"])
    plik = m.plik(pozycja["plik"])
    naglowek, tresc = czytaj(plik.read_text(encoding="utf-8"), pozycja["folder"])
    cel = CELE.get(cel or "", naglowek["cel"])
    docel, pl = plan(miejsca, og, m, naglowek, tresc, cel)
    if pl is None:
        raise M.BladUzytkownika("Cel ma już tę treść: nie ma czego przejmować.")
    if docel is m:
        return _wgraj_do_projektu(m, pl, plik)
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
    elif naglowek["rodzaj"] == "zasada" and pl.uwagi:
        wynik["uwaga"] = " ".join(pl.uwagi)
    return wynik


def _wgraj_do_projektu(m, pl, plik):
    """Ustawienia do projektu z commitem w nim. Plik propozycji: zacommitowany i bez zmian – usunięty w tym samym
    commicie; nieśledzony – usunięty po commicie; śledzony ze zmianami – zostaje (pozycja i tak znika).
    Commit zatrzymany (np. bramka widzi niedokończoną pracę agenta): ustawienia zostają na dysku, bo bramka nowego
    projektu z kontenerem bez nich nie przejdzie; wynik ma wtedy „commit”: None i powód w uwadze."""
    sciezka = str(plik.resolve().relative_to(m.repo.resolve()))
    sledzony = M._git(m.repo, "ls-files", "--error-unmatch", "--", sciezka).returncode == 0
    if sledzony and sciezka not in M._zmienione(m.repo):
        pl.zmiany.append(M.Zmiana(str(plik.resolve().relative_to(m.tresc.resolve())), None))
    dziennik = M.Dziennik()
    M.zapisz(m, pl, M.znacznik(m, pl), dziennik)
    skrot, powod = M.zacommituj_albo_zostaw(m, dziennik)
    uwaga = f"{RESTART.format(m.nazwa)} {powod}".strip()
    if not sledzony:
        plik.unlink(missing_ok=True)
    return {"commit": skrot, "gdzie": m.nazwa, "wgrane": [], "opis": pl.opis, "uwaga": uwaga}


def _w_katalogu(centrala, nazwa):
    try:
        return f'"{nazwa}"' in (centrala / M.KATALOG).read_text(encoding="utf-8")
    except OSError:
        return True  # bez katalogu (np. w testach) nie ma czego pilnować
