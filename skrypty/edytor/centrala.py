"""Krok „1 Przejmij do centrali” w „Do zrobienia”: zmiany do przejęcia do centrali, każda z kierunkiem.
Ogólne: skille i zasady z ~/.claude różne od centrali. Z projektów: skille wzoru z liniami, których wzór nie miał,
oraz propozycje zapisane przez Claude'a w projekcie (propozycje.py). Kierunek z historii centrali: gdy treść w ~/.claude to
same dawne linie centrali, nowsza jest centrala („do-claude”, akcja „Wgraj”); nowe linie tylko w ~/.claude –
„do-centrali” („Przejmij”); nowe po obu stronach – „obie” (obie akcje, wybiera użytkownik).
„Pomiń” pamięta odcisk obu stron w pliku centrali poza gitem; pozycja wraca, gdy któraś strona się zmieni."""
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

import aktualizacja as A
import globalne as G
import historia as H
import miejsca as M
import propozycje as PR
import skille as SK

POMINIETE = ".edytor-pominiete.json"  # w centrali, poza gitem: {id: odcisk}
DO_CENTRALI, DO_CLAUDE, OBIE = "do-centrali", "do-claude", "obie"


def _kierunek(repo, pliki):
    """pliki: ścieżka względna w centrali → (bajty w centrali teraz, bajty w ~/.claude), tylko różne.
    Nowe linie w ~/.claude to te, których żadna wersja pliku w centrali nie miała; brakujące – linie centrali,
    których nie ma w ~/.claude. Bez nowych w ~/.claude nowsza jest centrala (wgranie odkłada starą wersję, więc
    niczego nie traci); nowe tylko w ~/.claude – do centrali; nowe i brakujące – „obie” (wybiera użytkownik)."""
    nowe, brakujace, _ = H.porownaj(repo, pliki)
    if not nowe:
        return DO_CLAUDE
    return OBIE if brakujace else DO_CENTRALI


OPISY = {DO_CENTRALI: "{0} w ~/.claude", DO_CLAUDE: "{1} w centrali",
         OBIE: "{0} w obu miejscach: zobacz różnicę i wybierz"}


def _bajty(tekst):
    return tekst.encode("utf-8") if tekst is not None else None


def _roznica(pliki, kierunek, nazwa_claude):
    """pliki: ścieżka w centrali → (bajty w centrali, bajty w ~/.claude). Różnica pokazuje to, co zrobi przycisk:
    przy „Wgraj” z ~/.claude do centrali (zielone dochodzi w ~/.claude), inaczej odwrotnie."""
    wynik = []
    for sciezka, (st, cl) in sorted(pliki.items()):
        try:
            st, cl = (b.decode("utf-8") if b is not None else None for b in (st, cl))
        except UnicodeDecodeError:
            wynik.append(f"Plik binarny {sciezka} różni się.\n")
            continue
        claude = nazwa_claude(sciezka)
        a, b, na, nb = (cl, st, claude, f"centrala/{sciezka}") if kierunek == DO_CLAUDE else (st, cl, f"centrala/{sciezka}", claude)
        wynik.append(M.roznica_wzgledem(a, b, sciezka).replace(f"{sciezka} (odniesienie)", na).replace(f"{sciezka} (tutaj)", nb))
    return "".join(wynik)


def _odcisk(*czesci):
    h = hashlib.sha256()
    for c in czesci:
        h.update(json.dumps(c, sort_keys=True, default=lambda b: H.hash_bloba(b)).encode())
    return h.hexdigest()


def _skill(og, nazwa, stan):
    w_centrali = G._bajty(og.plik(f"{G.SKILLE}/{nazwa}"))
    w_claude = G._bajty(G._w_claude(og, f"{G.SKILLE}/{nazwa}"))
    repo = og.repo.resolve()
    folder = og.plik(f"{G.SKILLE}/{nazwa}").resolve().relative_to(repo)
    rozne = {str(folder / s): (w_centrali.get(s), w_claude.get(s)) for s in set(w_centrali) | set(w_claude)
             if w_centrali.get(s) != w_claude.get(s)}
    kierunek = DO_CLAUDE if stan == "nie-wgrany" else _kierunek(repo, rozne)
    opis = {"nie-wgrany": "jest w centrali, brak w ~/.claude",
            "tylko-w-claude": "nowy w ~/.claude" if kierunek != DO_CLAUDE else "usunięty z centrali"}.get(
        stan, OPISY[kierunek].format("zmieniony", "nowszy"))
    return {"id": f"ogolne:skill:{nazwa}", "rodzaj": "skill", "nazwa": nazwa, "skad": "~/.claude", "kierunek": kierunek,
            "opis": opis, "roznica": _roznica(rozne, kierunek, lambda s: f"~/.claude/skills/{nazwa}/{Path(s).relative_to(folder)}"),
            "odcisk": _odcisk(w_centrali, w_claude)}


