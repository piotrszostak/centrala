"""Skille w macierzy edytora: .claude/skills/<nazwa>/ (wyłączone w .claude/skille-wylaczone/<nazwa>/).

Kolumna skilli ogólnych pokazuje i zmienia źródło w starterze (skrypty/globalne/skills/); zapis wgrywa je do
~/.claude/skills (globalne.py). Skill ogólny działa w każdym projekcie, chyba że projekt wyłącza go wpisem
w skillOverrides; jego kopia w .claude/skille-wylaczone/ projektu to tylko stara kopia zapasowa."""
import json
import re
import subprocess
from datetime import datetime

import globalne
import historia
from miejsca import (BladUzytkownika, Plan, Zmiana, _zmienione, bez_znacznikow, po_id, przenies_tekst,
                     roznica_wzgledem)
from miejsca import z_ogolnymi as _z_ogolnymi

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


def z_ogolnymi(miejsca, dom):
    """Miejsca dla zakładek skilli i zasad: wzór, kolumna ogólnych (starter, wgrywany do <dom>/.claude), potem projekty."""
    return _z_ogolnymi(miejsca, globalne.miejsce(miejsca[0].repo, dom))


def _kolumna_ogolnych(miejsca):
    return next((m for m in miejsca if m.ogolne), None)


def _nadpisanie(miejsce, nazwa):
    """Wartość skillOverrides dla skilla w ustawieniach miejsca (lokalne ważniejsze niż wspólne) albo None."""
    wynik = None
    for plik in USTAWIENIA:
        try:
            wpisy = json.loads(miejsce.czytaj(plik) or "{}").get("skillOverrides", {})
        except (ValueError, AttributeError):
            continue
        if isinstance(wpisy, dict) and isinstance(wpisy.get(nazwa), str):
            wynik = wpisy[nazwa]
    return wynik


def _komorka(miejsca, m, nazwa, pliki_wzoru, pliki_ogolne):
    """(stan, folder z treścią tej komórki albo None) skilla w miejscu."""
    wzor = miejsca[0]
    wl, wyl = _pliki(m, WLACZONE, nazwa), _pliki(m, WYLACZONE, nazwa)
    if m.ogolne:
        if not m.przekierowania:
            return ("jest", WLACZONE) if wl else ("brak", None)
        st = globalne.stan_skilla(m, nazwa)
        return st, {"jest": WLACZONE, "rozjazd": WLACZONE, "nie-wgrany": WLACZONE, "wylaczony": WYLACZONE}.get(st)
    if m.wzor:
        return ("jest", WLACZONE) if wl else (("wylaczony", WYLACZONE) if wyl else ("brak", None))
    if pliki_ogolne:  # skill ogólny: wyłącza go tylko skillOverrides, kopia w skille-wylaczone się nie liczy
        nadpisanie = _nadpisanie(m, nazwa)
        if nadpisanie == "off":
            return "wylaczony-ogolny", (WLACZONE if wl else None)
        if not wl:
            return ("tylko-recznie" if nadpisanie == "user-invocable-only" else "dziala-ogolny"), None
    elif wyl and not wl:
        return "wylaczony", WYLACZONE
    elif not wl:
        return "brak", None
    if pliki_wzoru:
        z_wzoru = {k: przenies_tekst(v, wzor, m) for k, v in pliki_wzoru.items()}
        return ("jak-wzor" if z_wzoru == wl else "inny"), WLACZONE
    if pliki_ogolne:
        return ("jak-ogolny" if pliki_ogolne == wl else "inny"), WLACZONE
    return "tylko-tutaj", WLACZONE


def _komorki(miejsca, nazwa):
    pliki_wzoru = _pliki(miejsca[0], WLACZONE, nazwa)
    og = _kolumna_ogolnych(miejsca)
    pliki_ogolne = _pliki(og, WLACZONE, nazwa) if og else {}
    if og and og.przekierowania and not pliki_ogolne:  # skill tylko w ~/.claude też działa w projektach
        pliki_ogolne = globalne.pliki_w_claude(og, nazwa)[0]
    return {m.id: _komorka(miejsca, m, nazwa, pliki_wzoru, pliki_ogolne) for m in miejsca}


def stan(miejsca, nazwa):
    """Stan skilla w każdym miejscu, względem wzoru (porównanie po zamianie znaczników) albo skilla ogólnego."""
    return {id_: s for id_, (s, _) in _komorki(miejsca, nazwa).items()}


def _historia(miejsce):
    """Daty ostatnich commitów plików skilli (ścieżka względem repo → czas) i pliki z niezacommitowanymi zmianami.
    None, gdy miejsce nie ma gita (jak zwykle ~/.claude)."""
    repo = miejsce.repo
    if not (repo / ".git").exists():
        return None
    foldery = [str(miejsce.plik(f).relative_to(repo)) for f in (WLACZONE, WYLACZONE)]
    r = subprocess.run(["git", "-C", str(repo), "-c", "core.quotePath=false", "log", "--format=%x00%ct", "--name-only",
                        "--", *foldery], capture_output=True, text=True)
    daty, kiedy = {}, None
    for linia in r.stdout.splitlines():
        if linia.startswith("\0"):
            kiedy = int(linia[1:])
        elif linia and kiedy is not None:
            daty.setdefault(linia, kiedy)
    return daty, _zmienione(repo)


