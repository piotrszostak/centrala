"""Miejsca edytora (wzór centrali i projekty), znaczniki wzoru i zapis planu zmian z commitem."""
import difflib
import hashlib
import os
import re
import subprocess
import shutil
import tempfile
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

ZNACZNIKI = ("__FOLDER_PROJEKTU__", "__KATALOG_ROZMOW__", "__NAZWA__")
MAPA = ".claude/MOJA-KONFIGURACJA.md"
SEKCJA_MAPY = "## Zmiany z edytora"
KATALOG = "formularz/katalog.js"  # w centrali, poza wzor/: każda zasada i skill wzoru ma tu wpis (test katalogu)
LISTA = "projekty.lista"  # w folderze centrali: projekty spoza folderu bazowego, jedna ścieżka na linię
OGOLNE = "ogolne"  # id kolumny ogólnych: skille i zasady z centrali (skrypty/globalne/), ustawienia z ~/.claude
BEZ_GITA = ("Kolumna ogólnych nie ma zbiorczego commita: skille i zasady commitowane są w centrali od razu przy zapisie, "
            "a ~/.claude/settings.json nie ma gita (poprzednie wersje leżą obok jako kopie z datą).")
ZNACZNIK_WZORU = re.compile(r"__[A-Z_]+__")


class BladUzytkownika(Exception):
    """Błąd do pokazania na stronie (zły wybór, brudne repozytorium, plik zmieniony w międzyczasie)."""


@dataclass(frozen=True)
class Miejsce:
    id: str
    nazwa: str
    repo: Path  # repozytorium, w którym powstaje commit
    tresc: Path  # folder z CLAUDE.md i .claude/ (we wzorze: centrala/wzor)
    wzor: bool = False
    ogolne: bool = False  # kolumna ogólnych: ~/.claude (tresc to folder domowy, bez gita, kopia obok pliku) albo centrala
    # (ścieżka w miejscu, prawdziwa ścieżka): skille i zasady ogólne leżą w centrali, a nie w <tresc>/.claude
    przekierowania: tuple = ()
    dom: "Path | None" = None  # ogólne z centrali: folder domowy, do którego ~/.claude edytor wgrywa zmiany

    def znaczniki(self):
        """Wartości znaczników dla projektu (we wzorze znaczniki zostają znacznikami)."""
        folder = str(self.tresc)
        return {
            "__FOLDER_PROJEKTU__": folder,
            "__KATALOG_ROZMOW__": re.sub(r"[^A-Za-z0-9]", "-", folder),
            "__NAZWA__": self.tresc.name,
        }

    def plik(self, sciezka):
        if self.wzor and sciezka == KATALOG:  # jedyny plik wzoru poza jego folderem: zmienia się razem z zasadą
            return self.repo / KATALOG
        for w_miejscu, prawdziwa in self.przekierowania:
            if sciezka == w_miejscu or sciezka.startswith(w_miejscu + "/"):
                return Path(prawdziwa) / sciezka[len(w_miejscu):].lstrip("/")
        return self.tresc / sciezka

    def czytaj(self, sciezka):
        p = self.plik(sciezka)
        return p.read_text(encoding="utf-8") if p.is_file() and not p.is_symlink() else None


@dataclass
class Zmiana:
    sciezka: str  # względem Miejsce.tresc
    nowa: "str | None"  # None: usunięcie pliku
    wykonywalny: "bool | None" = None  # None: prawa pliku bez zmian (nowy plik bez prawa wykonania)


@dataclass
class Plan:
    opis: str
    zmiany: list = field(default_factory=list)
    poluzowania: list = field(default_factory=list)  # zdania: co dana zmiana otwiera
    uwagi: list = field(default_factory=list)  # zdania: czego zmiana nie załatwi sama (np. brak pliku hooka)


@dataclass(frozen=True)
class WpisListy:
    sciezka: str  # tekst linii z listy (bez białych znaków na brzegach)
    stan: str  # projekt | w-bazie | centrala | powtorka | brak-folderu | bez-gita | nie-bezwzgledna
    miejsce: "str | None" = None  # id miejsca, gdy wpis jest w macierzy


