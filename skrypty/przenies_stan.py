"""Stan jednego komputera dla ./przenies. Ten sam kod działa tutaj i na drugim komputerze:
./przenies wysyła treść tego pliku przez ssh do `python3 -I -`, więc tylko biblioteka standardowa i jeden plik.
Niczego nie zmienia poza funkcjami zapisz_zapis i sprzataj_kopie."""
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess

# Co było niezacommitowane przy ostatnich udanych przenosinach (w .git, więc poza commitami; rsync go pomija).
ZAPIS = "centrala-przenies.json"
KOPIE = "sandbox-kopia"
NAZWA_KOPII = re.compile(r"\d{4}-\d{2}-\d{2}-\d{6}")
OGOLNE = ("CLAUDE.md", "MOJA-KONFIGURACJA.md", "skills", "hooks")


class BladGita(Exception):
    pass


def git(repo, *args, wejscie=None):
    # Bez blokad: samo sprawdzanie nie może odświeżać .git/index ani przeszkadzać otwartej sesji.
    env = {**os.environ, "GIT_OPTIONAL_LOCKS": "0", "LC_ALL": "C"}
    r = subprocess.run(["git", "-C", repo, *args], input=wejscie, capture_output=True, env=env)
    if r.returncode != 0:
        raise BladGita(os.fsdecode(r.stderr).strip() or f"git {args[0]}: kod {r.returncode}")
    return os.fsdecode(r.stdout)


def odcisk(sciezka):
    """Odcisk pliku liczony jak w gicie (blob), żeby dało się go poszukać w historii. None – pliku nie ma."""
    if os.path.islink(sciezka):
        tresc = os.fsencode(os.readlink(sciezka))
        return hashlib.sha1(b"blob %d\0" % len(tresc) + tresc).hexdigest()
    if not os.path.exists(sciezka):
        return None
    if not os.path.isfile(sciezka):
        return "nie-plik"
    try:
        with open(sciezka, "rb") as f:
            suma = hashlib.sha1(b"blob %d\0" % os.fstat(f.fileno()).st_size)
            while kawalek := f.read(1 << 20):
                suma.update(kawalek)
        return suma.hexdigest()
    except PermissionError:
        return "bez-dostepu"


def drzewa_robocze(repo):
    """Drzewa robocze gita w folderze projektu (ścieżki względne, „” to sam projekt) i commity HEAD wszystkich drzew,
    także tych poza folderem: ich plików nie kopiujemy, ale commity leżą w .git projektu."""
    foldery, glowy, poczatek = [], [], os.path.realpath(repo)
    for blok in git(repo, "worktree", "list", "--porcelain").split("\n\n"):
        pola = dict(w.partition(" ")[::2] for w in blok.split("\n"))
        if pola.get("HEAD", "").strip("0"):
            glowy.append(pola["HEAD"])
        folder = os.path.realpath(pola.get("worktree", "/"))
        if os.path.isdir(folder) and (folder == poczatek or folder.startswith(poczatek + os.sep)):
            wzgl = os.path.relpath(folder, poczatek)
            foldery.append("" if wzgl == "." else wzgl + "/")
    return foldery, glowy


def commity(repo, glowy):
    """Commity gałęzi, tagów, HEAD-ów i schowka z tytułami. Bez pobranych (refs/remotes): te są na serwerze."""
    schowek = git(repo, "stash", "list", "--format=%H").split()
    wiersze = git(repo, "rev-list", "--exclude=refs/remotes/*", "--all", "--stdin", "--no-commit-header",
                  "--format=%H%x09%s", wejscie="\n".join(schowek + glowy).encode())
    return dict(w.split("\t", 1) for w in wiersze.split("\n") if w)


