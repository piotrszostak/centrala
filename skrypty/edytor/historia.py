"""Kierunek zmiany z historii gita: które linie są nowe po jednej stronie, a które kopia usunie po drugiej.
Używa go krok „1 Przejmij do centrali” (centrala.py) i kopiowanie skilli oraz zasad w tabelach Skille i Zasady."""
import hashlib
import subprocess

PUSTY_BLOB = "0" * 40


def _bloby_w_historii(repo, sciezka):
    """Hashe wszystkich wersji pliku w historii repozytorium (git log --raw)."""
    r = subprocess.run(["git", "-C", str(repo), "log", "--format=", "--raw", "--no-abbrev", "--", sciezka],
                       capture_output=True, text=True)
    bloby = set()
    for linia in r.stdout.splitlines():
        czesci = linia.split()
        if len(czesci) >= 4 and linia.startswith(":"):
            bloby.update(czesci[2:4])
    return bloby - {PUSTY_BLOB}


def _linie_w_historii(repo, bloby):
    """Wszystkie linie, które kiedykolwiek były w tych wersjach pliku."""
    if not bloby:
        return set()
    r = subprocess.run(["git", "-C", str(repo), "cat-file", "--batch"], input="\n".join(bloby).encode() + b"\n",
                       capture_output=True)
    return set(r.stdout.splitlines())


def _linie(bajty):
    return set(bajty.splitlines()) if bajty is not None else set()


def hash_bloba(bajty):
    return hashlib.sha1(b"blob %d\0" % len(bajty) + bajty).hexdigest()


def porownaj(repo, pliki):
    """pliki: ścieżka względna w repo → (bajty w repo teraz, bajty z drugiej strony), tylko różne.
    Zwraca (nowe, brakujace, z_historia): nowe – druga strona ma linie, których żadna wersja pliku w repo nie miała;
    brakujace – linie z repo, których druga strona nie ma (lista bez powtórzeń, w kolejności plików);
    z_historia – czy któryś plik ma historię w repo (bez niej „nowe” niczego nie mówi)."""
    nowe, brakujace, z_historia = False, [], False
    for sciezka, (w_repo, z_drugiej) in sorted(pliki.items()):
        bloby = _bloby_w_historii(repo, sciezka)
        z_historia = z_historia or bool(bloby)
        if z_drugiej is not None and hash_bloba(z_drugiej) not in bloby \
                and _linie(z_drugiej) - _linie_w_historii(repo, bloby):
            nowe = True
        druga = _linie(z_drugiej)
        for linia in (w_repo or b"").splitlines():
            if linia not in druga and linia not in brakujace:
                brakujace.append(linia)
    return nowe, brakujace, z_historia


def uwaga_kopii(cel, zrodlo, pliki):
    """Zdanie do podglądu kopii ze źródła do celu, gdy kopia usunie z celu linie, których źródło nie ma.
    pliki: ścieżka względem cel.tresc → (tekst w celu, tekst kopii). None, gdy nic nie ginie albo cel bez historii."""
    try:
        repo = cel.repo.resolve()
        wzgledne = {str(cel.plik(s).resolve().relative_to(repo)): tuple(t.encode() if t is not None else None for t in p)
                    for s, p in pliki.items() if p[0] != p[1]}
    except (ValueError, OSError):
        return None
    if not wzgledne:
        return None
    nowe, brakujace, z_historia = porownaj(repo, wzgledne)
    brakujace = [b.decode("utf-8", "replace").strip() for b in brakujace]
    brakujace = [b for b in brakujace if b]
    if not z_historia or not brakujace:
        return None
    ile = len(brakujace)
    forma = 0 if ile == 1 else 1 if 2 <= ile % 10 <= 4 and not 12 <= ile % 100 <= 14 else 2
    linie, nowsze = ("linię", "linie", "linii")[forma], ("nowszą linię", "nowsze linie", "nowszych linii")[forma]
    przyklad = brakujace[0] if len(brakujace[0]) <= 80 else brakujace[0][:79] + "…"
    kropka = "" if przyklad.endswith((".", "…", "!", "?")) else "."  # bez „….”. na końcu cytatu
    if nowe:
        return (f"oba miejsca mają własne zmiany: kopia z miejsca „{zrodlo.nazwa}” usunie z „{cel.nazwa}” {ile} {linie}, "
                f"których „{zrodlo.nazwa}” nie ma, np. „{przyklad}”{kropka} Sprawdź różnicę niżej albo scal ręcznie.")
    return (f"to starsza wersja niż w miejscu „{cel.nazwa}”: kopia usunie {ile} {nowsze}, np. „{przyklad}”{kropka} "
            "Kopiuj tylko, jeśli chcesz cofnąć te zmiany.")