def ogolne(dom):
    """Kolumna ogólnych prosto z ~/.claude (ustawienia): folder domowy, w którym .claude/settings.json to plik ogólny."""
    dom = Path(dom).resolve()
    return Miejsce(OGOLNE, "Ogólne (~/.claude)", dom / ".claude", dom, ogolne=True)


def z_ogolnymi(miejsca, og):
    """Miejsca zakładki z kolumną ogólnych zaraz po wzorze."""
    return [miejsca[0], og, *miejsca[1:]]


def pokaz(miejsce, sciezka):
    """Ścieżka do pokazania: w ogólnych z centrali względem centrali, w ~/.claude od „~/”."""
    if miejsce.przekierowania:
        return str(miejsce.plik(sciezka).relative_to(miejsce.repo.resolve()))
    return "~/" + sciezka if miejsce.ogolne else sciezka


def domyslna_lista(centrala):
    return Path(centrala) / LISTA


def czytaj_liste(lista):
    """Ścieżki z listy projektów: puste linie i linie od # pominięte. Brak pliku: pusta lista."""
    try:
        tekst = Path(lista).read_text(encoding="utf-8")
    except (FileNotFoundError, NotADirectoryError):
        return []
    return [linia.strip() for linia in tekst.splitlines() if linia.strip() and not linia.strip().startswith("#")]


def _z_gitem(d):
    return d.is_dir() and (d / ".git").exists()


def _krotko(sciezka):
    dom = str(Path.home())
    s = str(sciezka)
    return "~" + s[len(dom):] if s == dom or s.startswith(dom + "/") else s


def przeglad(centrala, baza, lista=None):
    """Miejsca (wzór, projekty z folderu bazowego, projekty z listy) i stan każdego wpisu listy.

    Projekt z listy ma id równe ścieżce po realpath: nie zderzy się z nazwą folderu z bazy (bez „/”) ani z „wzor”.
    Nazwa w kolumnie to nazwa folderu, a przy powtórce nazwy także nazwa folderu nadrzędnego (albo cała jego ścieżka)."""
    centrala, baza = Path(centrala).resolve(), Path(baza).resolve()
    lista = domyslna_lista(centrala) if lista is None else Path(lista)
    miejsca = [Miejsce("wzor", "Wzór centrali", centrala, centrala / "wzor", True)]
    widziane = {centrala: None}
    if baza.is_dir():
        for d in sorted(baza.iterdir(), key=lambda p: p.name.lower()):
            if d.is_dir() and not d.is_symlink() and (d / ".git").exists() and d.resolve() != centrala:
                miejsca.append(Miejsce(d.name, d.name, d, d))
                widziane[d.resolve()] = d.name
    wpisy, z_listy = [], []
    for tekst in czytaj_liste(lista):
        if not Path(tekst).is_absolute():
            wpisy.append(WpisListy(tekst, "nie-bezwzgledna"))
            continue
        d = Path(tekst).resolve()
        if d == centrala:
            wpisy.append(WpisListy(tekst, "centrala"))
        elif d in widziane:
            stan = "powtorka" if any(m.repo == d for m in z_listy) else "w-bazie"
            wpisy.append(WpisListy(tekst, stan, widziane[d]))
        elif not d.is_dir():
            wpisy.append(WpisListy(tekst, "brak-folderu"))
        elif not _z_gitem(d):
            wpisy.append(WpisListy(tekst, "bez-gita"))
        else:
            z_listy.append(Miejsce(str(d), d.name, d, d))
            widziane[d] = str(d)
            wpisy.append(WpisListy(tekst, "projekt", str(d)))
    nazwy = [m.nazwa for m in miejsca + z_listy]
    krotkie = [f"{m.nazwa} ({m.repo.parent.name})" for m in z_listy]
    for m, krotka in zip(z_listy, krotkie):
        if nazwy.count(m.nazwa) == 1:
            nazwa = m.nazwa
        elif krotkie.count(krotka) == 1 and krotka not in nazwy:
            nazwa = krotka
        else:
            nazwa = f"{m.nazwa} ({_krotko(m.repo.parent)})"
        miejsca.append(Miejsce(m.id, nazwa, m.repo, m.tresc))
    return miejsca, wpisy


