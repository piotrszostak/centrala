# Moja konfiguracja Claude Code – wszystkie foldery

Zasady i automaty są w projektach (ze startera: `~/sandbox/claude-skille-eksport`), ogólne skille w `~/.claude/skills/`. Tu tylko to, co działa wszędzie. Opis projektu: jego `.claude/MOJA-KONFIGURACJA.md`.

| Co | Gdzie leży | Co robi | Jak wyłączyć |
| --- | --- | --- | --- |
| Zasady ogólne | `~/.claude/CLAUDE.md` | po polsku, krótko; w folderze bez zasad projektu propozycja `./zaloz-projekt` | usuń linię |
| Bez podpisu Claude | `attribution` w `~/.claude/settings.json` | commity i opisy PR bez `Co-Authored-By` i „Generated with Claude Code” | usuń klucz |
| Ogólne skille | `~/.claude/skills/` (źródło: `skrypty/globalne/skills/` startera) | procedury wspólne dla projektów; aktualizuje je `./zainstaluj-globalne` albo zapis w edytorze startera; zmianę zrobioną w `~/.claude/skills` (np. w sesji projektu) przejmuje do startera `przejmij-globalne` w terminalu albo „Przejmij do startera” w edytorze – agent podaje ją użytkownikowi zamiast prosić o dostęp do startera | w projekcie: `skillOverrides` (`off`); wszędzie: usuń folder |
| Odczyt dla sandboxa | `sandbox.filesystem.allowRead` w `~/.claude/settings.json` | projekty z izolacją czytają w Bashu `~/.claude/skills` i `~/.claude/projects` (`/post-mortem`); dopisuje `./zainstaluj-globalne` | usuń wpisy (`/post-mortem` przestanie działać w projektach) |
