# Mapa konfiguracji projektu __NAZWA__

Założony ze startera. Następny przegląd (`/przeglad-zasad`): do ustawienia przez `/nowy-projekt`.

| Co | Gdzie leży | Co robi | Jak wyłączyć |
| -- | ---------- | ------- | ------------ |
| Zasady pracy z agentem | `CLAUDE.md` | styl rozmowy, karty decyzji, małe kroki z commitem, granice pracy | usuń linię |
| Notatka dla następnej sesji | `HANDOVER.md` (poza gitem), wczytywana przez `@HANDOVER.md` w `CLAUDE.md` | nowa sesja zaczyna tam, gdzie skończyła poprzednia | usuń linię `@HANDOVER.md` |
| Skille | `.claude/skills/` | procedury na `/nazwa` albo same, gdy pasują; spis w starterze (`KATALOG.md`) | usuń folder skilla |
| Blokada odczytu i zapisu poza projektem | `.claude/settings.json`, `permissions.block…OutsideWorkingDirectories` | narzędzia plikowe nie wychodzą poza projekt | usuń klucz (osłabia izolację) |
| Sandbox Basha | `.claude/settings.json`, `sandbox` | polecenia powłoki nie widzą `~/` (poza `~/.gitconfig`), bez pytania o zgodę | `"enabled": false` (osłabia izolację) |
| Wyjątki spod sandboxa | `.claude/settings.json`, `sandbox.excludedCommands` | skrypt skrótu `/post-mortem` (rozmowy w `~/.claude`), a z kontenerem także `./zbuduj …` i `git commit …` (Podman) działają poza sandboxem | usuń wpis |
| Strażnik wyjątku | `.claude/settings.json`, `permissions.ask` i `sandbox.filesystem.denyWrite` | Bash nie zmieni `zbuduj`, `narzedzia/`, `.githooks/` (a `.claude/hooks` i `.claude/skills` chroni sam Claude Code); Edit i Write pytają o zgodę; plików ustawień agent nie zmienia wcale, zmieniasz je sam | usuń wpis |
| Blokada gita | `.claude/hooks/blokada-gita.js` | zatrzymuje `push`, kasowanie zmian i historii, omijanie bramki | usuń wpis `PreToolUse` w ustawieniach |
| Formatowanie po edycji | `.claude/hooks/formatuj.js` | Prettier na zmienionym pliku, gdy projekt ma jego konfigurację | usuń wpis `PostToolUse` w ustawieniach |
| Bez podpisu Claude | `.claude/settings.json`, `attribution` | commity i PR bez `Co-Authored-By` | usuń klucz |
| Bramka przed commitem | `.githooks/pre-commit`, włączona przez `./zaloz-projekt` | od początku zatrzymuje sekrety; sprawdzanie kodu ustawia `/nowy-projekt` | `git config --unset core.hooksPath` |
| Dziennik decyzji | `docs/decyzje.md` | decyzje o aplikacji z powodem i odrzuconymi opcjami | — |
