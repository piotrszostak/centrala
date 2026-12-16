---
name: podglad-edytora
description: Uruchomienie edytora centrali (`./edytor`) do obejrzenia w panelu podglądu, na kopiach danych w /tmp. Użyj przed oglądaniem albo klikaniem edytora w podglądzie, także w zleceniu dla subagenta.
---

Pod Claude Code edytor startuje tylko na kopiach w `/tmp`. Prawdziwej centrali, `~/sandbox` ani `~/.claude` nie dotyka.

1. Kopie w `/tmp` (własny folder na każdy podgląd):
   - centrala przez `git clone` z tego repo, bo aktualizacja projektów potrzebuje historii; w kopii zapisz `zasady-globalne.wybor` (`krotka` albo `pelna`);
   - baza projektów, lista projektów i `HOME` (z `.gitconfig`).
2. Skrypt startowy w scratchpadzie (np. `start-ed.sh`): ustawia `HOME` i `GIT_CONFIG_GLOBAL` na kopie i uruchamia `./edytor` z **tego** repo z `--centrala --baza --lista --port "${PORT:-<port>}"` (port od panelu). Strona idzie z drzewa roboczego, dane z kopii; zmiana `skrypty/edytor/*.py` wymaga restartu serwera.
3. Start:
   - główna sesja: tymczasowy wpis w `.claude/launch.json` z `"autoPort": true` (nie do commita) i `preview_start`;
   - subagent w worktree: nie zmieni `launch.json` głównego folderu, więc uruchamia skrypt w tle.
4. Adres z hasłem bierzesz z logów (`preview_logs` albo wyjście skryptu) i otwierasz przez `127.0.0.1`.
5. Kilku subagentów naraz dzieli scratchpad i panel: w zleceniu każdy dostaje własną kopię danych, własny skrypt startowy (inna nazwa), osobny port i własną kartę.
6. Po zmianie stylów lub skryptów strony: pobierz je z `fetch(…, {cache: 'reload'})` i przeładuj stronę.
