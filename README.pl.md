# Centrala projektów Claude Code

English summary: [README.md](README.md).

Centrala zakłada nowy projekt z kompletem: zasadami pracy z agentem (`CLAUDE.md`), skillami (gotowymi procedurami, które Claude wykonuje na `/nazwa` albo sam, gdy pasują do zadania: 16 ogólnych w `~/.claude/skills`, wspólnych dla projektów i kopiowanych tam przez `./wgraj-ogolne`, oraz 3 do obsługi centrali w projekcie), blokadą gita, bramką przed commitem i ustawieniami wybranego poziomu wpływu Claude'a na komputer. Wszystko inne leży w samym projekcie. Ogólny skill zmieniony w sesji dowolnego projektu wraca do centrali komendą `przejmij-ogolne` (w terminalu, z dowolnego folderu). Spis: [KATALOG.md](KATALOG.md).

**Poziom wpływu na komputer** wybierasz przy zakładaniu projektu. Skrypt zadaje cztery krótkie pytania (skąd kod, czy Claude potrzebuje rzeczy spoza folderu, czy są sekrety, aplikacja czy terminal), poleca poziom z powodem i pokazuje wszystkie cztery; `?numer` wypisuje zalety, wady i ograniczenia. Domyślnego nie ma, trzeba wpisać numer.

| Poziom | Co Claude może | Koszt |
| ------ | -------------- | ----- |
| 1. Izolacja | tylko folder projektu; komendy w sandboxie | wyjątki trzeba dopisywać; restart i `/sprawdz-izolacje` |
| 2. Projekt i pytania | cały komputer, ale o komendy i zapisy pyta | dużo okien zgody |
| 3. Swobodnie | cały komputer, bez pytań (tryb auto; plik projektu go nie włączy, robisz to w Claude Code) | może zmienić pliki poza projektem |
| 4. Kontener | tylko folder projektu, w kontenerze Podmana, bez pytań (`./claude-w-kontenerze`) | tylko terminal; narzędzia muszą być w obrazie; osobne logowanie |

Na każdym poziomie działa blokada gita i bramka przed commitem. W kontenerze zasady i skille ogólne są podpięte tylko do odczytu, z centrali (wersja krótka albo pełna) albo z `~/.claude` (o to też pyta skrypt), a skrypt kontenera, ustawienia, hooki i bramka są tam tylko do odczytu.

**Izolacja** oznacza, że Claude w projekcie czyta i zapisuje tylko jego pliki. Narzędzia plikowe odmawiają dostępu poza projekt, a polecenia powłoki działają w sandboxie (osobnym, ograniczonym środowisku), który nie widzi katalogu domowego. Narzędzia do budowania działają w kontenerze Podmana bez dostępu do sieci.

## Nowy projekt

1. Załóż folder albo weź istniejący, także z kodem, w dowolnym miejscu. W terminalu, w tym folderze: `./zaloz-projekt <folder>`. Sama nazwa, bez `/`, zakłada folder w `~/sandbox/` (inny folder bazowy ustawisz zmienną `PROJEKTY_DIR`). Skrypt zapyta o poziom wpływu na komputer (bez pytań: `--poziom izolacja|pytania|swobodnie|kontener`, przy kontenerze też `--ogolne centrala-krotkie|centrala-pelne|komputer|brak`). Niczego nie nadpisuje: Twoje pliki zostają, a wersja ze wzoru leży obok do porównania w `.centrala/wzor/`. Gita zakłada tylko wtedy, gdy go nie ma.
2. Skrypt otworzy w przeglądarce formularz startu. Polecane ustawienia są już wybrane: wystarczy kliknąć „Kopiuj prompt”. „Dostosuj” prowadzi przez pytania o Tobie i praktyki (zawsze, proponuj albo pomiń). „Bez formularza” kopiuje krótki prompt, po którym Claude pyta o to samo na czacie i zapisuje odpowiedzi w `.claude/odpowiedzi-startu.json`.
3. Otwórz folder w Claude Code (w terminalu `cd <folder>` i `claude`, w aplikacji desktopowej wybierz go jako folder sesji; przy kontenerze w terminalu `./claude-w-kontenerze`), potwierdź zaufanie i wklej prompt. Claude obejrzy projekt i pokaże jeden plan. Po Twoim „ok” zostawi wybrane skille, resztę wyłączy (włączysz ją w edytorze), zapisze zasady Twoimi słowami, opisze aplikację i usunie `.centrala/`.
4. Z izolacją: restart Claude Code w projekcie i `/sprawdz-izolacje`, żeby sprawdzić, że blokady działają.

Projekt trafia na listę edytora (`projekty.lista` w centrali, poza gitem).

## Istniejący projekt

