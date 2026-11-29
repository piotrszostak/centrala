# Autor commitów w konfiguracji gita samego projektu (.git/config).
# Sandbox projektu nie widzi ~/.gitconfig, więc bez tego commit agenta kończy się
# „Author identity unknown”. Wczytywane przez skrypty startera (source).

# Kopiuje imię i e-mail, które git widzi w projekcie (globalne, także z includeIf), do jego .git/config z argumentu, gdy projekt ich nie ma.
# Wypisuje zdanie do raportu skryptu; kod 1, gdy autora nie ma także globalnie.
zapisz_autora() {
  local projekt=$1 nazwa email
  if git -C "$projekt" config --local --get user.name >/dev/null \
    && git -C "$projekt" config --local --get user.email >/dev/null; then
    return 0
  fi
  nazwa="$(git -C "$projekt" config --get user.name || true)"
  email="$(git -C "$projekt" config --get user.email || true)"
  if [ -z "$nazwa" ] || [ -z "$email" ]; then
    printf 'Uwaga: brak autora commitów w ~/.gitconfig. Ustaw go w projekcie:\n  git -C "%s" config user.name "Imię Nazwisko"\n  git -C "%s" config user.email "adres@example.com"\n' "$projekt" "$projekt"
    return 1
  fi
  git -C "$projekt" config --local user.name "$nazwa"
  git -C "$projekt" config --local user.email "$email"
  printf 'Autor commitów (%s) zapisany w konfiguracji gita projektu, bo sandbox nie widzi ~/.gitconfig.\n' "$nazwa"
}
