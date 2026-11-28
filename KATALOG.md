# Katalog paczki

„Włącza się”: **sam** – Claude sięga po skill, gdy pasuje do zadania; **/nazwa** – tylko na wywołanie (`disable-model-invocation: true`).

## Skille (`skille/`)

| Skill                   | Grupa                | Co robi                                                                                                  | Włącza się | Wymaga                                                  | Domyślnie   |
| ----------------------- | -------------------- | -------------------------------------------------------------------------------------------------------- | ---------- | ------------------------------------------------------- | ----------- |
| `testy-najpierw`        | Metoda przy kodzie   | test logiki przed kodem, pętla czerwony → zielony                                                        | sam        | narzędzie testowe w projekcie                           | globalnie   |
| `naprawa`               | Metoda przy kodzie   | błąd: odtworzenie jedną komendą, zawężenie, hipotezy, test regresji, sprzątanie                          | sam        | —                                                       | globalnie   |
| `engineering`           | Zasady pisania kodu  | nazwy, komentarze, podział na odpowiedzialności, ponowne użycie, testy; konwencje projektu wygrywają     | sam        | —                                                       | globalnie   |
| `css-ui`                | Zasady pisania kodu  | układ w CSS, tokeny, stany, dostępność (nazwy, fokus, błędy formularzy)                                   | sam        | —                                                       | globalnie   |
| `wypytaj`               | Przed budowaniem     | pytania z rekomendacjami przed zmianą wyglądu lub działania, w kartach do klikania                       | sam        | —                                                       | globalnie   |
| `prototyp`              | Przed budowaniem     | 2–3 warianty do przeklikania w `_prototyp/` (poza gitem), wybór kartą                                    | sam        | podgląd aplikacji w przeglądarce                        | globalnie   |
| `drawing-board`         | Przed budowaniem     | brief do wklejenia agentowi od makiet (np. Claude Design); przy przeprojektowaniu spis wszystkich funkcji | sam        | agent od makiet                                         | globalnie   |
| `user-roleplay`         | Badanie aplikacji    | symulowane persony przechodzą działającą aplikację po zrzutach ekranu, raport UX                         | sam        | subagenci + przeglądarka sterowana przez Claude'a       | globalnie   |
| `na-telefonie`          | Badanie aplikacji    | prowadzi sprawdzenie dotyku i płynności na prawdziwym telefonie                                          | sam        | aplikacja w przeglądarce, serwer podglądu w sieci       | w projekcie |
| `nie-rozumiem`          | Rozmowa              | ostatnia wiadomość jeszcze raz, prościej                                                                 | /nazwa     | —                                                       | globalnie   |
| `one-by-one`            | Rozmowa              | wynik albo problem po jednym elemencie na wiadomość, z pauzą                                             | sam        | —                                                       | globalnie   |
| `terminal-walkthrough`  | Rozmowa              | zmiany w systemie po jednej sprawdzonej komendzie, którą uruchamia użytkownik                            | sam        | —                                                       | globalnie   |
| `przekazanie`           | Porządek             | notatka `HANDOVER.md` dla następnej sesji                                                                | /nazwa     | git                                                     | globalnie   |
| `przeglad-zasad`        | Porządek             | przegląd zasad, skilli i automatów, aktualizacja mapy konfiguracji                                       | /nazwa     | mapa `MOJA-KONFIGURACJA.md`                             | globalnie   |
| `nowy-projekt`          | Porządek             | zakłada w projekcie `CLAUDE.md`, bramkę przed commitem (wzór `pre-commit`), `.gitignore`, dziennik decyzji | /nazwa     | git                                                     | globalnie   |
| `post-mortem`           | Porządek             | analiza ostatnich sesji: powtarzane prośby i tarcie → propozycje skilli, zasad, automatów                | sam        | `python3`; wyniki w `~/.claude/post-mortem/`            | globalnie   |

Powiązania między skillami: `naprawa` → `na-telefonie`; `wypytaj` → `prototyp`; `post-mortem` → `one-by-one`; `przeglad-zasad` → mapa konfiguracji; `nowy-projekt` → automat formatowania i wzór bramki.

## Zasady (`zasady/zasady-wzor.md`)

Wzór pliku `~/.claude/CLAUDE.md` autora paczki: dwie części, „Jak ze mną pracować” (styl rozmowy, karty decyzji, plan przed zmianą, raport na koniec, subagenci) i „Praca z kodem” (małe kroki z commitem, test przed kodem, oglądanie efektu, przegląd, sekrety, dziennik decyzji). Część linii odwołuje się do skilli z tej paczki i do mapy konfiguracji.

## Automaty (`automaty/`)

| Co                     | Plik                         | Co robi                                                                                                                              | Wymaga          |
| ---------------------- | ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ | --------------- |
| Blokada gita           | `hooks/blokada-gita.js`      | zatrzymuje komendy: `push`, `reset --hard`, kasowanie zmian, `branch -D`, `rebase`, omijanie bramki (`--no-verify`); kopia w projekcie ma pierwszeństwo | Node.js         |
| Formatowanie po edycji | `hooks/formatuj.js`          | Prettier na pliku zmienionym przez Claude'a, tylko w projektach z konfiguracją Prettiera, bez Markdowna                              | Node.js, Prettier w projekcie |
| Bez podpisu Claude     | `settings-fragment.json`, klucz `attribution` | commity i opisy PR bez `Co-Authored-By: Claude` i „Generated with Claude Code”                                       | —               |

`settings-fragment.json` zawiera wpisy do `~/.claude/settings.json` dla wszystkich trzech; przy instalacji scala się tylko wybrane.

## Mapa konfiguracji

Autor trzyma w `~/.claude/MOJA-KONFIGURACJA.md` tabelę wszystkiego, co ma zainstalowane: **Co | Gdzie leży | Co robi | Jak wyłączyć**, z datą następnego przeglądu (`/przeglad-zasad`). Instalacja może założyć taką mapę z wierszy tego katalogu.