def znajdz(centrala, baza, lista=None):
    """Wzór centrali, projekty z gitem w folderze bazowym (bez samej centrali), potem projekty z listy."""
    return przeglad(centrala, baza, lista)[0]


def usun_z_listy(lista, sciezka):
    """Usuwa z listy linie z tą ścieżką (tylko linie: pliki projektu zostają). Zapis atomowy, reszta bez zmian."""
    lista = Path(lista)
    sciezka = str(sciezka).strip()
    if not sciezka or sciezka.startswith("#") or sciezka not in czytaj_liste(lista):
        raise BladUzytkownika(f"Tej ścieżki nie ma na liście projektów: {sciezka}")
    cel = lista.resolve()
    linie = cel.read_text(encoding="utf-8").splitlines(keepends=True)
    zostaja = "".join(linia for linia in linie if linia.strip() != sciezka)
    fd, tymczasowy = tempfile.mkstemp(dir=cel.parent, prefix=f".{cel.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(zostaja)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tymczasowy, cel.stat().st_mode & 0o7777)
        os.replace(tymczasowy, cel)
    except BaseException:
        Path(tymczasowy).unlink(missing_ok=True)
        raise


def po_id(miejsca, id_):
    for m in miejsca:
        if m.id == id_:
            return m
    raise BladUzytkownika(f"Nie ma miejsca „{id_}”.")


def roznica_wzgledem(odniesienie, tutaj, sciezka):
    """Różnica treści tej komórki względem odniesienia (wzoru albo ogólnego) w formacie podglądu zmian."""
    linie = difflib.unified_diff((odniesienie or "").splitlines(True), (tutaj or "").splitlines(True),
                                 f"{sciezka} (odniesienie)", f"{sciezka} (tutaj)", n=2)
    return "".join(linie)


def przenies_tekst(tekst, z, do):
    """Treść z jednego miejsca do drugiego: znaczniki wzoru zamieniane na wartości projektu i z powrotem."""
    if z.wzor == do.wzor and (z.wzor or z.tresc == do.tresc) or z.ogolne or do.ogolne:
        return tekst  # ogólne (~/.claude) nie mają znaczników wzoru
    if not z.wzor:  # wartości projektu źródłowego → znaczniki (nazwa tylko jako osobne słowo; widać to w podglądzie)
        for znak, wartosc in z.znaczniki().items():
            if znak == "__NAZWA__":
                tekst = re.sub(rf"(?<![\w-]){re.escape(wartosc)}(?![\w-])", znak, tekst)
            else:
                tekst = tekst.replace(wartosc, znak)
    if not do.wzor:  # znaczniki → wartości projektu docelowego
        for znak, wartosc in do.znaczniki().items():
            tekst = tekst.replace(znak, wartosc)
    return tekst


def _git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)


def czysty(repo):
    r = _git(repo, "status", "--porcelain")
    return r.returncode == 0 and r.stdout.strip() == ""


def _lokalnie(repo, klucz):
    return _git(repo, "config", "--local", "--get", klucz).stdout.strip()


def z_centrali(miejsce):
    """Czy projekt ma zapisaną wersję centrali (dołączony przez ./zaloz-projekt). Sam ./zabezpiecz-projekt jej nie zapisuje."""
    return any(miejsce.plik(p).is_file() for p in (".claude/centrala-wersja", ".claude/starter-wersja"))


def podpiety(repo):
    """Czy projekt z centrali ma w .git/config bramkę i autora commitów (klon ich nie ma: git nie przenosi
    .git/config). None dla folderu spoza centrali. Bez .githooks/pre-commit bramki nie ma czego włączać –
    ./podepnij-projekt jej nie dołoży, więc to nie sprawa dla przycisku."""
    repo = Path(repo)
    if not any((repo / ".claude" / p).exists() for p in ("MOJA-KONFIGURACJA.md", "centrala-wersja", "starter-wersja")):
        return None
    bramka = (_lokalnie(repo, "core.hooksPath") or os.access(repo / ".git/hooks/pre-commit", os.X_OK)
              or not (repo / ".githooks/pre-commit").is_file())
    return bool(bramka and _lokalnie(repo, "user.name") and _lokalnie(repo, "user.email"))


