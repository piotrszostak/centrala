#!/usr/bin/env bash
# Wgrywanie skilli i zasad ogólnych z centrali do ~/.claude; poprzednia wersja trafia do
# ~/.claude/skille-poprzednie/<data i czas>/. Wspólne dla ./zainstaluj-globalne (source) i edytora (komenda).
# Komenda: wgraj_globalne.sh <centrala> skill <nazwa> | odloz-skill <nazwa> | zasady <krotka|pelna>
# Wypisuje stan (nowy, zmieniony, bez-zmian, odlozony, brak, wgrane, wgrane-odlozone) i, gdy coś odłożyła,
# w drugiej linii folder z poprzednią wersją.

# Ścieżka wolna do odłożenia: druga w tym samym folderze dostaje -2, -3…
wolne_miejsce() {
  local p="$1" n=2
  while [ -e "$p" ]; do p="$1-$n"; n=$((n + 1)); done
  printf '%s' "$p"
}

# wgraj_skill <folder skilla w centrali> <~/.claude/skills> <folder odłożonych> → nowy | zmieniony | bez-zmian
wgraj_skill() {
  local folder="${1%/}" cel="$2" odlozone="$3" nazwa wynik
  nazwa="$(basename -- "$folder")"
  if [ ! -e "$cel/$nazwa" ]; then
    wynik=nowy
  elif diff -rq -x __pycache__ -- "$folder" "$cel/$nazwa" >/dev/null 2>&1; then
    echo bez-zmian
    return 0
  else
    mkdir -p -- "$odlozone"
    mv -- "$cel/$nazwa" "$(wolne_miejsce "$odlozone/$nazwa")"
    wynik=zmieniony
  fi
  mkdir -p -- "$cel"
  cp -a -- "$folder" "$cel/$nazwa"
  find "$cel/$nazwa" -name __pycache__ -type d -prune -exec rm -rf -- {} +
  echo "$wynik"
}

# odloz_skill <~/.claude/skills> <nazwa> <folder odłożonych> → odlozony | brak (skill zdjęty z centrali)
odloz_skill() {
  if [ -e "$1/$2" ]; then
    mkdir -p -- "$3"
    mv -- "$1/$2" "$(wolne_miejsce "$3/$2")"
    echo odlozony
  else
    echo brak
  fi
}

# wgraj_zasady <plik zasad w centrali> <~/.claude/CLAUDE.md> <folder odłożonych> → bez-zmian | wgrane | wgrane-odlozone
wgraj_zasady() {
  local zrodlo="$1" cel="$2" odlozone="$3" wynik=wgrane
  if [ -e "$cel" ] && cmp -s -- "$zrodlo" "$cel"; then
    echo bez-zmian
    return 0
  fi
  if [ -e "$cel" ]; then
    mkdir -p -- "$odlozone"
    mv -- "$cel" "$(wolne_miejsce "$odlozone/CLAUDE.md")"
    wynik=wgrane-odlozone
  fi
  mkdir -p -- "$(dirname -- "$cel")"
  cp -- "$zrodlo" "$cel"
  echo "$wynik"
}

# plik_zasad <centrala> <krotka|pelna>: krótka wersja dla innych albo pełna osobista
plik_zasad() {
  case "$2" in
    krotka) echo "$1/skrypty/globalne/CLAUDE.md" ;;
    pelna) echo "$1/skrypty/globalne/osobiste/CLAUDE.md" ;;
    *) return 1 ;;
  esac
}

# Zapamiętany wybór wersji zasad (dla edytora): plik centrali poza gitem; GLOBALNE_WYBOR podmienia go w testach.
plik_wyboru() {
  echo "${GLOBALNE_WYBOR:-$1/zasady-globalne.wybor}"
}

if [ "${BASH_SOURCE[0]}" = "$0" ]; then
  set -euo pipefail
  CENTRALA="${1:?Użycie: wgraj_globalne.sh <centrala> skill|odloz-skill|zasady <nazwa>}" CO="${2:-}" ARG="${3:-}"
  CEL="$HOME/.claude"
  ODLOZONE="$CEL/skille-poprzednie/$(date +%F-%H%M%S)"
  case "$CO" in
    skill | odloz-skill)
      [[ "$ARG" =~ ^[a-z0-9-]+$ ]] || { echo "Zła nazwa skilla: „$ARG”." >&2; exit 2; }
      if [ "$CO" = skill ]; then
        [ -f "$CENTRALA/skrypty/globalne/skills/$ARG/SKILL.md" ] || { echo "Nie ma skilla $ARG w centrali." >&2; exit 2; }
        WYNIK="$(wgraj_skill "$CENTRALA/skrypty/globalne/skills/$ARG" "$CEL/skills" "$ODLOZONE")"
      else
        WYNIK="$(odloz_skill "$CEL/skills" "$ARG" "$ODLOZONE")"
      fi
      ;;
    zasady)
      ZRODLO="$(plik_zasad "$CENTRALA" "$ARG")" || { echo "Zła wersja zasad: „$ARG” (krotka albo pelna)." >&2; exit 2; }
      WYNIK="$(wgraj_zasady "$ZRODLO" "$CEL/CLAUDE.md" "$ODLOZONE")"
      ;;
    *) echo "Nieznane polecenie: „$CO” (skill, odloz-skill albo zasady)." >&2; exit 2 ;;
  esac
  echo "$WYNIK"
  case "$WYNIK" in zmieniony | odlozony | wgrane-odlozone) echo "$ODLOZONE" ;; esac
fi
