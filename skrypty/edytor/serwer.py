"""Serwer edytora: strona i API tylko pod adresem lokalnym, z jednorazowym hasłem."""
import difflib
import errno
import hmac
import json
import os
import secrets
import tempfile
import threading
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import aktualizacja
import audyt
import polecane
import centrala as zmiany_centrali
import globalne
import miejsca as M
import poziom
import skille
import uprawnienia
import zasady
import zestawy

RODZAJE = {r.NAZWA: r for r in (skille, zasady, uprawnienia)}
Z_OGOLNYMI = (skille, zasady, uprawnienia)  # zakładki z kolumną ogólnych (skille i zasady z centrali, ustawienia z ~/.claude)
STRONA = Path(__file__).with_name("strona")
TYPY = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8"}
ZMIENNE_CLAUDE = ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_AGENT_SDK_VERSION")


def uruchomiony_przez_claude(srodowisko=os.environ):
    return any(srodowisko.get(z) for z in ZMIENNE_CLAUDE)


def w_folderze_tymczasowym(sciezka):
    tmp = Path(tempfile.gettempdir()).resolve()
    return Path(sciezka).resolve().is_relative_to(tmp)


def sprawdz_start(centrala, baza, srodowisko=os.environ, lista=None, dom=None):
    """Edytor zmienia ustawienia izolacji (także ~/.claude), więc Claude Code może go uruchomić tylko na kopiach
    w folderze tymczasowym."""
    lista = M.domyslna_lista(centrala) if lista is None else lista
    dom = Path.home() if dom is None else dom
    if uruchomiony_przez_claude(srodowisko) and not all(map(w_folderze_tymczasowym, (centrala, baza, lista, dom))):
        raise SystemExit("Edytor uruchamiasz sam w terminalu, nie przez Claude Code: inaczej agent mógłby przez niego "
                         "zmienić własne ograniczenia. (Pod Claude Code działa tylko na kopiach w folderze tymczasowym.)")


def roznica(stara, nowa, sciezka):
    linie = difflib.unified_diff((stara or "").splitlines(True), (nowa or "").splitlines(True),
                                 f"{sciezka} (było)", f"{sciezka} (będzie)", n=2)
    return "".join(linie)


