---
name: aktualizuj-projekt
description: Nanosi na projekt zmiany wzoru startera od wersji zapisanej w projekcie, po przygotowaniu skryptem ./aktualizuj-projekt – każda zmiana do akceptacji, nic nie ginie.
disable-model-invocation: true
---

Wzór startera zmienił się od założenia projektu. Skrypt startera `./aktualizuj-projekt` (uruchamiany przez edytor startera przyciskiem „Aktualizuj”) położył w `.starter-aktualizacja/` (poza gitem):
- `stary/` – wzór z wersji projektu, `nowy/` – obecny wzór; w obu wstawione nazwa i ścieżki projektu, a pliki takie, jakie dostaje projekt na swoim poziomie (`.claude/poziom`): `.claude/settings.json` z ustawień poziomu, przy kontenerze także `claude-w-kontenerze` i `.claude/kontener/Containerfile`;
- `zmiany.txt` – zmienione pliki: `A` nowy, `M` zmieniony (też prawo wykonania), `D` usunięty;
- `historia.txt` – commity startera z tymi zmianami (po co je zrobiono);
- `wersja` – nowa wersja startera.

Niczego nie zmieniasz bez akceptacji. Zmiany projektu (opis aplikacji, kontener, bramka, własne zasady i wyjątki) zostają.

Brak `.starter-aktualizacja/` → powiedz, że najpierw trzeba w edytorze startera kliknąć przy tym projekcie plakietkę „wzór nowszy”, potem „Aktualizuj” (zapasowo: w terminalu, w folderze startera, `./aktualizuj-projekt <ścieżka do tego projektu>`), i przerwij.

## 1. Porównanie (tylko odczyt)

Dla każdego wiersza `zmiany.txt` porównaj plik projektu ze `stary/` i `nowy/`:
- Projekt jak `nowy/` → już naniesione (np. edytorem startera, który nanosi pliki nieruszane przez projekt); pomiń bez pytania.
- `M`, projekt jak `stary/` → podmiana w całości.
- `M`, projekt zmieniony → nanieś tylko różnicę `stary/` → `nowy/` w miejscu, które jej odpowiada. Fragment, który zmieniły obie strony, zestaw obok siebie. Zmiana zaślepki (`zbuduj`, bramka, `narzedzia/`), którą projekt zastąpił własnym plikiem (np. przez `/nowy-projekt`), zwykle nie dotyczy projektu: powiedz to.
- `claude-w-kontenerze` po zmianie zostaje wykonywalny (`chmod +x claude-w-kontenerze`).
- `M` albo `D`, projekt nie ma pliku → projekt go usunął; nie przywracasz bez pytania.
- `A` → dodanie; gdy projekt ma już plik o tej nazwie, porównanie jak przy `M`.
- `D`, projekt jak `stary/` → usunięcie; zmieniony → zostaje, chyba że zdecydujesz inaczej z użytkownikiem.

Przy każdej zmianie sprawdź w `historia.txt`, po co ją zrobiono, i podaj to jednym zdaniem.

Pliki, których nie zmienisz sam:
- `.claude/settings.json`: plików ustawień nie zmieniasz wcale. Przygotuj scalony fragment do wklejenia (klucz po kluczu, tablice łączone bez usuwania wpisów projektu) i powiedz, co każda zmiana otwiera albo zamyka.
- `.claude/hooks/`, `.claude/skills/`, `zbuduj`, `narzedzia/`, `.githooks/`: tylko narzędziami Edit i Write, za zgodą w oknie Claude Code (Bash ich nie zmieni). Nowy plik wykonywalny w tych miejscach: po zapisie podaj użytkownikowi komendę `chmod +x <plik>` do uruchomienia w terminalu.

## 2. Plan i akceptacja

Krótki plan pogrupowany: podmiany w całości, naniesione fragmenty, dodane i usunięte pliki, fragment ustawień do wklejenia, zmiany wymagające zgody w oknie, pominięte (z powodem). Każdy fragment zmieniony po obu stronach i każda zmiana izolacji to osobna karta decyzji. Uprzedź, że pominięta zmiana nie wróci przy następnej aktualizacji, bo ta liczy od nowej wersji.

## 3. Po akceptacji

1. Nanieś zmiany.
2. Sprawdź: testy i sprawdzenie projektu przechodzą jak przed zmianą; fragment ustawień po wklejeniu parsuje się jako JSON.
3. Przenieś `.starter-aktualizacja/wersja` do `.claude/starter-wersja`. Usuń `.starter-aktualizacja/` i wymień to w raporcie.
4. Wpis w `docs/decyzje.md` (wersja startera przed i po, pominięte zmiany z powodem), wiersze w `.claude/MOJA-KONFIGURACJA.md`, gdy zmieniło się coś z mapy. Commit według zasad projektu.
5. Gdy zmieniły się ustawienia albo hooki: powiedz, że zadziałają po restarcie Claude Code w tym folderze, a potem warto wpisać `/sprawdz-izolacje`.
