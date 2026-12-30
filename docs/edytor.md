# Edytor skilli, zasad i uprawnień

`./edytor` w terminalu, w folderze centrali, otwiera stronę w przeglądarce. Działa tylko na Twoim komputerze, z jednorazowym hasłem w adresie wypisanym w terminalu. Claude Code nie może go uruchomić, bo edytor zmienia ustawienia izolacji. Zmiany działają w nowej sesji Claude Code w danym projekcie. Prawdą są pliki każdego miejsca: edytor nie ma własnej bazy, czyta pliki przy każdym widoku.

## Do zrobienia

Ekran startowy w trzech krokach, od góry (przycisk (i) przy kroku objaśnia, po co jest):

1. **Przejmij do centrali** – skille i zasady ogólne, którymi `~/.claude` różni się od centrali, skille wzoru poprawione w projektach (tylko te z nowymi liniami) i propozycje, które Claude zapisał w projekcie w `.claude/do-centrali/`, oraz ustawienia tylko dla projektu z `.claude/do-projektu/`. Akcje: „Przejmij” (zmiana do centrali, commit), „Wgraj do ~/.claude” (nowsza wersja z centrali), „Scal do wzoru” (skill zmieniony i w projekcie, i we wzorze), „Wgraj do projektu” (ustawienie samego projektu; gdy bramka projektu zatrzyma commit, ustawienia zostają na dysku, a commit robi potem agent) albo „Pomiń”. Gdy nowe linie są po obu stronach, wybierasz sam po obejrzeniu różnicy.
2. **Wgraj do ~/.claude** – zasady i skille ogólne nowsze w centrali.
3. **Aktualizuj projekty** – projekty w tyle za centralą, z „Aktualizuj” (zob. niżej).

Pod nimi **Dopasuj poziom projektów**: audyt z ustawień projektu i rozmów Claude Code z ostatnich 30 dni („za ciasny”, „za luźny”, „w porządku”) z naprawą jednym kliknięciem.

## Pasek boczny

Projekty (ze stanem) i widoki Skille, Zasady, Uprawnienia, Poziomy (na telefonie pod przyciskiem ☰). W widokach jest tabela: wiersze to skille, zasady z `CLAUDE.md` albo ustawienia izolacji, a kolumny to wzór centrali, „Ogólne (~/.claude)” i projekty (z `~/sandbox` i z `projekty.lista`).

- Kliknięcie komórki pozwala edytować, wyłączyć albo skopiować element do innego miejsca, także z projektu do wzoru. „Zapisz” pokazuje najpierw różnicę (poluzowanie uprawnień na czerwono), a „Zacommituj zmiany” robi jeden commit na repozytorium.
- Kolumna ogólnych zmienia źródło w centrali (`skrypty/globalne/`) i od razu wgrywa zmianę do `~/.claude` (poprzednia wersja do `~/.claude/skille-poprzednie/`). Gdy `~/.claude` różni się od centrali, komórka ma „zmienione w ~/.claude” z akcjami „Przejmij do centrali” i „Przywróć z centrali”.
- Ustawienia ogólne (`~/.claude/settings.json`) edytor zmienia wprost w `~/.claude`, z kopią pliku obok.
- Pod każdą komórką skilla jest data ostatniej zmiany; najnowsza wersja w wierszu ma znacznik „najnowsza”.
- Gdy projekty założone przez „Wolę odpowiadać na czacie” w większości (co najmniej dwa) wybrały coś innego niż polecane w formularzu, pasek nad tabelą proponuje zmianę polecanych („Przyjmij” albo „Odrzuć”).

## Plakietki nad kolumną projektu

- **Poziom** (np. „4. Kontener”; żółta ze znakiem „?”, gdy rozpoznany z ustawień, bo projekt nie ma `.claude/poziom`). Kliknięcie pokazuje cztery poziomy z zaletami i wadami; „Zmień” uruchamia `./zabezpiecz-projekt --poziom …` i robi commit w projekcie.
- **„centrala nowsza o N zmian”**, gdy centrala zmieniła się od wersji zapisanej w projekcie (`.claude/centrala-wersja`).

## Aktualizacja projektu z centrali

Projekt pamięta, z której wersji centrali powstał. Po zmianach wzoru kliknij „Aktualizuj” (albo „Aktualizuj wszystkie”). Pliki, których projekt nie zmieniał, edytor nanosi od razu z commitem; resztę (konflikty i zawsze `.claude/settings.json`) przygotowuje dla Claude'a – wtedy w tamtym projekcie wpisujesz `/aktualizuj-projekt`, a Claude pokaże każdą zmianę wzoru i naniesie ją po akceptacji. Projekt bez zapisanej wersji przechodzi raz przez `./zaloz-projekt`. Z terminala to samo przygotowuje `./aktualizuj-projekt <ścieżka>`.