class Edytor:
    def __init__(self, centrala, baza, lista=None, dom=None):
        self.centrala, self.baza = Path(centrala), Path(baza)
        self.dom = Path.home() if dom is None else Path(dom)  # kolumna ogólnych: <dom>/.claude
        self.lista = M.domyslna_lista(centrala) if lista is None else Path(lista)
        self.haslo = secrets.token_urlsafe(24)
        self.dziennik = M.Dziennik()
        self.blokada = threading.Lock()
        self.audyt = audyt.Audyt(self.centrala, self.dom)  # audyt poziomu projektów: liczony w tle

    def miejsca(self):
        return M.znajdz(self.centrala, self.baza, self.lista)

    def ogolne(self, rodzaj=None):
        """Kolumna ogólnych: ustawienia prosto z ~/.claude, skille i zasady z centrali (wgrywane do ~/.claude)."""
        return M.ogolne(self.dom) if rodzaj is uprawnienia else globalne.miejsce(self.centrala, self.dom)

    def obsluz(self, metoda, sciezka, zapytanie, dane):
        """Zwraca (kod, obiekt JSON). Ścieżki: /api/miejsca, /api/<rodzaj>/(macierz|szczegoly|podglad|zapisz), /api/commit,
        /api/lista/usun, /api/ogolne/przywroc."""
        miejsca, wpisy = M.przeglad(self.centrala, self.baza, self.lista)
        czesci = sciezka.strip("/").split("/")[1:]
        if czesci == ["miejsca"] and metoda == "GET":
            og = self.ogolne()
            return 200, {"miejsca": [{"id": m.id, "nazwa": m.nazwa, "wzor": m.wzor, "sciezka": str(m.repo),
                                      "niezacommitowane": self.dziennik.stan(m),
                                      "poziom": None if m.wzor else poziom.opis(m.tresc),
                                      "czysty": None if m.wzor else M.czysty(m.repo),
                                      "podpiety": None if m.wzor else M.podpiety(m.repo)} for m in miejsca],
                         "ogolne": {"id": og.id, "nazwa": og.nazwa, "wzor": False, "ogolne": True,
                                    "rodzaje": [r.NAZWA for r in Z_OGOLNYMI], "tylko_odczyt": [],
                                    "sciezki": {skille.NAZWA: str(og.plik(skille.WLACZONE)),
                                                zasady.NAZWA: str(og.plik(zasady.PLIK_OGOLNY)),
                                                uprawnienia.NAZWA: str(self.ogolne(uprawnienia).plik(uprawnienia.PLIK))},
                                    "rozjazd": globalne.rozjazd(og), "niezacommitowane": []},
                         "lista": {"plik": str(self.lista),
                                   "wpisy": [{"sciezka": w.sciezka, "stan": w.stan, "miejsce": w.miejsce} for w in wpisy]}}
        if czesci == ["lista", "usun"] and metoda == "POST":
            with self.blokada:
                M.usun_z_listy(self.lista, dane.get("sciezka", ""))
            return 200, {"usunieta": str(dane.get("sciezka", "")).strip()}
        if czesci == ["podepnij"] and metoda == "POST":  # klon bez bramki i autora: ./podepnij-projekt
            with self.blokada:
                return 200, M.podepnij(self.centrala, M.po_id(miejsca, dane.get("miejsce", "")), self.lista)
        if czesci == ["ogolne", "przywroc"] and metoda == "POST":
            with self.blokada:
                return 200, {"wgrane": globalne.przywroc(self.ogolne(), dane.get("rodzaj"), dane.get("id"))}
        if czesci == ["commit"] and metoda == "POST":
            if dane.get("miejsce") == M.OGOLNE:
                raise M.BladUzytkownika(M.BEZ_GITA)
            with self.blokada:
                skrot = M.zacommituj(M.po_id(miejsca, dane.get("miejsce", "")), self.dziennik)
            return 200, {"commit": skrot}
        if czesci == ["poziom", "opcje"] and metoda == "GET":  # panel zmiany poziomu projektu
            return 200, poziom.opcje(self.centrala, M.po_id(miejsca, zapytanie.get("miejsce", "")))
        if czesci == ["poziom", "zmien"] and metoda == "POST":  # ./zabezpiecz-projekt --poziom … i commit
            with self.blokada:
                return 200, poziom.zmien(self.centrala, M.po_id(miejsca, dane.get("miejsce", "")), dane, self.dziennik)
        if czesci[:1] == ["zestawy"]:  # zestawy poziomów: pliki ustawień poziomów w centrali
            return zestawy.obsluz(self, metoda, czesci[1:], zapytanie, dane, miejsca)
        if czesci[:1] == ["polecane"]:  # polecane w formularzu startu z odpowiedzi projektów
            return polecane.obsluz(self, metoda, czesci[1:], dane, miejsca)
        if czesci[:1] == ["centrala"]:  # krok „1 Przejmij do centrali”: zmiany do przejęcia do centrali
            return zmiany_centrali.obsluz(self, metoda, czesci[1:], dane, miejsca)
        if czesci[:1] == ["audyt"]:  # audyt poziomu projektów z rozmów Claude Code
            return audyt.obsluz(self, metoda, czesci[1:], dane, miejsca)
        if czesci[:1] == ["aktualizacja"]:  # aktualizacja projektu z centrali
            return aktualizacja.obsluz(self, metoda, czesci[1:], zapytanie, dane, miejsca)
        if len(czesci) != 2 or czesci[0] not in RODZAJE:
            return 404, {"blad": "Nie ma takiego adresu."}
        rodzaj, co = RODZAJE[czesci[0]], czesci[1]
        if rodzaj in Z_OGOLNYMI:
            miejsca = M.z_ogolnymi(miejsca, self.ogolne(rodzaj))
        if co == "macierz" and metoda == "GET":
            return 200, rodzaj.macierz(miejsca)
        if co == "szczegoly" and metoda == "GET":
            return 200, rodzaj.szczegoly(miejsca, zapytanie.get("miejsce", ""), zapytanie.get("id", ""))
        if co in ("podglad", "zapisz") and metoda == "POST":
            miejsce = M.po_id(miejsca, dane.get("miejsce", ""))
            if miejsce.przekierowania and dane.get("akcja") == "przejmij":
                plan = globalne.plan_przejecia(miejsce, rodzaj.NAZWA, (dane.get("dane") or {}).get("id"))
            else:
                plan = rodzaj.plan(miejsca, miejsce.id, dane.get("akcja", ""), dane.get("dane") or {})
            if co == "podglad":
                pokaz = lambda s: M.pokaz(miejsce, s)  # noqa: E731
                uwagi = plan.uwagi + (globalne.uwagi(miejsce, plan) if miejsce.przekierowania else [])
                return 200, {"opis": plan.opis, "poluzowania": plan.poluzowania, "uwagi": uwagi, "znacznik": M.znacznik(miejsce, plan),
                             "zmiany": [{"sciezka": pokaz(z.sciezka), "usuniecie": z.nowa is None,
                                         "roznica": roznica(miejsce.czytaj(z.sciezka), z.nowa, pokaz(z.sciezka))}
                                        for z in plan.zmiany]}
            with self.blokada:
                if miejsce.przekierowania:
                    sciezki, skrot, wgrane = globalne.zapisz(miejsce, plan, dane.get("znacznik", ""))
                    return 200, {"zapisane": sciezki, "commit": skrot, "wgrane": wgrane, "niezacommitowane": []}
                if miejsce.ogolne:
                    sciezki, kopie = M.zapisz_ogolne(miejsce, plan, dane.get("znacznik", ""))
                    return 200, {"zapisane": sciezki, "kopie": kopie, "uwaga": rodzaj.UWAGA_OGOLNE,
                                 "niezacommitowane": []}
                sciezki = M.zapisz(miejsce, plan, dane.get("znacznik", ""), self.dziennik)
            return 200, {"zapisane": sciezki, "niezacommitowane": self.dziennik.stan(miejsce)}
        return 404, {"blad": "Nie ma takiego adresu."}


