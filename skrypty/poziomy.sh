# Poziomy wpływu Claude'a na komputer: teksty, plik ustawień i przewodnik w terminalu.
# Wczytują go ./zaloz-projekt i ./zabezpiecz-projekt (source). Identyfikatory i numery to kontrakt
# z formularzem i skryptami kontenera: 1 izolacja, 2 pytania, 3 swobodnie, 4 kontener.

POZIOMY=(izolacja pytania swobodnie kontener)

poziom_nazwa() {
  case "$1" in
    izolacja) echo "Izolacja" ;;
    pytania) echo "Projekt i pytania" ;;
    swobodnie) echo "Swobodnie" ;;
    kontener) echo "Kontener" ;;
  esac
}

poziom_numer() {
  local i
  for i in "${!POZIOMY[@]}"; do [ "${POZIOMY[$i]}" != "$1" ] || echo $((i + 1)); done
}

poziom_zdanie() {
  case "$1" in
    izolacja) echo "Claude czyta i zapisuje tylko folder projektu, komendy działają w sandboksie." ;;
    pytania) echo "bez sandboksa; Claude Code pyta o zgodę przed zmianami i komendami." ;;
    swobodnie) echo "tryb auto: Claude działa bez pytania, Claude Code sam ocenia ryzyko komend." ;;
    kontener) echo "Claude Code w kontenerze (podman), który widzi tylko folder projektu." ;;
  esac
}

# Linie „+ zaleta”, „− wada”, „! ograniczenie albo wymaganie”.
poziom_szczegoly() {
  case "$1" in
    izolacja) cat <<'TEKST'
  + Claude nie czyta ani nie zapisuje niczego poza folderem projektu, także przez komendy.
  + Komendy w sandboksie idą bez pytania; sieć tylko do npm, PyPI, crates.io i GitHuba.
  + Blokada groźnych komend gita i bramka przed commitem.
  − Inne domeny i programy spoza sandboksa (np. podman, adb) trzeba dopisywać jako wyjątki.
  − Na starcie restart Claude Code i sprawdzenie /sprawdz-izolacje.
  ! Wymaga sandboksa Claude Code (na Linuksie bubblewrap i socat); bez niego komendy nie ruszą.
TEKST
      ;;
    pytania) cat <<'TEKST'
  + Bez wyjątków do dopisywania: każdy program i domena, ale po Twojej zgodzie.
  + Blokada groźnych komend gita i bramka przed commitem zostają.
  − Dużo pytań o zgodę; łatwo odruchowo klikać „tak”.
  − Po zgodzie komenda działa z Twoimi uprawnieniami na całym komputerze (pliki, klucze, sieć).
  ! Projekt ustawia tryb startowy z pytaniami; tryb wybrany ręcznie w aplikacji desktop ma pierwszeństwo.
TEKST
      ;;
    swobodnie) cat <<'TEKST'
  + Claude pracuje bez przerw na pytania, także przy długich zadaniach.
  + Claude Code blokuje ryzykowne akcje (np. curl | bash, force push, kasowanie istniejących plików).
  + Blokada groźnych komend gita i bramka przed commitem zostają.
  − Claude może zmienić pliki poza projektem i korzystać z sieci; ocenia to automat, który może się pomylić.
  ! Tryb auto włącza Claude Code, nie plik projektu: w terminalu (od wersji 2.1.283) jest domyślny,
    poza tym Shift+Tab, claude --permission-mode auto albo przełącznik trybu w aplikacji.
  ! Wymaga nowszego modelu (np. Opus 4.6 lub Sonnet 4.6 i nowsze); bez niego Claude Code pyta jak w 2.
TEKST
      ;;
    kontener) cat <<'TEKST'
  + Claude widzi tylko folder projektu; reszta komputera (klucze, ~/.claude, inne projekty) jest poza zasięgiem.
  + W środku bez pytań o zgodę; blokada groźnych komend gita i bramka przed commitem zostają.
  − W kontenerze Claude ma pełną sieć i może zmienić wszystko w folderze projektu (cofniesz to gitem).
  − Narzędzia, których projekt potrzebuje, muszą być w obrazie (.claude/kontener/Containerfile).
  ! Wymaga podmana; uruchamiasz komendą ./claude-w-kontenerze w terminalu, nie w aplikacji desktop.
  ! Logujesz się raz, w osobnym wolumenie podmana wspólnym dla projektów z kontenerem.
TEKST
      ;;
  esac
}

# Plik ustawień projektu dla poziomu (ścieżka względem startera); każdy poziom ma własny zestaw.
# Kontener poza kontenerem pyta jak 2 (zestaw na start ten sam co 2); bez pytań w kontenerze załatwia
# flaga przy uruchomieniu, nie settings.json.
poziom_plik_ustawien() {
  case "$1" in
    izolacja) echo "wzor/.claude/settings.json" ;;
    pytania) echo "skrypty/ustawienia-bez-izolacji.json" ;;
    swobodnie) echo "skrypty/ustawienia-swobodnie.json" ;;
    kontener) echo "skrypty/ustawienia-kontener.json" ;;
  esac
}

