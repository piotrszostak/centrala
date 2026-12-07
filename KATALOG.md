# Katalog startera

## Skrypty startera (uruchamiasz w terminalu)

| Skrypt | Co robi |
| ------ | ------- |
| `./zaloz-projekt <folder> [--poziom <poziom>] [--ogolne <źródło>]` | przygotowuje folder (nowy albo z kodem; sama nazwa to folder w `${PROJEKTY_DIR:-~/sandbox}`): pyta o charakter projektu, poleca jeden z czterech poziomów wpływu Claude'a na komputer (izolacja, pytania, swobodnie, kontener; `skrypty/poziomy.sh`) i kładzie pasujące ustawienia, przy kontenerze też `./claude-w-kontenerze`, `.claude/kontener/Containerfile` i wybór zasad i skilli ogólnych (`.claude/kontener/ogolne`), dokłada brakujące pliki wzoru bez nadpisywania, kładzie w `.starter/` (poza gitem) formularz startu, instrukcję dla agenta i wzór do porównania, zakłada gita, gdy go brak, commituje dodane pliki i dopisuje projekt do `projekty.lista`; otwiera formularz w przeglądarce |
| `formularz/` | formularz startu (z pliku, bez serwera): pytania o osobę i praktyki z `katalog.js` (skille i zasady wzoru plus pomysły z dawnej paczki), „Kopiuj prompt” dla agenta; `START.md` to instrukcja dla agenta w projekcie |
| `./aktualizuj-projekt <ścieżka>` | dopisuje autora commitów do gita projektu, gdy go brak; w projekcie z zapisaną wersją startera (`.claude/starter-wersja`, z gitem, bez niezacommitowanych zmian) kładzie w `.starter-aktualizacja/` wzór z wersji projektu, obecny wzór i listę zmian wzoru od tamtej pory; projektu nie zmienia (dokłada tylko brakujący skill `aktualizuj-projekt`) |
| `./zabezpiecz-projekt <ścieżka> [--poziom <poziom>] [--ogolne <źródło>]` | ten sam przewodnik po poziomach; zmienia poziom w obie strony (zejście z izolacji zdejmuje sandbox, dodatki projektu zostają). Przy izolacji nakłada na dowolny projekt (z gitem, bez niezacommitowanych zmian) samą warstwę uprawnień: ustawienia izolacji (istniejące scala, poluzowania usuwa i wymienia, stary plik zostaje obok), blokadę gita, bramkę przed commitem (własnej bramki projektu nie podmienia), `/sprawdz-izolacje`, odczyt `~/.claude/skills` i `~/.claude/projects` (skille globalne, `/post-mortem`) i `.post-mortem/` w `.gitignore`; usuwa stary wyjątek skryptu `/post-mortem`; zasad i innych skilli nie dokłada |
| `./zainstaluj-globalne` | kopiuje skille globalne (`skrypty/globalne/skills/`) do `~/.claude/skills/`; zmieniony skill o tej samej nazwie odkłada do `~/.claude/skille-poprzednie/<data>/`, innych skilli nie rusza; pyta, którą wersję zasad ogólnych wgrać do `~/.claude/CLAUDE.md` (1 – krótka `skrypty/globalne/CLAUDE.md`, 2 – pełna `skrypty/globalne/osobiste/CLAUDE.md`, Enter – zostaw), poprzednie odkłada tam samo; dopisuje w `~/.claude/settings.json` odczyt `~/.claude/skills` i `~/.claude/projects` dla sandboxa projektów (tylko tam aplikacja go uwzględnia); zakłada dowiązanie `~/.local/bin/przejmij-globalne` |
| `przejmij-globalne` | odwrotnie: skille zmienione albo dodane w `~/.claude/skills/` (np. w sesji innego projektu) przejmuje do `skrypty/globalne/skills/`, a Twoje pełne zasady `~/.claude/CLAUDE.md` do `skrypty/globalne/osobiste/CLAUDE.md` (krótka wersja dla innych zostaje); pokazuje różnice, pyta, robi commit w starterze; z dowolnego folderu; bez wpisu nowego skilla w katalogu formularza kopiuje bez commita; usuniętych ze startera nie usuwa |
| `./claude-w-kontenerze` (w projekcie, ze `skrypty/kontener/`) | uruchamia Claude Code w kontenerze Podmana (bez roota): buduje obraz przy pierwszym razie i po zmianie `Containerfile`, podpina tylko folder projektu, wolumen konta `claude-starter-konto` i wybrane zasady i skille ogólne (tylko do odczytu); skrypt, ustawienia, hooki i bramka tylko do odczytu; Claude bez pytań o zgodę; `--przebuduj`, `--uruchom KOMENDA` |
| `./edytor [--baza <folder>]` | strona w przeglądarce (tylko adres lokalny, hasło w adresie z terminala): macierz skilli, zasad i uprawnień wzoru i projektów; edycja, wyłączanie, kopiowanie w obie strony, podgląd różnicy, zbiorczy commit; nie uruchomi go Claude Code |
| `python3 -I -m unittest discover -s testy/edytor` | testy edytora |
| `node --test testy/` | testy blokady gita, skryptu kontenera, bramki (także próby bramki z `/nowy-projekt`), `./zabezpiecz-projekt`, `./zaloz-projekt`, `./zainstaluj-globalne`, `przejmij-globalne` i promptu formularza (w folderze startera) |
| `python3 -I -m unittest discover -s testy/formularz` | test katalogu formularza: każdy skill startera (wzoru i globalny) i każda zasada wzoru ma dokładnie jedną praktykę |
| `SPRZATANIE-CLAUDE.md` | instrukcja: co z `~/.claude` przenieść, a co usunąć po dawnej paczce |

