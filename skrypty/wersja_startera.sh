# Wersja startera: commit startera, z którego pochodzi wzór projektu.
# Projekt trzyma ją w .claude/starter-wersja; ./aktualizuj-projekt liczy od niej zmiany wzoru.
# Wczytywane przez skrypty startera (source); wymaga zmiennej STARTER.

# Wypisuje commit startera albo kończy się kodem 1, gdy starter nie jest własnym repozytorium gita.
wersja_startera() {
  [ "$(git -C "$STARTER" rev-parse --show-toplevel 2>/dev/null)" = "$STARTER" ] || return 1
  git -C "$STARTER" rev-parse --verify -q HEAD
}

# Kod 0, gdy wzór ma niezacommitowane zmiany (także nowe pliki).
wzor_zmieniony() {
  [ -n "$(git -C "$STARTER" status --porcelain -- wzor)" ]
}

# Zapisuje wersję do pliku z argumentu i wypisuje zdanie do raportu skryptu.
zapisz_wersje() {
  local plik=$1 wersja
  if ! wersja="$(wersja_startera)"; then
    printf 'Uwaga: starter nie jest repozytorium gita, więc projekt nie ma zapisanej wersji startera (./aktualizuj-projekt nie zadziała).\n'
    return 0
  fi
  mkdir -p -- "$(dirname "$plik")"
  printf '%s\n' "$wersja" > "$plik"
  if wzor_zmieniony; then
    printf 'Uwaga: wzór ma niezacommitowane zmiany, więc projekt dostał więcej niż wersja startera %s. Przy aktualizacji wyglądają one jak zmiany projektu.\n' "${wersja:0:7}"
  else
    printf 'Wersja startera: %s.\n' "${wersja:0:7}"
  fi
}