def _zasady(og, z):
    w_claude = G._tekst(G._w_claude(og, G.ZASADY))
    w_centrali = G._tekst(og.repo / z["plik"])
    pliki = {z["plik"]: (_bajty(w_centrali), _bajty(w_claude))}
    if z["stan"] == "nie-wgrane":
        kierunek = DO_CLAUDE
    elif z["stan"] == "rozjazd":
        kierunek = _kierunek(og.repo.resolve(), pliki)
    else:
        kierunek = DO_CENTRALI  # wersja nieznana: wgrać się nie da, zostaje przejęcie (jako pełna)
    opis = {"nie-wgrane": "brak ~/.claude/CLAUDE.md", "nieznana-wersja": "zmienione w ~/.claude (wersja nieznana)"}.get(
        z["stan"], OPISY[kierunek].format("zmienione", "nowsze"))
    return {"id": "ogolne:zasady", "rodzaj": "zasady", "nazwa": "Zasady ogólne", "skad": "~/.claude",
            "kierunek": kierunek, "opis": opis, "roznica": _roznica(pliki, kierunek, lambda s: "~/.claude/CLAUDE.md"), "odcisk": _odcisk(w_centrali, w_claude)}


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
    p = {"id": f"projekt:{m.id}:skill:{nazwa}", "rodzaj": "skill", "nazwa": nazwa, "skad": m.nazwa,
         "kierunek": kierunek, "opis": f"zmieniony w {m.nazwa}", "miejsce": m.id,
         "roznica": _roznica(rozne, DO_CENTRALI, lambda s: f"{m.nazwa}/{SK.WLACZONE}/{nazwa}/{Path(s).relative_to(folder)}"),
         "odcisk": _odcisk(we_wzorze, jako_wzor)}
    if kierunek == OBIE:
        scalone, powod = _scalenie(wzor, m, folder, we_wzorze, jako_wzor)
        if scalone:
            # Różnica pokazuje to, co zmieni „Scal do wzoru”: obecny wzór → wynik scalenia.
            obie = any(t != jako_wzor.get(s) for s, t in scalone.items())  # wzór zmieniony od wersji projektu
            p.update(scal=True, opis=f"zmieniony w {m.nazwa}, " + ("a wzór ma nowsze linie: „Scal do wzoru” połączy obie zmiany"
                                                                    if obie else "z poprawionymi liniami wzoru: „Scal do wzoru” je przeniesie"),
                     roznica=_roznica({str(folder / s): (_bajty(we_wzorze.get(s)), _bajty(t)) for s, t in scalone.items()},
                                      DO_CENTRALI, lambda s: f"wzór po scaleniu ({Path(s).relative_to(folder)})"))
        else:
            p["opis"] = (f"zmieniony w {m.nazwa}, ale bez nowszych linii wzoru ({powod}): "
                         f"różnicę scali /aktualizuj-projekt w {m.nazwa}")
    return p


def _scalenie(wzor, m, folder, we_wzorze, jako_wzor):
    """Scalenie trójstronne plików skilla w postaci wzoru: baza – wzór z wersji centrali zapisanej w projekcie,
    nasze – obecny wzór, ich – projekt. Zwraca ({ścieżka w skillu: nowa treść|None}, None) tylko ze zmienionymi
    plikami wzoru albo (None, powód), gdy scalić się nie da."""
    wersja = A._wersja_projektu(m)
    if not wersja:
        return None, "projekt nie ma zapisanej wersji centrali"
    if A._git(wzor.repo, "rev-parse", "-q", "--verify", f"{wersja}^{{commit}}").returncode != 0:
        return None, "wersji centrali z projektu nie ma w historii centrali"
    wynik = {}
    for s in sorted(set(we_wzorze) | set(jako_wzor)):
        nasze, ich = we_wzorze.get(s), jako_wzor.get(s)
        if nasze == ich:
            continue
        baza = A._tekst(A._blob(wzor.repo, wersja, str(folder / s))[0])
        if baza is False:
            return None, "plik binarny"
        if ich == baza:
            continue  # projekt tego pliku nie zmieniał
        if nasze == baza:
            wynik[s] = ich
        elif None in (baza, nasze, ich):
            return None, "plik dodany albo usunięty po obu stronach"
        else:
            wynik[s] = _scal_plik(baza, nasze, ich)
            if wynik[s] is None:
                return None, "te same linie zmienione po obu stronach"
    if not wynik:
        return None, "scalenie nic nie zmienia we wzorze"
    if "SKILL.md" in wynik and wynik["SKILL.md"] is None:
        return None, "projekt usunął SKILL.md"
    return wynik, None