Tak samo: `./zaloz-projekt <ścieżka>`. Twoje pliki zostają, a agent po wklejeniu promptu scala je ze wzorem po Twojej zgodzie. Własne ustawienia projektu scala z wybranym poziomem `./zabezpiecz-projekt <ścieżka>`. W folderze z kodem skrypt nie robi commita (uruchomiłby bramkę projektu); commituje agent po planie.

## Same uprawnienia dla dowolnego projektu

`./zabezpiecz-projekt <ścieżka>` w terminalu nakłada na projekt (także założony inaczej niż z centrali) samą warstwę uprawnień, bez zasad i skilli centrali, z tym samym przewodnikiem po poziomach. Zmienia poziom w obie strony: zejście z izolacji zdejmuje sandbox i jego wpisy, a dodatki projektu (`env`, hooki, własne wpisy) zostają; stary plik ustawień leży obok. Zejście z kontenera usuwa jego pliki (`./claude-w-kontenerze`, `.claude/kontener/`); poprzednia wersja jest w gicie, a pliki spoza gita zostają obok jako kopie `*.przed-zabezpieczeniem`. Powrót na kontener kładzie je od nowa. Przy izolacji Claude dalej edytuje, testuje, commituje, łączy się z rejestrami pakietów (npm, PyPI, crates.io, GitHub) i używa przeglądarki w aplikacji. Nie może: czytać ani pisać poza projektem, uruchamiać komend poza sandboxem (poza kilkoma domyślnymi wyjątkami, zob. „Ograniczenia”), używać Twojego panelu terminala, Chrome'a ani pulpitu, przenosić sesji do innego folderu ani włączyć trybu bez pytań. Nowa sesja, zadanie cykliczne i wiadomość do innej sesji wymagają Twojej zgody. Istniejące ustawienia projektu zostają, a poluzowania skrypt usuwa i wymienia. Potem restart Claude Code w projekcie i `/sprawdz-izolacje`.

## Edytor skilli, zasad i uprawnień

`./edytor` w terminalu otwiera w przeglądarce ekran „Do zrobienia” w trzech krokach, od góry (przycisk (i) przy kroku objaśnia, po co jest i dlaczego w tym miejscu). „1 Przejmij do centrali” pokazuje skille i zasady ogólne, którymi `~/.claude` różni się od centrali, skille wzoru poprawione w projektach (tylko te z nowymi liniami; sama stara wersja to sprawa „Aktualizuj”) i propozycje, które Claude zapisał w projekcie w `.claude/do-centrali/` (zasada, skill albo ustawienie przydatne też gdzie indziej, z celem „wzór” albo „ogólne” do zmiany jednym kliknięciem): „Przejmij” (zmiana z `~/.claude` do centrali, commit), „Wgraj do ~/.claude” (nowsza wersja z centrali) albo „Pomiń” (do następnej zmiany). Kierunek edytor rozpoznaje z historii centrali; gdy nowe linie są po obu stronach, wybierasz sam po obejrzeniu różnicy. „2 Wgraj do ~/.claude” to zasady i skille ogólne nowsze w centrali. „3 Aktualizuj projekty” to projekty w tyle za centralą z „Aktualizuj”. Pasek boczny z lewej prowadzi do projektów (ze stanem) i do widoków Skille, Zasady, Uprawnienia i Poziomy: tam jest tabela: wiersze to skille, zasady z `CLAUDE.md` albo ustawienia izolacji, a kolumny to wzór centrali, projekty z `~/sandbox` i projekty z listy (`projekty.lista`). Druga kolumna „Ogólne (~/.claude)” w skillach i zasadach pokazuje i zmienia ich źródło w centrali (`skrypty/globalne/skills/` i wersję zasad, którą wybrałeś w `./wgraj-ogolne`): zapis robi commit w centrali i od razu wgrywa zmianę do `~/.claude` tak jak `./wgraj-ogolne` (poprzednia wersja do `~/.claude/skille-poprzednie/`). Gdy `~/.claude` różni się od centrali (zmiana z innego projektu albo ręczna), edytor pokazuje to nad tabelą i w komórce („zmienione w ~/.claude”) z akcjami „Przejmij do centrali” i „Przywróć z centrali”. W projekcie bez własnej kopii skill ogólny ma stan „działa (ogólny)”, a „wyłączony” dopiero przy wpisie `"off"` w `skillOverrides`. Ustawienia ogólne (`~/.claude/settings.json`) edytor zmienia wprost w `~/.claude`, z kopią pliku obok (`settings.json.kopia-RRRR-MM-DD-GGMMSS`). Pod każdą komórką skilla jest data ostatniej zmiany (z commita albo z pliku), a gdy treści w wierszu się różnią, najnowsza ma znacznik „najnowsza”. Od razu widać, gdzie czegoś brakuje albo co różni się od wzoru. Kliknięcie komórki pozwala edytować, wyłączyć albo skopiować element do innego miejsca, także z projektu do wzoru. „Zapisz” pokazuje najpierw różnicę (poluzowanie uprawnień na czerwono, a uwagę, gdy dodany hook uruchamia plik, którego w projekcie nie ma) i zapisuje pliki, a „Zacommituj zmiany” robi jeden commit na repozytorium.

