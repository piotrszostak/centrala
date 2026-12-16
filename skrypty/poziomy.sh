# Poziomy wpływu Claude'a na komputer: nazwy, opisy (z poziomy-opisy.txt), plik ustawień i przewodnik
# w terminalu.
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

# Opisy poziomów leżą w pliku danych obok (format opisany na jego początku); edytor zmienia je tam.
POZIOMY_OPISY="$(dirname -- "${BASH_SOURCE[0]}")/poziomy-opisy.txt"

# Linie sekcji poziomu z pliku opisów, bez komentarzy i nagłówków.
_poziom_sekcja() {
  local linia w=0
  while IFS= read -r linia || [ -n "$linia" ]; do
    case "$linia" in
      "#"*) continue ;;
      "["*"]") if [ "$linia" = "[$1]" ]; then w=1; else w=0; fi; continue ;;
    esac
    [ "$w" -eq 0 ] || printf '%s\n' "$linia"
  done < "$POZIOMY_OPISY"
}

poziom_zdanie() {
  local linia
  while IFS= read -r linia; do
    case "$linia" in "zdanie: "*) printf '%s\n' "${linia#zdanie: }"; return 0 ;; esac
  done < <(_poziom_sekcja "$1")
}

# Linie „+ zaleta”, „− wada”, „! ograniczenie albo wymaganie” z wcięciem; dalszy ciąg punktu głębiej.
poziom_szczegoly() {
  local linia
  while IFS= read -r linia; do
    case "$linia" in "" | "zdanie: "*) ;; *) printf '  %s\n' "$linia" ;; esac
  done < <(_poziom_sekcja "$1")
}

# Plik ustawień projektu dla poziomu (ścieżka względem centrali); każdy poziom ma własny zestaw.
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

# Dawny plik ustawień poziomu: w wersjach centrali bez pliku z poziom_plik_ustawien źródłem był ten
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

# Programy sandboksa Claude Code, których brak na Linuksie (po jednym w linii; gdzie indziej nic).
brak_sandboksa() {
  local p
  [ "$(uname -s)" = Linux ] || return 0
  for p in bwrap socat; do command -v "$p" >/dev/null || echo "$p"; done
}

# Komenda instalacji brakujących programów dla menedżera pakietów z /etc/os-release
# (czytany jako dane, nie wykonywany); pusto, gdy systemu nie rozpoznano.
komenda_instalacji() {
  local plik="${OS_RELEASE:-/etc/os-release}" id="" pakiety=() p
  [ -r "$plik" ] || return 0
  id=" $(sed -n 's/^\(ID\|ID_LIKE\)=//p' "$plik" | tr -d '"' | tr '\n' ' ') "
  for p in "$@"; do [ "$p" = bwrap ] && pakiety+=(bubblewrap) || pakiety+=("$p"); done
  case "$id" in
    *" arch "*) echo "sudo pacman -S --needed ${pakiety[*]}" ;;
    *" debian "* | *" ubuntu "*) echo "sudo apt install ${pakiety[*]}" ;;
    *" fedora "* | *" rhel "*) echo "sudo dnf install ${pakiety[*]}" ;;
    *" suse "* | *" opensuse "*) echo "sudo zypper install ${pakiety[*]}" ;;
  esac
}

# Jedna linia „jak zainstalować” dla brakujących programów (z wcięciem).
jak_zainstalowac() {
  local komenda
  komenda="$(komenda_instalacji "$@")"
  if [ -n "$komenda" ]; then printf '  %s\n' "$komenda"
  else printf '  pakiety bubblewrap i socat menedżerem pakietów swojego systemu\n'; fi
}

# Ostrzeżenie, gdy poziom izolacja trafia na Linuksa bez programów sandboksa Claude Code.
# Bez nich Claude Code z failIfUnavailable nie uruchomi żadnej komendy; projekt i tak powstaje.
ostrzezenie_sandboksa() {
  local brak
  [ "$1" = izolacja ] || return 0
  brak="$(brak_sandboksa | tr '\n' ' ')"; brak="${brak% }"
  [ -n "$brak" ] || return 0
  printf 'Uwaga: poziom 1 wymaga programów bubblewrap i socat (brak: %s); bez nich Claude Code nie uruchomi w projekcie żadnej komendy.\n' "$brak"
  printf 'Zainstaluj, zanim otworzysz projekt:\n'
  # shellcheck disable=SC2086 # lista nazw bez spacji w środku
  jak_zainstalowac $brak
}

