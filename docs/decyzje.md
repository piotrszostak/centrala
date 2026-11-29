# Decyzje o starterze

Wpis: data, decyzja, powód, odrzucone opcje. Własne założenia agenta oznaczone „(założenie)”. Zamkniętych tematów nie otwieramy bez nowego powodu.

## 2026-11-29 – Starter zamiast paczki instalowanej do ~/.claude

1. **Pełna kopia w projekcie.** Nowy projekt dostaje komplet: `CLAUDE.md`, skille w `.claude/skills/`, ustawienia, automaty, własny git. Nic nie trafia do `~/.claude` ani `~/bin`.
   Powód: projekt jest samowystarczalny, a izolacja nie zależy od tego, co leży w katalogu domowym.
   Odrzucone: instalacja globalna przez `/instaluj` (dotychczasowa), skrypt w `~/bin` i szablon w `~/.claude/templates` (z handoveru).
2. **Izolacja w `.claude/settings.json` projektu.** Blokada odczytu i zapisu poza projektem (`permissions.blockReadsOutsideWorkingDirectories`, `permissions.blockWritesOutsideWorkingDirectories`), sandbox dla Basha (`denyRead: ["~/"]`, `allowRead` tylko potrzebnych ścieżek, bez `~/.ssh` i poświadczeń), narzędzia w Podmanie bez sieci według wzoru z budżetu.
   Powód: zasady w `CLAUDE.md` niczego nie egzekwują. Egzekwują ustawienia, a ustawienia projektu mogą blokadę tylko włączyć, nie wyłączyć.
   Odrzucone: blokady w `~/.claude/settings.json` (krok 4 handoveru).
3. **`~/.claude` opróżnia użytkownik.** Starter ma instrukcję, co przenieść, a co usunąć. Agent tego nie robi.
4. **Zakładanie projektu skryptem w terminalu:** `./zaloz-projekt <nazwa>` kopiuje komplet do `~/sandbox/<nazwa>` (folder bazowy w zmiennej), robi `git init` i nie nadpisuje istniejącego folderu. Potem w nowym folderze `/nowy-projekt` dopasowuje resztę.
5. **Kontener dobierany w `/nowy-projekt` kartą decyzji**, gdy wiadomo, jaki jest język. Starter ma wspólny wzór: bez sieci, wyłączona telemetria, raport połączeń, sieć tylko za wiedzą użytkownika.
6. **Wypytanie o preferencje zostaje** (język, commity, karty, dziennik decyzji). Odpowiedzi autora są domyślne.
7. **Istniejące projekty (budżet, mindmapa) później, osobno.** Starter dostaje tylko komendę „dopasuj istniejący projekt”. Tamtych folderów teraz nie ruszamy.
8. **Cztery zmiany we wzorze zasad (z post-mortemu):** `CLAUDE.md` wczytuje notatkę sam (`@HANDOVER.md`); plan ma punkt „Podagenci: które kroki równolegle”, a „ok” na plan to wyraźna prośba o nich; pod koniec kroku agent sam usuwa własne pliki robocze i wymienia je w raporcie; po „ok” na plan kroki idą bez stawania (przerwa tylko na kartę decyzji, sprawdzenie na telefonie albo błąd).

## 2026-11-29 – Układ startera (założenie)

Wszystko, co trafia do nowego projektu, leży w `wzor/` dokładnie w takim układzie, w jakim ma się znaleźć w projekcie. Skrypt kopiuje ten folder w całości.
Powód: jedno miejsce do zmian, a kopiowanie bez przekładania ścieżek.
Odrzucone: osobne `skille/`, `zasady/`, `automaty/` (stary układ paczki).

## 2026-11-29 – `allowRead` bez całego `~/.claude` (założenie)

Handover otwierał w sandboxie odczyt całego `~/.claude`. Starter tego nie robi: w `~/.claude` Claude Code trzyma dane logowania. Skille leżą w projekcie, więc nie trzeba.