def dawne_commity(repo):
    """Commity z dziennika gita (np. sprzed `commit --amend`): ten komputer je miał i świadomie zostawił."""
    kropka_git = os.path.join(repo, ".git")
    dzienniki = [os.path.join(kropka_git, "logs", "HEAD"), os.path.join(kropka_git, "logs", "refs", "stash")]
    for folder, _, pliki in os.walk(os.path.join(kropka_git, "logs", "refs", "heads")):
        dzienniki += [os.path.join(folder, p) for p in pliki]
    drzewa = os.path.join(kropka_git, "worktrees")
    if os.path.isdir(drzewa):
        dzienniki += [os.path.join(drzewa, d, "logs", "HEAD") for d in os.listdir(drzewa)]
    skroty = set()
    for plik in dzienniki:
        if os.path.isfile(plik):
            with open(plik, "rb") as f:
                for wiersz in f:
                    skroty.update(s.decode() for s in wiersz.split(b" ", 2)[:2] if s.strip(b"0"))
    if not skroty:
        return []
    return git(repo, "rev-list", "--ignore-missing", "--stdin", wejscie="\n".join(skroty).encode()).split()


def odcisk_repozytorium(repo):
    """Jeden odcisk gałęzi, HEAD, schowka i niezacommitowanych plików: każda różnica znaczy inną pracę."""
    if not os.path.lexists(os.path.join(repo, ".git")):
        return "nie-plik"
    stan_repo = [git(repo, "for-each-ref", "--format=%(objectname) %(refname)", "refs/heads", "refs/tags"),
                 git(repo, "stash", "list", "--format=%H"), git(repo, "rev-parse", "--verify", "--quiet", "HEAD")
                 if git(repo, "rev-list", "--all", "-n1") else "", sorted(niezacommitowane(repo, [""]).items())]
    return "repo:" + hashlib.sha1(json.dumps(stan_repo).encode()).hexdigest()


def niezacommitowane(repo, foldery):
    wynik = {}
    for poczatek in foldery:
        wpisy = git(os.path.join(repo, poczatek), "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all")
        for wpis in filter(None, wpisy.split("\0")):
            wzgl = poczatek + wpis[3:]
            if wzgl in foldery:
                continue  # drzewo robocze ma własny przebieg pętli
            pelna = os.path.join(repo, wzgl)
            # Folder na liście zmian to osobne repozytorium w środku projektu albo submoduł.
            folder = os.path.isdir(pelna) and not os.path.islink(pelna)
            wynik[wzgl] = odcisk_repozytorium(pelna) if folder else odcisk(pelna)
    return wynik


def spoza_gita(repo):
    """Ignorowane pliki i całe foldery (np. HANDOVER.md, .env, node_modules/); folderów nie czytamy w środku."""
    wpisy = git(repo, "ls-files", "-o", "-i", "--exclude-standard", "--directory", "-z").split("\0")
    return {w: "folder" if w.endswith("/") else odcisk(os.path.join(repo, w)) for w in wpisy if w}