# Pauza w przewodniku po wyborze izolacji bez programów sandboksa: komenda instalacji,
# Enter sprawdza jeszcze raz, „p” pomija. Koniec wejścia też idzie dalej (projekt i tak powstaje).
czekaj_na_sandboks() {
  local brak odp
  [ "$1" = izolacja ] || return 0
  brak="$(brak_sandboksa | tr '\n' ' ')"; brak="${brak% }"
  [ -n "$brak" ] || return 0
  printf '\nPoziom 1 wymaga programów bubblewrap i socat (brak: %s); bez nich Claude Code nie uruchomi w projekcie żadnej komendy.\n' "$brak"
  printf 'Zainstaluj je w drugim terminalu:\n'
  # shellcheck disable=SC2086
  jak_zainstalowac $brak
  while :; do
    printf 'Potem naciśnij Enter, żeby sprawdzić jeszcze raz (p – pomiń, zainstaluję później): '
    IFS= read -r odp || { printf '\n'; return 0; }
    odp="${odp//[[:space:]]/}"
    case "$odp" in
      "")
        brak="$(brak_sandboksa | tr '\n' ' ')"; brak="${brak% }"
        if [ -z "$brak" ]; then printf 'Są bubblewrap i socat.\n'; return 0; fi
        printf 'Nadal brak: %s.\n' "$brak"
        ;;
      p | P) printf 'Pomijam: zainstaluj je, zanim otworzysz projekt.\n'; return 0 ;;
      *) printf 'Naciśnij Enter albo wpisz p.\n' ;;
    esac
  done
}

# Rekomendacja z czterech odpowiedzi: KOD (wlasny|cudzy), POZA (t|n: rzeczy spoza folderu projektu),
# SEKRETY (t|n), GDZIE (aplikacja|terminal). Swobodnie i pytania nigdy nie są polecane automatycznie
# (pytania: za dużo zgód; rzeczy spoza folderu otwierają wyjątki izolacji wgrywane w edytorze).
poziom_polecany() {
  local kod=$1 poza=$2 gdzie=$4
  if [ "$poza" = t ]; then echo izolacja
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
      if [ "$poza" = t ]; then
        powod="Claude potrzebuje rzeczy spoza folderu projektu, ale zamiast zgody na każdą akcję dostanie tylko potrzebne wyjątki (folder, program, domena): agent je zaproponuje, a Ty wgrasz je jednym kliknięciem w edytorze centrali"
        [ "$sekrety" = n ] || powod="$powod; przy sekretach czytaj uważnie, co wyjątek otwiera"
      elif [ "$kod" = cudzy ]; then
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
        czekaj_na_sandboks "$POZIOM"
        return 0
        ;;
      *) printf 'Nie rozumiem „%s”. Wpisz 1–4 albo ?1–?4.\n' "$odp" ;;
    esac
  done
}

# Zasady i skille ogólne w kontenerze: skąd ./claude-w-kontenerze podpina je tylko do odczytu.
# Wybór leży w projekcie w .claude/kontener/ogolne (czytany jako dane, nie wykonywany).
OGOLNE=(centrala-krotkie centrala-pelne komputer brak)

ogolne_opis() {
  case "$1" in
    centrala-krotkie) echo "z centrali, krótka wersja zasad (skrypty/globalne/CLAUDE.md) i skille ogólne centrali" ;;
    centrala-pelne) echo "z centrali, pełna wersja zasad (skrypty/globalne/osobiste/CLAUDE.md) i skille ogólne centrali" ;;
    komputer) echo "z Twojego ~/.claude (CLAUDE.md i skills), jak w projektach poza kontenerem" ;;
    brak) echo "bez ogólnych: tylko zasady i skille projektu" ;;
  esac
}

# Identyfikator z numeru albo nazwy; kod 1, gdy nie pasuje.
ogolne_z_wartosci() {
  local w=$1 o
  case "$w" in [1-4]) echo "${OGOLNE[$((w - 1))]}"; return 0 ;; esac
  # Dawne nazwy sprzed zmiany nazwy na „centrala” (2026-12-13).
  case "$w" in starter-krotkie | starter-pelne) w="centrala-${w#starter-}" ;; esac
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
  zapytaj "Odpowiedź (1–4):" "Wpisz numer od 1 do 4." 1=centrala-krotkie 2=centrala-pelne 3=komputer 4=brak || return 1
  OGOLNE_WYBOR=$ODP
}

# Folder pod katalogiem domowym zapisany od ~ (przetrwa przeniesienie domu); poza nim bez zmian.
# Czyta go ./claude-w-kontenerze (skrypty/kontener/), który rozumie też starą, bezwzględną postać.
od_katalogu_domowego() {
  local dom=${HOME%/}
  if [ -n "$dom" ] && [ "$1" = "$dom" ]; then echo "~"
  elif [ -n "$dom" ] && [ "${1#"$dom"/}" != "$1" ]; then echo "~/${1#"$dom"/}"
  else echo "$1"; fi
}

# Treść pliku .claude/kontener/ogolne: wybór i folder centrali, z którego go wziąć.
tresc_ogolnych() {
  printf '# Skąd ./claude-w-kontenerze bierze zasady i skille ogólne (podpina je tylko do odczytu).\n'
  printf '# Zmiana: ./zabezpiecz-projekt <projekt> --poziom kontener --ogolne <%s> w folderze centrali.\n' "$(IFS='|'; echo "${OGOLNE[*]}")"
  printf 'ZRODLO=%s\nCENTRALA=%s\n' "$1" "$(od_katalogu_domowego "$2")"
}

# Treść .claude/poziom w projekcie (czyta go edytor: skrypty/edytor/poziom.py).
tresc_poziomu() {
  printf "# Poziom wpływu Claude'a na komputer (izolacja|pytania|swobodnie|kontener).\n"
  printf '# Zmieniasz go ./zabezpiecz-projekt albo w edytorze centrali, nie ręcznie.\n'
  printf '%s\n' "$1"
}