POWODY = {errno.EACCES: "brak uprawnień", errno.EPERM: "brak uprawnień", errno.EROFS: "dysk tylko do odczytu",
          errno.ENOSPC: "brak miejsca na dysku", errno.ENOENT: "nie ma takiego pliku ani folderu"}


def komunikat_bledu(blad, centrala):
    """Błąd spoza BladUzytkownika jako tekst dla strony: czego nie zrobiono, dlaczego, co zrobić."""
    if isinstance(blad, OSError):
        plik = Path(blad.filename) if blad.filename else None
        if plik and plik.is_relative_to(Path(centrala).resolve()):
            plik = plik.relative_to(Path(centrala).resolve())
        powod = POWODY.get(blad.errno, blad.strerror or str(blad))
        return (f"Nie dokończono: {plik or 'plik'} – {powod}. Popraw to (np. uprawnienia pliku i jego folderu) "
                "i spróbuj jeszcze raz; co zdążyło się zmienić, pokaże git status.")
    return (f"Nie dokończono: błąd wewnętrzny edytora ({type(blad).__name__}: {blad}). "
            "Szczegóły są w terminalu, w którym działa ./edytor.")


def handler(edytor, port):
    dozwolone_hosty = {f"127.0.0.1:{port}", f"localhost:{port}"}

    class Obsluga(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _wyslij(self, kod, tresc, typ="application/json; charset=utf-8"):
            dane = tresc if isinstance(tresc, bytes) else json.dumps(tresc, ensure_ascii=False).encode()
            self.send_response(kod)
            self.send_header("Content-Type", typ)
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(dane)

        def _dostep(self):
            # Host chroni przed podszyciem się innej strony pod adres lokalny; hasło w nagłówku przed resztą.
            if self.headers.get("Host") not in dozwolone_hosty:
                return False
            haslo = self.headers.get("X-Edytor", "")
            return hmac.compare_digest(haslo.encode(), edytor.haslo.encode())

        def _obsluz(self, metoda):
            url = urlparse(self.path)
            if not url.path.startswith("/api/"):
                if metoda != "GET" or self.headers.get("Host") not in dozwolone_hosty:
                    return self._wyslij(403, {"blad": "Brak dostępu."})
                nazwa = "index.html" if url.path in ("/", "") else url.path.lstrip("/")
                plik = (STRONA / nazwa).resolve()
                if not plik.is_relative_to(STRONA.resolve()) or not plik.is_file():
                    return self._wyslij(404, {"blad": "Nie ma takiego pliku."})
                return self._wyslij(200, plik.read_bytes(), TYPY.get(plik.suffix, "application/octet-stream"))
            if not self._dostep():
                return self._wyslij(403, {"blad": "Brak dostępu: otwórz adres z hasłem z terminala."})
            dane = {}
            if metoda == "POST":
                if not self.headers.get("Content-Type", "").startswith("application/json"):
                    return self._wyslij(415, {"blad": "Oczekuję JSON."})
                try:
                    dane = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
                except (ValueError, json.JSONDecodeError):
                    return self._wyslij(400, {"blad": "Niepoprawny JSON."})
            zapytanie = {k: v[0] for k, v in parse_qs(url.query).items()}
            try:
                kod, wynik = edytor.obsluz(metoda, url.path, zapytanie, dane if isinstance(dane, dict) else {})
            except M.BladUzytkownika as blad:
                kod, wynik = 409, {"blad": str(blad)}
            except Exception as blad:  # bez odpowiedzi strona widzi tylko zerwane połączenie
                traceback.print_exc()
                kod, wynik = 500, {"blad": komunikat_bledu(blad, edytor.centrala)}
            self._wyslij(kod, wynik)

        def do_GET(self):
            self._obsluz("GET")

        def do_POST(self):
            self._obsluz("POST")

    return Obsluga


def uruchom(centrala, baza, port=0, przegladarka=True, srodowisko=os.environ, lista=None, dom=None):
    sprawdz_start(centrala, baza, srodowisko, lista, dom)
    edytor = Edytor(centrala, baza, lista, dom)
    serwer = ThreadingHTTPServer(("127.0.0.1", port), None)
    port = serwer.server_address[1]
    serwer.RequestHandlerClass = handler(edytor, port)
    adres = f"http://127.0.0.1:{port}/#{edytor.haslo}"
    edytor.audyt.start(edytor.miejsca())  # w tle: strona pokaże wynik, gdy będzie gotowy
    return serwer, edytor, adres


def argumenty(argv):
    import argparse

    centrala = Path(__file__).resolve().parents[2]
    p = argparse.ArgumentParser(prog="edytor", description="Edytor skilli, zasad i uprawnień centrali i projektów.")
    p.add_argument("--baza", default=os.environ.get("PROJEKTY_DIR", str(Path.home() / "sandbox")),
                   help="folder z projektami (domyślnie PROJEKTY_DIR albo ~/sandbox)")
    p.add_argument("--lista", default=os.environ.get("PROJEKTY_LISTA"),
                   help=f"lista projektów spoza folderu bazowego (domyślnie PROJEKTY_LISTA albo <centrala>/{M.LISTA})")
    # --starter: dawna nazwa opcji (skrypty i notatki sprzed zmiany nazwy na centralę)
    p.add_argument("--centrala", "--starter", dest="centrala", default=str(centrala), help=argparse.SUPPRESS)
    p.add_argument("--port", type=int, default=0)
    p.add_argument("--bez-przegladarki", action="store_true")
    return p.parse_args(argv)


def main(argv):
    a = argumenty(argv)
    serwer, _, adres = uruchom(a.centrala, a.baza, a.port, lista=a.lista)
    print(f"Edytor: {adres}\nAdres zawiera jednorazowe hasło: nie udostępniaj go. Zakończenie: Ctrl+C.", flush=True)
    if not a.bez_przegladarki:
        webbrowser.open(adres)
    try:
        serwer.serve_forever()
    except KeyboardInterrupt:
        print("\nEdytor zamknięty. Niezacommitowane zmiany zostały w plikach.")
