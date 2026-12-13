"""Skille i zasady ogólne: źródło w centrali (skrypty/globalne/), zapis z commitem w centrali i od razu wgranie
do ~/.claude tym samym skryptem co ./zainstaluj-globalne (skrypty/wgraj_globalne.sh, poprzednia wersja odłożona).
Rozjazd: plik w ~/.claude różni się od centrali (zmiana z innego projektu albo ręczna)."""
import os
import subprocess
from pathlib import Path

import miejsca as M

GLOBALNE = "skrypty/globalne"
WYBOR = "zasady-globalne.wybor"  # w centrali, poza gitem: krotka albo pelna; zapisuje ./zainstaluj-globalne
WERSJE = {"krotka": "skrypty/globalne/CLAUDE.md", "pelna": "skrypty/globalne/osobiste/CLAUDE.md"}
NAZWY_WERSJI = {"krotka": "krótka", "pelna": "pełna"}
DOMYSLNA = "pelna"  # bez znanej wersji kolumna pokazuje pełną (tam przejmuje też przejmij-globalne)
SKRYPT = Path(__file__).resolve().parents[1] / "wgraj_globalne.sh"
SKILLE, SKILLE_WYL = ".claude/skills", ".claude/skille-wylaczone"
ZASADY, ZASADY_WYL = ".claude/CLAUDE.md", ".claude/zasady-wylaczone.md"
NIEZNANA = ("nie wiem, której wersji zasad używasz w ~/.claude/CLAUDE.md (brak zapamiętanego wyboru, a treść nie pasuje "
            "ani do krótkiej, ani do pełnej). Uruchom ./zainstaluj-globalne i wybierz wersję.")


def wersja_zasad(centrala, dom):
    """(krotka|pelna, skąd: wybor|tresc) albo (None, None): zapamiętany wybór, a bez niego treść ~/.claude/CLAUDE.md."""
    centrala, dom = Path(centrala), Path(dom)
    try:
        zapis = (centrala / WYBOR).read_text(encoding="utf-8").strip()
    except OSError:
        zapis = ""
    if zapis:
        return (zapis, "wybor") if zapis in WERSJE else (None, None)
    try:
        obecne = (dom / ZASADY).read_bytes()
    except OSError:
        return None, None
    for wersja in (DOMYSLNA, *(w for w in WERSJE if w != DOMYSLNA)):
        try:
            if (centrala / WERSJE[wersja]).read_bytes() == obecne:
                return wersja, "tresc"
        except OSError:
            pass
    return None, None


def miejsce(centrala, dom):
    """Kolumna ogólnych dla skilli i zasad: pliki centrali pod ścieżkami jak w ~/.claude."""
    centrala, dom = Path(centrala).resolve(), Path(dom).resolve()
    g = centrala / GLOBALNE
    zasady = centrala / WERSJE[wersja_zasad(centrala, dom)[0] or DOMYSLNA]
    return M.Miejsce(M.OGOLNE, "Ogólne (~/.claude)", centrala, g, ogolne=True, dom=dom, przekierowania=(
        (SKILLE, g / "skills"), (SKILLE_WYL, g / "skille-wylaczone"),
        (ZASADY, zasady), (ZASADY_WYL, zasady.parent / "zasady-wylaczone.md")))


# --- porównanie centrali z ~/.claude

def _bajty(folder):
    """Pliki skilla (bez __pycache__) jako ścieżka względna → zawartość."""
    folder = Path(folder)
    if not folder.is_dir():
        return {}
    return {str(p.relative_to(folder)): p.read_bytes() for p in sorted(folder.rglob("*"))
            if p.is_file() and "__pycache__" not in p.relative_to(folder).parts}


def _w_claude(og, sciezka):
    return og.dom / sciezka