# Dawny plik ustawień poziomu: w wersjach startera bez pliku z poziom_plik_ustawien źródłem był ten
# (kontener do 2026-12-09 brał zestaw poziomu 2). Pusty, gdy poziom nie zmieniał pliku.
poziom_dawny_plik_ustawien() {
  case "$1" in
    kontener) echo "skrypty/ustawienia-bez-izolacji.json" ;;
  esac
}

# Identyfikator z numeru albo nazwy; pusty wynik i kod 1, gdy nie pasuje.
poziom_z_wartosci() {
  local w=$1
  case "$w" in [1-4]) echo "${POZIOMY[$((w - 1))]}"; return 0 ;; esac
  local p
  for p in "${POZIOMY[@]}"; do [ "$p" = "$w" ] && { echo "$p"; return 0; }; done
  return 1
}

# Rekomendacja z czterech odpowiedzi: KOD (wlasny|cudzy), POZA (t|n: rzeczy spoza folderu projektu),
# SEKRETY (t|n), GDZIE (aplikacja|terminal). Swobodnie nigdy nie jest polecane automatycznie.
poziom_polecany() {
  local kod=$1 poza=$2 gdzie=$4
  if [ "$poza" = t ]; then echo pytania
  elif [ "$kod" = cudzy ] && [ "$gdzie" = terminal ]; then echo kontener
  else echo izolacja
  fi
}

# Jedno zdanie „Polecam: N. Nazwa – powód.” z tych samych odpowiedzi.
poziom_powod() {
  local kod=$1 poza=$2 sekrety=$3 gdzie=$4 p powod
  p="$(poziom_polecany "$@")"
  case "$p" in
    kontener) powod="kod jest cudzy i wszystko mieści się w folderze projektu, a kontener odcina go od reszty komputera" ;;
    izolacja)
      if [ "$kod" = cudzy ]; then
        powod="kod jest cudzy i wszystko mieści się w folderze projektu; kontener odpada, bo działa tylko w terminalu, nie w aplikacji"
      else
        powod="kod jest Twój i wszystko mieści się w folderze projektu"
      fi ;;
    pytania)
      powod="Claude potrzebuje rzeczy spoza folderu projektu, więc izolacja by przeszkadzała, a zgoda na każdą akcję pilnuje reszty komputera"
      [ "$kod" = wlasny ] || powod="$powod (przy cudzym kodzie to ważne)"
      [ "$sekrety" = n ] || powod="$powod; przy sekretach czytaj uważnie, na co się zgadzasz" ;;
  esac
  printf 'Polecam: %s. %s – %s.\n' "$(poziom_numer "$p")" "$(poziom_nazwa "$p")" "$powod"
}

# Zadaje pytanie, aż odpowiedź pasuje do jednego z wzorców „odpowiedź=wartość”; wynik w ODP.
# Bez domyślnej: pusta albo zła odpowiedź pyta ponownie. Kod 1, gdy wejście się skończy.
zapytaj() {
  local pytanie=$1 podpowiedz=$2 linia para
  shift 2
  while :; do
    printf '%s ' "$pytanie"
    IFS= read -r linia || { printf '\n'; return 1; }
    linia="$(printf '%s' "$linia" | tr -d '[:space:]' | tr '[:upper:]' '[:lower:]')"
    for para in "$@"; do
      [ "$linia" != "${para%%=*}" ] || { ODP="${para#*=}"; return 0; }
    done
    printf '%s\n' "$podpowiedz"
  done
}

# Cztery pytania o charakter projektu; ustawia POLECANY i wypisuje powód.
pytania_o_projekt() {
  local kod poza sekrety gdzie
  printf '\nCztery pytania o projekt; na ich podstawie polecę poziom.\n'
  printf 'Skąd kod?\n  1. mój albo nowy\n  2. cudzy, pobrany z sieci\n'
  zapytaj "Odpowiedź (1–2):" "Wpisz 1 albo 2." 1=wlasny 2=cudzy || return 1; kod=$ODP
  zapytaj "Czy Claude będzie potrzebował rzeczy spoza folderu projektu (inne foldery, aplikacje na komputerze, urządzenia, docker)? [t/n]" \
    "Wpisz t albo n." t=t tak=t n=n nie=n || return 1; poza=$ODP
  zapytaj "Czy projekt dotyka sekretów albo ważnych danych (klucze, dostęp do serwerów, pieniądze)? [t/n]" \
    "Wpisz t albo n." t=t tak=t n=n nie=n || return 1; sekrety=$ODP
  printf "Gdzie pracujesz z Claude'em?\n  1. aplikacja Claude (desktop)\n  2. terminal\n"
  zapytaj "Odpowiedź (1–2):" "Wpisz 1 albo 2." 1=aplikacja 2=terminal || return 1; gdzie=$ODP
  POLECANY="$(poziom_polecany "$kod" "$poza" "$sekrety" "$gdzie")"
  printf '\n'
  poziom_powod "$kod" "$poza" "$sekrety" "$gdzie"
}