Gdy projekty założone „Bez formularza” zapisały odpowiedzi (`.claude/odpowiedzi-startu.json`), a większość z nich, co najmniej dwa, wybrała coś innego niż polecane w formularzu, nad tabelą pojawia się pasek z propozycją. „Przyjmij” zmienia polecane w formularzu centrali (commit), więc następny projekt dostaje je od razu.

Nad kolumną każdego projektu są dwie plakietki:
- **Poziom** (np. „4. Kontener”; żółta ze znakiem „?”, gdy rozpoznany z ustawień, bo projekt nie ma `.claude/poziom`). Kliknięcie pokazuje cztery poziomy z zaletami i wadami; „Zmień” uruchamia `./zabezpiecz-projekt --poziom …` i robi commit w projekcie. Uprawnienia projektu na poziomach 2–4 są porównywane z ustawieniami jego poziomu, więc zamierzone różnice nie są czerwone.
- **„centrala nowsza o N zmian”**, gdy centrala zmieniła się od wersji zapisanej w projekcie (`.claude/centrala-wersja`). Pliki, których projekt nie zmieniał, edytor nanosi jednym przyciskiem, od razu z commitem (różnice w „Pokaż zmiany”); resztę (konflikty i zawsze `.claude/settings.json`) tym samym przyciskiem przygotowuje dla Claude'a i mówi, co dalej: otworzyć projekt w Claude Code i wpisać `/aktualizuj-projekt`.

Prawdą są pliki każdego miejsca: edytor nie ma własnej bazy, czyta pliki przy każdym widoku. Działa tylko na Twoim komputerze, z jednorazowym hasłem w adresie wypisanym w terminalu. Claude Code nie może go uruchomić, bo edytor zmienia ustawienia izolacji. Zmiany działają w nowej sesji Claude Code w danym projekcie.

## Aktualizacja projektu z centrali

Projekt pamięta, z której wersji centrali powstał (`.claude/centrala-wersja`). Po zmianach wzoru edytor pokaże projekt w „Do zrobienia” (krok 3) jako „centrala nowsza o N zmian”: kliknij „Aktualizuj” (albo „Aktualizuj wszystkie” dla kilku projektów). Zmiany wymagające decyzji edytor przygotuje dla Claude'a; wtedy w tamtym projekcie wpisujesz `/aktualizuj-projekt`. Claude pokaże każdą zmianę wzoru i naniesie ją po akceptacji. Projekt bez zapisanej wersji przechodzi raz przez dopasowanie.

## Porządek w `~/.claude`

Jeśli masz skille, zasady albo hooki w `~/.claude` (np. z dawnej paczki `/instaluj`), działają one we wszystkich projektach obok zawartości projektu. Co przenieść, a co usunąć: [SPRZATANIE-CLAUDE.md](SPRZATANIE-CLAUDE.md).

## Wymagania

Claude Code 2.1.314 lub nowszy, Linux z `bubblewrap` i `socat` (sandbox), `git`, Node.js (blokada gita), Podman (kontener narzędzi), `python3` (raport połączeń, `/post-mortem`).

## Ograniczenia

- Sandbox obejmuje polecenia powłoki. Hooki i serwery MCP działają poza nim, z pełnym dostępem. Narzędzia aplikacji desktopowej, które sięgają poza projekt (terminal, Chrome, pulpit, zmiana folderu), są zakazane w ustawieniach; serwery MCP dodane przez Ciebie działają dalej, więc dodawaj tylko te, którym ufasz.
- Blokada gita rozpoznaje komendy po treści: chroni przed pomyłką, ale nie przed agentem, który obejdzie ją innym interpreterem albo usunie `.git`. Kopią historii jest Twój push na serwer. Pełną izolację całego procesu daje dopiero kontener (poziom 4) albo maszyna wirtualna.
- Domyślnie poza sandboxem, z pełnym dostępem, działają `git merge`, `git worktree remove`, `git worktree prune`, `git config --remove-section` (gałęzie robocze) i `adb` (telefon); blokada gita dalej pilnuje komend gita. Wyjątek łapie tylko komendę w dokładnej postaci.
- `./zbuduj` z Podmanem działa poza sandboxem (Podman nie działa w sandboxie). Jego izolację zapewnia kontener: bez sieci, z podpiętym tylko folderem projektu.
- Claude Code uruchamiaj zawsze z folderu projektu, nigdy z `~`. Folder startowy i katalogi dodane przez `/add-dir` to obszar, do którego agent ma dostęp.
- Pliki, które Claude czyta w projekcie, trafiają do API.