def stan_skilla(og, nazwa):
    """jest | rozjazd | nie-wgrany | tylko-w-claude | wylaczony | brak: skill w centrali względem ~/.claude/skills."""
    w_centrali = og.plik(f"{SKILLE}/{nazwa}")
    w_claude = _w_claude(og, f"{SKILLE}/{nazwa}")
    if (w_centrali / "SKILL.md").is_file():
        if not w_claude.is_dir():
            return "nie-wgrany"
        return "jest" if _bajty(w_centrali) == _bajty(w_claude) else "rozjazd"
    if (w_claude / "SKILL.md").is_file():
        return "tylko-w-claude"
    return "wylaczony" if (og.plik(f"{SKILLE_WYL}/{nazwa}") / "SKILL.md").is_file() else "brak"


def nazwy_w_claude(og):
    folder = _w_claude(og, SKILLE)
    return {p.name for p in folder.iterdir() if (p / "SKILL.md").is_file()} if folder.is_dir() else set()


def pliki_w_claude(og, nazwa):
    """Pliki tekstowe skilla z ~/.claude/skills (dla „tylko w ~/.claude” i przejęcia) i pominięte (binarne)."""
    tekstowe, pominiete = {}, []
    for sciezka, zawartosc in _bajty(_w_claude(og, f"{SKILLE}/{nazwa}")).items():
        try:
            tekstowe[sciezka] = zawartosc.decode("utf-8")
        except UnicodeDecodeError:
            pominiete.append(sciezka)
    return tekstowe, pominiete


def _tekst(p):
    try:
        return Path(p).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def roznica_skilla(og, nazwa):
    """Różnica centrala → ~/.claude dla skilla w rozjeździe (pliki tekstowe)."""
    centrala = _bajty(og.plik(f"{SKILLE}/{nazwa}"))
    claude = _bajty(_w_claude(og, f"{SKILLE}/{nazwa}"))
    wynik = []
    for s in sorted(set(centrala) | set(claude), key=lambda s: (s != "SKILL.md", s)):
        if centrala.get(s) == claude.get(s):
            continue
        try:
            a, b = (x.decode("utf-8") if x is not None else None for x in (centrala.get(s), claude.get(s)))
        except UnicodeDecodeError:
            wynik.append(f"Plik binarny {s} różni się.\n")
            continue
        wynik.append(M.roznica_wzgledem(a, b, s).replace(f"{s} (odniesienie)", f"centrala/{s}")
                     .replace(f"{s} (tutaj)", f"~/.claude/skills/{nazwa}/{s}"))
    return "".join(wynik)


def stan_zasad(og):
    """None (zgodne albo nic do porównania) albo słownik: stan rozjazd | nie-wgrane | nieznana-wersja, wersja, różnica."""
    wersja, skad = wersja_zasad(og.repo, og.dom)
    w_claude = _tekst(_w_claude(og, ZASADY))
    if wersja is None:
        if w_claude is None:
            return None
        stan = "nieznana-wersja"
    elif w_claude is None:
        stan = "nie-wgrane"
    elif w_claude == _tekst(og.repo / WERSJE[wersja]):
        return None
    else:
        stan = "rozjazd"
    plik = WERSJE[wersja or DOMYSLNA]
    roznica = M.roznica_wzgledem(_tekst(og.repo / plik), w_claude, "CLAUDE.md") \
        .replace("CLAUDE.md (odniesienie)", f"centrala/{plik}").replace("CLAUDE.md (tutaj)", "~/.claude/CLAUDE.md")
    return {"stan": stan, "wersja": wersja, "skad": skad, "plik": plik, "roznica": roznica}


def rozjazd(og):
    """Co w ~/.claude różni się od centrali: skille (nazwa → stan) i zasady (stan_zasad)."""
    nazwy = nazwy_w_claude(og)
    folder = og.plik(SKILLE)
    if folder.is_dir():
        nazwy |= {p.name for p in folder.iterdir() if (p / "SKILL.md").is_file()}
    skille = {n: s for n in sorted(nazwy) if (s := stan_skilla(og, n)) in ("rozjazd", "nie-wgrany", "tylko-w-claude")}
    return {"skille": skille, "zasady": stan_zasad(og)}


# --- przejęcie do centrali (plan jak każda zmiana: podgląd, zapis, commit)

