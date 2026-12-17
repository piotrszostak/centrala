"""Poziom wpływu Claude'a na komputer w projekcie. Przewodnik jest w skrypty/poziomy.sh, opisy poziomów
w skrypty/poziomy-opisy.txt; tu odczyt poziomu projektu, plik ustawień poziomu (to samo przypisanie co
poziom_plik_ustawien), odczyt i zapis opisów oraz zmiana poziomu w edytorze przez ./zabezpiecz-projekt."""
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

import miejsca as M

POZIOMY = ("izolacja", "pytania", "swobodnie", "kontener")
NAZWY = {"izolacja": "Izolacja", "pytania": "Projekt i pytania", "swobodnie": "Swobodnie", "kontener": "Kontener"}
PLIK = ".claude/poziom"  # zapisują go ./zaloz-projekt i ./zabezpiecz-projekt
_USTAWIENIA = {
    "izolacja": "wzor/.claude/settings.json",
    "pytania": "skrypty/ustawienia-bez-izolacji.json",
    "swobodnie": "skrypty/ustawienia-swobodnie.json",
    "kontener": "skrypty/ustawienia-kontener.json",
}
# Dawne źródło ustawień poziomu (jak poziom_dawny_plik_ustawien): w wersjach centrali bez pliku z _USTAWIENIA.
DAWNE_USTAWIENIA = {"kontener": "skrypty/ustawienia-bez-izolacji.json"}


def plik_ustawien(centrala, poziom):
    return Path(centrala) / _USTAWIENIA[poziom]


def _zapisany(tresc):
    p = Path(tresc) / PLIK
    if not p.is_file():
        return None
    for linia in p.read_text(encoding="utf-8").splitlines():
        linia = linia.strip()
        if linia and not linia.startswith("#"):
            return linia if linia in POZIOMY else None
    return None


