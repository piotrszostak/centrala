"""Zasady w macierzy edytora: punkty listy z CLAUDE.md w sekcjach (# i ##); wyłączone w .claude/zasady-wylaczone.md.
Zasady ogólne: wersja zasad w centrali (skrypty/globalne/…/CLAUDE.md, wgrywana do ~/.claude/CLAUDE.md), wyłączone
w zasady-wylaczone.md obok niej.

Rozbiór zachowuje każdy znak pliku: złożenie niezmienionego rozbioru daje ten sam tekst, a zmiana dotyka tylko punktu.
Tożsamość punktu (id wiersza) to klucz sekcji i klucz punktu w formie wzoru, np. „praca z kodem/małe kroki”.
"""
import difflib
import json
import re
from dataclasses import dataclass

import historia
from miejsca import KATALOG, BladUzytkownika, Plan, Zmiana, bez_znacznikow, po_id, pokaz, przenies_tekst, roznica_wzgledem

NAZWA = "zasady"
PLIK = "CLAUDE.md"
PLIK_OGOLNY = ".claude/CLAUDE.md"  # w kolumnie ogólnych (przekierowany do pliku wersji w centrali)
WYLACZONE = ".claude/zasady-wylaczone.md"
POMIJANE_SEKCJE = {"ten projekt"}  # treść z natury inna w każdym projekcie
NAGLOWEK_SEKCJI = re.compile(r"#{1,2}[ \t]")
NAGLOWEK_MARKDOWN = re.compile(r"[ ]{0,3}#{1,6}([ \t]|$)")
ZNACZNIK = re.compile(r"__[A-Z_]+__")
SLOWA_KLUCZA = 8
DLUGOSC_NAZWY = 90


@dataclass
class Element:
    rodzaj: str  # "naglowek", "punkt" albo "tekst" (wszystko inne, linia po linii)
    tekst: str  # dokładne linie z pliku, z końcami linii


def rozbierz(tekst):
    """Elementy pliku: nagłówki # i ##, punkty „- ” z wciętymi liniami kontynuacji i reszta tekstu."""
    elementy, w_bloku_kodu = [], False
    for linia in (tekst or "").splitlines(keepends=True):
        tresc = linia.strip()
        if tresc and linia[0] in " \t" and elementy and elementy[-1].rodzaj == "punkt" and not w_bloku_kodu:
            elementy[-1].tekst += linia
        elif tresc.startswith(("```", "~~~")):
            w_bloku_kodu = not w_bloku_kodu
            elementy.append(Element("tekst", linia))
        elif w_bloku_kodu:
            elementy.append(Element("tekst", linia))
        elif NAGLOWEK_SEKCJI.match(linia):
            elementy.append(Element("naglowek", linia))
        elif linia.startswith("- "):
            elementy.append(Element("punkt", linia))
        else:
            elementy.append(Element("tekst", linia))
    return elementy


def zloz(elementy):
    return "".join(e.tekst for e in elementy)


def _slowa(tekst):
    return re.findall(r"\w+", ZNACZNIK.sub(" ", tekst).lower())


def _pierwsza_linia(punkt):
    linia = punkt.split("\n", 1)[0].rstrip("\r")
    return linia[2:] if linia.startswith("- ") else linia


def klucz(punkt):
    """Klucz punktu: słowa do pierwszego „:” (gdy jest ich najwyżej 8), inaczej pierwsze 8 słów; bez znaczników."""
    linia = _pierwsza_linia(punkt)
    glowa, dwukropek, _ = linia.partition(":")
    slowa = _slowa(glowa)
    if dwukropek and 0 < len(slowa) <= SLOWA_KLUCZA:
        return " ".join(slowa)
    return " ".join(_slowa(linia)[:SLOWA_KLUCZA])


def klucz_sekcji(naglowek):
    return " ".join(re.findall(r"\w+", (naglowek or "").lower()))


def nazwa_sekcji(naglowek):
    return (naglowek or "").strip().lstrip("#").strip()


def _krotko(punkt):
    """Początek punktu do opisu zmiany, np. „Małe kroki…”."""
    linia = _pierwsza_linia(punkt)
    glowa, dwukropek, _ = linia.partition(":")
    if dwukropek and 0 < len(glowa.split()) <= SLOWA_KLUCZA:
        return glowa.strip() + "…"
    slowa = linia.split()
    return " ".join(slowa[:5]) + ("…" if len(slowa) > 5 else "")