def plan_przejecia(og, rodzaj, id_):
    """Plan „Przejmij do centrali”: treść z ~/.claude do pliku centrali (jak przejmij-globalne dla jednego pliku)."""
    if rodzaj == "skille":
        if not isinstance(id_, str) or not id_ or "/" in id_ or id_.startswith("."):
            raise M.BladUzytkownika(f"Zła nazwa skilla: „{id_}”.")
        pliki, pominiete = pliki_w_claude(og, id_)
        if not pliki:
            raise M.BladUzytkownika(f"Skilla {id_} nie ma w ~/.claude/skills.")
        if pominiete:
            raise M.BladUzytkownika(f"Skill {id_} ma pliki binarne ({', '.join(pominiete)}), których edytor nie przenosi. "
                                    "Uruchom przejmij-globalne w terminalu.")
        obecne = {s: og.czytaj(f"{SKILLE}/{id_}/{s}") for s in _bajty(og.plik(f"{SKILLE}/{id_}"))}
        zmiany = [M.Zmiana(f"{SKILLE}/{id_}/{s}", t) for s, t in sorted(pliki.items()) if obecne.get(s) != t]
        zmiany += [M.Zmiana(f"{SKILLE}/{id_}/{s}", None) for s in sorted(obecne) if s not in pliki]
        zmiany += [M.Zmiana(f"{SKILLE_WYL}/{id_}/{s}", None) for s in sorted(_bajty(og.plik(f"{SKILLE_WYL}/{id_}")))]
        opis = f"skill {id_}: przejęty z ~/.claude do centrali"
    elif rodzaj == "zasady":
        tekst = _tekst(_w_claude(og, ZASADY))
        if tekst is None:
            raise M.BladUzytkownika("Nie ma ~/.claude/CLAUDE.md do przejęcia.")
        zmiany = [M.Zmiana(ZASADY, tekst)] if tekst != og.czytaj(ZASADY) else []
        opis = f"zasady ogólne: przejęte z ~/.claude do centrali ({M.pokaz(og, ZASADY)})"
    else:
        raise M.BladUzytkownika("Przejąć do centrali można skill albo zasady ogólne.")
    if not zmiany:
        raise M.BladUzytkownika("Centrala ma już tę treść: nie ma czego przejmować.")
    return M.Plan(opis, zmiany)


# --- wgranie do ~/.claude

def _uruchom(og, co, arg):
    r = subprocess.run(["bash", str(SKRYPT), str(og.repo), co, arg], capture_output=True, text=True,
                       env={**os.environ, "HOME": str(og.dom)})
    if r.returncode != 0:
        raise M.BladUzytkownika(f"Wgranie do ~/.claude się nie udało: {(r.stderr or r.stdout).strip()}")
    linie = r.stdout.strip().splitlines()
    return linie[0], (linie[1] if len(linie) > 1 else None)


def wgraj_skill(og, nazwa):
    """Skill z centrali do ~/.claude/skills (gdy w centrali go nie ma: zdjęty z ~/.claude, z odłożeniem)."""
    cel = f"~/.claude/skills/{nazwa}"
    if (og.plik(f"{SKILLE}/{nazwa}") / "SKILL.md").is_file():
        stan, odlozone = _uruchom(og, "skill", nazwa)
        return {"nowy": f"{cel}: wgrany.", "bez-zmian": f"{cel}: już taki sam."}.get(
            stan, f"{cel}: wgrany, poprzednia wersja w {odlozone}.")
    stan, odlozone = _uruchom(og, "odloz-skill", nazwa)
    return f"{cel}: zdjęty, poprzednia wersja w {odlozone}." if stan == "odlozony" else f"{cel}: nie było go."


def wgraj_zasady(og, wersja):
    if wersja is None:
        raise M.BladUzytkownika("Zasady nie wgrane: " + NIEZNANA)
    stan, odlozone = _uruchom(og, "zasady", wersja)
    nazwa = NAZWY_WERSJI[wersja]
    return {"bez-zmian": f"~/.claude/CLAUDE.md: już ta wersja ({nazwa}).",
            "wgrane": f"~/.claude/CLAUDE.md: wgrana wersja {nazwa}."}.get(
        stan, f"~/.claude/CLAUDE.md: wgrana wersja {nazwa}, poprzednie zasady w {odlozone}.")


