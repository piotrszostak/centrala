# Centrala projektów Claude Code

**Dla kogo:** dla osoby, która pracuje z Claude Code w kilku projektach na jednym komputerze z Linuksem i chce, żeby w każdym obowiązywały te same zasady i to samo bezpieczeństwo, bez ustawiania wszystkiego od nowa. **Co daje:** Claude pracuje w każdym projekcie tak samo (plan przed większą zmianą, testy, małe commity), nie wykona groźnych komend gita, nie zacommituje sekretu, a Ty decydujesz, ile wolno mu na Twoim komputerze.

Centrala zakłada projekty do pracy z [Claude Code](https://code.claude.com/docs) i potem trzyma je w porządku. Każdy projekt dostaje ten sam komplet: zasady pracy z agentem (`CLAUDE.md`), skille (gotowe procedury, które Claude wykonuje na `/nazwa` albo sam, gdy pasują do zadania), blokadę groźnych komend gita, bramkę przed commitem (zatrzymuje commit z sekretem, a po ustawieniu projektu także z nieprzechodzącym sprawdzeniem kodu) i ustawienia wybranego poziomu wpływu Claude'a na komputer. Komplet leży w samym projekcie; centrala go zakłada, porównuje i aktualizuje.

Wszystko (skrypty, zasady, skille, ekrany) jest po polsku.

## Wymagania

### Potrzebne zawsze

- Linux z `bash`, Claude Code 2.1.314 lub nowszy (od tej wersji działa blokada zapisu poza folderem projektu w ustawieniach poziomu 1; wersję pokaże `claude --version`), `git`, Node.js 22 lub nowszy (bez niego nie działa blokada gita), `python3` 3.11 lub nowszy.
- Autor commitów w gicie. Bez niego projekt powstaje bez pierwszego commita. Ustawisz go raz na komputerze:
  ```bash
  git config --global user.name "Imię Nazwisko"
  ```
  ```bash
  git config --global user.email "adres@example.com"
  ```
- Przeglądarka (do formularza startu); na komputerze bez okien zob. [skróty](#skróty).

### Tylko w niektórych przypadkach

- Poziom 1 (izolacja): `bubblewrap` i `socat` (sandbox Claude Code). Gdy ich brak, przewodnik poda komendę instalacji i poczeka.
- Poziom 4 (kontener): Podman.
- Nieobowiązkowo: [gitleaks](https://github.com/gitleaks/gitleaks) (MIT). Gdy jest w systemie, bramka przed commitem szuka nim setek rodzajów sekretów zamiast kilkunastu.

Na macOS i w WSL centrali nie sprawdzano.

## Poziomy wpływu Claude'a na komputer

Wybierasz go przy zakładaniu projektu; skrypt poleci jeden z powodem.

1. **Izolacja** – Claude widzi tylko folder projektu, komendy działają w sandboxie (odgrodzonym środowisku).
2. **Projekt i pytania** – cały komputer, ale o każdą komendę i zapis pyta.
3. **Swobodnie** – cały komputer, bez pytań.
4. **Kontener** – tylko folder projektu, w kontenerze Podmana, bez pytań, tylko w terminalu.

Na każdym poziomie działa blokada gita i bramka przed commitem. Zalety, koszty i zmiana poziomu: [docs/poziomy.md](docs/poziomy.md).

## Pierwszy projekt

Kroki 1–3 i 5 robisz w terminalu: komendę kopiujesz przyciskiem w prawym górnym rogu jej ramki, wklejasz do terminala (zwykle Ctrl+Shift+V) i naciskasz Enter.

1. Pobierz centralę do `~/sandbox/centrala` (tę ścieżkę podają zasady ogólne):
   ```bash
   git clone https://github.com/piotrszostak/centrala ~/sandbox/centrala
   ```
2. Raz na komputerze wgraj skille i zasady ogólne do `~/.claude` (skrypt zapyta, którą wersję zasad: 1 – krótka, 2 – pełna, autora centrali). Gdy nie wiesz, wybierz 1: to zasady pracy z agentem dla każdego. Pełna dokłada osobiste upodobania autora, np. tylko otwarte oprogramowanie i grafiki z domeny publicznej. Wersję zmienisz później, uruchamiając skrypt jeszcze raz.
   ```bash
   ~/sandbox/centrala/wgraj-ogolne
   ```
   Bez tego kroku projekty mają zasady, ale skille ogólne, do których zasady odsyłają (`/wypytaj`, `/naprawa`, `/przekazanie` i inne), nie działają. Co skrypt zmienia w `~/.claude`, opisuje sekcja [Co zmienia `wgraj-ogolne`](#co-zmienia-wgraj-ogolne).
3. Załóż projekt. Sama nazwa zakłada folder w `~/sandbox/`; możesz też podać ścieżkę istniejącego folderu, także z kodem – nic nie zostanie nadpisane:
   ```bash
   ~/sandbox/centrala/zaloz-projekt moj-projekt
   ```
   Skrypt zada cztery pytania i poleci [poziom](#poziomy-wpływu-claudea-na-komputer). Wpisz numer.
4. Skrypt otworzy w przeglądarce formularz startu: 20 krótkich pytań o aplikację i współpracę, z zaznaczonymi polecanymi odpowiedziami. Kliknij „Zacznij”, a na ostatnim ekranie „Kopiuj prompt”. Szybciej: „Kopiuj polecane bez pytań” (Claude dopyta o brakujące) albo „Wolę odpowiadać na czacie”.
5. Otwórz folder projektu w Claude Code (w terminalu `cd ~/sandbox/moj-projekt` i `claude`; przy kontenerze `./claude-w-kontenerze`), potwierdź zaufanie do folderu i wklej prompt. Claude pokaże plan, a po Twoim „ok” ustawi projekt.
6. Przy izolacji: uruchom Claude Code w projekcie od nowa i wpisz `/sprawdz-izolacje` – zobaczysz, że blokady działają.

### Skróty

- `--poziom <nazwa albo numer>` przy `zaloz-projekt` (np. `--poziom pytania` albo `--poziom 2`) – skrypt o nic nie pyta.
- `--bez-przegladarki` – na komputerze bez okien: skrypt nie otwiera formularza, tylko podaje ścieżkę pliku `.centrala/formularz/index.html` w projekcie (otwórz go dwuklikiem). Podaj wtedy od razu poziom, np. `--poziom izolacja`.

## Na co dzień

- `./edytor` (w folderze centrali) – strona z listą spraw do zrobienia oraz skillami, zasadami i uprawnieniami wszystkich projektów; aktualizuje projekty, gdy centrala się zmieni. Opis: [docs/edytor.md](docs/edytor.md).
- `./zabezpiecz-projekt <ścieżka>` (też w folderze centrali) – zmiana poziomu albo same uprawnienia dla projektu spoza centrali: [docs/poziomy.md](docs/poziomy.md).
- Drugi komputer: w tej samej sieci domowej `./przenies <komputer>` wysyła wszystko naraz przez SSH (najpierw pokazuje próbę i pyta); bez wspólnej sieci centrala i projekty z gita, `./podepnij-projekt <ścieżka>` w każdym sklonowanym projekcie (włącza bramkę i wpisuje autora commitów, których git nie przenosi), `./przenies-notatki spakuj` i `rozpakuj` (notatki przekazania są poza gitem, przenosisz je jedną paczką) i stała kolejność przy zmianie komputera: [docs/drugi-komputer.md](docs/drugi-komputer.md).
- `przejmij-ogolne` – skill ogólny poprawiony w sesji dowolnego projektu wraca do centrali. Komenda działa z dowolnego folderu, gdy `~/.local/bin` jest w `PATH` (skrypt `wgraj-ogolne` ostrzega, gdy nie jest). W `bash` dopiszesz go poleceniem `echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc`, w `fish` poleceniem `fish_add_path ~/.local/bin`; działa w nowym oknie terminala.

## Co zmienia `wgraj-ogolne`

W `~/.claude`:
- `skills/` – kopiuje skille ogólne. Zmieniony skill o tej samej nazwie najpierw odkłada do `skille-poprzednie/<data>/`, innych skilli nie rusza.
- `CLAUDE.md` – zasady ogólne w wybranej wersji; poprzedni plik odkłada w to samo miejsce.
- `hooks/dlugosc-sesji.js` – przypomnienie o nowej sesji, gdy rozmowa przekroczy 300 tys. tokenów, razem z komunikatem dla agenta, żeby skończył krok i zapisał przekazanie.
- `settings.json` – dopisuje: odczyt `~/.claude/skills` i `~/.claude/projects` dla sandboxa projektów, podagentów domyślnie na Sonnecie (`env.CLAUDE_CODE_SUBAGENT_MODEL`) i commity bez podpisu Claude (`attribution`) – oba, gdy nie masz własnego wyboru – oraz hook z przypomnieniem (Stop, PostToolBatch, UserPromptSubmit). Innych ustawień nie zmienia.

Poza `~/.claude`: dowiązanie `~/.local/bin/przejmij-ogolne`.

## Odinstalowanie

1. Usuń z `~/.claude/skills/` skille, które są też w `skrypty/globalne/skills/` centrali. Poprzednie wersje leżą w `~/.claude/skille-poprzednie/`.
2. Przywróć `~/.claude/CLAUDE.md` z `~/.claude/skille-poprzednie/` albo usuń go.
3. W `~/.claude/settings.json` usuń wpisy z `dlugosc-sesji.js` w `hooks` (Stop, PostToolBatch, UserPromptSubmit), `CLAUDE_CODE_SUBAGENT_MODEL`, `attribution` i dwie ścieżki w `sandbox.filesystem.allowRead`; potem usuń `~/.claude/hooks/dlugosc-sesji.js`.
4. Usuń `~/.local/bin/przejmij-ogolne` i folder centrali.

Projekty zostają samowystarczalne: zasady, skille obsługi, blokada gita i ustawienia leżą w każdym z nich.

Spis wszystkich skryptów i skilli: [KATALOG.md](KATALOG.md). Czego centrala nie chroni: [docs/ograniczenia.md](docs/ograniczenia.md). Tylko po dawnej paczce `/instaluj` (sprzed centrali): [docs/archiwum/SPRZATANIE-CLAUDE.md](docs/archiwum/SPRZATANIE-CLAUDE.md). Decyzje projektowe: [docs/decyzje.md](docs/decyzje.md), kierunek: [docs/plan-ramowy.md](docs/plan-ramowy.md).

## Testy

```bash
node --test 'testy/**/*.test.js'
python3 -I -m unittest discover -s testy/edytor
python3 -I -m unittest discover -s testy/formularz
python3 -I -B -m unittest discover -s testy/post-mortem
```

## Licencja

[MIT](LICENSE)