def _pusty(e):
    return e.rodzaj == "tekst" and not e.tekst.strip()


def _koniec_linii(elementy, pozycja):
    if pozycja > 0 and not elementy[pozycja - 1].tekst.endswith("\n"):
        elementy[pozycja - 1].tekst += "\n"


@dataclass
class Punkt:
    indeks: int
    tekst: str
    naglowek: "str | None"  # linia nagłówka sekcji w tym pliku (None: przed pierwszym nagłówkiem)


class Plik:
    """Rozbiór jednego pliku zasad miejsca; zmiany na elementach, potem tekst() do planu."""

    def __init__(self, miejsce, sciezka, wzor):
        self.miejsce, self.sciezka, self.wzor = miejsce, sciezka, wzor
        self.pierwotny = miejsce.czytaj(sciezka)
        self.elementy = rozbierz(self.pierwotny)
        self._spisz()

    def _wzorowy(self, tekst):
        return przenies_tekst(tekst, self.miejsce, self.wzor)

    def _spisz(self):
        """Punkty (id → Punkt) i sekcje (klucz → indeks nagłówka; -1 to tekst przed pierwszym nagłówkiem)."""
        self.punkty, self.sekcje = {}, {"": -1}
        naglowek, ksekcji = None, ""
        for i, e in enumerate(self.elementy):
            if e.rodzaj == "naglowek":
                naglowek, ksekcji = e.tekst, klucz_sekcji(self._wzorowy(e.tekst))
                self.sekcje.setdefault(ksekcji, i)
            elif e.rodzaj == "punkt" and ksekcji not in POMIJANE_SEKCJE:
                id_ = f"{ksekcji}/{klucz(self._wzorowy(e.tekst))}"
                n = 2
                if id_ in self.punkty:  # ten sam początek drugi raz w sekcji

                    while f"{id_} #{n}" in self.punkty:
                        n += 1
                    id_ = f"{id_} #{n}"
                self.punkty[id_] = Punkt(i, e.tekst, naglowek)

    def tekst(self):
        return zloz(self.elementy)

    def podmien(self, id_, tekst):
        self.elementy[self.punkty[id_].indeks].tekst = tekst
        self._spisz()

    def usun(self, id_):
        e, i = self.elementy, self.punkty[id_].indeks
        del e[i]
        if 0 < i < len(e) and _pusty(e[i - 1]) and _pusty(e[i]):
            del e[i]
        elif i == len(e) and e and _pusty(e[-1]):
            del e[-1]
        self._spisz()

    def dodaj(self, ksekcji, naglowek, tekst):
        """Punkt na koniec sekcji o tym kluczu; gdy jej brak, nowa sekcja na końcu pliku."""
        e, nowy = self.elementy, Element("punkt", tekst)
        if ksekcji not in self.sekcje:
            _koniec_linii(e, len(e))
            if e and not _pusty(e[-1]):
                e.append(Element("tekst", "\n"))
            e += [Element("naglowek", naglowek.rstrip("\r\n") + "\n"), Element("tekst", "\n"), nowy]
            return self._spisz()
        start = self.sekcje[ksekcji]
        koniec = next((i for i in range(start + 1, len(e)) if e[i].rodzaj == "naglowek"), len(e))
        punkty = [i for i in range(start + 1, koniec) if e[i].rodzaj == "punkt"]
        if punkty:
            _koniec_linii(e, punkty[-1] + 1)
            e.insert(punkty[-1] + 1, nowy)
            return self._spisz()
        pozycja = koniec
        while pozycja > start + 1 and _pusty(e[pozycja - 1]):
            pozycja -= 1
        wstaw = [nowy]
        if pozycja > 0:
            _koniec_linii(e, pozycja)
            wstaw.insert(0, Element("tekst", "\n"))
        if pozycja < len(e) and not _pusty(e[pozycja]):
            wstaw.append(Element("tekst", "\n"))
        e[pozycja:pozycja] = wstaw
        self._spisz()

    def bez_pustych_sekcji(self):
        """W pliku wyłączonych: nagłówki bez punktów i bez innego tekstu znikają razem z pustymi liniami."""
        e = self.elementy
        naglowki = [i for i, x in enumerate(e) if x.rodzaj == "naglowek"]
        for i in reversed(naglowki):
            koniec = next((j for j in range(i + 1, len(e)) if e[j].rodzaj == "naglowek"), len(e))
            if all(_pusty(x) for x in e[i + 1:koniec]):
                del e[i:koniec]
        self._spisz()

    def zmiana(self, usun_pusty=False):
        nowa = self.tekst()
        if usun_pusty and not nowa.strip():
            nowa = None
        if nowa == self.pierwotny or (nowa is None and self.pierwotny is None):
            return []
        return [Zmiana(self.sciezka, nowa)]


