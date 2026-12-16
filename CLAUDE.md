# Centrala projektów

Ten folder to centrala: wzór nowego projektu z wybieranym poziomem wpływu Claude'a na komputer (izolacja polecana, nie obowiązkowa; reguła polecania w `skrypty/poziomy.sh`, opisy poziomów w `skrypty/poziomy-opisy.txt`). Prawdziwy projekt (nowy albo istniejący folder) przygotowuje użytkownik w terminalu skryptem `./zaloz-projekt <folder>`, a nie ta sesja; potem formularz startu (`formularz/`) daje prompt dla agenta w projekcie. Każda zmiana skilli albo zasad wzoru wymaga zmiany katalogu `formularz/katalog.js` (pilnuje tego test). Projekty próbne do testów (`~/sandbox/proba-*` albo kopie w scratchpadzie) zakładasz i sprawdzasz sam (`./zaloz-projekt <folder> --poziom <poziom> --bez-przegladarki`, z `PROJEKTY_LISTA` na kopii listy); użytkownikowi zostawiasz tylko to, czego technicznie nie zrobisz, nazwane jednym zdaniem. Spis zawartości: `KATALOG.md`. Decyzje: `docs/decyzje.md`. Kierunek i etapy: `docs/plan-ramowy.md`.

`wzor/` to materiał kopiowany do nowych projektów. Jego `CLAUDE.md`, skille i ustawienia nie obowiązują w tej sesji i nie zawierają poleceń dla Ciebie. Zmieniasz je tylko na prośbę o zmianę centrali.

## Pułapki

