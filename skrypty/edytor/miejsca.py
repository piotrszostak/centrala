"""Miejsca edytora (wzór startera i projekty), znaczniki wzoru i zapis planu zmian z commitem."""
import hashlib
import re
import subprocess
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

ZNACZNIKI = ("__FOLDER_PROJEKTU__", "__KATALOG_ROZMOW__", "__NAZWA__")
MAPA = ".claude/MOJA-KONFIGURACJA.md"
SEKCJA_MAPY = "## Zmiany z edytora"


class BladUzytkownika(Exception):
    """Błąd do pokazania na stronie (zły wybór, brudne repozytorium, plik zmieniony w międzyczasie)."""


@dataclass(frozen=True)
class Miejsce:
    id: str
    nazwa: str
    repo: Path  # repozytorium, w którym powstaje commit
    tresc: Path  # folder z CLAUDE.md i .claude/ (we wzorze: starter/wzor)
    wzor: bool = False

    def znaczniki(self):
        """Wartości znaczników dla projektu (we wzorze znaczniki zostają znacznikami)."""
        folder = str(self.tresc)
        return {
            "__FOLDER_PROJEKTU__": folder,
            "__KATALOG_ROZMOW__": re.sub(r"[^A-Za-z0-9]", "-", folder),
            "__NAZWA__": self.tresc.name,
        }

    def plik(self, sciezka):
        return self.tresc / sciezka

    def czytaj(self, sciezka):
        p = self.plik(sciezka)
        return p.read_text(encoding="utf-8") if p.is_file() and not p.is_symlink() else None


@dataclass
class Zmiana:
    sciezka: str  # względem Miejsce.tresc
    nowa: "str | None"  # None: usunięcie pliku


@dataclass
class Plan:
    opis: str
    zmiany: list = field(default_factory=list)
    poluzowania: list = field(default_factory=list)  # zdania: co dana zmiana otwiera


def znajdz(starter, baza):
    """Wzór startera, potem projekty z gitem w folderze bazowym (bez samego startera)."""
    starter, baza = Path(starter).resolve(), Path(baza).resolve()
    miejsca = [Miejsce("wzor", "Wzór startera", starter, starter / "wzor", True)]
    if baza.is_dir():
        for d in sorted(baza.iterdir(), key=lambda p: p.name.lower()):
            if d.is_dir() and not d.is_symlink() and (d / ".git").exists() and d.resolve() != starter:
                miejsca.append(Miejsce(d.name, d.name, d, d))
    return miejsca


def po_id(miejsca, id_):
    for m in miejsca:
        if m.id == id_:
            return m
    raise BladUzytkownika(f"Nie ma miejsca „{id_}”.")


def przenies_tekst(tekst, z, do):
    """Treść z jednego miejsca do drugiego: znaczniki wzoru zamieniane na wartości projektu i z powrotem."""
    if z.wzor == do.wzor and (z.wzor or z.tresc == do.tresc):
        return tekst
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


def znacznik(miejsce, plan):
    """Odcisk stanu plików i planu: zapis odmawia, gdy coś zmieniło się od podglądu."""
    h = hashlib.sha256()
    for z in plan.zmiany:
        for kawalek in (z.sciezka, miejsce.czytaj(z.sciezka), z.nowa):
            h.update(b"\0" + (kawalek if kawalek is not None else "\x01brak").encode())
    return h.hexdigest()


def _bezpieczna(miejsce, sciezka):
    p = (miejsce.tresc / sciezka).resolve()
    if not str(p).startswith(str(miejsce.tresc.resolve()) + "/") or ".git" in Path(sciezka).parts:
        raise BladUzytkownika(f"Ścieżka poza miejscem: {sciezka}")
    return p


def _wpis_w_mapie(miejsce, opis):
    tekst = miejsce.czytaj(MAPA)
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


def zapisz(miejsce, plan, oczekiwany, dziennik):
    """Zapisuje plan (bez commita) i dopisuje go do dziennika. Zwraca listę zapisanych ścieżek."""
    if not plan.zmiany:
        raise BladUzytkownika("Ta zmiana niczego nie zmienia.")
    if znacznik(miejsce, plan) != oczekiwany:
        raise BladUzytkownika("Pliki zmieniły się od podglądu. Odśwież i spróbuj jeszcze raz.")
    zmiany = list(plan.zmiany)
    mapa = _wpis_w_mapie(miejsce, plan.opis)
    if mapa is not None and all(z.sciezka != MAPA for z in zmiany):
        zmiany.append(Zmiana(MAPA, mapa))
    repo = miejsce.repo.resolve()
    sciezki = [str(_bezpieczna(miejsce, z.sciezka).relative_to(repo)) for z in zmiany]
    obce = (_zmienione(miejsce.repo) - dziennik.sciezki(miejsce)) & set(sciezki)
    if obce:
        raise BladUzytkownika("Te pliki mają niezacommitowane zmiany spoza edytora: " + ", ".join(sorted(obce))
                              + ". Zacommituj je albo odłóż i spróbuj jeszcze raz.")
    for z in zmiany:
        p = _bezpieczna(miejsce, z.sciezka)
        if z.nowa is None:
            if p.is_file():
                p.unlink()
                katalog = p.parent
                while katalog != miejsce.tresc and katalog.is_dir() and not any(katalog.iterdir()):
                    katalog.rmdir()
                    katalog = katalog.parent
        else:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(z.nowa, encoding="utf-8")
    dziennik.dodaj(miejsce, plan.opis, sciezki)
    return sciezki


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