def czytaj_zapis(repo):
    try:
        with open(os.path.join(repo, ".git", ZAPIS), encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def stan_projektu(repo):
    if not os.path.lexists(repo):
        return {"typ": "brak"}
    if not os.path.isdir(repo):
        return {"typ": "nie-folder"}
    kropka_git = os.path.join(repo, ".git")
    if not os.path.lexists(kropka_git):
        return {"typ": "bez-gita", "pusty": not os.listdir(repo)}
    if not os.path.isdir(kropka_git):
        return {"typ": "dowiazany-git"}
    try:
        foldery, glowy = drzewa_robocze(repo)
        return {
            "typ": "git",
            "commity": commity(repo, glowy),
            "dawne": dawne_commity(repo),
            "zmiany": niezacommitowane(repo, foldery),
            "spoza_gita": spoza_gita(repo),
            "zapis": czytaj_zapis(repo),
        }
    except (BladGita, OSError, ValueError) as e:
        return {"typ": "blad", "powod": str(e)}


def pliki_ogolne(dom):
    baza, wynik = os.path.join(dom, ".claude"), {}
    for nazwa in OGOLNE:
        poczatek = os.path.join(baza, nazwa)
        sciezki = [poczatek] if os.path.isfile(poczatek) else []
        for folder, podfoldery, pliki in os.walk(poczatek):
            podfoldery[:] = [p for p in podfoldery if p != "__pycache__"]
            sciezki += [os.path.join(folder, p) for p in pliki]
        for s in sciezki:
            wynik[os.path.relpath(s, baza)] = [odcisk(s), int(os.lstat(s).st_mtime)]
    return wynik


def klucze_ustawien(dom):
    """Ścieżki kluczy settings.json z odciskiem wartości: same wartości (mogą być tajne) nie opuszczają komputera."""
    def rozwin(wartosc, sciezka):
        if isinstance(wartosc, dict) and wartosc:
            for k, v in wartosc.items():
                yield from rozwin(v, sciezka + [k])
        else:
            yield ".".join(sciezka), hashlib.sha256(json.dumps(wartosc, sort_keys=True).encode()).hexdigest()
    try:
        with open(os.path.join(dom, ".claude", "settings.json"), encoding="utf-8") as f:
            return dict(rozwin(json.load(f), []))
    except FileNotFoundError:
        return {}
    except ValueError as e:
        return {"blad": f"settings.json nie jest poprawnym JSON-em: {e}"}


def pakiety():
    if not shutil.which("pacman"):
        return None
    def lista(opcja):  # kod 1 bez treści znaczy „nic nie pasuje”
        return subprocess.run(["pacman", opcja], capture_output=True, text=True).stdout.split()
    return {"wszystkie": lista("-Qq"), "wybrane": lista("-Qqe"), "spoza_repo": lista("-Qqm")}


def zbierz(baza, dodatkowe):
    """baza i dodatkowe: ścieżki względem katalogu domowego."""
    dom = os.path.realpath(os.path.expanduser("~"))
    folder = os.path.join(dom, baza)
    nazwy = sorted(os.listdir(folder)) if os.path.isdir(folder) else []
    w_bazie = [os.path.join(baza, n) for n in nazwy
               if not n.startswith(".") and os.path.isdir(os.path.join(folder, n)) and not os.path.islink(os.path.join(folder, n))]
    s = os.stat(dom)
    return {
        "nazwa": socket.gethostname(),
        "dom": dom,
        "dom_id": [socket.gethostname(), s.st_dev, s.st_ino],
        "brak_programow": [p for p in ("git", "rsync") if not shutil.which(p)],
        "projekty": {p: stan_projektu(os.path.join(dom, p)) for p in dict.fromkeys(w_bazie + dodatkowe)}
        if shutil.which("git") else {},
        "ogolne": pliki_ogolne(dom),
        "ustawienia": klucze_ustawien(dom),
        "pakiety": pakiety(),
    }


def zapisz_zapis(projekt, zapis):
    plik = os.path.join(os.path.expanduser("~"), projekt, ".git", ZAPIS)
    with open(plik + ".tmp", "w", encoding="utf-8") as f:
        json.dump(zapis, f)
    os.replace(plik + ".tmp", plik)


def sprzataj_kopie(ile):
    """Usuwa najstarsze kopie zrobione przez ./przenies ponad `ile`; innych folderów nie rusza."""
    folder = os.path.join(os.path.expanduser("~"), KOPIE)
    kopie = sorted(n for n in os.listdir(folder) if NAZWA_KOPII.fullmatch(n)) if os.path.isdir(folder) else []
    usuniete, nieudane = [], []
    for n in kopie[:-ile]:
        try:
            shutil.rmtree(os.path.join(folder, n))
            usuniete.append(n)
        except OSError as e:
            nieudane.append(f"{n}: {e}")
    return {"usuniete": usuniete, "nieudane": nieudane, "sa": kopie[-ile:]}
