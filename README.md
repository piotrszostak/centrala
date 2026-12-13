# Centrala projektów Claude Code

Centrala zakłada projekty do pracy z [Claude Code](https://code.claude.com/docs) i potem trzyma je w porządku. Każdy projekt dostaje ten sam komplet: zasady pracy z agentem (`CLAUDE.md`), skille (gotowe procedury, które Claude wykonuje na `/nazwa` albo sam, gdy pasują do zadania), blokadę groźnych komend gita, bramkę przed commitem i ustawienia wybranego poziomu wpływu Claude'a na komputer. Komplet leży w samym projekcie; centrala go zakłada, porównuje i aktualizuje.

Wszystko (skrypty, zasady, skille, ekrany) jest po polsku.

## Wymagania

Linux, Claude Code 2.1.314 lub nowszy, `git`, Node.js, `python3`, do sandboxa `bubblewrap` i `socat`, do kontenera Podman.

## Pierwszy projekt

1. Pobierz centralę do `~/sandbox/centrala` (tę ścieżkę podają zasady ogólne):
   ```bash
   git clone https://github.com/piotrszostak/centrala ~/sandbox/centrala
   ```
2. Raz na komputerze wgraj skille i zasady ogólne do `~/.claude` (skrypt zapyta, którą wersję zasad: 1 – krótka, 2 – pełna, autora centrali):
   ```bash
   ~/sandbox/centrala/wgraj-ogolne
   ```
3. Załóż projekt. Sama nazwa zakłada folder w `~/sandbox/`; możesz też podać ścieżkę istniejącego folderu, także z kodem – nic nie zostanie nadpisane:
   ```bash
   ~/sandbox/centrala/zaloz-projekt moj-projekt
   ```
   Skrypt zada cztery pytania i poleci [poziom wpływu Claude'a na komputer](docs/poziomy.md): 1 izolacja, 2 pytania o zgodę, 3 swobodnie, 4 kontener. Wpisz numer.
4. Skrypt otworzy w przeglądarce formularz startu. Polecane ustawienia są już wybrane: kliknij „Kopiuj prompt” („Dostosuj” prowadzi przez pytania, „Bez formularza” przenosi je na czat).
5. Otwórz folder projektu w Claude Code (w terminalu `cd ~/sandbox/moj-projekt` i `claude`; przy kontenerze `./claude-w-kontenerze`), potwierdź zaufanie do folderu i wklej prompt. Claude pokaże plan, a po Twoim „ok” ustawi projekt.
6. Przy izolacji: uruchom Claude Code w projekcie od nowa i wpisz `/sprawdz-izolacje` – zobaczysz, że blokady działają.

## Na co dzień

- `./edytor` (w folderze centrali) – strona z listą spraw do zrobienia oraz skillami, zasadami i uprawnieniami wszystkich projektów; aktualizuje projekty, gdy centrala się zmieni. Opis: [docs/edytor.md](docs/edytor.md).
- `./zabezpiecz-projekt <ścieżka>` (też w folderze centrali) – zmiana poziomu albo same uprawnienia dla projektu spoza centrali: [docs/poziomy.md](docs/poziomy.md).
- `przejmij-ogolne` – skill ogólny poprawiony w sesji dowolnego projektu wraca do centrali.

Spis wszystkich skryptów i skilli: [KATALOG.md](KATALOG.md). Czego centrala nie chroni: [docs/ograniczenia.md](docs/ograniczenia.md). Skille i zasady w `~/.claude` sprzed centrali: [SPRZATANIE-CLAUDE.md](SPRZATANIE-CLAUDE.md). Decyzje projektowe: [docs/decyzje.md](docs/decyzje.md), kierunek: [docs/plan-ramowy.md](docs/plan-ramowy.md).

## Testy

```bash
node --test testy/
python3 -I -m unittest discover -s testy/edytor
python3 -I -m unittest discover -s testy/formularz
```

## Licencja

[MIT](LICENSE)
