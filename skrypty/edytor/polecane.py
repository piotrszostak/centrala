"""Polecane ustawienia formularza startu z odpowiedzi projektów: agent zapisuje je przy starcie na czacie
w .claude/odpowiedzi-startu.json (formularz/START.md). Gdy większość projektów, i co najmniej dwa, wybrała inaczej
niż „polecane” w formularz/katalog.js, edytor to proponuje; przyjęcie zmienia katalog i robi commit w centrali.
Odrzucenie zapisuje wartość i liczbę głosów w formularz/polecane-odrzucone.json (commit w centrali): propozycja
wraca dopiero przy większej liczbie głosów za tą samą wartością."""
import json
from collections import Counter
from pathlib import Path

import miejsca as M

PLIK = ".claude/odpowiedzi-startu.json"
KATALOG = "formularz/katalog.js"
POCZATEK = "window.CENTRALA_CATALOG ="
DAWNY_POCZATEK = "window.STARTER_CATALOG ="  # katalog sprzed zmiany nazwy: też się wczytuje
ODRZUCONE = "formularz/polecane-odrzucone.json"
MIN_GLOSOW = 2


def czytaj_katalog(centrala):
    """(tekst przed JSON-em, dane): reszta pliku po znaku równości to czysty JSON (jak w testach formularza)."""
    tekst = (Path(centrala) / KATALOG).read_text(encoding="utf-8")
    poczatek = POCZATEK if POCZATEK in tekst else DAWNY_POCZATEK
    i = tekst.index(poczatek) + len(poczatek)
    return tekst[:i], json.loads(tekst[i:].strip().removesuffix(";"))


def _zapisz_katalog(centrala, poczatek, dane):
    (Path(centrala) / KATALOG).write_text(f"{poczatek} {json.dumps(dane, indent=2, ensure_ascii=False)};\n",
                                         encoding="utf-8")