def podepnij(centrala, miejsce, lista):
    """Krok „Podepnij klony”: ./podepnij-projekt z listą projektów edytora."""
    r = subprocess.run([str(Path(centrala) / "podepnij-projekt"), str(Path(miejsce.repo).resolve())],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60,
                       env={**os.environ, "PROJEKTY_LISTA": str(lista)})
    if r.returncode != 0:
        raise BladUzytkownika("Nie udało się podpiąć projektu:\n" + (r.stderr + r.stdout).strip())
    return {"wyjscie": r.stdout.strip()}


def znacznik(miejsce, plan):
    """Odcisk stanu plików i planu: zapis odmawia, gdy coś zmieniło się od podglądu."""
    h = hashlib.sha256()
    for z in plan.zmiany:
        for kawalek in (z.sciezka, miejsce.czytaj(z.sciezka), z.nowa):
            h.update(b"\0" + (kawalek if kawalek is not None else "\x01brak").encode())
    return h.hexdigest()


def bez_znacznikow(tekst):
    """Treść dla ogólnych: znacznik wzoru (np. __NAZWA__) nie ma tam wartości, więc odmowa."""
    znalezione = sorted(set(ZNACZNIK_WZORU.findall(tekst or "")))
    if znalezione:
        raise BladUzytkownika(f"Treść ma znacznik wzoru ({', '.join(znalezione)}): w ogólnych (~/.claude) nie ma on "
                              "wartości. Wpisz zamiast niego konkretną treść.")
    return tekst


def _w_srodku(p, korzen, albo_rowna=False):
    korzen = Path(korzen).resolve()
    return (albo_rowna and p == korzen) or str(p).startswith(str(korzen) + "/")


def _bezpieczna(miejsce, sciezka):
    if ".." in Path(sciezka).parts or ".git" in Path(sciezka).parts:
        raise BladUzytkownika(f"Ścieżka poza miejscem: {sciezka}")
    p = miejsce.plik(sciezka).resolve()
    if miejsce.przekierowania:  # ogólne z centrali: tylko przekierowane pliki i foldery
        dobra = any(_w_srodku(p, cel, albo_rowna=True) for _, cel in miejsce.przekierowania)
    elif miejsce.wzor and sciezka == KATALOG:
        dobra = p == miejsce.repo.resolve() / KATALOG  # dowiązanie prowadzące gdzie indziej: odmowa
    else:
        dobra = _w_srodku(p, miejsce.tresc / ".claude" if miejsce.ogolne else miejsce.tresc)  # ogólne: tylko w ~/.claude
    if not dobra:
        raise BladUzytkownika(f"Ścieżka poza miejscem: {sciezka}")
    return p


def _wpis_w_mapie(miejsce, opis):
    tekst = miejsce.czytaj(MAPA) if not miejsce.przekierowania else None  # ogólne z centrali: historia w gicie
    if tekst is None or miejsce.wzor:  # mapa wzoru trafia do nowych projektów; historię wzoru pokazuje git
        return None
    linia = f"- {date.today().isoformat()}: {opis}"
    if SEKCJA_MAPY in tekst:
        return tekst.replace(SEKCJA_MAPY + "\n", f"{SEKCJA_MAPY}\n\n{linia}\n", 1).replace("\n\n\n", "\n\n")
    return tekst.rstrip("\n") + f"\n\n{SEKCJA_MAPY}\n\n{linia}\n"


class Dziennik:
    """Zmiany zapisane przez edytor, jeszcze bez commita: opisy i ścieżki (względem repozytorium)."""

    def __init__(self):
        self.wpisy = {}  # id miejsca → [(opis, [ścieżki])]

    def dodaj(self, miejsce, opis, sciezki):
        self.wpisy.setdefault(miejsce.id, []).append((opis, sciezki))

    def sciezki(self, miejsce):
        return {s for _, lista in self.wpisy.get(miejsce.id, []) for s in lista}

    def stan(self, miejsce):
        return [opis for opis, _ in self.wpisy.get(miejsce.id, [])]


