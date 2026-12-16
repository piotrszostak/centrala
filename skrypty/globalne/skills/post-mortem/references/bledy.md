# Błędy skryptu skrótu

- Brak katalogu z zapisami: zwykle Claude Code działa w kontenerze, którego katalog domowy nie jest trwały. Nie ma czego analizować, dopóki `~/.claude/` nie będzie zachowywany między uruchomieniami.
- `no transcripts directory for this project` mimo rozmów w tym projekcie: zwykle sandbox nie wpuszcza do rozmów. `~/.claude/settings.json` potrzebuje `~/.claude/projects` w `sandbox.filesystem.allowRead` (dopisuje go `./wgraj-ogolne` centrali; wpis w ustawieniach projektu aplikacja pomija).