def _scal_plik(baza, nasze, ich):
    """git merge-file -p: wynik bez konfliktu albo None."""
    with tempfile.TemporaryDirectory() as tmp:
        sciezki = []
        for nazwa, tresc in (("nasze", nasze), ("baza", baza), ("ich", ich)):
            (Path(tmp) / nazwa).write_text(tresc, encoding="utf-8")
            sciezki.append(str(Path(tmp) / nazwa))
        r = subprocess.run(["git", "merge-file", "-p", *sciezki], capture_output=True)
    return r.stdout.decode("utf-8") if r.returncode == 0 else None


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


def _pominiete(centrala):
    try:
        dane = json.loads((Path(centrala) / POMINIETE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return dane if isinstance(dane, dict) else {}


def pozycje(centrala, og, miejsca=()):
    """(pozycje do pokazania, liczba pominiętych)."""
    pom, wszystkie = _pominiete(centrala), _wszystkie(og, miejsca)
    widoczne = [p for p in wszystkie if pom.get(p["id"]) != p["odcisk"]]
    return widoczne, len(wszystkie) - len(widoczne)


def _pozycja(og, id_, miejsca=()):
    for p in _wszystkie(og, miejsca):
        if p["id"] == id_:
            return p
    raise M.BladUzytkownika("Nie ma takiej zmiany do przejęcia (może już przejęta?). Odśwież.")


def _rodzaj_i_id(p):
    return ("skille", p["nazwa"]) if p["rodzaj"] == "skill" else ("zasady", None)


def _zapisz_pominiete(centrala, pom):
    (Path(centrala) / POMINIETE).write_text(json.dumps(pom, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def przejmij(centrala, og, miejsca, id_, cel=None):
    p = _pozycja(og, id_, miejsca)
    if p.get("propozycja"):
        # Po przejęciu (także do innego celu niż w pliku) propozycja znika do kolejnej zmiany pliku.
        wynik = PR.przejmij(miejsca, og, p, cel)
        pom = _pominiete(centrala)
        pom[id_] = p["odcisk"]
        _zapisz_pominiete(centrala, pom)
        return wynik
    if p["kierunek"] == DO_CLAUDE:
        raise M.BladUzytkownika("Centrala ma nowszą wersję: przejęcie cofnęłoby ją. Użyj „Wgraj do ~/.claude”.")
    if "miejsce" not in p:
        plan = G.plan_przejecia(og, *_rodzaj_i_id(p))
        _, skrot, wgrane = G.zapisz(og, plan, M.znacznik(og, plan))
        return {"commit": skrot, "wgrane": wgrane, "opis": plan.opis}
    if p["kierunek"] == OBIE:
        # Przejęcie usunęłoby nowsze linie wzoru; scala „Scal do wzoru” albo /aktualizuj-projekt w projekcie.
        raise M.BladUzytkownika(f"Projekt {p['skad']} nie ma nowszych linii wzoru: przejęcie by je usunęło. "
                                + ("Użyj „Scal do wzoru”." if p.get("scal") else f"Różnicę scali /aktualizuj-projekt w {p['skad']}."))
    # Skill z projektu do wzoru: osobny dziennik, więc commit obejmuje tylko ten skill.
    wzor = next(m for m in miejsca if m.wzor)
    plan = SK.plan(miejsca, wzor.id, "kopiuj", {"id": p["nazwa"], "z": p["miejsce"]})
    dziennik = M.Dziennik()
    M.zapisz(wzor, plan, M.znacznik(wzor, plan), dziennik)
    skrot = M.zacommituj(wzor, dziennik)
    # Inne wersje tego skilla z projektów: „użyta inna wersja” – pominięte do kolejnej zmiany.
    pom = _pominiete(centrala)
    for inna in _wszystkie(og, miejsca):
        if inna.get("miejsce") and inna["nazwa"] == p["nazwa"] and inna["rodzaj"] == p["rodzaj"]:
            pom[inna["id"]] = inna["odcisk"]
    _zapisz_pominiete(centrala, pom)
    return {"commit": skrot, "wgrane": [], "opis": plan.opis}


def scal(og, miejsca, id_):
    """Skill z nowymi liniami w projekcie i we wzorze: wynik scalenia trójstronnego do wzoru, z commitem w centrali.
    Pozycja znika sama: wszystkie linie projektu są już w historii wzoru."""
    p = _pozycja(og, id_, miejsca)
    if not p.get("miejsce") or p.get("propozycja") or p["kierunek"] != OBIE:
        raise M.BladUzytkownika("Scalenie jest tylko dla skilla zmienionego i w projekcie, i we wzorze. Użyj „Przejmij”.")
    if not p.get("scal"):
        raise M.BladUzytkownika(f"Tego skilla nie da się scalić samoczynnie: {p['opis']}.")
    wzor = next(m for m in miejsca if m.wzor)
    m = next(x for x in miejsca if x.id == p["miejsce"])
    we_wzorze = SK._pliki(wzor, SK.WLACZONE, p["nazwa"])
    jako_wzor = {s: M.przenies_tekst(t, m, wzor) for s, t in SK._pliki(m, SK.WLACZONE, p["nazwa"]).items()}
    folder = wzor.plik(f"{SK.WLACZONE}/{p['nazwa']}").resolve().relative_to(wzor.repo.resolve())
    scalone, _ = _scalenie(wzor, m, folder, we_wzorze, jako_wzor)
    plan = M.Plan(f"skill {p['nazwa']}: scalenie zmian z projektu {m.nazwa} do wzoru",
                  [M.Zmiana(f"{SK.WLACZONE}/{p['nazwa']}/{s}", t) for s, t in sorted(scalone.items())])
    dziennik = M.Dziennik()
    M.zapisz(wzor, plan, M.znacznik(wzor, plan), dziennik)
    return {"commit": M.zacommituj(wzor, dziennik), "wgrane": [], "opis": plan.opis}


def wgraj(og, miejsca, id_):
    p = _pozycja(og, id_, miejsca)
    if p.get("propozycja"):
        raise M.BladUzytkownika("Propozycję z projektu przejmuje się do centrali, nie wgrywa.")
    if "miejsce" in p:
        raise M.BladUzytkownika("Do projektu zmiany z centrali nanosi „Aktualizuj” w kroku „3 Aktualizuj projekty”.")
    if p["rodzaj"] == "skill" and p["kierunek"] == DO_CLAUDE:
        # Też skill usunięty z centrali (historia to potwierdza): wgranie zdejmuje go z ~/.claude z odłożeniem.
        return {"wgrane": [G.wgraj_skill(og, p["nazwa"])]}
    return {"wgrane": G.przywroc(og, *_rodzaj_i_id(p))}


def pomin(centrala, og, miejsca, id_):
    p = _pozycja(og, id_, miejsca)
    pom = _pominiete(centrala)
    pom[id_] = p["odcisk"]
    _zapisz_pominiete(centrala, pom)
    return {"pominiete": id_}


def obsluz(edytor, metoda, czesci, dane, miejsca):
    """API pod /api/centrala[/przejmij|/scal|/wgraj|/pomin]. Zwraca (kod, obiekt JSON)."""
    og = edytor.ogolne()
    if czesci == [] and metoda == "GET":
        widoczne, pominiete = pozycje(edytor.centrala, og, miejsca)
        return 200, {"pozycje": widoczne, "pominiete": pominiete}
    id_ = (dane or {}).get("id", "")
    if metoda == "POST" and czesci in (["przejmij"], ["scal"], ["wgraj"], ["pomin"]):
        with edytor.blokada:
            if czesci == ["przejmij"]:
                return 200, przejmij(edytor.centrala, og, miejsca, id_, (dane or {}).get("cel"))
            if czesci == ["scal"]:
                return 200, scal(og, miejsca, id_)
            if czesci == ["wgraj"]:
                return 200, wgraj(og, miejsca, id_)
            return 200, pomin(edytor.centrala, og, miejsca, id_)
    return 404, {"blad": "Nie ma takiego adresu."}