def _zmienione(repo):
    """Ścieżki z niezacommitowanymi zmianami (względem repozytorium)."""
    r = _git(repo, "-c", "core.quotePath=false", "status", "--porcelain", "-uall", "-z")
    wynik, wpisy = set(), iter(r.stdout.split("\0"))
    for wpis in wpisy:
        if len(wpis) > 3:
            wynik.add(wpis[3:])
            if wpis[0] in "RC":  # zmiana nazwy: następny token to stara ścieżka, bez stanu
                wynik.add(next(wpisy, ""))
    return wynik - {""}


def sprawdz_obce(miejsce, sciezki, dziennik):
    """Odmawia, gdy któraś ścieżka ma niezacommitowane zmiany spoza edytora: commit edytora wciągnąłby je po cichu."""
    obce = (_zmienione(miejsce.repo) - dziennik.sciezki(miejsce)) & set(sciezki)
    if obce:
        raise BladUzytkownika("Te pliki mają niezacommitowane zmiany spoza edytora: " + ", ".join(sorted(obce))
                              + ". Zacommituj je albo odłóż i spróbuj jeszcze raz.")


def zapisz(miejsce, plan, oczekiwany, dziennik):
    """Zapisuje plan (bez commita) i dopisuje go do dziennika. Zwraca listę zapisanych ścieżek.
    Mapa z cudzymi niezacommitowanymi zmianami nie blokuje zapisu: dostaje wpis, ale zostaje poza commitem edytora."""
    if miejsce.ogolne:
        raise BladUzytkownika("Zmiany ogólnych zapisuje zapisz_ogolne (~/.claude) albo globalne.zapisz (centrala).")
    if not plan.zmiany:
        raise BladUzytkownika("Ta zmiana niczego nie zmienia.")
    if znacznik(miejsce, plan) != oczekiwany:
        raise BladUzytkownika("Pliki zmieniły się od podglądu. Odśwież i spróbuj jeszcze raz.")
    zmiany = list(plan.zmiany)
    repo = miejsce.repo.resolve()

    def w_repo(sciezka):
        return str(_bezpieczna(miejsce, sciezka).relative_to(repo))

    sciezki = [w_repo(z.sciezka) for z in zmiany]
    sprawdz_obce(miejsce, sciezki, dziennik)
    mapa = _wpis_w_mapie(miejsce, plan.opis)
    if mapa is not None and all(z.sciezka != MAPA for z in zmiany):
        zmiany.append(Zmiana(MAPA, mapa))
        if w_repo(MAPA) not in _zmienione(miejsce.repo) - dziennik.sciezki(miejsce):
            sciezki.append(w_repo(MAPA))
    _zapisz_pliki(miejsce, zmiany)
    dziennik.dodaj(miejsce, plan.opis, sciezki)
    return sciezki


def _zapisz_pliki(miejsce, zmiany):
    granice = {miejsce.tresc.resolve(), *(Path(cel).resolve() for _, cel in miejsce.przekierowania)}
    for z in zmiany:
        p = _bezpieczna(miejsce, z.sciezka)
        if z.nowa is None:
            if p.is_file():
                p.unlink()
                katalog = p.parent
                while katalog not in granice and katalog.is_dir() and not any(katalog.iterdir()):
                    katalog.rmdir()
                    katalog = katalog.parent
        else:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(z.nowa, encoding="utf-8")
            if z.wykonywalny is not None:
                tryb = p.stat().st_mode & 0o7777
                os.chmod(p, tryb | (tryb & 0o444) >> 2 if z.wykonywalny else tryb & ~0o111)


def _kopia_obok(p, teraz):
    """Kopia pliku obok niego, z datą i godziną w nazwie; druga w tej samej sekundzie dostaje -2, -3…"""
    baza = p.with_name(f"{p.name}.kopia-{teraz:%Y-%m-%d-%H%M%S}")
    kopia, n = baza, 2
    while kopia.exists():
        kopia, n = baza.with_name(f"{baza.name}-{n}"), n + 1
    shutil.copy2(p, kopia)
    return kopia