def _czytaj_odrzucone(centrala):
    """{id: {"wartosc", "glosy"}}; brak albo zepsuty plik i złe wpisy znaczą „nic odrzuconego”."""
    try:
        dane = json.loads((Path(centrala) / ODRZUCONE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(dane, dict):
        return {}
    return {k: w for k, w in dane.items() if isinstance(w, dict) and isinstance(w.get("wartosc"), str)
            and type(w.get("glosy")) is int}


def _odrzucona(odrzucone, id_, wartosc, glosy):
    w = odrzucone.get(id_)
    return bool(w) and w["wartosc"] == wartosc and glosy <= w["glosy"]


def _odpowiedzi(miejsca):
    wynik = []
    for m in miejsca:
        if m.wzor or m.ogolne:
            continue
        try:
            dane = json.loads(m.plik(PLIK).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue  # brak pliku albo zepsuty: projekt się nie liczy
        if isinstance(dane, dict):
            wynik.append({k: dane.get(k) if isinstance(dane.get(k), dict) else {} for k in ("answers", "practiceModes")})
    return wynik


def _glosowanie(wartosci, obecna, dozwolone):
    """(wartość, głosy, z ilu) albo None: wygrywa wartość inna niż obecna, z większością i co najmniej MIN_GLOSOW."""
    wartosci = [w for w in wartosci if isinstance(w, str) and w in dozwolone]  # zły zapis projektu się nie liczy
    if not wartosci:
        return None
    wartosc, glosy = Counter(wartosci).most_common(1)[0]
    if wartosc == obecna or glosy < MIN_GLOSOW or glosy * 2 <= len(wartosci):
        return None
    return wartosc, glosy, len(wartosci)


def _kandydaci(katalog):
    """(id propozycji, tytuł, obecna, {wartość: etykieta}, część odpowiedzi, id w odpowiedziach, ustaw(wartość, powód))."""
    tryby = {m["id"]: m["label"] for m in katalog["modes"]}
    for g in katalog["practiceGroups"]:
        for p in g["practices"]:
            yield (f"praktyka:{p['id']}", p["title"], p["recommended"], tryby, "practiceModes", p["id"],
                   lambda w, powod, p=p: p.update(recommended=w, recommendedReason=powod))
    for q in (q for r in katalog["chapters"] for q in r["questions"]):
        if q["type"] != "single":
            continue
        obecna = next((o["value"] for o in q["options"] if o.get("recommended")), None)
        yield (f"pytanie:{q['id']}", q["label"], obecna, {o["value"]: o["label"] for o in q["options"]}, "answers",
               q["id"], lambda w, powod, q=q: _polec_opcje(q, w, powod))


def _polec_opcje(pytanie, wartosc, powod):
    for o in pytanie["options"]:
        if o["value"] == wartosc:
            o.update(recommended=True, recommendedReason=powod)
        else:
            o.pop("recommended", None)
            o.pop("recommendedReason", None)


def _policz(katalog, miejsca, odrzucone):
    odpowiedzi = _odpowiedzi(miejsca)
    for id_, tytul, obecna, etykiety, czesc, klucz, ustaw in _kandydaci(katalog):
        g = _glosowanie([o[czesc].get(klucz) for o in odpowiedzi], obecna, etykiety)
        if g and not _odrzucona(odrzucone, id_, g[0], g[1]):
            yield {"id": id_, "rodzaj": id_.split(":")[0], "tytul": tytul, "obecne": etykiety.get(obecna, "brak"),
                   "wartosc": g[0], "etykieta": etykiety[g[0]], "glosy": g[1], "z": g[2]}, ustaw


def propozycje(centrala, miejsca):
    return [p for p, _ in _policz(czytaj_katalog(centrala)[1], miejsca, _czytaj_odrzucone(centrala))]


def _aktualna(centrala, katalog, miejsca, id_, wartosc, plik):
    """Odmowa przy obcych zmianach w pliku do zapisu; (propozycja, ustaw) albo odmowa, gdy już jej nie ma."""
    if plik in M._zmienione(Path(centrala).resolve()):
        raise M.BladUzytkownika(f"{plik} ma niezacommitowane zmiany. Zacommituj je albo odłóż i spróbuj jeszcze raz.")
    trafienie = next(((p, ustaw) for p, ustaw in _policz(katalog, miejsca, _czytaj_odrzucone(centrala))
                      if p["id"] == id_ and p["wartosc"] == wartosc), None)
    if not trafienie:
        raise M.BladUzytkownika("Ta propozycja jest już nieaktualna. Odśwież edytor.")
    return trafienie


def _commit(centrala, plik, opis):
    repo = Path(centrala).resolve()
    r = M._git(repo, "add", "--", plik)
    if r.returncode == 0:
        r = M._git(repo, "commit", "-q", "-m", opis, "--", plik)
    if r.returncode != 0:
        raise M.BladUzytkownika(f"{plik} zapisany, ale commit się nie udał (sprawdź git status):\n{(r.stderr or r.stdout).strip()}")
    return {"commit": M._git(repo, "rev-parse", "--short", "HEAD").stdout.strip(), "opis": opis}


def przyjmij(centrala, miejsca, id_, wartosc):
    poczatek, katalog = czytaj_katalog(centrala)
    p, ustaw = _aktualna(centrala, katalog, miejsca, id_, wartosc, KATALOG)
    ustaw(wartosc, f"Tak wybrała większość projektów ({p['glosy']} z {p['z']}).")
    _zapisz_katalog(centrala, poczatek, katalog)
    return _commit(centrala, KATALOG,
                   f"Formularz: polecane z odpowiedzi projektów – {p['tytul']}: {p['etykieta']} ({p['glosy']} z {p['z']})")


def odrzuc(centrala, miejsca, id_, wartosc):
    """Zapamiętuje odrzucenie (jedno na ustawienie: nowsze zastępuje starsze) i robi commit w centrali."""
    p, _ = _aktualna(centrala, czytaj_katalog(centrala)[1], miejsca, id_, wartosc, ODRZUCONE)
    odrzucone = _czytaj_odrzucone(centrala)
    odrzucone[id_] = {"wartosc": wartosc, "glosy": p["glosy"]}
    (Path(centrala) / ODRZUCONE).write_text(json.dumps(odrzucone, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
                                           encoding="utf-8")
    return _commit(centrala, ODRZUCONE,
                   f"Formularz: odrzucona propozycja polecanych – {p['tytul']}: {p['etykieta']} ({p['glosy']} z {p['z']})")


def obsluz(edytor, metoda, czesci, dane, miejsca):
    """API edytora pod /api/polecane[/przyjmij|/odrzuc]. Zwraca (kod, obiekt JSON)."""
    if czesci == [] and metoda == "GET":
        return 200, {"propozycje": propozycje(edytor.centrala, miejsca)}
    if czesci == ["przyjmij"] and metoda == "POST":
        with edytor.blokada:
            return 200, przyjmij(edytor.centrala, miejsca, dane.get("id", ""), dane.get("wartosc", ""))
    if czesci == ["odrzuc"] and metoda == "POST":
        with edytor.blokada:
            return 200, odrzuc(edytor.centrala, miejsca, dane.get("id", ""), dane.get("wartosc", ""))
    return 404, {"blad": "Nie ma takiego adresu."}