def plik_zasad(miejsce):
    return PLIK_OGOLNY if miejsce.ogolne else PLIK


def _pliki(miejsca, miejsce):
    wzor = miejsca[0]
    return Plik(miejsce, plik_zasad(miejsce), wzor), Plik(miejsce, WYLACZONE, wzor)


def macierz(miejsca):
    wzor = miejsca[0]
    spisy = {m.id: tuple(p.punkty for p in _pliki(miejsca, m)) for m in miejsca}
    sekcje = {}  # klucz sekcji → {id → wiersz}, w kolejności pierwszego pojawienia się
    for m in miejsca:
        for spis in spisy[m.id]:
            for id_, p in spis.items():
                grupa = sekcje.setdefault(id_.rsplit("/", 1)[0] if "/" in id_ else "", {})
                if all(id_ not in g for g in sekcje.values()):
                    nazwa = _pierwsza_linia(przenies_tekst(p.tekst, m, wzor))
                    if len(nazwa) > DLUGOSC_NAZWY:
                        nazwa = nazwa[:DLUGOSC_NAZWY - 1] + "…"
                    grupa[id_] = {"id": id_, "nazwa": nazwa, "opis": nazwa_sekcji(przenies_tekst(p.naglowek or "", m, wzor)),
                                  "komorki": {}}
    wzor_wl, _ = spisy[wzor.id]
    wiersze = [w for g in sekcje.values() for w in g.values()]
    for w in wiersze:
        id_ = w["id"]
        for m in miejsca:
            wl, wyl = spisy[m.id]
            if m.wzor:
                stan = "jest" if id_ in wl else ("wylaczony" if id_ in wyl else "brak")
            elif id_ in wl:
                if id_ not in wzor_wl:
                    stan = "tylko-tutaj"
                else:
                    z_wzoru = przenies_tekst(wzor_wl[id_].tekst, wzor, m)
                    stan = "jak-wzor" if z_wzoru.rstrip() == wl[id_].tekst.rstrip() else "inny"
            else:
                stan = "wylaczony" if id_ in wyl else "brak"
            w["komorki"][m.id] = stan
    return {"wiersze": wiersze}


def szczegoly(miejsca, miejsce_id, el_id):
    m = po_id(miejsca, miejsce_id)
    wl, wyl = _pliki(miejsca, m)
    p = wl.punkty.get(el_id) or wyl.punkty.get(el_id)
    plik = wl.sciezka if el_id in wl.punkty else WYLACZONE
    wynik = {"istnieje": p is not None, "wlaczony": el_id in wl.punkty, "tekst": p.tekst if p else "",
             "sekcja": nazwa_sekcji(p.naglowek) if p else "", "plik": pokaz(m, plik)}
    wzor = next(x for x in miejsca if x.wzor)
    wzor_p = _pliki(miejsca, wzor)[0].punkty.get(el_id) if not m.wzor and el_id in wl.punkty else None
    if wzor_p:
        z_wzoru = przenies_tekst(wzor_p.tekst, wzor, m)
        if z_wzoru.rstrip() != p.tekst.rstrip():  # jak stan „inny” w macierzy
            wynik["odniesienie"] = {"z": wzor.id, "roznica": roznica_wzgledem(z_wzoru, p.tekst, plik)}
    return wynik


def _sprawdz_tekst(tekst):
    tekst = str(tekst or "").replace("\r\n", "\n").rstrip() + "\n"
    if not tekst.startswith("- "):
        raise BladUzytkownika("Zasada musi zaczynać się od „- ” (punkt listy).")
    if any(NAGLOWEK_MARKDOWN.match(linia) for linia in tekst.split("\n")):
        raise BladUzytkownika("Zasada nie może zawierać nagłówka (linii zaczynającej się od #).")
    elementy = rozbierz(tekst)
    if len(elementy) != 1 or elementy[0].rodzaj != "punkt":
        raise BladUzytkownika("Zasada to jeden punkt: kolejne linie muszą być wcięte, bez pustych linii między nimi.")
    return tekst


