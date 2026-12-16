# Centrala na drugim komputerze

Ta sama praca na dwóch komputerach z Linuksem: centrala i projekty leżą na obu w tych samych miejscach (`~/sandbox/centrala`, `~/sandbox/<projekt>`), a łączy je git przez GitHuba. Wysyłasz (`push`) i pobierasz (`pull`) Ty; Claude tego nie robi.

## Co przenosi git, a co zostaje na komputerze

| Przenosi git | Zostaje na każdym komputerze osobno |
| ------------ | ----------------------------------- |
| centrala: skrypty, wzór, zasady i skille ogólne, decyzje | **notatki przekazania `HANDOVER.md`** (centrali i projektów) – celowo poza gitem, bo repozytoria są publiczne; przenosi je paczka `przenies-notatki` |
| | `~/.claude`: wgrane zasady i skille ogólne (wgrywa je `wgraj-ogolne` albo edytor), logowanie do Claude Code |
| projekt: kod, `CLAUDE.md`, skille i ustawienia projektu, bramka `.githooks/` | historia rozmów (`~/.claude/projects`): `/post-mortem` i audyt poziomu w edytorze widzą tylko rozmowy z tego komputera |
| | `.git/config` projektu: włączona bramka przed commitem i autor commitów – ustawia je `podepnij-projekt` |
| | w centrali: `projekty.lista`, `zasady-globalne.wybor`, pominięcia i audyt edytora (`.edytor-*.json`) |
| | w projekcie: zależności (`node_modules`, `.venv`), pliki z sekretami (`.env`), obraz i konto kontenera |

## Raz: przygotowanie drugiego komputera

1. Zainstaluj programy z [README, „Wymagania”](../README.md#wymagania): Claude Code, `git`, Node.js 22+, `python3` 3.11+; dla izolacji `bubblewrap` i `socat`, dla kontenera Podman, nieobowiązkowo gitleaks. Zaloguj się do GitHuba tak, jak na pierwszym komputerze (np. klucz SSH).
2. Ustaw autora commitów (te same dane co na pierwszym komputerze):
   ```bash
   git config --global user.name "Imię Nazwisko"
   ```
   ```bash
   git config --global user.email "adres@example.com"
   ```
3. Pobierz centralę:
   ```bash
   git clone git@github.com:piotrszostak/centrala.git ~/sandbox/centrala
   ```
4. Włącz bramkę samej centrali (zatrzymuje commit z plikiem sekretów):
   ```bash
   git -C ~/sandbox/centrala config core.hooksPath .githooks
   ```
5. Wgraj zasady i skille ogólne do `~/.claude`; na pytanie o wersję zasad wybierz tę samą co na pierwszym komputerze:
   ```bash
   ~/sandbox/centrala/wgraj-ogolne
   ```
   Gdy skrypt napisze, że `~/.local/bin` nie jest w `PATH`, dopisz go jak w [README, „Na co dzień”](../README.md#na-co-dzień).
6. Dla każdego projektu, nad którym chcesz tu pracować – pobierz go i podepnij (przykład dla `przepisy`):
   ```bash
   git clone git@github.com:piotrszostak/przepisy.git ~/sandbox/przepisy
   ```
   ```bash
   ~/sandbox/centrala/podepnij-projekt ~/sandbox/przepisy
   ```
   Zobaczysz „Podpięto … bramka przed commitem włączona … autor commitów …”. To samo robi przycisk „Podepnij” w edytorze (`~/sandbox/centrala/edytor`, karta „Podepnij sklonowane projekty” na górze „Do zrobienia”).
7. Rozłóż notatki przekazania z pierwszego komputera (jak niżej, „Na drugim komputerze”, krok 2).
8. Otwórz projekt w Claude Code i napisz „dalej”. Zależności (np. `npm install`) Claude doinstaluje według „Ten projekt” w `CLAUDE.md`. Przy izolacji wpisz najpierw `/sprawdz-izolacje`; przy kontenerze pierwsze `./claude-w-kontenerze` zbuduje obraz i poprosi o zalogowanie.

## Za każdym razem: zmiana komputera

### Zanim odejdziesz od komputera

1. Zadanie w każdej sesji skończone i zacommitowane – Claude zapisał wtedy notatkę `HANDOVER.md`. Przerywasz w połowie? Napisz Claude'owi „przekazanie i commit roboczy”.
2. W edytorze (`~/sandbox/centrala/edytor`), ekran „Do zrobienia”, krok **1 Przejmij do centrali**: kliknij „Przejmij” przy każdej zmianie z `~/.claude` (skille i zasady poprawione w sesjach). Bez tego drugi komputer ich nie dostanie, a krok 2 tam nadpisze je starą wersją.
3. Wyślij centralę i projekty, nad którymi pracowałeś:
   ```bash
   git -C ~/sandbox/centrala push
   ```
   ```bash
   git -C ~/sandbox/przepisy push
   ```
4. Spakuj notatki przekazania wszystkich projektów do jednego pliku:
   ```bash
   ~/sandbox/centrala/przenies-notatki spakuj
   ```
   Zobaczysz „Spakowano N notatek do ~/notatki-centrali-<data>.tar.gz” z listą. Pod nią „Uwaga” wymienia projekty z niezacommitowanymi albo niewysłanymi zmianami – wróć wtedy do kroku 1 albo 3 i spakuj jeszcze raz. Paczkę przenieś na drugi komputer (pendrive albo `scp`), nie przez gita ani GitHuba. W paczce jest instrukcja `PRZECZYTAJ.txt`.

### Na drugim komputerze

1. Pobierz zmiany centrali i projektu:
   ```bash
   git -C ~/sandbox/centrala pull
   ```
   ```bash
   git -C ~/sandbox/przepisy pull
   ```
2. Rozłóż notatki z paczki (podaj jej ścieżkę, np. z pendrive'a):
   ```bash
   ~/sandbox/centrala/przenies-notatki rozpakuj ~/notatki-centrali-2026-12-20-1800.tar.gz
   ```
   Zobaczysz „Notatki na miejscu” z listą. „Pominięte” to projekty, których tu jeszcze nie ma – pobierz je i podepnij (część „Raz”, krok 6), potem rozpakuj jeszcze raz. Notatka, która już tu była, trafia do `~/notatki-poprzednie/<data>/`. Paczkę potem usuń.
3. W edytorze, „Do zrobienia”: krok **1** (gdy coś pokazuje – zmiany zrobione na tym komputerze przed pobraniem; przejmij je), potem krok **2 Wgraj do ~/.claude**. Nowo sklonowany projekt pokaże się na górze w „Podepnij sklonowane projekty”.
4. Otwórz projekt w Claude Code i napisz „dalej” – sesja zaczyna od `HANDOVER.md` z pierwszego komputera.

`pull` zgłasza konflikt (ten sam plik zmieniony na obu komputerach)? Otwórz Claude Code w tym folderze i napisz „rozwiąż konflikt po pull”.