def zapisz_ogolne(miejsce, plan, oczekiwany, teraz=None):
    """Zapis w ~/.claude (bez gita i bez dziennika): przed zmianą każdego istniejącego pliku kopia obok niego.
    Zwraca (zapisane ścieżki względem ~/.claude/.., ścieżki kopii)."""
    if not miejsce.ogolne or miejsce.przekierowania:
        raise BladUzytkownika("To nie jest kolumna ogólnych z ~/.claude.")
    if not plan.zmiany:
        raise BladUzytkownika("Ta zmiana niczego nie zmienia.")
    if znacznik(miejsce, plan) != oczekiwany:
        raise BladUzytkownika("Pliki zmieniły się od podglądu. Odśwież i spróbuj jeszcze raz.")
    zmiany = list(plan.zmiany)
    mapa = _wpis_w_mapie(miejsce, plan.opis)  # ~/.claude/MOJA-KONFIGURACJA.md, gdy istnieje
    if mapa is not None and all(z.sciezka != MAPA for z in zmiany):
        zmiany.append(Zmiana(MAPA, mapa))
    sciezki = [z.sciezka for z in zmiany if _bezpieczna(miejsce, z.sciezka)]
    teraz = teraz or datetime.now()
    kopie = [str(_kopia_obok(p, teraz)) for p in (_bezpieczna(miejsce, z.sciezka) for z in zmiany) if p.is_file()]
    _zapisz_pliki(miejsce, zmiany)
    return sciezki, kopie


def zacommituj(miejsce, dziennik):
    """Jeden commit ze wszystkimi zmianami edytora w tym miejscu. Zwraca skrót commita."""
    wpisy = dziennik.wpisy.get(miejsce.id, [])
    if not wpisy:
        raise BladUzytkownika("W tym miejscu nie ma zmian z edytora do zacommitowania.")
    # Plik utworzony i usunięty przed commitem nie istnieje ani nie jest śledzony: git by go odrzucił.
    sledzone = set(_git(miejsce.repo, "ls-files", "-z", "--", *dziennik.sciezki(miejsce)).stdout.split("\0"))
    sciezki = sorted(s for s in dziennik.sciezki(miejsce) if s in sledzone or (miejsce.repo / s).exists())
    if not sciezki:
        del dziennik.wpisy[miejsce.id]
        raise BladUzytkownika("Zmiany z edytora wzajemnie się zniosły: nie ma czego commitować.")
    r = _git(miejsce.repo, "add", "-A", "--", *sciezki)
    if r.returncode == 0:
        tytul = f"Edytor: {wpisy[0][0]}" if len(wpisy) == 1 else f"Edytor: {len(wpisy)} zmian skilli, zasad i uprawnień"
        tresc = "\n".join(f"- {opis}" for opis, _ in wpisy)
        r = _git(miejsce.repo, "commit", "-q", "-m", tytul, "-m", tresc, "--", *sciezki)
    if r.returncode != 0:
        raise BladUzytkownika(f"Commit się nie udał (pliki są zapisane, sprawdź git status):\n{(r.stderr or r.stdout).strip()}")
    del dziennik.wpisy[miejsce.id]
    return _git(miejsce.repo, "rev-parse", "--short", "HEAD").stdout.strip()


def zacommituj_albo_zostaw(miejsce, dziennik):
    """(skrót commita, "") albo (None, powód), gdy commit się nie udał (np. bramka widzi niedokończoną pracę agenta):
    zmiany zostają na dysku, ale poza indeksem – inaczej trafiłyby po cichu do następnego commita w projekcie."""
    sciezki = sorted(dziennik.sciezki(miejsce))
    try:
        return zacommituj(miejsce, dziennik), ""
    except BladUzytkownika as blad:
        _git(miejsce.repo, "reset", "-q", "--", *sciezki)
        return None, f"Zmiany zacommituje potem agent razem ze swoją pracą. {blad}"