def _dla(cel, tekst):
    return bez_znacznikow(tekst) if cel.ogolne else tekst


def _nazwa_miejsca(m, przyimek=""):
    if m.wzor:
        return {"z": "ze wzoru", "do": "do wzoru"}.get(przyimek, "wzór")
    return f"{przyimek} {m.nazwa}".strip()


def plan(miejsca, miejsce_id, akcja, dane):
    wynik = _plan(miejsca, miejsce_id, akcja, dane)
    dolacz_katalog(po_id(miejsca, miejsce_id), wynik)
    return wynik


def dolacz_katalog(cel, plan_):
    """Przy zmianie CLAUDE.md wzoru: zmiana formularz/katalog.js w tym samym planie albo uwaga, gdy wpis trzeba zrobić ręcznie."""
    zmiana = next((z for z in plan_.zmiany if z.sciezka == PLIK and z.nowa is not None), None)
    if not cel.wzor or not zmiana:
        return
    katalog, uwaga = _katalog_po_zmianie(cel, cel.czytaj(PLIK), zmiana.nowa)
    if katalog:
        plan_.zmiany.append(katalog)
    if uwaga:
        plan_.uwagi.append(uwaga)


def _id_zasad(wzor, tekst):
    """Id zasad po kolei (bez sekcji ze znacznikiem nazwy) z tekstu CLAUDE.md wzoru – tak, jak liczy je test katalogu."""
    plik = Plik(wzor, PLIK, wzor)
    plik.elementy = rozbierz(tekst or "")
    plik._spisz()
    return [i for i in plik.punkty if i.split("/")[0] != "__nazwa__"]


def _zmienione_poczatki(przed, po):
    """[(stare id, nowe id)]: zasady z nowym początkiem w tym samym miejscu pliku i w tej samej sekcji."""
    pary = []
    for co, a1, a2, b1, b2 in difflib.SequenceMatcher(None, przed, po, autojunk=False).get_opcodes():
        if co == "replace" and a2 - a1 == b2 - b1:
            pary += [(s, n) for s, n in zip(przed[a1:a2], po[b1:b2]) if s.rsplit("/", 1)[0] == n.rsplit("/", 1)[0]]
    return pary


def _katalog_po_zmianie(wzor, przed, po):
    """(Zmiana katalogu albo None, uwaga albo None) dla zmiany CLAUDE.md wzoru (tekst przed i po). Zasada z nowym
    początkiem: odwołanie w formularz/katalog.js poprawione. Nowa albo usunięta: uwaga, bo praktykę wybiera człowiek
    (pilnuje tego testy/formularz/test_katalog.py). Bez pliku katalogu: (None, None)."""
    katalog = wzor.czytaj(KATALOG)
    if katalog is None:
        return None, None
    przed, po, nowy = _id_zasad(wzor, przed), _id_zasad(wzor, po), katalog
    wpis = lambda id_: json.dumps(id_, ensure_ascii=False)  # noqa: E731
    for stare, nowe in _zmienione_poczatki(przed, po):
        if wpis(stare) in nowy and wpis(nowe) not in nowy and stare not in po:
            nowy = nowy.replace(wpis(stare), wpis(nowe))
    dopisac = [i for i in sorted(set(po) - set(przed)) if wpis(i) not in nowy]
    usunac = [i for i in sorted(set(przed) - set(po)) if wpis(i) in nowy]
    co = []
    if dopisac:
        co.append("dopisz do praktyki: " + ", ".join(f"„{i}”" for i in dopisac))
    if usunac:
        co.append("usuń odwołanie: " + ", ".join(f"„{i}”" for i in usunac))
    uwaga = ("zasady wzoru rozjadą się z formularz/katalog.js (" + "; ".join(co)
             + ") – zrób to np. w sesji centrali; do tego czasu przejmij-ogolne nie zrobi commita.") if co else None
    return (Zmiana(KATALOG, nowy) if nowy != katalog else None), uwaga


