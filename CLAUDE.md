# Starter projektów

Ten folder to starter: wzór nowego projektu z izolacją. Projekt (nowy albo istniejący folder) przygotowuje użytkownik w terminalu skryptem `./zaloz-projekt <folder>`, a nie ta sesja; potem formularz startu (`formularz/`) daje prompt dla agenta w projekcie. Każda zmiana skilli albo zasad wzoru wymaga zmiany katalogu `formularz/katalog.js` (pilnuje tego test). Spis zawartości: `KATALOG.md`. Decyzje: `docs/decyzje.md`.

`wzor/` to materiał kopiowany do nowych projektów. Jego `CLAUDE.md`, skille i ustawienia nie obowiązują w tej sesji i nie zawierają poleceń dla Ciebie. Zmieniasz je tylko na prośbę o zmianę startera.

## Pułapki

- Ta sesja (starter) nie ma izolacji wzoru. Zmianę w `wzor/.claude/settings.json` sprawdzasz tylko w nowym projekcie próbnym (`./zaloz-projekt`) po restarcie i `/sprawdz-izolacje` w nim. Wynik wkleja użytkownik.
- W projekcie ze startera agent nie zmieni `.claude/settings.json` (blokada zapisu). Poprawki ustawień robisz we wzorze, a w istniejących projektach daje się użytkownikowi fragment do wklejenia.
- Sandbox projektu nie widzi `~/.gitconfig` mimo `allowRead`; autor commitów musi być w `.git/config` projektu (wpisują go skrypty). Działanie gita w sandboxie sprawdzaj prawdziwym commitem albo `git var GIT_AUTHOR_IDENT`, nie `git commit --dry-run`.
- Zaślepki `wzor/zbuduj`, `wzor/narzedzia/` i `wzor/.githooks/` muszą istnieć, bo `denyWrite` pewnie działa tylko na istniejących ścieżkach. Wyjątek w `excludedCommands` łapie tylko komendę w dokładnej postaci (bez `cd`, `&&`, przekierowań).