„Włącza się”: **sam** – Claude sięga po skill, gdy pasuje do zadania; **/nazwa** – tylko na wywołanie (`disable-model-invocation: true`).

## Skille

Ogólne (wszystkie poza trzema skillami obsługi startera) leżą w `skrypty/globalne/skills/` i działają z `~/.claude/skills/` we wszystkich projektach; projekt wyłącza je u siebie przez `skillOverrides` (`off` albo `user-invocable-only`). Skille obsługi startera (`nowy-projekt`, `aktualizuj-projekt`, `sprawdz-izolacje`) są w `wzor/.claude/skills/`.

| Skill                   | Grupa                | Co robi                                                                                                  | Włącza się | Wymaga                                                  |
| ----------------------- | -------------------- | -------------------------------------------------------------------------------------------------------- | ---------- | ------------------------------------------------------- |
| `testy-najpierw`        | Metoda przy kodzie   | test logiki przed kodem, pętla czerwony → zielony                                                        | sam        | narzędzie testowe w projekcie                           |
| `naprawa`               | Metoda przy kodzie   | błąd: odtworzenie jedną komendą, zawężenie, hipotezy, test regresji, sprzątanie                          | sam        | —                                                       |
| `engineering`           | Zasady pisania kodu  | nazwy, komentarze, podział na odpowiedzialności, ponowne użycie, testy; konwencje projektu wygrywają     | sam        | —                                                       |
| `css-ui`                | Zasady pisania kodu  | układ w CSS, tokeny, stany, dostępność (nazwy, fokus, błędy formularzy); telefon i komputer (wskaźnik, animacje, „ogranicz ruch”)                                   | sam        | —                                                       |
| `wypytaj`               | Przed budowaniem     | pytania z rekomendacjami przed zmianą wyglądu lub działania, w kartach do klikania                       | sam        | —                                                       |
| `prototyp`              | Przed budowaniem     | 2–3 warianty do przeklikania w `_prototyp/` (poza gitem), wybór kartą                                    | sam        | podgląd aplikacji w przeglądarce                        |
| `drawing-board`         | Przed budowaniem     | brief do wklejenia agentowi od makiet (np. Claude Design); przy przeprojektowaniu spis wszystkich funkcji | sam        | agent od makiet                                         |
| `user-roleplay`         | Badanie aplikacji    | symulowane persony przechodzą działającą aplikację po zrzutach ekranu, raport UX                         | sam        | subagenci + przeglądarka sterowana przez Claude'a       |
| `na-telefonie`          | Badanie aplikacji    | prowadzi sprawdzenie dotyku i płynności na prawdziwym telefonie                                          | sam        | aplikacja w przeglądarce, serwer podglądu w sieci       |
| `nie-rozumiem`          | Rozmowa              | ostatnia wiadomość jeszcze raz, prościej                                                                 | /nazwa     | —                                                       |
| `one-by-one`            | Rozmowa              | wynik albo problem po jednym elemencie na wiadomość, z pauzą                                             | sam        | —                                                       |
| `terminal-walkthrough`  | Rozmowa              | zmiany w systemie po jednej sprawdzonej komendzie, którą uruchamia użytkownik                            | sam        | —                                                       |
| `przekazanie`           | Porządek             | notatka `HANDOVER.md` dla następnej sesji                                                                | /nazwa     | git                                                     |
| `przeglad-zasad`        | Porządek             | przegląd zasad, skilli i automatów, aktualizacja mapy konfiguracji                                       | /nazwa     | mapa `MOJA-KONFIGURACJA.md`                             |
| `nowy-projekt`          | Porządek             | dopasowuje świeży projekt: wypytanie o preferencje, opis aplikacji, kontener do języka (wzór `kontener/`), bramka (`.githooks/pre-commit`) | /nazwa     | git                                                     |
| `aktualizuj-projekt` | Porządek | nanosi zmiany wzoru od wersji projektu po skrypcie `./aktualizuj-projekt`: każda zmiana do akceptacji, ustawienia do wklejenia | /nazwa | `.starter-aktualizacja/` od skryptu |
| `sprawdz-izolacje` | Porządek | przechodzi testy izolacji: odczyt i zapis poza projektem blokowane, skille, narzędzia i commit działają | /nazwa | restart Claude Code po zmianie ustawień |
| `post-mortem`           | Porządek             | analiza ostatnich sesji: powtarzane prośby i tarcie → propozycje skilli, zasad, automatów                | sam        | `python3`; tylko rozmowy tego projektu (skrypt w sandboxie z odczytem `~/.claude/projects`), wyniki w `.post-mortem/` |