def _wgraj(og, zmiany, wersja):
    wynik = []
    skille = sorted({czesci[2] for z in zmiany if len(czesci := z.sciezka.split("/")) > 3
                     and "/".join(czesci[:2]) in (SKILLE, SKILLE_WYL)})
    for nazwa in skille:
        wynik.append(wgraj_skill(og, nazwa))
    if any(z.sciezka == ZASADY for z in zmiany):
        if wersja is None and wersja_zasad(og.repo, og.dom)[0] is None:
            wynik.append("Zasady zapisane w centrali, ale nie wgrane: " + NIEZNANA)
        else:
            wynik.append(wgraj_zasady(og, wersja or wersja_zasad(og.repo, og.dom)[0]))
    return wynik


def zapisz(og, plan, oczekiwany):
    """Zapis w centrali, od razu commit tych plików i wgranie do ~/.claude. Zwraca (ścieżki, skrót commita, wgrane)."""
    if not og.przekierowania:
        raise M.BladUzytkownika("To nie jest kolumna ogólnych z centrali.")
    if not plan.zmiany:
        raise M.BladUzytkownika("Ta zmiana niczego nie zmienia.")
    if M.znacznik(og, plan) != oczekiwany:
        raise M.BladUzytkownika("Pliki zmieniły się od podglądu. Odśwież i spróbuj jeszcze raz.")
    wersja = wersja_zasad(og.repo, og.dom)[0]  # przed zapisem: potem treść ~/.claude nie pasuje już do centrali
    repo = og.repo.resolve()
    sciezki = [str(M._bezpieczna(og, z.sciezka).relative_to(repo)) for z in plan.zmiany]
    obce = M._zmienione(repo) & set(sciezki)
    if obce:
        raise M.BladUzytkownika("Te pliki centrali mają niezacommitowane zmiany spoza edytora: " + ", ".join(sorted(obce))
                                + ". Zacommituj je albo odłóż i spróbuj jeszcze raz.")
    M._zapisz_pliki(og, plan.zmiany)
    r = M._git(repo, "add", "-A", "--", *sciezki)
    if r.returncode == 0:
        r = M._git(repo, "commit", "-q", "-m", f"Edytor (ogólne): {plan.opis}", "--", *sciezki)
    if r.returncode != 0:
        raise M.BladUzytkownika("Pliki centrali zapisane, ale commit się nie udał, więc nic nie wgrano do ~/.claude "
                                f"(sprawdź git status):\n{(r.stderr or r.stdout).strip()}")
    skrot = M._git(repo, "rev-parse", "--short", "HEAD").stdout.strip()
    return sciezki, skrot, _wgraj(og, plan.zmiany, wersja)


def przywroc(og, rodzaj, id_=None):
    """„Przywróć z centrali”: wgranie wersji centrali do ~/.claude z odłożeniem obecnej."""
    if rodzaj == "skille":
        if not isinstance(id_, str) or not (og.plik(f"{SKILLE}/{id_}") / "SKILL.md").is_file() or "/" in id_:
            raise M.BladUzytkownika(f"Skilla {id_} nie ma w centrali: nie ma czego przywracać.")
        return [wgraj_skill(og, id_)]
    if rodzaj == "zasady":
        return [wgraj_zasady(og, wersja_zasad(og.repo, og.dom)[0])]
    raise M.BladUzytkownika("Przywrócić z centrali można skill albo zasady ogólne.")


def uwagi(og, plan):
    """Zdania do podglądu: co zapis zrobi poza centralą."""
    wynik = ["zapis od razu robi commit w centrali i wgrywa zmianę do ~/.claude (poprzednią wersję odkłada do "
             "~/.claude/skille-poprzednie/)."]
    if any(z.sciezka == ZASADY for z in plan.zmiany) and wersja_zasad(og.repo, og.dom)[0] is None:
        wynik.append("zasady trafią tylko do centrali: " + NIEZNANA)
    return wynik