def _plan(miejsca, miejsce_id, akcja, dane):
    cel = po_id(miejsca, miejsce_id)
    id_ = str(dane.get("id") or "")
    if not id_:
        raise BladUzytkownika("Nie wiadomo, której zasady dotyczy zmiana.")
    wl, wyl = _pliki(miejsca, cel)
    jest = wl.punkty.get(id_) or wyl.punkty.get(id_)
    if akcja != "kopiuj" and jest is None:
        raise BladUzytkownika(f"Tej zasady nie ma w: {cel.nazwa}.")
    ksekcji = id_.rsplit("/", 1)[0] if "/" in id_ else ""

    if akcja == "edytuj":
        plik = wl if id_ in wl.punkty else wyl
        tekst = _dla(cel, _sprawdz_tekst(dane.get("tekst")))
        if tekst.rstrip() == jest.tekst.rstrip():
            raise BladUzytkownika("Treść zasady się nie zmieniła.")
        nowy_id = f"{ksekcji}/{klucz(przenies_tekst(tekst, cel, miejsca[0]))}"
        if nowy_id.split(" #")[0] != id_.split(" #")[0] and (nowy_id in wl.punkty or nowy_id in wyl.punkty):
            raise BladUzytkownika("W tej sekcji jest już zasada o takim początku: zmień początek albo edytuj tamtą.")
        plik.podmien(id_, tekst)
        return Plan(f"zasada „{_krotko(tekst)}”: nowa treść", plik.zmiana())
    if akcja == "wylacz":
        if id_ not in wl.punkty:
            raise BladUzytkownika("Ta zasada jest już wyłączona.")
        p = wl.punkty[id_]
        wl.usun(id_)
        if id_ in wyl.punkty:
            wyl.podmien(id_, p.tekst)
        else:
            wyl.dodaj(ksekcji, p.naglowek or "", p.tekst if p.tekst.endswith("\n") else p.tekst + "\n")
        return Plan(f"zasada „{_krotko(p.tekst)}”: wyłączona", wl.zmiana() + wyl.zmiana())
    if akcja == "wlacz":
        if id_ in wl.punkty:
            raise BladUzytkownika("Ta zasada jest już włączona.")
        p = wyl.punkty[id_]
        wyl.usun(id_)
        wyl.bez_pustych_sekcji()
        wl.dodaj(ksekcji, p.naglowek or "", p.tekst if p.tekst.endswith("\n") else p.tekst + "\n")
        return Plan(f"zasada „{_krotko(p.tekst)}”: włączona", wl.zmiana() + wyl.zmiana(usun_pusty=True))
    if akcja == "usun":
        plik = wl if id_ in wl.punkty else wyl
        plik.usun(id_)
        if plik is wyl:
            wyl.bez_pustych_sekcji()
        return Plan(f"zasada „{_krotko(jest.tekst)}”: usunięta", plik.zmiana(usun_pusty=plik is wyl))
    if akcja == "kopiuj":
        zrodlo = po_id(miejsca, str(dane.get("z") or ""))
        if zrodlo.id == cel.id:
            raise BladUzytkownika("Źródło i cel kopiowania to to samo miejsce.")
        z_wl, z_wyl = _pliki(miejsca, zrodlo)
        p = z_wl.punkty.get(id_) or z_wyl.punkty.get(id_)
        if p is None:
            raise BladUzytkownika(f"Tej zasady nie ma w: {zrodlo.nazwa}.")
        tekst = _dla(cel, przenies_tekst(p.tekst, zrodlo, cel))
        tekst = tekst if tekst.endswith("\n") else tekst + "\n"
        stary = wl.punkty.get(id_) or wyl.punkty.get(id_)
        nowsze = stary and historia.uwaga_kopii(cel, zrodlo, {(wl if id_ in wl.punkty else wyl).sciezka: (stary.tekst, tekst)})
        if id_ in wl.punkty:
            wl.podmien(id_, tekst)
        else:
            wl.dodaj(ksekcji, _dla(cel, przenies_tekst(p.naglowek or "", zrodlo, cel)), tekst)
        if id_ in wyl.punkty:  # kopia włącza zasadę: stara wyłączona wersja znika
            wyl.usun(id_)
            wyl.bez_pustych_sekcji()
        opis = f"zasada „{_krotko(tekst)}”: {_nazwa_miejsca(zrodlo, 'z')} {_nazwa_miejsca(cel, 'do')}"
        return Plan(opis, wl.zmiana() + wyl.zmiana(usun_pusty=True), uwagi=[nowsze] if nowsze else [])
    raise BladUzytkownika(f"Nieznana akcja: {akcja}.")
