---
name: dopasuj-projekt
description: Scala istniejący projekt ze wzorem startera (zasady, izolacja, .gitignore, mapa) po przygotowaniu skryptem ./dopasuj-projekt – różnice do akceptacji, nic nie ginie.
disable-model-invocation: true
---

Projekt istniał przed starterem. Skrypt startera `./dopasuj-projekt` położył pełny wzór w `.starter-wzor/` (poza gitem) i dołożył brakujące skille i hooki. Ty scalasz resztę. Istniejące zasady, ustawienia i skille projektu zostają: dopisujesz, nie zastępujesz.

Brak `.starter-wzor/` → powiedz, że najpierw trzeba w terminalu, w folderze startera, uruchomić `./dopasuj-projekt <ścieżka do tego projektu>`, i przerwij.

## 1. Porównanie (tylko odczyt)

Dla każdej pary pliku wzoru i projektu zbierz różnice:
- `CLAUDE.md`: linie i sekcje wzoru, których projekt nie ma (zwłaszcza `@HANDOVER.md`, „Granice pracy”, zasady planu i commitów). Linie sprzeczne z zasadami projektu zestaw obok siebie. Opis aplikacji projektu zostaje.
- `.claude/settings.json`: klucz po kluczu. Blokady odczytu i zapisu, `sandbox` (z `allowRead` i wyjątkami), `permissions.ask` i `sandbox.filesystem.denyWrite` strażnika (każdy plik uruchamiany poza sandboxem: skrypt budowania, bramka, ich przepisy), `hooks`, `attribution`. `git commit` wyjmuj spod sandboxa tylko wtedy, gdy bramka uruchamia kontener; bramka uruchamiająca testy na komputerze musi zostać w sandboxie. Istniejące wpisy `allow`, `deny`, `ask`, `hooks` zostają. Hooki projektu, które wskazują na `~/.claude/`, przestaw na kopie w `.claude/hooks/`.
- Narzędzia projektu: jak dziś się buduje i testuje (skrypty, `package.json`, kontener). Każda ścieżka w katalogu domowym, której potrzebują (`which`, skrypty, skille projektu), to kandydat do `sandbox.filesystem.allowRead`: konkretna ścieżka, nigdy `~/`, `~/.ssh`, `~/.aws` ani inne poświadczenia. Projekt bez `./zbuduj`, który używa Podmana albo Dockera, nie zadziała w sandboxie: wtedy karta (wyjątek dla jego skryptu ze strażnikiem albo przejście na wzór kontenera z `.claude/skills/nowy-projekt/kontener/`).
- `.gitignore`: brakujące linie. `docs/decyzje.md` i `.claude/MOJA-KONFIGURACJA.md`: utwórz, jeśli nie ma, albo dopisz wiersze.

## 2. Plan i akceptacja

Krótki plan: co dopiszesz gdzie, co zostaje bez zmian, które wyjątki izolacji (i co każdy otwiera), co wymaga restartu. Sprzeczności i każdy wyjątek izolacji to osobne karty decyzji. Zmiana `.claude/hooks/` wymaga zgody w oknie Claude Code: uprzedź o tym. Gdy projekt ma już `blockWritesOutsideWorkingDirectories`, pliku `.claude/settings.json` nie zmienisz wcale: podaj wtedy użytkownikowi gotowy, scalony plik albo fragment do wklejenia.

## 3. Po akceptacji

1. Dopisz zmiany. JSON scalaj klucz po kluczu, tablice łącz bez usuwania wpisów.
2. Sprawdź: `.claude/settings.json` parsuje się jako JSON; testy i sprawdzenie projektu przechodzą jak przed zmianą.
3. Przenieś `.starter-wzor/.claude/starter-wersja` do `.claude/starter-wersja` (wersja startera; od niej `./aktualizuj-projekt` liczy następne zmiany wzoru). Brak tego pliku → powiedz, że aktualizacje ze startera nie zadziałają. Usuń `.starter-wzor/` i wymień to w raporcie.
4. Commit (według zasad projektu) i wpis w `docs/decyzje.md`.
5. Powiedz, że ustawienia izolacji zadziałają po restarcie Claude Code w tym folderze, a potem warto wpisać `/sprawdz-izolacje`.