Powiązania między skillami: `naprawa` → `na-telefonie`; `wypytaj` → `prototyp`; `post-mortem` → `one-by-one`; `przeglad-zasad` → mapa konfiguracji; `nowy-projekt` → wzór kontenera, bramka w `.githooks/`, `sprawdz-izolacje`.

## Zasady (`wzor/CLAUDE.md`)

Wzór `CLAUDE.md` nowego projektu: „Jak ze mną pracować” (styl rozmowy, karty decyzji, plan przed zmianą, raport na koniec, podagenci), „Praca z kodem” (małe kroki z commitem, test przed kodem, oglądanie efektu, przegląd, sekrety, dziennik decyzji) i „Granice pracy” (tylko folder projektu). `/nowy-projekt` dopisuje do niego część o samej aplikacji.

## Automaty (`wzor/.claude/hooks/`)

| Co                     | Plik                         | Co robi                                                                                                                              | Wymaga          |
| ---------------------- | ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ | --------------- |
| Blokada gita           | `blokada-gita.js`            | zatrzymuje komendy: `push`, `reset --hard`, kasowanie zmian, `branch -D`, `rebase`, omijanie bramki (`--no-verify`, zmienne `GIT_*`, aliasy), commit wczytujący plik (`-F`, `--template`); chroni przed pomyłką, nie przed uporem (inny interpreter, `rm -rf .git`) | Node.js         |
| Bez podpisu Claude     | `.claude/settings.json`, klucz `attribution` | commity i opisy PR bez `Co-Authored-By: Claude` i „Generated with Claude Code”                                       | —               |