def _data(miejsce, folder, nazwa, historia):
    """Data ostatniej zmiany plików skilla (dzień, godzina z sekundami, znacznik t): z commita, a przy
    niezacommitowanych zmianach albo bez gita z pliku."""
    korzen = miejsce.plik(f"{folder}/{nazwa}")
    pliki = [p for p in korzen.rglob("*")
             if p.is_file() and not p.is_symlink() and "__pycache__" not in p.relative_to(korzen).parts]
    if not pliki:
        return None
    zrodlo, t = "plik", None
    if historia is not None:
        daty, zmienione = historia
        sciezki = [str(p.relative_to(miejsce.repo)) for p in pliki]
        if any(s in zmienione or s not in daty for s in sciezki):
            zrodlo = "zmiany"
        else:
            zrodlo, t = "commit", max(daty[s] for s in sciezki)
    if t is None:
        t = int(max(p.stat().st_mtime for p in pliki))
    kiedy = datetime.fromtimestamp(t)
    return {"data": kiedy.date().isoformat(), "czas": kiedy.strftime("%H:%M:%S"), "zrodlo": zrodlo, "t": t}


def macierz(miejsca):
    nazwy = set()
    for m in miejsca:
        nazwy |= _nazwy(m, WLACZONE) | (set() if m.ogolne and not m.przekierowania else _nazwy(m, WYLACZONE))
        if m.przekierowania:
            nazwy |= globalne.nazwy_w_claude(m)
    historie = {m.id: _historia(m) for m in miejsca}
    wzor = miejsca[0]
    wiersze = []
    for n in sorted(nazwy):
        zrodlo = next((m for m in miejsca if (m.plik(f"{WLACZONE}/{n}/SKILL.md")).is_file()), None)
        tekst = zrodlo.czytaj(f"{WLACZONE}/{n}/SKILL.md") if zrodlo else ""
        komorki = _komorki(miejsca, n)
        daty, tresci = {}, {}
        for m in miejsca:
            folder = komorki[m.id][1]
            data = _data(m, folder, n, historie[m.id]) if folder else None
            if data:
                daty[m.id] = data
                tresci[m.id] = json.dumps({k: przenies_tekst(v, m, wzor) for k, v in _pliki(m, folder, n).items()},
                                          sort_keys=True)
        najnowsza = []
        if len(set(tresci.values())) > 1:
            t = max(d["t"] for d in daty.values())
            najnowsza = [id_ for id_, d in daty.items() if d["t"] == t]
        wiersze.append({"id": n, "nazwa": n, "opis": opis(tekst), "komorki": {k: s for k, (s, _) in komorki.items()},
                        "daty": daty, "najnowsza": najnowsza})
    return {"wiersze": wiersze}



def _porownanie(miejsca, m, nazwa, wl):
    """Przy stanie „inny”: z czym porównano (wzór albo ogólny) i różnica plików, po zamianie znaczników wzoru."""
    if stan(miejsca, nazwa)[m.id] != "inny":
        return None
    wzor, og = miejsca[0], _kolumna_ogolnych(miejsca)
    pliki_wzoru = _pliki(wzor, WLACZONE, nazwa)
    if pliki_wzoru:
        z, odniesienie = wzor, {k: przenies_tekst(v, wzor, m) for k, v in pliki_wzoru.items()}
    else:
        z, odniesienie = og, _pliki(og, WLACZONE, nazwa) or globalne.pliki_w_claude(og, nazwa)[0]
    sciezki = sorted(set(odniesienie) | set(wl), key=lambda s: (s != "SKILL.md", s))
    return {"z": z.id, "roznica": "".join(roznica_wzgledem(odniesienie.get(s), wl.get(s), s) for s in sciezki)}


def _szczegoly_ogolnych(m, el_id):
    """Kolumna ogólnych: pliki ze startera i rozjazd z ~/.claude; skill tylko w ~/.claude do odczytu i przejęcia."""
    st = globalne.stan_skilla(m, el_id)
    if st == "tylko-w-claude":
        pliki, pominiete = globalne.pliki_w_claude(m, el_id)
        return {"pliki": pliki, "wlaczony": True, "istnieje": True, "pominiete": pominiete, "tylko_odczyt": True,
                "rozjazd": {"stan": st}}
    folder = WYLACZONE if st == "wylaczony" else WLACZONE
    pliki, pominiete = _przegladaj(m, folder, el_id)
    wynik = {"pliki": pliki, "wlaczony": folder == WLACZONE, "istnieje": bool(pliki), "pominiete": pominiete}
    if st == "rozjazd":
        wynik["rozjazd"] = {"stan": st, "roznica": globalne.roznica_skilla(m, el_id)}
    elif st == "nie-wgrany":
        wynik["rozjazd"] = {"stan": st}
    return wynik


