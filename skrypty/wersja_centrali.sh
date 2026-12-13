# Wersja centrali: commit centrali, z którego pochodzi wzór projektu.
# Projekt trzyma ją w .claude/centrala-wersja; ./aktualizuj-projekt liczy od niej zmiany wzoru.
# Wczytywane przez skrypty centrali (source); wymaga zmiennej CENTRALA.

# Wypisuje commit centrali albo kończy się kodem 1, gdy centrala nie jest własnym repozytorium gita.
wersja_centrali() {
  [ "$(git -C "$CENTRALA" rev-parse --show-toplevel 2>/dev/null)" = "$CENTRALA" ] || return 1
  git -C "$CENTRALA" rev-parse --verify -q HEAD
}

# Kod 0, gdy wzór ma niezacommitowane zmiany (także nowe pliki).
wzor_zmieniony() {
  [ -n "$(git -C "$CENTRALA" status --porcelain -- wzor)" ]
}

# Zapisuje wersję do pliku z argumentu i wypisuje zdanie do raportu skryptu.
zapisz_wersje() {
  local plik=$1 wersja
  if ! wersja="$(wersja_centrali)"; then
    printf 'Uwaga: centrala nie jest repozytorium gita, więc projekt nie ma zapisanej wersji centrali (./aktualizuj-projekt nie zadziała).\n'
    return 0
  fi
  mkdir -p -- "$(dirname "$plik")"
  printf '%s\n' "$wersja" > "$plik"
  if wzor_zmieniony; then
    printf 'Uwaga: wzór ma niezacommitowane zmiany, więc projekt dostał więcej niż wersja centrali %s. Przy aktualizacji wyglądają one jak zmiany projektu.\n' "${wersja:0:7}"
  else
    printf 'Wersja centrali: %s.\n' "${wersja:0:7}"
  fi
}
