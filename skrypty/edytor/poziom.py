"""Poziom wpływu Claude'a na komputer w projekcie. Teksty i przewodnik są w skrypty/poziomy.sh;
tu tylko odczyt poziomu projektu i plik ustawień poziomu (to samo przypisanie co poziom_plik_ustawien)."""
import json
from pathlib import Path

POZIOMY = ("izolacja", "pytania", "swobodnie", "kontener")
NAZWY = {"izolacja": "Izolacja", "pytania": "Projekt i pytania", "swobodnie": "Swobodnie", "kontener": "Kontener"}
PLIK = ".claude/poziom"  # zapisują go ./zaloz-projekt i ./zabezpiecz-projekt
_USTAWIENIA = {
    "izolacja": "wzor/.claude/settings.json",
    "pytania": "skrypty/ustawienia-bez-izolacji.json",
    "swobodnie": "skrypty/ustawienia-swobodnie.json",
    "kontener": "skrypty/ustawienia-bez-izolacji.json",
}


def plik_ustawien(starter, poziom):
    return Path(starter) / _USTAWIENIA[poziom]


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
            "# Zmieniasz go ./zabezpiecz-projekt albo w edytorze startera, nie ręcznie.\n"
            f"{poziom}\n")