def poziom_projektu(tresc):
    """(poziom, "zapisany" | "rozpoznany"). Bez zapisu: sandbox → izolacja, skrypt kontenera → kontener,
    reszta → pytania (projekty sprzed poziomów „bez izolacji”; swobodnie rozpoznać się nie da)."""
    zapisany = _zapisany(tresc)
    if zapisany:
        return zapisany, "zapisany"
    try:
        dane = json.loads((Path(tresc) / ".claude" / "settings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        dane = {}
    sandbox = dane.get("sandbox") if isinstance(dane, dict) else None
    if isinstance(sandbox, dict) and sandbox.get("enabled"):
        return "izolacja", "rozpoznany"
    if (Path(tresc) / "claude-w-kontenerze").is_file():
        return "kontener", "rozpoznany"
    return "pytania", "rozpoznany"


def tresc_pliku(poziom):
    return ("# Poziom wpływu Claude'a na komputer (izolacja|pytania|swobodnie|kontener).\n"
            "# Zmieniasz go ./zabezpiecz-projekt albo w edytorze centrali, nie ręcznie.\n"
            f"{poziom}\n")


# --- opisy poziomów: skrypty/poziomy-opisy.txt (format na początku pliku; czyta go też poziomy.sh) -----

PLIK_OPISOW = "skrypty/poziomy-opisy.txt"
RODZAJE = ("+", "−", "!")  # zaleta, wada, ograniczenie albo wymaganie
_ZDANIE = "zdanie: "


def _sekcje_opisow(centrala):
    """(linie pliku, {poziom: (indeks nagłówka, indeks końca sekcji)})."""
    plik = Path(centrala) / PLIK_OPISOW
    try:
        linie = plik.read_text(encoding="utf-8").split("\n")
    except OSError as e:
        raise M.BladUzytkownika(f"Nie da się odczytać opisów poziomów ({PLIK_OPISOW}): {e.strerror}.")
    naglowki = [(i, linia[1:-1]) for i, linia in enumerate(linie) if linia.startswith("[") and linia.endswith("]")]
    sekcje = {p: (i, naglowki[n + 1][0] if n + 1 < len(naglowki) else len(linie)) for n, (i, p) in enumerate(naglowki)}
    brak = [p for p in POZIOMY if p not in sekcje]
    if brak:
        raise M.BladUzytkownika(f"W {PLIK_OPISOW} brak sekcji poziomu: {', '.join(brak)}.")
    return linie, sekcje


def _opis_z_linii(poziom, linie):
    """Opis poziomu z linii jego sekcji; punkt z wciętym dalszym ciągiem to jeden tekst (linie łączy spacja)."""
    opis = {"id": poziom, "numer": POZIOMY.index(poziom) + 1, "nazwa": NAZWY[poziom], "zdanie": "", "szczegoly": []}
    for linia in linie:
        if not linia.strip() or linia.startswith("#"):
            continue
        if linia.startswith(_ZDANIE):
            opis["zdanie"] = linia[len(_ZDANIE):]
        elif linia[:1] in RODZAJE:
            opis["szczegoly"].append({"rodzaj": linia[0], "tekst": linia[1:].strip()})
        elif linia[:1].isspace() and opis["szczegoly"]:
            opis["szczegoly"][-1]["tekst"] += " " + linia.strip()
        else:
            raise M.BladUzytkownika(f"Nie rozumiem linii w sekcji [{poziom}] pliku {PLIK_OPISOW}: „{linia}”.")
    return opis


def opisy_poziomow(centrala):
    """Opisy czterech poziomów w kolejności numerów:
    [{id, numer, nazwa, zdanie, szczegoly: [{rodzaj: "+"|"−"|"!", tekst}]}]."""
    linie, sekcje = _sekcje_opisow(centrala)
    return [_opis_z_linii(p, linie[sekcje[p][0] + 1:sekcje[p][1]]) for p in POZIOMY]


def _jedna_linia(tekst, co):
    if not isinstance(tekst, str) or not tekst.strip():
        raise M.BladUzytkownika(f"{co} nie może być puste.")
    if tekst.splitlines() != [tekst] or any(ord(z) < 32 for z in tekst):
        raise M.BladUzytkownika(f"{co} musi być jedną linią tekstu (bez znaków nowej linii).")
    return tekst.strip()


def zapisz_opis_poziomu(centrala, poziom, zdanie, szczegoly):
    """Zapisuje zdanie i punkty jednego poziomu w PLIK_OPISOW; reszta pliku zostaje co do znaku. Punkt
    o niezmienionym rodzaju i tekście zachowuje swoje dawne linie (np. łamanie na ekranie przewodnika).
    Zwraca nowy opis poziomu jak w opisy_poziomow."""
    if poziom not in POZIOMY:
        raise M.BladUzytkownika(f"Nie znam poziomu „{poziom}”.")
    zdanie = _jedna_linia(zdanie, "Zdanie poziomu")
    if not isinstance(szczegoly, list):
        raise M.BladUzytkownika("Punkty poziomu muszą być listą.")
    punkty = []
    for punkt in szczegoly:
        if not isinstance(punkt, dict) or punkt.get("rodzaj") not in RODZAJE:
            raise M.BladUzytkownika("Każdy punkt ma rodzaj „+” (zaleta), „−” (wada) albo „!” (ograniczenie).")
        punkty.append((punkt["rodzaj"], _jedna_linia(punkt.get("tekst"), "Tekst punktu")))
    linie, sekcje = _sekcje_opisow(centrala)
    poczatek, koniec = sekcje[poziom]
    stare = linie[poczatek + 1:koniec]
    tresc = [i for i, linia in enumerate(stare) if linia.strip() and not linia.startswith("#")]
    ogon = stare[tresc[-1] + 1:] if tresc else stare  # puste linie i komentarze przed następną sekcją
    grupy = []  # linie każdego dawnego punktu: linia z rodzajem i wcięty dalszy ciąg
    for i in tresc:
        if stare[i][:1] in RODZAJE:
            grupy.append([stare[i]])
        elif stare[i][:1].isspace() and grupy:
            grupy[-1].append(stare[i])
    dawne = {}  # (rodzaj, tekst) → linie punktu w pliku
    for grupa in grupy:
        punkt = _opis_z_linii(poziom, grupa)["szczegoly"][0]
        dawne.setdefault((punkt["rodzaj"], punkt["tekst"]), grupa)
    nowe = [_ZDANIE + zdanie]
    for rodzaj, tekst in punkty:
        nowe += dawne.get((rodzaj, tekst), [f"{rodzaj} {tekst}"])
    wynik = linie[:poczatek + 1] + nowe + ogon + linie[koniec:]
    _zapisz_atomowo(Path(centrala) / PLIK_OPISOW, "\n".join(wynik))
    return opisy_poziomow(centrala)[POZIOMY.index(poziom)]


def _zapisz_atomowo(cel, tekst):
    fd, tymczasowy = tempfile.mkstemp(dir=cel.parent, prefix=f".{cel.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(tekst)
        os.chmod(tymczasowy, cel.stat().st_mode & 0o7777)
        os.replace(tymczasowy, cel)
    except BaseException:
        Path(tymczasowy).unlink(missing_ok=True)
        raise


# --- w edytorze: plakietka, opcje panelu i zmiana przez ./zabezpiecz-projekt -----------------------

OGOLNE = ("centrala-krotkie", "centrala-pelne", "komputer", "brak")  # jak OGOLNE w skrypty/poziomy.sh
OGOLNE_KROTKO = {"centrala-krotkie": "z centrali, krótka wersja", "centrala-pelne": "z centrali, pełna wersja",
                 "komputer": "z komputera", "brak": "bez ogólnych"}  # skrót ogolne_opis do tytułu commita
# Wartości ZRODLO w .claude/kontener/ogolne projektów sprzed zmiany nazwy: czytane jako nowe.
DAWNE_OGOLNE = {"starter-krotkie": "centrala-krotkie", "starter-pelne": "centrala-pelne"}
KOPIA = ".przed-zabezpieczeniem"  # przyrostek kopii, które zostawia ./zabezpiecz-projekt
_OGOLNE_OPISY = r'''
. "$1/skrypty/poziomy.sh"
for o in "${OGOLNE[@]}"; do printf '%s %s\n' "$o" "$(ogolne_opis "$o")"; done
'''


def opis(tresc):
    """Plakietka poziomu projektu: {id, numer, nazwa, zrodlo}."""
    p, zrodlo = poziom_projektu(tresc)
    return {"id": p, "numer": POZIOMY.index(p) + 1, "nazwa": NAZWY[p], "zrodlo": zrodlo}


def _ogolne_opisy(centrala):
    """Opisy źródeł zasad i skilli ogólnych dla kontenera prosto ze skrypty/poziomy.sh (ogolne_opis)."""
    r = subprocess.run(["bash", "-c", _OGOLNE_OPISY, "bash", str(centrala)], capture_output=True, text=True, timeout=30)
    if r.returncode != 0:
        raise M.BladUzytkownika(f"Nie udało się wczytać opisów zasad ogólnych (skrypty/poziomy.sh):\n{r.stderr.strip()}")
    return [dict(zip(("id", "opis"), linia.split(" ", 1))) for linia in r.stdout.splitlines() if linia]


def _projekt(miejsce):
    if miejsce.wzor or miejsce.ogolne:
        raise M.BladUzytkownika("Poziom wpływu Claude'a na komputer ma tylko projekt, nie wzór ani ogólne.")
    return miejsce


def _znacznik(miejsce):
    """Stan projektu przy otwarciu panelu: zmiana wymaga czystego gita, więc wystarczy ostatni commit."""
    return M._git(miejsce.repo, "rev-parse", "HEAD").stdout.strip()


def _obecne_ogolne(tresc):
    try:
        tekst = (Path(tresc) / ".claude/kontener/ogolne").read_text(encoding="utf-8")
    except OSError:
        return None
    for linia in tekst.splitlines():
        if linia.startswith("ZRODLO="):
            wartosc = linia.split("=", 1)[1].strip()
            wartosc = DAWNE_OGOLNE.get(wartosc, wartosc)
            return wartosc if wartosc in OGOLNE else None
    return None


def opcje(centrala, miejsce):
    """Dane panelu zmiany poziomu: cztery poziomy z opisami, źródła ogólnych dla kontenera, stan projektu."""
    _projekt(miejsce)
    return {"poziomy": opisy_poziomow(centrala), "ogolne": _ogolne_opisy(centrala), "obecny": opis(miejsce.tresc),
            "obecne_ogolne": _obecne_ogolne(miejsce.tresc), "znacznik": _znacznik(miejsce),
            "czysty": M.czysty(miejsce.repo), "z_centrali": M.z_centrali(miejsce)}


def _sledzony(repo, sciezka):
    return M._git(repo, "cat-file", "-e", f"HEAD:{sciezka}").returncode == 0


def _bez_usunietych_kopii(tekst, usuniete):
    """Wynik ./zabezpiecz-projekt bez odesłań do kopii, które edytor usunął (poprzednia wersja jest w gicie)."""
    w_gicie = "poprzednia wersja w poprzednim commicie"
    for kopia in usuniete:
        tekst = tekst.replace(f"(poprzednie w {kopia})", f"({w_gicie})")
        tekst = tekst.replace(f"(poprzednia wersja w {kopia})", f"({w_gicie})")
        if kopia == ".claude/settings.json" + KOPIA:  # raport scalania ustawień (skrypty/scal_ustawienia.py)
            tekst = tekst.replace("poprzednia wersja w kopii obok", w_gicie)
    return tekst


def _kroki_po_commicie(tekst):
    """Wynik ./zabezpiecz-projekt do okna edytora: bez kroku 1 („przejrzyj, zacommituj, usuń kopie”), który
    edytor już zrobił; dalsze kroki (ponowne uruchomienie Claude Code itd.) zostają z nowymi numerami."""
    poczatek, znalezione, kroki = tekst.partition("\nNastępne kroki:\n")
    if not znalezione:
        return tekst
    linie = kroki.splitlines()
    drugi = next((i for i, linia in enumerate(linie) if re.match(r"  2\. ", linia)), len(linie))
    reszta = [re.sub(r"^  (\d+)\. ", lambda m: f"  {int(m.group(1)) - 1}. ", linia) for linia in linie[drugi:]]
    return poczatek + ("\nNastępne kroki:\n" + "\n".join(reszta) + "\n" if reszta else "\n")


def _co_zmienione(przed, po, ogolne_przed, ogolne_po):
    """Dopisek do tytułu commita: poprzedni poziom, zmiana samego źródła ogólnych kontenera albo odświeżenie."""
    if przed["id"] != po["id"]:
        return f"było: {przed['numer']}. {przed['nazwa']}"
    if ogolne_po and ogolne_przed != ogolne_po:
        bylo = f", było: {OGOLNE_KROTKO[ogolne_przed]}" if ogolne_przed else ""
        return f"zasady ogólne: {OGOLNE_KROTKO[ogolne_po]}{bylo}"
    if przed.get("zrodlo") == "rozpoznany":
        return "poziom zapisany, był rozpoznany z ustawień"
    return "ustawienia poziomu odświeżone"


def zmien(centrala, miejsce, dane, dziennik):
    """Uruchamia ./zabezpiecz-projekt --poziom … na projekcie i commituje wynik („Poziom: …”).
    Kopie *.przed-zabezpieczeniem plików z gita znikają: poprzednia wersja jest w poprzednim commicie."""
    _projekt(miejsce)
    poziom, ogolne = dane.get("poziom"), DAWNE_OGOLNE.get(dane.get("ogolne"), dane.get("ogolne"))
    if poziom not in POZIOMY:
        raise M.BladUzytkownika(f"Nie znam poziomu „{poziom}”.")
    if poziom != "kontener":
        ogolne = None
    elif ogolne not in OGOLNE:
        raise M.BladUzytkownika("Przy kontenerze wybierz, skąd Claude ma brać zasady i skille ogólne.")
    if dziennik.stan(miejsce):
        raise M.BladUzytkownika("W tym projekcie są niezacommitowane zmiany z edytora: zacommituj je przyciskiem "
                                "na dole strony, potem zmień poziom.")
    if _znacznik(miejsce) != dane.get("znacznik"):
        raise M.BladUzytkownika("Projekt zmienił się od otwarcia okna (nowy commit): zamknij okno i otwórz je ponownie.")
    if not M.czysty(miejsce.repo):
        raise M.BladUzytkownika("Projekt ma niezacommitowane zmiany. Zacommituj je albo odłóż (git stash -u): "
                                "zmiana poziomu ma być osobnym, czytelnym commitem.")
    przed, ogolne_przed = opis(miejsce.tresc), _obecne_ogolne(miejsce.tresc)
    komenda = [str(Path(centrala) / "zabezpiecz-projekt"), "--poziom", poziom]
    komenda += ["--ogolne", ogolne] if ogolne else []
    r = subprocess.run(komenda + [str(miejsce.tresc)], stdin=subprocess.DEVNULL, capture_output=True, text=True,
                       timeout=300)
    if r.returncode != 0:
        raise M.BladUzytkownika("./zabezpiecz-projekt się nie udał:\n" + (r.stderr or r.stdout).strip())
    uwagi, zostaja, usuniete = [], set(), []
    for sciezka in sorted(M._zmienione(miejsce.repo)):
        if sciezka.endswith(KOPIA):
            if _sledzony(miejsce.repo, sciezka[:-len(KOPIA)]):
                (miejsce.repo / sciezka).unlink()
                usuniete.append((miejsce.repo / sciezka).relative_to(miejsce.tresc).as_posix())
            else:
                zostaja.add(sciezka)
                uwagi.append(f"Kopia {sciezka} zostaje poza commitem: oryginału nie było w gicie.")
    po = opis(miejsce.tresc)
    tekst = _bez_usunietych_kopii(r.stdout, usuniete)
    wynik = {"wynik": _kroki_po_commicie(tekst), "uwagi": uwagi, "commit": None, "poziom": po}
    if not M._zmienione(miejsce.repo) - zostaja:
        return wynik
    zmiana = f"{po['numer']}. {po['nazwa']} ({_co_zmienione(przed, po, ogolne_przed, ogolne)})"
    mapa = M._wpis_w_mapie(miejsce, f"poziom wpływu Claude'a na komputer: {zmiana}")
    if mapa is not None:
        M._zapisz_pliki(miejsce, [M.Zmiana(M.MAPA, mapa)])
    sciezki = sorted(M._zmienione(miejsce.repo) - zostaja)
    tresc = tekst.split("\nNastępne kroki:")[0].strip()
    c = M._git(miejsce.repo, "add", "-A", "--", *sciezki)
    if c.returncode == 0:
        c = M._git(miejsce.repo, "commit", "-q", "-m", f"Poziom: {zmiana}", "-m", tresc, "--", *sciezki)
    if c.returncode != 0:
        raise M.BladUzytkownika("Poziom zmieniony, ale commit się nie udał (zmiany są w plikach, sprawdź git status):\n"
                                + (c.stderr or c.stdout).strip())
    wynik["commit"] = M._git(miejsce.repo, "rev-parse", "--short", "HEAD").stdout.strip()
    return wynik