# Przewodnik: najpierw pytania o projekt i rekomendacja, potem wybór poziomu; ustawia zmienną POZIOM.
# Pusty Enter niczego nie wybiera (brak domyślnej). Kod 1, gdy wejście się skończy.
przewodnik_poziomu() {
  local i p odp numer POLECANY=""
  pytania_o_projekt || return 1
  printf '\nJaki wpływ ma mieć Claude na komputer?\n'
  for i in "${!POZIOMY[@]}"; do
    p="${POZIOMY[$i]}"
    printf ' %d. %s – %s%s\n' $((i + 1)) "$(poziom_nazwa "$p")" "$(poziom_zdanie "$p")" \
      "$([ "$p" != "$POLECANY" ] || echo " (polecane dla tego projektu)")"
  done
  printf 'Numer wybiera, ?numer pokazuje zalety, wady i ograniczenia.\n'
  while :; do
    printf 'Wybór (1–4): '
    IFS= read -r odp || { printf '\n'; return 1; }
    odp="${odp//[[:space:]]/}"
    case "$odp" in
      "") printf 'Wpisz numer od 1 do 4 (bez domyślnej), albo ?numer, żeby poznać szczegóły.\n' ;;
      \?[1-4])
        numer="${odp#\?}"
        p="${POZIOMY[$((numer - 1))]}"
        printf '%s. %s:\n' "$numer" "$(poziom_nazwa "$p")"
        poziom_szczegoly "$p"
        ;;
      [1-4])
        POZIOM="${POZIOMY[$((odp - 1))]}"
        printf 'Wybrano: %s. %s.\n' "$odp" "$(poziom_nazwa "$POZIOM")"
        return 0
        ;;
      *) printf 'Nie rozumiem „%s”. Wpisz 1–4 albo ?1–?4.\n' "$odp" ;;
    esac
  done
}

# Zasady i skille ogólne w kontenerze: skąd ./claude-w-kontenerze podpina je tylko do odczytu.
# Wybór leży w projekcie w .claude/kontener/ogolne (czytany jako dane, nie wykonywany).
OGOLNE=(starter-krotkie starter-pelne komputer brak)

ogolne_opis() {
  case "$1" in
    starter-krotkie) echo "ze startera, krótka wersja zasad (skrypty/globalne/CLAUDE.md) i skille ogólne startera" ;;
    starter-pelne) echo "ze startera, pełna wersja zasad (skrypty/globalne/osobiste/CLAUDE.md) i skille ogólne startera" ;;
    komputer) echo "z Twojego ~/.claude (CLAUDE.md i skills), jak w projektach poza kontenerem" ;;
    brak) echo "bez ogólnych: tylko zasady i skille projektu" ;;
  esac
}

# Identyfikator z numeru albo nazwy; kod 1, gdy nie pasuje.
ogolne_z_wartosci() {
  local w=$1 o
  case "$w" in [1-4]) echo "${OGOLNE[$((w - 1))]}"; return 0 ;; esac
  for o in "${OGOLNE[@]}"; do [ "$o" = "$w" ] && { echo "$o"; return 0; }; done
  return 1
}

# Pytanie o źródło zasad i skilli ogólnych dla kontenera; ustawia OGOLNE_WYBOR. Bez domyślnej.
przewodnik_ogolnych() {
  local i
  printf "\nW kontenerze Claude nie widzi Twojego ~/.claude. Skąd ma brać zasady i skille ogólne (tylko do odczytu)?\n"
  for i in "${!OGOLNE[@]}"; do
    printf '  %d. %s%s\n' $((i + 1)) "$(ogolne_opis "${OGOLNE[$i]}")" "$([ "$i" -ne 0 ] || echo " (polecane)")"
  done
  zapytaj "Odpowiedź (1–4):" "Wpisz numer od 1 do 4." 1=starter-krotkie 2=starter-pelne 3=komputer 4=brak || return 1
  OGOLNE_WYBOR=$ODP
}

# Treść pliku .claude/kontener/ogolne: wybór i folder startera, z którego go wziąć.
tresc_ogolnych() {
  printf '# Skąd ./claude-w-kontenerze bierze zasady i skille ogólne (podpina je tylko do odczytu).\n'
  printf '# Zmiana: ./zabezpiecz-projekt <projekt> --poziom kontener --ogolne <%s> w folderze startera.\n' "$(IFS='|'; echo "${OGOLNE[*]}")"
  printf 'ZRODLO=%s\nSTARTER=%s\n' "$1" "$2"
}

# Treść .claude/poziom w projekcie (czyta go edytor: skrypty/edytor/poziom.py).
tresc_poziomu() {
  printf "# Poziom wpływu Claude'a na komputer (izolacja|pytania|swobodnie|kontener).\n"
  printf '# Zmieniasz go ./zabezpiecz-projekt albo w edytorze startera, nie ręcznie.\n'
  printf '%s\n' "$1"
}