def szczegoly(miejsca, miejsce_id, el_id):
    m = po_id(miejsca, miejsce_id)
    if m.przekierowania:
        return _szczegoly_ogolnych(m, el_id)
    wl, pominiete = _przegladaj(m, WLACZONE, el_id)
    og = _kolumna_ogolnych(miejsca)
    if og and not m.ogolne and not m.wzor and (_pliki(og, WLACZONE, el_id)
                                                  or og.przekierowania and globalne.pliki_w_claude(og, el_id)[0]):
        ogolny = {"stan": stan(miejsca, el_id)[m.id], "stara_kopia": bool(_pliki(m, WYLACZONE, el_id)),
                  "nadpisanie": _nadpisanie(m, el_id)}
        if not wl:
            return {"pliki": {}, "wlaczony": False, "istnieje": False, "pominiete": [], "ogolny": ogolny}
        wynik = {"pliki": wl, "wlaczony": True, "istnieje": True, "pominiete": pominiete, "ogolny": ogolny}
    elif not wl and not m.ogolne:
        wl_wyl, pominiete = _przegladaj(m, WYLACZONE, el_id)
        return {"pliki": wl_wyl, "wlaczony": False, "istnieje": bool(wl_wyl), "pominiete": pominiete}
    else:
        wynik = {"pliki": wl, "wlaczony": True, "istnieje": bool(wl), "pominiete": pominiete}
    porownanie = _porownanie(miejsca, m, el_id, wl) if wl else None
    if porownanie:
        wynik["odniesienie"] = porownanie
    return wynik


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
    if m.ogolne and not m.przekierowania:
        raise BladUzytkownika("Skille ogólne zmieniasz w kolumnie ogólnych ze startera.")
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
            if m.ogolne:
                bez_znacznikow(tresc)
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
        og = _kolumna_ogolnych(miejsca)
        pliki = _pliki(zrodlo, WLACZONE, n)
        if not pliki and not zrodlo.wzor and og and _pliki(og, WLACZONE, n):
            raise BladUzytkownika(f"W {zrodlo.nazwa} jest tylko stara kopia zapasowa skilla ogólnego {n}. "
                                  f"Skopiuj go z kolumny {og.nazwa}.")
        pliki = pliki or _pliki(zrodlo, WYLACZONE, n)
        if not pliki:
            raise BladUzytkownika(f"Skilla {n} nie ma w miejscu {zrodlo.nazwa}.")
        nowe = {s: przenies_tekst(t, zrodlo, m) for s, t in pliki.items()}
        if m.ogolne:
            for t in nowe.values():
                bez_znacznikow(t)
        zmiany = [Zmiana(f"{WLACZONE}/{n}/{s}", t) for s, t in nowe.items() if wl.get(s) != t]
        zmiany += [Zmiana(f"{WLACZONE}/{n}/{s}", None) for s in wl if s not in nowe]
        zmiany += [Zmiana(f"{WYLACZONE}/{n}/{s}", None) for s in wyl]
        opis_ = f"skill {n}: {_nazwa_miejsca(zrodlo, 'z')} {_nazwa_miejsca(m, 'do')}"
        nowsze = historia.uwaga_kopii(m, zrodlo, {f"{folder}/{n}/{s}": (obecne.get(s), nowe.get(s))
                                                  for folder, obecne in ((WLACZONE, wl), (WYLACZONE, wyl)) if obecne
                                                  for s in set(obecne) | set(nowe)})
    elif akcja == "usun":
        zmiany = _usun(m, n, WLACZONE) + _usun(m, n, WYLACZONE)
        if not zmiany:
            raise BladUzytkownika(f"Skilla {n} nie ma {gdzie}.")
        opis_ = f"skill {n}: usunięcie {gdzie}"
    else:
        raise BladUzytkownika(f"Nieznana akcja dla skilli: „{akcja}”.")

    if not zmiany:
        raise BladUzytkownika("Ta zmiana niczego nie zmienia: treść jest taka sama.")
    uwagi = [nowsze] if akcja == "kopiuj" and nowsze else []
    if m.ogolne:
        skill_md = f"{WLACZONE}/{n}/SKILL.md"
        po = any(z.sciezka == skill_md and z.nowa is not None for z in zmiany) or (
            bool(wl) and not any(z.sciezka == skill_md and z.nowa is None for z in zmiany))
        if po != bool(wl):
            uwagi.append(f"lista skilli ogólnych {'zyskuje' if po else 'traci'} {n}: "
                         f"{'dopisz' if po else 'usuń'} wpis w formularz/katalog.js i KATALOG.md "
                         "(pilnuje tego test katalogu), np. w sesji startera.")
    return Plan(opis_, zmiany, _poluzowania(m, zmiany), uwagi)
