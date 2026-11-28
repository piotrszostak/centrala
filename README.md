# Skille, zasady i automaty do Claude Code

16 skilli (gotowych procedur, które Claude wykonuje na `/nazwa` albo sam, gdy pasują do zadania), wzór zasad pracy z agentem i dwa automaty (blokada groźnych komend gita, formatowanie po edycji). Spis z opisem każdej pozycji: [KATALOG.md](KATALOG.md).

## Instalacja

1. Rozpakuj paczkę w dowolnym miejscu.
2. Otwórz ten folder w Claude Code: w terminalu `cd` do folderu i `claude`, a w aplikacji desktopowej wybierz ten folder jako katalog sesji.
3. Wpisz `/instaluj` (albo po prostu „zainstaluj”).

Claude najpierw tylko czyta: sprawdza, co już masz. Potem wypytuje Cię w kilku krótkich rundach o preferencje: język, gdzie instalować, które skille, czy agent może sam robić commity, jak ma zadawać pytania itd. Na tej podstawie dopasowuje treść skilli, pokazuje plan i dopiero po Twoim „zgadza się” kopiuje pliki. Niczego nie nadpisuje bez pytania, a kopie zapasowe trafiają do `~/.claude/backups/`. Zmiany w ustawieniach i hookach potwierdzasz osobno.

Wymagania: Claude Code. Do automatów potrzebny jest Node.js, do `/post-mortem` – `python3`, do `/user-roleplay` – przeglądarka sterowana przez Claude'a.

Skille i zasady są napisane po polsku. Przy instalacji można je przetłumaczyć.

## English

Claude Code skills, a rules template and two hooks, written in Polish. To install, open this folder in Claude Code and type `/instaluj` (or "install"). Claude first asks about your preferences (including the language: it can translate everything during install), shows a plan and copies files only after you approve. Nothing is overwritten without asking, and backups go to `~/.claude/backups/`.