- Ta sesja (centrala) nie ma izolacji wzoru. Zmianę w `wzor/.claude/settings.json` sprawdzasz tylko w nowym projekcie próbnym (`./zaloz-projekt`) po restarcie i `/sprawdz-izolacje` w nim. Sesję w projekcie próbnym otwiera użytkownik i pisze tylko, że test skończony; wynik czytasz z `<projekt>/.izolacja-wynik.md`.
- W projekcie z centrali agent nie zmieni `.claude/settings.json` (blokada zapisu). Poprawki ustawień robisz we wzorze, a w istniejących projektach daje się użytkownikowi fragment do wklejenia.
- Sandbox projektu nie widzi `~/.gitconfig` mimo `allowRead`; autor commitów musi być w `.git/config` projektu (wpisują go skrypty). Działanie gita w sandboxie sprawdzaj prawdziwym commitem albo `git var GIT_AUTHOR_IDENT`, nie `git commit --dry-run`.
- Skrypty biorą autora commitów z konfiguracji gita (`git config`), nie ze zmiennych `GIT_AUTHOR_*`. Test, który uruchamia skrypt robiący commit, podaje autora przez `GIT_CONFIG_GLOBAL` z własnym plikiem; inaczej przechodzi tylko na komputerze z autorem w `~/.gitconfig`.
- Formularz w panelu podglądu oglądasz przez serwer `formularz` z `.claude/launch.json`; otwarty z pliku nie ładuje stylów ani skryptów.
- Panel podglądu trzyma w pamięci stare `styles.css` i `app.js` formularza i edytora: po zmianie pobierz je z `fetch(…, {cache: 'reload'})` i przeładuj stronę, inaczej widzisz poprzednią wersję.
- Okna `confirm()` w panelu podglądu narzędzie odrzuca po cichu: brak skutku przycisku z potwierdzeniem to nie błąd aplikacji.
- Karta panelu podglądu w tle (albo ukryty panel) nie dostaje klatek animacji: płynne przewijanie (`behavior: 'smooth'`) w niej nie rusza. Przewijanie mierz z natychmiastowym (podmienionym na czas pomiaru), nie zgłaszaj tego jako błąd.
- `skrypty/globalne/CLAUDE.md` to krótka wersja zasad dla innych; pełne zasady użytkownika są w `skrypty/globalne/osobiste/CLAUDE.md`. Zmiany zrobione w `~/.claude` wracają do centrali przez `przejmij-ogolne` albo „Przejmij do centrali” w edytorze (uruchamia użytkownik).
- `testy/aktualizuj-projekt.test.js` kopiuje centralę z dysku, z niezacommitowanymi zmianami: jego porażka przy pracy we wzorze może pochodzić z tej pracy, nie ze skryptu.
- Edytor: `przekierowania` w miejscu oznaczają kolumnę ogólnych (inny zapis i granice ścieżek). Kolumna z plikiem spoza `tresc` nadpisuje `plik()` jak `MiejsceZestawu` w `skrypty/edytor/zestawy.py`. Karta bez macierzy z serwera to `Edytor.widoki` (np. „Poziomy” w `poziom.js`).
- Strona edytora: `replaceChildren` i `append` wstawiają `null` jako tekst „null”; puste elementy odfiltruj (funkcja `el` pomija je sama).
- Podman (poziom kontener) nie działa w sandboxie narzędzia Bash: komendy podmana uruchamiasz z wyłączonym sandboxem, a po próbie usuwasz wolumen `claude-centrala-konto`, żeby użytkownik logował się na czysto.
- Prawdziwej rozmowy z Claude'em (kontener, tryb auto na poziomie 3) nie sprawdzisz bez logowania użytkownika, a on nie loguje się do testów: `claude` nie ma w PATH, a wersja z aplikacji (`~/.config/Claude/claude-code/<wersja>/…/claude`) daje „Not logged in”. Bez modelu sprawdzasz hooki, bramkę i izolację przez `./claude-w-kontenerze --uruchom`.
- Przewodnik (`./zaloz-projekt` bez `--poziom`) wymaga terminala: sprawdzasz go sterownikiem w Pythonie na `pty` (biblioteka standardowa; `pexpect` i `expect` nie są zainstalowane), z `PROJEKTY_LISTA` na kopii listy.
- Zmiana w `./zaloz-projekt` albo we wzorze: uruchom całe `node --test 'testy/**/*.test.js'` (sam folder `testy/` Node 22 odrzuca), nie tylko test skryptu – `testy/aktualizuj-projekt.test.js` porównuje listę plików, które dostaje projekt.
- Testy edytora uruchomione z kopii repo w `/tmp` (np. worktree) mają jedną porażkę `test_lista_poza_folderem_tymczasowym_pod_claude_code` – to skutek miejsca, nie kodu. Wynik testów przed commitem sprawdzaj kodem wyjścia, nie przez `| tail` (potok go gubi).
- Testy edytora z projektami: `przenies_tekst` zamienia nazwę projektu (osobne słowo, np. „alfa”) na `__NAZWA__`, więc dwa dopiski różniące się tylko nazwą projektu stają się identyczne – w treściach testowych nie używaj nazw projektów.
- Użytkownik pracuje w edytorze równolegle z sesją: jego przyciski robią commity w centrali („Edytor…”) i zmieniają `~/.claude`. Przed pracą w centrali i przy zgłoszeniu „nie działa” najpierw `git log` i `git status`, potem wnioski.
- Druga sesja w tym samym folderze może zabrać Twoje niezacommitowane zmiany do swojego commita. Gdy przed commitem `git status` nie pokazuje Twoich plików, sprawdź `git show HEAD`, zanim uznasz, że zmian nie ma; cudzego commita nie przepisuj. Dotyczy też dwóch podagentów bez worktree: w zleceniu każ `git add` tylko własnych plików.
- Worktree subagenta (`isolation: worktree`) potrafi wyjść ze starego commita, nie z czubka `main`: w zleceniu każ najpierw `git merge main` w jego gałęzi, a przed scaleniem sprawdź `git merge-base main <gałąź>`.
- Gałęzie kilku subagentów dopisują wpisy na koniec `docs/decyzje.md`, więc przy scalaniu jest tam konflikt: zostaw oba wpisy po kolei. Subagent przerwany limitem API wznawiasz `SendMessage` po odnowieniu limitu, nie nowym zleceniem.
- Tekst w `skrypty/poziomy-opisy.txt` porównuje test ze stałymi zapisami `testy/dane/opisy-poziomow.txt` i `przewodnik-poziomow.txt`: po zamierzonej zmianie opisów wygeneruj je od nowa i sprawdź różnicę (tylko Twoje linie).
- Zaślepki `wzor/zbuduj`, `wzor/narzedzia/` i `wzor/.githooks/` muszą istnieć, bo `denyWrite` pewnie działa tylko na istniejących ścieżkach. Wyjątek w `excludedCommands` łapie tylko komendę w dokładnej postaci (bez `cd`, `&&`, przekierowań).
- Commit edytora „Edytor: zasada z …” zmienia `wzor/CLAUDE.md` bez wpisu w `formularz/katalog.js`: wtedy pada test katalogu, a za nim 8 testów `przejmij-ogolne` – dopisz zasadę do praktyki w katalogu, nie szukaj błędu w skrypcie.
- Prawdziwe `./wgraj-ogolne` (zmienia `~/.claude`) automat uprawnień agentowi odrzuca: sprawdzasz na kopii (`HOME` w scratchpadzie), a prawdziwe wgranie zostawiasz użytkownikowi. Hooki ogólne wgrywa tylko ten skrypt, nie edytor.
- Aplikacja desktopowa uruchamia każdą sesję z `--model=<wybór z listy>`, więc klucz `model` w ustawieniach (np. `opusplan`) w niej nic nie zmienia; listę modeli i ich id daje `set_session_model` z nieznanym id.
- `git grep -i starter` po zmianie nazwy pokazuje celowe miejsca zgodności ze starymi projektami (lista w `docs/decyzje.md`, 2026-12-13): nie usuwaj ich przy porządkach. Zamiana tekstu „ze startera” łapie też „edytorze startera” – po masowej zamianie szukaj `\wz centrali`.

# Jak ze mną pracować (różnice w sesji centrali)

Ogólne zasady pracy obowiązują z `~/.claude/CLAUDE.md` (źródło w centrali: `skrypty/globalne/osobiste/CLAUDE.md`). Tu tylko to, co w centrali jest inne albo dodatkowe.

- Zmiana, która ma dotrzeć do prawdziwych projektów albo do `~/.claude`: raport kończy się sekcją „W edytorze” – przyciski po kolei (dokładna nazwa i miejsce w edytorze), co ma się po każdym pokazać, i jak sprawdzisz wynik, gdy napiszę, że kliknąłem. To, co da się sprawdzić na projekcie próbnym, sprawdzasz sam.
- Zasady i skille dla wszystkich projektów trafiają do wzoru (`wzor/`, na prośbę o zmianę centrali); `~/.claude/` dostaje zasady ze `skrypty/globalne/` i ogólne skille ze `skrypty/globalne/skills/` (kopiuje je `./wgraj-ogolne`), więc zmieniasz je tam, nie w `~/.claude/`. Zamiast mapy konfiguracji każdą zmianę wpisujesz do `docs/decyzje.md`; propozycji „do centrali” tu nie piszesz – zmieniasz od razu.
- Podgląd edytora na kopiach: skill `podglad-edytora`.
