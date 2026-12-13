"""Zestawy poziomów (karta „Poziomy” → „Zestawy”): co każdy poziom ustawia w .claude/settings.json projektu.
Kolumny to pliki ustawień poziomów w centrali (poziom.plik_ustawien) udające miejsca wzoru, więc tabela, panel,
plan i podgląd różnic są te same co w karcie Uprawnienia. Zmiany czekają na commit razem ze zmianami wzoru."""
from dataclasses import dataclass
from pathlib import Path

import miejsca as M
import poziom as P
import uprawnienia as U

NAZWA = "zestawy"
PRZEDROSTEK = "zestaw-"


@dataclass(frozen=True)
class MiejsceZestawu(M.Miejsce):
    """Plik ustawień poziomu jako .claude/settings.json; inne ścieżki (np. hooki) jak we wzorze centrali.
    tresc to centrala, żeby zapis mieścił się w granicach miejsca; bez przekierowań (te oznaczają ogólne)."""
    plik_poziomu: "Path | None" = None

    def plik(self, sciezka):
        if sciezka == U.PLIK:
            return self.plik_poziomu
        return self.tresc / "wzor" / sciezka


def miejsca(centrala):
    centrala = Path(centrala)
    return [MiejsceZestawu(id=PRZEDROSTEK + p, nazwa=f"{i}. {P.NAZWY[p]}", repo=centrala, tresc=centrala, wzor=True,
                           plik_poziomu=P.plik_ustawien(centrala, p))
            for i, p in enumerate(P.POZIOMY, 1)]


class _DziennikWzoru:
    """Wpisy zapisu trafiają pod wzór centrali: jeden przycisk commita na dole strony, jak dla zmian wzoru."""

    def __init__(self, dziennik, wzor):
        self.dziennik, self.wzor = dziennik, wzor

    def dodaj(self, _miejsce, opis, sciezki):
        self.dziennik.dodaj(self.wzor, opis, sciezki)

    def sciezki(self, _miejsce):
        return self.dziennik.sciezki(self.wzor)


def _plan(kolumny, miejsce, akcja, dane):
    plan = U.plan(kolumny, miejsce.id, akcja, dane)
    plan.opis = f"zestaw {miejsce.nazwa}: {plan.opis}"
    if plan.zmiany:
        plan.uwagi.append(f"Sprawdź opis poziomu {miejsce.nazwa} pod tabelą: czy zalety, wady i wymagania "
                          "dalej zgadzają się z ustawieniami.")
    return plan


def obsluz(edytor, metoda, czesci, zapytanie, dane, wszystkie):
    """/api/zestawy/(macierz|szczegoly|podglad|zapisz|opisy|opis)."""
    kolumny = miejsca(edytor.centrala)
    co = czesci[0] if len(czesci) == 1 else None
    if co == "macierz" and metoda == "GET":
        wynik = U.macierz(kolumny)
        wynik["kolumny"] = [{"id": m.id, "nazwa": m.nazwa, "wzor": True, "sciezka": str(m.plik_poziomu)} for m in kolumny]
        return 200, wynik
    if co == "opisy" and metoda == "GET":
        return 200, {"poziomy": P.opisy_poziomow(edytor.centrala), "plik": P.PLIK_OPISOW}
    if co == "opis" and metoda == "POST":  # opis jednego poziomu; commit przyciskiem na dole, pod wzorem
        wzor = next(m for m in wszystkie if m.wzor)
        poziom = str(dane.get("poziom", ""))
        with edytor.blokada:
            M.sprawdz_obce(wzor, [P.PLIK_OPISOW], edytor.dziennik)
            wynik = P.zapisz_opis_poziomu(edytor.centrala, poziom, dane.get("zdanie", ""), dane.get("szczegoly"))
            edytor.dziennik.dodaj(wzor, f"opis poziomu {wynik['numer']}. {wynik['nazwa']}", [P.PLIK_OPISOW])
        return 200, {"poziom": wynik, "niezacommitowane": edytor.dziennik.stan(wzor)}
    if co == "szczegoly" and metoda == "GET":
        return 200, U.szczegoly(kolumny, zapytanie.get("miejsce", ""), zapytanie.get("id", ""))
    if co in ("podglad", "zapisz") and metoda == "POST":
        miejsce = M.po_id(kolumny, dane.get("miejsce", ""))
        plan = _plan(kolumny, miejsce, dane.get("akcja", ""), dane.get("dane") or {})
        if co == "podglad":
            from serwer import roznica  # przy wywołaniu: serwer importuje ten moduł
            pokaz = lambda s: str(miejsce.plik(s).relative_to(miejsce.repo))  # noqa: E731
            return 200, {"opis": plan.opis, "poluzowania": plan.poluzowania, "uwagi": plan.uwagi,
                         "znacznik": M.znacznik(miejsce, plan),
                         "zmiany": [{"sciezka": pokaz(z.sciezka), "usuniecie": z.nowa is None,
                                     "roznica": roznica(miejsce.czytaj(z.sciezka), z.nowa, pokaz(z.sciezka))}
                                    for z in plan.zmiany]}
        wzor = next(m for m in wszystkie if m.wzor)
        with edytor.blokada:
            sciezki = M.zapisz(miejsce, plan, dane.get("znacznik", ""), _DziennikWzoru(edytor.dziennik, wzor))
        return 200, {"zapisane": sciezki, "niezacommitowane": edytor.dziennik.stan(wzor)}
    return 404, {"blad": "Nie ma takiego adresu."}
