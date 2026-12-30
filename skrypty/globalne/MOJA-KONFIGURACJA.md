# Moja konfiguracja Claude Code – wszystkie foldery

Zasady i automaty są w projektach (z centrali: `~/sandbox/centrala`), ogólne skille w `~/.claude/skills/`. Tu tylko to, co działa wszędzie. Opis projektu: jego `.claude/MOJA-KONFIGURACJA.md`.

| Co | Gdzie leży | Co robi | Jak wyłączyć |
| --- | --- | --- | --- |
| Zasady ogólne | `~/.claude/CLAUDE.md` (źródło: `skrypty/globalne/` centrali) | wersja krótka albo pełna, wybierana w `./wgraj-ogolne`: po polsku, krótko; w folderze bez zasad projektu propozycja `./zaloz-projekt` | usuń linię |
| Bez podpisu Claude | `attribution` w `~/.claude/settings.json` | commity i opisy PR bez `Co-Authored-By` i „Generated with Claude Code”; dopisuje `./wgraj-ogolne`, własnego wyboru nie zmienia | usuń klucz |
| Ogólne skille | `~/.claude/skills/` (źródło: `skrypty/globalne/skills/` centrali) | procedury wspólne dla projektów; aktualizuje je `./wgraj-ogolne` albo zapis w edytorze centrali; zmianę zrobioną w `~/.claude/skills` (np. w sesji projektu) przejmuje do centrali `przejmij-ogolne` w terminalu albo „Przejmij do centrali” w edytorze – agent podaje ją użytkownikowi zamiast prosić o dostęp do centrali | w projekcie: `skillOverrides` (`off`); wszędzie: usuń folder |
| Odczyt dla sandboxa | `sandbox.filesystem.allowRead` w `~/.claude/settings.json` | projekty z izolacją czytają w Bashu `~/.claude/skills` i `~/.claude/projects` (`/post-mortem`); dopisuje `./wgraj-ogolne` | usuń wpisy (`/post-mortem` przestanie działać w projektach) |
| Podagenci na Sonnecie | `env.CLAUDE_CODE_SUBAGENT_MODEL` w `~/.claude/settings.json` | podagenci bez podanego modelu pracują na Sonnecie; dopisuje `./wgraj-ogolne`, własnego wyboru nie zmienia | usuń klucz |
| Komendy agenta w bashu | `env.CLAUDE_CODE_SHELL` w `~/.claude/settings.json` | narzędzie Bash uruchamia komendy w `/bin/bash`, a nie w zsh, bo agent pisze składnią basha; dopisuje `./wgraj-ogolne` tylko przy pełnej wersji zasad, własnego wyboru nie zmienia | usuń klucz (kolejne `./wgraj-ogolne` z pełną wersją dopisze go znowu; na stałe: wpisz ścieżkę zsh) |
| Przypomnienie o nowej sesji | `~/.claude/hooks/dlugosc-sesji.js` i hooki `Stop`, `PostToolBatch`, `UserPromptSubmit` w `~/.claude/settings.json` | komunikat, gdy rozmowa przekroczy 300 tys. tokenów, potem co 50 tys.; od 300 tys. raz komunikat dla agenta: skończ krok, zapisz przekazanie; wgrywa `./wgraj-ogolne` | usuń wpisy z `dlugosc-sesji.js` |
