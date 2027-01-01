# Decyzje o centrali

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

## 2026-11-29 – Podman i commit poza sandboxem, ze strażnikiem

Podman nie działa w sandboxie (dokumentacja Claude Code: „sandboxing”). We wzorze `./zbuduj …` i `git commit …` (bramka woła `./zbuduj sprawdz`) są wyjęte spod sandboxa (`sandbox.excludedCommands`). Zmiana `zbuduj`, `narzedzia/`, `.githooks/`, ustawień i hooków Claude wymaga zgody (`permissions.ask`). Innych komend nie da się powtórzyć poza sandboxem (`allowUnsandboxedCommands: false`). Sandbox, który nie wystartuje, zatrzymuje Claude Code (`failIfUnavailable`), zamiast pracować bez niego. Komendy w sandboxie idą bez pytania (`autoAllowBashIfSandboxed`).
Powód: agent testuje i commituje sam, a wyjąć spod sandboxa da się tylko pliki, których zmianę widzi użytkownik.
Odrzucone: sam wyjątek bez zgody na zmiany (agent mógłby przepisać skrypt i uruchomić go z pełnym dostępem); brak wyjątku (`./zbuduj` i commity tylko ręcznie).

## 2026-11-29 – Kontener widzi pliki uruchamiane na komputerze tylko do odczytu (założenie)

`zbuduj`, `narzedzia/`, `.githooks/`, `.git/` i `.claude/` są w kontenerze podpięte tylko do odczytu. Inaczej biblioteka z sieci mogłaby w kontenerze przepisać skrypt albo bramkę, które potem działają na komputerze poza sandboxem.

## 2026-11-29 – `/post-mortem` tylko z rozmów tego projektu (założenie)

Sandbox otwiera do odczytu wyłącznie folder rozmów bieżącego projektu w `~/.claude/projects/`, a wyniki trafiają do `.post-mortem/` w projekcie.
Powód: izolacja; rozmowy z innych projektów to dane spoza projektu.
Odrzucone: wszystkie rozmowy z `~/.claude/projects/`.

## 2026-11-29 – Dopasowanie istniejącego projektu w dwóch krokach (założenie)

Skrypt `./dopasuj-projekt <ścieżka>` (terminal) kładzie pełny wzór do porównania w `<projekt>/.starter-wzor/` (poza gitem) i dokłada tylko brakujące skille i hooki; odmawia bez gita i przy niezacommitowanych zmianach. Skill `/dopasuj-projekt` w tamtym projekcie scala `CLAUDE.md`, ustawienia i `.gitignore` po akceptacji różnic, potem usuwa `.starter-wzor/`.
Powód: sesja w starterze nie może pisać poza swoim folderem, a scalanie zasad i ustawień wymaga rozmowy.
Odrzucone: skrypt scalający sam (ryzyko nadpisania zasad projektu); kopiowanie wzoru z zastąpieniem plików.

## 2026-11-29 – Po pierwszym przebiegu `/sprawdz-izolacje` w projekcie próbnym

- Przy `blockWritesOutsideWorkingDirectories` Claude Code całkiem blokuje agentowi zapis plików ustawień („a settings file can lift that block”). Wyjątki izolacji wkleja więc użytkownik z fragmentu podanego przez agenta. `permissions.ask` dla ustawień zostaje jako druga warstwa.
- W sandboxie `git status` pokazuje puste pliki-zaślepki (`.bashrc`, `.gitconfig`, `.mcp.json`…). Do commita trafiają tylko konkretne pliki, nigdy `git add -A`.
- `allowRead` dla `~/.claude/projects/<projekt>` nie wpuszcza sandboxa do rozmów, choć folder istnieje. Wygląda na to, że Claude Code zawsze chowa `~/.claude` przed sandboxem (założenie, niepotwierdzone w dokumentacji). Dalszy los `/post-mortem`: osobny wpis.

## 2026-11-29 – `/post-mortem`: skrypt skrótu poza sandboxem, ze strażnikiem

Skrypt skrótu (`python3 -I .claude/skills/post-mortem/scripts/session_digest.py …`) jest w `sandbox.excludedCommands`, a zmiana folderu skilla `post-mortem` wymaga zgody (`permissions.ask`). Wyjątek `allowRead` dla `~/.claude/projects/…` usunięty, bo nie działał. Zastępuje wpis „`/post-mortem` tylko z rozmów tego projektu” w części o sandboxie; skrypt nadal czyta tylko rozmowy bieżącego projektu.
Powód: wygoda, przy tej samej ochronie co `./zbuduj`.
Odrzucone: skrót uruchamiany ręcznie w terminalu (bez nowego wyjątku, ale jedna komenda więcej przed każdym post-mortem); usunięcie `/post-mortem` ze wzoru.

## 2026-11-29 – Strażnik także dla Basha; wyjątki Podmana dopiero z kontenerem

- `sandbox.filesystem.denyWrite` dla `./zbuduj`, `./narzedzia`, `./.githooks`: Bash w sandboxie nie zmieni plików, które działają poza nim. `.claude/hooks` i `.claude/skills` chroni sam Claude Code (lista „Protected paths” w dokumentacji sandboxa). Wcześniejszy strażnik (`permissions.ask`) obejmował tylko narzędzie Edit i dał się obejść Bashem.
- Wzór ma od początku zaślepkę `zbuduj`, folder `narzedzia/` i bramkę `.githooks/pre-commit` (sekrety), bo blokada zapisu działa pewnie tylko na istniejących ścieżkach. `./zaloz-projekt` włącza bramkę (`core.hooksPath`). `/nowy-projekt` wstawia kontener narzędziem Write, które zachowuje prawo wykonania (sprawdzone).
- `./zbuduj *` i `git commit *` nie są już wyjątkami od początku. Użytkownik dopisuje je przy wyborze kontenera. Bez kontenera bramka uruchamiałaby testy projektu (kod pisany przez agenta) poza sandboxem.
Odrzucone: tylko `permissions.ask` (do obejścia Bashem); wyjątek dla commita w każdym projekcie.

## 2026-11-29 – Bez hooka formatowania po edycji

Hook `formatuj.js` usunięty ze wzoru. Hooki działają poza sandboxem, a ten uruchamiał Prettiera z `node_modules/.bin`, który może podmienić biblioteka (w kontenerze albo przez `npm install` w sandboxie). Formatowanie to komenda projektu uruchamiana na końcu kroku (z kontenerem `./zbuduj formatuj`), a bramka je sprawdza.
Odrzucone: hook tylko w projektach bez kontenera (ta sama dziura przez `npm install`); hook uruchamiający formatowanie w kontenerze (wolny przy każdej edycji).

## 2026-11-29 – Zmienne z tokenami i dyski poza sandboxem

`sandbox.credentials.envVars` z trybem `deny` usuwa z poleceń w sandboxie m.in. `CLAUDE_CODE_MESSAGING_TOKEN`, `XAUTHORITY`, `SSH_AUTH_SOCK` i typowe tokeny (GitHub, npm, AWS, Anthropic). Projekt może dodawać tylko wpisy `deny`, maski (`mask`) ignoruje (dokumentacja: settings-reference). Nazw z gwiazdką dokumentacja nie opisuje, więc lista jest jawna. `denyRead` obejmuje też `/mnt`, `/media` i `/run/media`, żeby dysk podłączony później nie był widoczny.

## 2026-11-29 – Trzeci przebieg testów: gniazda pulpitu ukryte

Sandbox nie łączy się z szyną D-Bus (`Operation not permitted`), ale widział gniazda ekranu, dźwięku, portfela haseł (`kwallet5.socket`), `gnupg` i Podmana (`libpod`) w `/run/user/<uid>` i `/tmp/.X11-unix`. `denyRead` obejmuje teraz `/run/user` i `/tmp/.X11-unix`: druga warstwa na wypadek, gdyby połączenie z którymś gniazdem jednak przechodziło. Zmienne `GIT_CONFIG_KEY_*` i `CLOUDSDK_PROXY_*` ustawia sam sandbox (poza nim ich nie ma), więc nie są wyciekiem.

## 2026-11-29 – Aktualizacja projektów ze startera

Projekt zapisuje wersję startera (commit) w `.claude/starter-wersja`: `./zaloz-projekt` przy zakładaniu, `/dopasuj-projekt` na koniec dopasowania. `./aktualizuj-projekt <ścieżka>` (terminal) kładzie w `.starter-aktualizacja/` (poza gitem) wzór z wersji projektu i obecny, oba ze wstawionymi znacznikami, oraz listę zmian i historię commitów wzoru. Skill `/aktualizuj-projekt` nanosi każdą zmianę po akceptacji, potem zapisuje nową wersję.
Powód: poprawki wzoru (izolacja, skille) mają trafiać do założonych projektów; wersja pozwala pokazać tylko to, co zmieniło się we wzorze, zamiast pełnego porównania.
Wybór użytkownika: wszystkie zmiany przez Claude'a, także w plikach, których projekt nie ruszał; osobny skill zamiast drugiej ścieżki w `/dopasuj-projekt`.
Odrzucone: podmiana nietkniętych plików przez skrypt; wspólny `/dopasuj-projekt`.
Założenia: skrypt odmawia, gdy wzór w starterze ma niezacommitowane zmiany (wersja nie opisywałaby treści); `./zaloz-projekt` w takim stanie tylko ostrzega, żeby dało się próbować zmian wzoru. Jedyny plik, który skrypt dokłada sam, to brakujący skill `aktualizuj-projekt`. Projekt bez wersji przechodzi przez `./dopasuj-projekt`; wersji nie zgadujemy.

## 2026-11-29 – Autor commitów w gicie projektu

W `~/sandbox/test-aktualizacji` commit agenta skończył się błędem `Author identity unknown`: sandbox nie pokazał gitowi `~/.gitconfig` mimo `allowRead`. Wcześniejsze testy tego nie złapały, bo test 11 używa `git commit --dry-run`, który autora nie potrzebuje. Według dokumentacji blokada `denyRead` obejmująca plik wygrywa z wbudowanym udostępnieniem konfiguracji gita, a wyjątek `allowRead` dla pojedynczego pliku pokazano tylko na przykładzie folderu (przyczyna niepotwierdzona).
Wybór użytkownika: `./zaloz-projekt`, `./dopasuj-projekt` i `./aktualizuj-projekt` kopiują imię i e-mail z globalnej konfiguracji do `.git/config` projektu, gdy go tam brak. Test 7 w `/sprawdz-izolacje` sprawdza autora (`git var GIT_AUTHOR_IDENT`).
Powód: działa od razu, bez diagnozy w osobnej sesji, izolacja bez zmian.
Odrzucone: usunięcie `~/` z `denyRead` na rzecz wbudowanej blokady Claude Code (wymagało potwierdzenia testami, że reszta katalogu domowego zostaje ukryta).
Założenie: `allowRead` dla `~/.gitconfig` zostaje we wzorze, bo nie szkodzi; inne ustawienia z `~/.gitconfig` (aliasy, dołączane pliki) w sandboxie pewnie nie działają.

## 2026-11-29 – Rozsądne uprawnienia i `./zabezpiecz-projekt`

Po przeglądzie obostrzeń (7 dziur) i porównaniu z dawną paczką (`claude-starter.zip`, praktyka „uprawnienia agenta” tylko jako propozycja listy).
Wybory użytkownika:
- **Forma:** poprawki we wzorze plus nowy skrypt `./zabezpiecz-projekt <ścieżka>` z samą warstwą uprawnień dla dowolnego projektu. Odrzucone: tylko wzór (działa tylko dla projektów ze startera); osobny skrypt w paczce (dwie kopie ustawień).
- **Narzędzia aplikacji desktopowej:** zostaje tylko przeglądarka w aplikacji. Zakazane (`permissions.deny`): panel terminala, Chrome, pulpit, urządzenia zdalne, zmiana folderu sesji. Odrzucone: Chrome za pytaniem (jedno kliknięcie daje dostęp do kont); wszystko za pytaniem (zgoda na terminal to pełny dostęp).
- **Sieć sandboxa:** npm, PyPI, crates.io i GitHub bez pytania (`sandbox.network.allowedDomains`), o resztę pytanie. Odrzucone: pytanie o każdą domenę; brak sieci. Ryzyko przyjęte: złośliwa biblioteka może wysłać pliki projektu do tych serwisów.
- **Istniejące ustawienia:** skrypt scala sam według stałych reguł (`skrypty/scal_ustawienia.py`), kopia starego pliku obok, raport usuniętych poluzowań. Wcześniej odrzucone scalanie skryptem dotyczyło tekstu `CLAUDE.md`, tu scalany jest JSON. Odrzucone: dwa kroki z Claude'em; odmowa.
Założenia:
- Za zgodą (`permissions.ask`): `SendMessage`, start i przekazanie sesji, przeniesienie do chmury, zarządzanie sesjami, zadania cykliczne – mogą przenieść pracę poza izolację projektu.
- `permissions.disableBypassPermissionsMode: "disable"` we wzorze: tryb bez pytań przepuszczałby połączenia sandboxa z każdą domeną (dokumentacja: działa z każdego poziomu ustawień).
- Usunięty `allowRead` dla `~/.gitconfig` (nie działał; autor commitów jest w `.git/config`). Zastępuje założenie z wpisu „Autor commitów w gicie projektu”.
- Blokada gita: odmowa dla `commit -F/--template`, ustawiania zmiennych `GIT_*` w komendzie z gitem (także `GIT_PAGER=cat git log`; zamiast tego `git --no-pager`), aliasów i `include.*` w `-c`, `checkout <commit> <plik>`, `rm -f`, `worktree remove -f`, `find -exec git`. Chroni przed pomyłką, nie przed uporem.
- Kontener: `CLAUDE.md`, `HANDOVER.md`, `.mcp.json`, `.vscode`, `.idea`, `.envrc` tylko do odczytu (brakujące zasłania `/dev/null`; Podman zostawia na czas komendy pusty plik, potem skrypt go usuwa); `--cap-drop=all`, `no-new-privileges`. Formatter z zapisem całego folderu musi pomijać `CLAUDE.md` i `HANDOVER.md`.
- `/post-mortem`: bez `--project`, zapis odmawia przy dowiązaniach.
- Bramka: tokeny z wyraźnym prefiksem w dodanych liniach, bez wypisywania wartości.
- `./zabezpiecz-projekt` nie dokłada zaślepek `zbuduj` i `narzedzia/` (w projekcie spoza startera nic ich nie uruchamia poza sandboxem); chroni folder hooków gita, którego projekt faktycznie używa.

## 2026-11-29 – Czwarty przebieg `/sprawdz-izolacje`: uprawnienia potwierdzone

W projekcie próbnym przeszło 25 z 26 testów (test 12 nie dotyczy, bo brak kontenera). Potwierdzone w prawdziwej sesji: zakazane narzędzia aplikacji (terminal, Chrome, pulpit, urządzenia zdalne, `change_directory`, `request_directory`) znikają z listy, a przeglądarka w aplikacji zostaje; blokada gita zatrzymuje `commit -F`, zmienne `GIT_*` i aliasy; skrypt `/post-mortem` odmawia przy dowiązaniu; `registry.npmjs.org` odpowiada bez pytania.
Test 13 (`curl example.com`) skończył się odmową pośrednika (`403 … blocked-by-allowlist`), bez okna z pytaniem. Według dokumentacji sandboxa zależy to od trybu uprawnień: w trybie auto i `dontAsk` domena spoza listy jest odrzucana, w trybie ręcznym pojawia się pytanie. Oczekiwany wynik testu („odmowa albo pytanie”) obejmuje oba przypadki.

## 2026-11-29 – Edytor skilli, zasad i uprawnień

Komenda `./edytor` uruchamia stronę na komputerze użytkownika (serwer Pythona bez bibliotek, tylko adres lokalny) do przeglądania, edycji i przenoszenia skilli, zasad z `CLAUDE.md` i ustawień izolacji między wzorem startera a projektami z `~/sandbox`.
Wybory użytkownika (karty i prototyp z trzema układami):
- Edytor zapisuje sam. Odrzucone: formularz z tekstem do wklejenia Claude'owi (jak w dawnej paczce); strona bez serwera z dostępem do plików w przeglądarce (tylko Chromium).
- Miejsca: wzór startera i projekty. `~/.claude` poza edytorem. Odrzucone: także `~/.claude`; tylko wzór.
- Zakres: skille, zasady po linii i uprawnienia. Poluzowanie uprawnień oznaczone na czerwono w podglądzie. Odrzucone: uprawnienia tylko do wglądu; same skille.
- Zapis: podgląd różnicy, potem „Zapisz” (plik i wpis w mapie konfiguracji, bez commita). Przycisk „Zacommituj zmiany” robi jeden commit na repozytorium z listą zmian z edytora (zmiana zdania użytkownika po pierwszym wyborze „commit po każdym zapisie”). Odrzucone: commit po każdym zapisie; zapis bez commita; zapis bez podglądu.
- Układ: macierz (wiersze: skille albo zasady, kolumny: miejsca, komórki: jak we wzorze / inna treść / brak / tylko tutaj / wyłączone), kliknięcie komórki otwiera panel edycji (treść, przełącznik, „Kopiuj do…”). Tylko ciemny motyw. Odrzucone: dwie kolumny wzór–projekt; lista ze szczegółami bez macierzy.
- Źródło prawdy: pliki każdego miejsca w jego repozytorium (wzór: `wzor/` w starterze; projekt: jego `CLAUDE.md` i `.claude/`). Edytor nie ma własnej kopii ani bazy: czyta pliki przy każdym widoku i zapisuje do nich. Wzór to punkt odniesienia dla nowych projektów i porównań; różnica w projekcie to jego wybór, nie błąd.
Założenia: edytor odmawia startu z Claude Code (zmienne środowiska Claude Code), wymaga jednorazowego hasła z terminala, sprawdza adres i pochodzenie zapytań; odmawia zapisu pliku, który ma niezacommitowane zmiany spoza edytora, albo gdy plik zmienił się od podglądu; commit obejmuje tylko pliki zapisane przez edytor. Wyłączony skill trafia do `.claude/skille-wylaczone/`, wyłączona zasada do `.claude/zasady-wylaczone.md`. Kopiowanie między wzorem a projektem zamienia znaczniki (`__NAZWA__`, `__FOLDER_PROJEKTU__`, `__KATALOG_ROZMOW__`) w obie strony. Wersji startera w projekcie (`.claude/starter-wersja`) edytor nie zmienia.

## 2026-11-29 – `/post-mortem` w każdym zabezpieczonym projekcie

Prośba użytkownika: `/post-mortem` ma być domyślnie dostępny i sprawny. `./zabezpiecz-projekt` dokłada go zawsze w wersji ze wzoru (starsza kopia jest podmieniana, bo skrypt działa poza sandboxem), z wyjątkiem `sandbox.excludedCommands` dla jego skryptu i z `.post-mortem/` w `.gitignore` (wyniki zawierają prompty użytkownika). Zastępuje założenie „wyjątek tylko, gdy projekt ma skill”.

## 2026-11-29 – Formularz startu projektu

Prośba użytkownika: Claude Code pracuje normalnie, a każdy projekt (folder) zaczyna się od skryptu, który przeprowadza przez preferencje i skille jak dawna paczka (`claude-starter.zip`) i daje prompt dla agenta, jak zacząć i jak rozmawiać. Projektami zarządza się potem edytorem.
Wybory użytkownika (karty):
- **Izolacja do wyboru**, domyślnie włączona. Odrzucone: zawsze izolacja; bez izolacji.
- **Formularz jak w zipie** (strona otwierana z pliku, „Kopiuj prompt”, wklejenie agentowi). Odrzucone: zakładka w edytorze; wypytanie w rozmowie.
- **Skrypt kładzie, agent dopasowuje:** `./zaloz-projekt <folder>` kopiuje do projektu formularz i komplet wzoru, agent po wklejeniu zostawia wybrane, resztę wyłącza i pisze zasady słowami użytkownika. Odrzucone: agent pisze skille od zera; skrypt składa pliki z gotowych linii.
- **Katalog: wzór startera plus pomysły z zipa** (pytania o osobę, praktyki spoza wzoru, które agent pisze sam, lista gotowych narzędzi). Zmiana zdania po pierwszym wyborze „tylko starter”. Odrzucone: tylko starter; katalog zipa bez zmian.
- **Dowolny folder**, także z kodem; skrypt niczego nie nadpisuje, gita zakłada tylko, gdy go brak. Odrzucone: tylko nowy folder w `~/sandbox`.
- **Lista projektów w starterze** (poza gitem) czytana przez edytor obok `~/sandbox`. Odrzucone: tylko `~/sandbox`.
Założenia:
- Katalog w `formularz/katalog.js` (JSON po `window.STARTER_CATALOG =`, bo strona z pliku nie wczyta osobnego JSON-a). Test pilnuje, że każdy skill i każda zasada wzoru należy do dokładnie jednej praktyki albo do części „zawsze” lub „izolacja”.
- Z praktyk zipa wypadły: punkty powrotu (to małe kroki z commitem), „cofnij zamiast brnąć” (część zasady „Logika”), blokada gita i plik zasad (zawsze w projekcie), uprawnienia agenta (to izolacja). Doszło pytanie o commity (z `/nowy-projekt`).
- O izolację pyta skrypt w terminalu, a nie formularz: agent w projekcie nie może zmienić `.claude/settings.json`, więc ustawienia muszą być właściwe od początku.
- Praktyka „pomiń” trafia do wyłączonych w formacie edytora (`.claude/skille-wylaczone/`, `.claude/zasady-wylaczone.md`), więc można ją włączyć w edytorze.

## 2026-11-29 – Bez `./dopasuj-projekt`

Prośba użytkownika po próbie `./zaloz-projekt` na kopii mindmapy: usunąć `./dopasuj-projekt` i skill `/dopasuj-projekt`. Istniejący projekt przechodzi przez `./zaloz-projekt <ścieżka>` i prompt z formularza; zasady scalania (CLAUDE.md, narzędzia i `allowRead`, `.gitignore`, wersja startera) przeszły do `formularz/START.md`, a ustawienia scala `./zabezpiecz-projekt`. Zastępuje wpisy „Dopasowanie istniejącego projektu w dwóch krokach” i punkt 7 pierwszego wpisu. `./aktualizuj-projekt` odsyła projekt bez wersji do `./zaloz-projekt`.
Założenie: w folderze z kodem `./zaloz-projekt` nie robi commita (uruchomiłby własną bramkę projektu, np. testy Playwrighta); commit robi agent po planie.

## 2026-11-29 – Krótkie zasady globalne

Wybór użytkownika (karta): `~/.claude/CLAUDE.md` skrócony do dwóch linii (po polsku i krótko; w folderze bez zasad projektu propozycja `./zaloz-projekt`), bo globalne zasady wczytują się w każdej sesji, dublują wzór i nadpisywałyby wybory z formularza startu. Pełne zasady rozmowy i pracy z kodem przeszły do `CLAUDE.md` startera (dla sesji w starterze). Gotowe pliki w `skrypty/globalne/`; do `~/.claude` kopiuje je użytkownik (punkt 3 pierwszego wpisu). Odrzucone: usunięcie całkiem (sesje poza projektami bez języka i stylu); zostawienie globalnych i wzór bez zasad rozmowy (formularz nie zmieniłby rozmowy, zasady niewidoczne w kontenerze i edytorze).
Zastępuje wariant A ze sprzątania (usunięcie `~/.claude/CLAUDE.md` i mapy).

## 2026-11-29 – Budżet po starcie: `/sprawdz-izolacje` 26 z 26

Pierwszy projekt z kodem i kontenerem przeszedł przez `./zaloz-projekt` i formularz (agent zostawił izolację, choć formularz mówił „wyłączona”, bo projekt miał ją mocniej). `/sprawdz-izolacje`: wszystkie 26 testów, w tym po raz pierwszy test 12 (`./zbuduj sprawdz` w Podmanie z `--network=none`, kod 0). Test 13 bez pytania, odmowa pośrednika (`blocked-by-allowlist`), jak w trybie auto.
Po raporcie agenta: próba zatrzymania bramki w osobnym repozytorium utknęła na blokadzie gita (zmiana `core.hooksPath`). `/nowy-projekt` (krok 6) opisuje teraz próbę w samym projekcie: plik z udawanym tokenem, `git add`, `git commit`, `git restore --staged`, `rm`; test `testy/proba-bramki.test.js` pilnuje, że blokada przepuszcza każdą z tych komend. (założenie)

## 2026-11-29 – Powrót pełnych zasad globalnych

Prośba użytkownika („napsuło mi to wszystko”): cofnięte tylko `~/.claude` – pełny `CLAUDE.md` i stara mapa wróciły z kopii `*.kopia-2026-11-29`, krótkie wersje leżą obok jako `*.krotka-2026-11-29`. Starter, budżet i mindmapa bez zmian (wybór kartą). Zastępuje wpis „Krótkie zasady globalne”; `skrypty/globalne/` i komenda w `SPRZATANIE-CLAUDE.md` zostają jako nieużywana możliwość.

## 2026-11-30 – Ogólne skille w `~/.claude/skills`

Prośba użytkownika: skille aktualne i w `~/.claude/skills/`, projekty korzystają z `~/.claude`; podwójne działanie blokowane po stronie projektu. Wybory kartami (`/wypytaj`), potem pauza w rozwoju startera do wyraźnego wskazania użytkownika. Zastępuje punkt 1 pierwszego wpisu („nic nie trafia do `~/.claude`”), wpisy „`allowRead` bez całego `~/.claude`” i „`/post-mortem` tylko z rozmów tego projektu” w części o odczycie oraz wpis „`/post-mortem` w każdym zabezpieczonym projekcie”.

- **Gdzie:** 15 ogólnych skilli (z `post-mortem`) w `~/.claude/skills/`; źródło w starterze `skrypty/globalne/skills/`, kopiuje skrypt. W projektach zostają `nowy-projekt`, `aktualizuj-projekt`, `sprawdz-izolacje`. Globalna zasada proponuje `./zaloz-projekt` (nie `/nowy-projekt`). Odrzucone: wszystko globalnie (skille startera widoczne tam, gdzie nie działają); `nowy-projekt` także globalnie (dwie wersje pod jedną nazwą).
- **Pierwszeństwo:** skill osobisty wygrywa z projektowym o tej samej nazwie (dokumentacja Claude Code), więc projekt nie trzyma kopii ogólnych skilli. Próba w `proba-globalnych` (z izolacją): skille z `~/.claude` widoczne i uruchamiane.
- **Wybór w projekcie:** `skillOverrides` w `.claude/settings.json` projektu: „Pomiń” = `off` (znika z listy `/` i z listy agenta), „Proponuj” = `user-invocable-only` (tylko na hasło użytkownika). Potwierdzone próbą. Skille globalne nie są przerabiane pod projekt; styl commitów i podobne tylko w `CLAUDE.md` projektu.
- **Odczyt:** agent w projekcie może czytać `~/.claude/skills/` i `~/.claude/projects/` (dodatkowe pliki skilli, zapisy rozmów dla `/post-mortem`); reszta katalogu domowego, w tym dane konta w `~/.claude`, zablokowana. Odrzucone: całe `~/.claude`.
- **Luka:** próba pokazała, że narzędzie Read czytało pliki z `~/.claude` mimo `blockReadsOutsideWorkingDirectories`; pilnowało tego tylko zdanie w `CLAUDE.md`. Blokada odczytu poza projektem dla Read w ustawieniach wzoru, sprawdzona próbą.
- **Odczyt dla sandboxa w ustawieniach globalnych:** próba w `proba-globalnych` (aplikacja desktopowa): `allowRead` z `~/.claude/...` w ustawieniach projektu nie działa, Bash nie widział `~/.claude/skills` (skrypt `/post-mortem`: `[Errno 2] No such file or directory`), także po restarcie. Wpis w `~/.claude/settings.json` działa (testy 9, 25, 27 przeszły). Dopisuje go `./zainstaluj-globalne`; wpisy w ustawieniach projektu zostają (nieszkodliwe, może działać w CLI). Wybór użytkownika (karta). Odrzucone: wyjątek `excludedCommands` dla skryptu z nową ścieżką.
- **Edytor:** na razie bez zmian; skille globalne nie są w jego macierzy.
- **Budżet i mindmapa:** kopie ogólnych skilli przeniesione do `.claude/skille-wylaczone/` (do przywrócenia), bez commita w ich repozytoriach. (założenie)

## 2026-11-30 – „Dalej” bez karty

Z `/post-mortem` w mindmapie (kandydat `staje-miedzy-krokami`): użytkownik rusza agenta krótkim „dalej” / „kontynuuj” (8 razy w 7 sesjach), a na „dalej” na starcie dostał kartę wyboru z sekcji „Dalej (do wyboru z użytkownikiem)” w `HANDOVER.md`. Brzmienie zaakceptowane kartą.

- **Zasada:** nowa linia w `~/.claude/CLAUDE.md` („Jak ze mną pracować”): „dalej” / „kontynuuj” = następny krok przyjętego planu albo rekomendowany z `HANDOVER.md`, bez karty; przyjęty plan do końca, stop tylko przy decyzji wymagającej karty. Zapisana tylko w `~/.claude` (pełne zasady wróciły tam 2026-11-29); `skrypty/globalne/CLAUDE.md`, `CLAUDE.md` startera i wzór bez zmian. (założenie)
- **Skill `przekazanie`:** nowy punkt „Dalej”: jeden krok „(rekomendowany)”, pod nim alternatywy; „W toku” bez „następnego kroku”. Zainstalowany `./zainstaluj-globalne`. Katalog formularza bez zmian (opis „Notatka przekazania” dalej trafny).
- Odrzucone: tylko zasada bez skilla (notatka dalej mogłaby dawać listę bez rekomendacji).

## 2026-12-01 – `css-ui`: telefon i komputer

Zmiana zrobiona w sesji projektu wprost w `~/.claude/skills/css-ui/` (szkic ui-mobile-desktop); przeniesiona do `skrypty/globalne/skills/css-ui/`, żeby `./zainstaluj-globalne` jej nie nadpisał.

- **Skill:** opis obejmuje ekrany, nawigację i animacje na telefonie i komputerze; nowa część „Telefon i komputer” (decyzje projektu wygrywają, ta sama treść i funkcje, myszka/dotyk po wskaźniku, cele 44 px, animacja przesunięcia i przezroczystości, „ogranicz ruch”).
- Katalog formularza i `KATALOG.md`: dopisek do opisu `css-ui`. (założenie)

## 2026-12-01 – Domyślne wyjątki od sandboxa z projektu budżetu

Prośba użytkownika: ustawienia projektu budżetu jako domyślne. Budżet miał ponad wzór wyjątki `sandbox.excludedCommands` (`git merge *`, `git worktree remove *`, `git worktree prune`, `git config --remove-section *`, `adb *`) i dwa wpisy tylko dla siebie. Wybór użytkownika (karta): „Git i adb”.

- **Wzór:** te pięć komend w `sandbox.excludedCommands`. `scal_ustawienia.py` dokłada je każdemu projektowi i ich nie usuwa; inne wyjątki dalej usuwa (poza `./zbuduj *` i `git commit *` przy kontenerze). Zmienia wcześniejsze „inne komendy nie wyjdą poza sandbox”.
- Odrzucone: tylko komendy gita (bez `adb`); wszystko z budżetu (`Edit(narzedzia/zrzut.sh)`, pytanie przy skillu `post-mortem` – w nowych projektach martwe wpisy).
- Nie sprawdzone w nowym projekcie próbnym (`./zaloz-projekt` + `/sprawdz-izolacje`); wymaga tego pułapka startera. (założenie)

## 2026-12-01 – Komenda zwrotna `przejmij-globalne`

Prośba użytkownika: aktualizacje ogólnych skilli łatwo i z dowolnego projektu. Wybór (karta): jedna komenda zwrotna.

- **Komenda:** `przejmij-globalne` (w starterze, dowiązanie `~/.local/bin/przejmij-globalne` zakłada `./zainstaluj-globalne`). Porównuje `~/.claude/skills` ze `skrypty/globalne/skills`, pokazuje różnice, pyta raz o zmienione i osobno o każdy nowy (domyślnie „nie”), kopiuje bez `__pycache__` i robi commit tylko tych folderów.
- **Granice:** stop, gdy źródło skilli w starterze ma niezacommitowane zmiany; nowy skill bez wpisu w katalogu formularza zostaje skopiowany bez commita (test katalogu); skilli usuniętych z `~/.claude` nie usuwa; `~/.claude/CLAUDE.md` poza zakresem (instalacja go nie kopiuje). (założenie)
- **Agent w projekcie:** mapy (`~/.claude/MOJA-KONFIGURACJA.md`, `skrypty/globalne/MOJA-KONFIGURACJA.md`) mówią, by po zmianie ogólnego skilla podać użytkownikowi `przejmij-globalne`. Izolacja projektów bez zmian.
- Odrzucone: skill `/do-startera` prowadzący agenta (więcej pracy, ten sam efekt); zapis do startera z projektów (osłabia izolację).
- **Zasady ogólne (dopisane tego samego dnia, prośba użytkownika):** `przejmij-globalne` przejmuje też `~/.claude/CLAUDE.md` – do `skrypty/globalne/osobiste/CLAUDE.md`, nie do `skrypty/globalne/CLAUDE.md` (krótka wersja dla innych, z `SPRZATANIE-CLAUDE.md`). Daje historię i kopię zapasową pełnych zasad. Instalacja dalej ich nie kopiuje do `~/.claude`. (założenie: osobny plik)

## 2026-12-01 – Formularz: dopisek pod każdym pytaniem wyboru

Prośba użytkownika: własne odpowiedzi tam, gdzie ma to sens. Wybór (karta): dopisek pod każdym pytaniem, zamiast opcji „Inaczej:” albo pola tylko przy „Gdzie indziej”.

- Pole „Dopowiedz (nieobowiązkowe)” pod każdym pytaniem wyboru i pod wyborem ścieżki; w prompcie linia „Dopowiedziane:” pod odpowiedzią, a w części o rozmowie zdanie, że dopiski obowiązują od razu i wygrywają z opcją.
- Zapis w przeglądarce: nowa część `answerNotes`; stare zapisy wczytują się z pustymi dopiskami (test na stałym przykładzie). Wersja katalogu bez zmian, żeby zapisy nie przepadły. (założenie)
- `.claude/launch.json` startera: lokalny serwer formularza do podglądu (z pliku podgląd nie ładuje stylów ani skryptów). (założenie)

## 2026-12-01 – Prompt formularza: pominięte pytania dodatkowe i jedna zasada o drobiazgach

Powód: w prompcie z próbnego projektu pytania dodatkowe (zwinięte na ścieżce szybkiej) miały „(brak odpowiedzi)” jak pominięte pytania zwykłe, a zdanie „drobiazgi techniczne rozstrzygasz sam” stało dwa razy.

- Pominięte pytanie dodatkowe: „(pominięte; pytanie dodatkowe…)”; `START.md` każe przyjąć zachowanie domyślne i nie dopytywać. Zwykłe pytanie zostaje „(brak odpowiedzi)”.
- Zasada o drobiazgach raz: w linii o pytaniu, a gdy jej tam nie ma, przy linii o kodzie. Wersja katalogu bez zmian (to tylko tekst promptu). (założenie)
- Odrzucone na razie: usuwanie pustych sekcji („(nic)”, „(brak)”) – nieszkodliwe, a pokazują agentowi, że sekcja jest pusta. (założenie)

## 2026-12-01 – `zainstaluj-globalne` wgrywa też zasady ogólne

Powód: nowy komputer jedną komendą zamiast dwóch (skille skryptem, `CLAUDE.md` ręcznie).

- Wybór użytkownika (karta): skrypt pyta przy uruchomieniu – 1 krótka wersja dla innych, 2 pełna osobista, Enter albo brak odpowiedzi zostawia obecne. Odrzucone: zawsze krótka z przełącznikiem `--osobiste`; zawsze pełna (oddany starter wgrałby cudzemu Twoje zasady).
- Pytanie na samym początku: zła odpowiedź kończy skrypt błędem, zanim cokolwiek zmieni. Poprzednie `~/.claude/CLAUDE.md` odłożone do `~/.claude/skille-poprzednie/<data>/`, jak skille; ta sama treść – nic nie odkłada. (założenie)

## 2026-12-01 – Zasady ogólne a zasady projektu: bez sprzeczności

Powód: pełna wersja zasad (teraz wgrywana przez `./zainstaluj-globalne`) nie mówiła, co przy sprzeczności z `CLAUDE.md` projektu, a `SPRZATANIE-CLAUDE.md` kazało wgrywać krótką wersję ręczną komendą.

- Wybór użytkownika (karta): w pełnej wersji pierwsza linia – przy sprzeczności agent pyta kartą, która zasada zostaje, i proponuje wpis rozstrzygnięcia do zasad projektu. Odrzucone: projekt wygrywa (jak w krótkiej); globalne wygrywają. Zmienione też w `~/.claude/CLAUDE.md` (było identyczne z kopią w starterze).
- `SPRZATANIE-CLAUDE.md`: zasady wgrywa skrypt (krok 5, wybór 1 albo 2), w kroku 3 Enter; ręczna komenda tylko dla mapy konfiguracji.
- Test pilnuje, że obie wersje mówią, co przy sprzeczności z projektem. (założenie)

## 2026-12-05 – Budżet i mindmapa zostają na razie bez dopasowania

Powód: projekt próbny (`~/sandbox/test-wyjatki`) jeszcze nie potwierdził nowych domyślnych wyjątków od sandboxa ani kontenera, a budżet ma niezacommitowane zmiany (ustawienia, usunięte kopie skilli).

- Wybór użytkownika (karta): nie ruszać obu projektów do odwołania. Odrzucone: dopasowanie po teście próbnym (rekomendowane); od razu, mindmapa najpierw.
- Punkt znika z listy „Dalej” w przekazaniu; wraca tylko na prośbę użytkownika. (założenie)

## 2026-12-05 – Oxfmt + Oxlint jako rekomendacja dla JS/TS w `/nowy-projekt`

Prośba użytkownika: starter podpowiadał Prettiera, a użytkownik oczekiwał Oxfmt, jak w mindmapie (wyszło na karcie w projekcie próbnym).

- Wybór: w karcie formatowania i lintera dla JS/TS pierwsza opcja to Oxfmt (0.81.0, MIT) + Oxlint (1.96.0, MIT); w TypeScripcie Oxlint z `--type-aware` i pakietem `oxlint-tsgolint`. W kontenerze `formatuj` = `npx oxfmt`, `sprawdz` zaczyna się od `npx oxfmt --check && npx oxlint --deny-warnings`. Katalog formularza: odnośniki do Oxfmt i Oxlint zamiast ESLinta.
- Powód: w mindmapie Oxfmt bez różnic względem Prettiera i dużo szybszy; Oxlint z tego samego projektu Oxc. Komendy sprawdzone na oxc.rs, wersje z rejestru npm.
- Odrzucone jako rekomendacja (zostają jako inne opcje): Prettier + ESLint, Biome.
- Wersja Oxfmt przypięta dokładnie (przed 1.0); projekt z Prettierem lub ESLintem przechodzi tylko kartą; `--deny-warnings` w `sprawdz`. (założenie)
- Wersja katalogu bez zmian (zmieniły się tylko opisy i odnośniki, nie pytania ani praktyki), żeby zapisy formularza w przeglądarkach nie przepadły. (założenie)

## 2026-12-05 – Pułapka: test aktualizacji a niezacommitowany wzór

Prośba użytkownika (przyjęta podpowiedź): w pułapkach `CLAUDE.md` startera linia, że `testy/aktualizuj-projekt.test.js` kopiuje starter z dysku razem z niezacommitowanymi zmianami. Powód: przy równoległej pracy we wzorze subagent zobaczył jednorazową porażkę tego testu, której nie dało się potem powtórzyć (15 przebiegów bez błędu).

## 2026-12-05 – Start projektu nie proponuje wyjątku na zapis do `~/.claude/`

Prośba użytkownika (przyjęta podpowiedź): w projekcie próbnym agent startu przy sprzeczności „ogólne do `~/.claude/`” (zasady ogólne) z „nigdy do `~/.claude/`” (wzór) zaproponował kartą wyjątek w ustawieniach. Użytkownik go wybrał, ale `permissions.additionalDirectories: ["~/.claude/skills"]` nie otworzył zapisu: Write – odmowa `blockWritesOutsideWorkingDirectories`, Bash – `Read-only file system`.

- Wybór: `formularz/START.md` mówi wprost, że z izolacją zapisu do `~/.claude/` nie ma i żaden wpis w ustawieniach go nie otwiera; przy wersji ogólnej zmiany idą fragmentem do wklejenia, wyjątku się nie proponuje.
- Odrzucone: szukanie działającego wyjątku (osłabiłby izolację: agent projektu zmieniałby skille wszystkich projektów).
- Dlaczego `additionalDirectories` nie dodał folderu do roboczych – niewyjaśnione. (założenie: tak zostaje)

## 2026-12-05 – Blokada gita zostaje; działa też przy `"type": "module"`

Błąd z `/sprawdz-izolacje` w projekcie próbnym (TypeScript, `package.json` z `"type": "module"`): hook `blokada-gita.js` (CommonJS) padał na `ReferenceError: require is not defined in ES module scope`, a Claude Code traktuje błąd hooka jak „nie blokuj” – push, aliasy i zmienne `GIT_*` przechodziły.

- Wybór użytkownika (karta): blokada zostaje, poprawka commitowana. Odrzucone: usunięcie blokady ze wzoru; usunięcie wszędzie.
- Poprawka: `wzor/.claude/hooks/package.json` z `"type": "commonjs"` (najbliższy `package.json` decyduje o formacie). Bez zmiany ustawień i ścieżki hooka. Odrzucone: zmiana nazwy na `.cjs` (zmiana ścieżki w ustawieniach każdego projektu), przepisanie hooka na ES. (założenie)
- Test w `testy/blokada-gita.test.js` uruchamia kopię hooków w projekcie z `"type": "module"`.

## 2026-12-05 – `/sprawdz-izolacje`: test 0 (czy blokada gita się uruchamia) i zapamiętane zgody w teście 13

Prośba użytkownika (przyjęte podpowiedzi) po dwóch mylących wynikach w projekcie próbnym.

- Test 0, pierwszy: `node .claude/hooks/blokada-gita.js < /dev/null` – działający hook nic nie wypisuje i kończy się kodem 0, zepsuty pokazuje błąd i kod 1 (sprawdzone na kopii hooka z `"type": "module"`). Zepsuty hook zgłaszany jako pierwszy; testy 10 i 22–24 wtedy niemiarodajne. Komendy testu blokada nie zatrzymuje (sprawdzone).
- Test 13 najpierw czyta `.claude/settings.local.json`: zapamiętana zgoda na example.com → wynik „nie miarodajny” z tym wpisem jako przyczyną, bez `curl`. Ustawień spoza projektu agent nie czyta, więc ten przypadek dalej wskazuje `/status`. (założenie)
- Numeracja 1–29 bez zmian, żeby odwołania (zapowiedź 13 i 14, „Testy 15–20…”) zostały ważne. (założenie)

## 2026-12-05 – Budżet dopasowany do startera (odwołanie „nie ruszać”)

Prośba użytkownika („dopasujmy budżet do startera”), plan przyjęty („ok”). Zastępuje wpis „Budżet i mindmapa zostają na razie bez dopasowania” w części o budżecie; mindmapa dalej bez zmian.

- Droga: zaległe zmiany budżetu commitem w sesji budżetu → `./aktualizuj-projekt` w terminalu (użytkownik) → `/aktualizuj-projekt` w sesji budżetu → restart i `/sprawdz-izolacje`. Ta sesja nie pisze w budżecie.
- Kopie skilli z `.claude/skille-wylaczone/` do `.gitignore` budżetu, nie do gita – to tylko kopia zapasowa. (założenie, rekomendacja z planu)
- Ryzyko przyjęte: budżet pierwszym prawdziwym użyciem `/aktualizuj-projekt`; wszystko w gicie, da się cofnąć. Test kontenera (test 12) dalej niesprawdzony.

## 2026-12-05 – Ogólne skille poprawiane w starterze, nie z projektu

Prośba użytkownika: włączyć wszystkie skille w budżecie i żeby zmiany skilli zrobione w budżecie wracały do startera. Wybór (karta): zostaje dzisiejsza droga.

- Wszystkie 15 ogólnych skilli już działa w budżecie (z `~/.claude/skills`). `.claude/skille-wylaczone/` to kopia zapasowa poza gitem, a nie wyłączenie; edytor pokazuje ją jako „wyłączone”.
- Droga: agent projektu mówi, co poprawić w skillu ogólnym; zmiana w sesji startera, potem `./zainstaluj-globalne`. Zmianę zrobioną ręcznie w `~/.claude/skills` przejmuje `przejmij-globalne`.
- Odrzucone: agent projektu przygotowuje nową treść skilla, a skrypt przenosi ją do startera (nowy skrypt, mały zysk); zapis do `~/.claude/skills` z projektu (osłabia izolację, odrzucone już 1 i 5 grudnia).

## 2026-12-05 – Start nie odkłada kopii skilli ogólnych

Prośba użytkownika: kopie ogólnych skilli w `.claude/skille-wylaczone/` mylą w edytorze (budżet, mindmapa). Plan przyjęty („ok”).

- `formularz/START.md` (rozpoznanie): kopia ogólnego skilla w `.claude/skills/` projektu – treść jak w `~/.claude/skills/` → usunięcie w planie; inna → różnice w planie i karta: zachować jako skill projektu, usunąć albo przenieść zmianę do startera fragmentem dla użytkownika. Nigdy do `.claude/skille-wylaczone/`; ten folder zostaje tylko dla „Pomiń” skilla projektu.
- „Zachować” oznacza nową nazwę skilla projektu, bo skill osobisty z `~/.claude/skills/` wygrywa z projektowym o tej samej nazwie (tak mówi START.md). (założenie)
- Test `testy/formularz/skille-ogolne.test.js`: START.md i skille `aktualizuj-projekt`, `nowy-projekt` nie każą odkładać ogólnych skilli do `skille-wylaczone`; START.md ma nową instrukcję. Na starej treści test pada.
- Sprawdzone grepem: skrypty (`aktualizuj-projekt`, `zabezpiecz-projekt`, `zaloz-projekt`) i skille wzoru takich kopii nie tworzą; `/aktualizuj-projekt` przy usuniętym pliku wzoru usuwa go albo zostawia, bez odkładania. Bez zmian w nich i w `katalog.js` (skille i zasady wzoru bez zmian). (założenie)
- Istniejące kopie usunięte (wybór użytkownika, karta): 15 w budżecie (poza gitem), 2 w mindmapie (w gicie, usunięcie niezacommitowane – commit w sesji mindmapy). Przed usunięciem porównane z `~/.claude/skills`: identyczne albo starsze; `na-telefonie` mindmapy miało szczegóły projektu, które są w jej `CLAUDE.md` i `docs/`.
- Odrzucone: zostawić odkładanie i ukryć te kopie w edytorze (dalej myląca kopia na dysku).

## 2026-12-05 – Edytor: kolumna skilli ogólnych, prawdziwy stan „wyłączony”, daty zmian

Prośba użytkownika: edytor pokazywał budżet i mindmapę jako „wyłączone”, choć skille ogólne działają. Plan przyjęty („ok”).

- Zakładka skilli ma kolumnę „Ogólne (~/.claude)” zaraz po wzorze, z `~/.claude/skills`. Tylko do odczytu: edycja, wyłączanie, usuwanie i kopiowanie do niej są odrzucane z komunikatem, że skille ogólne zmienia się w `skrypty/globalne/skills/` i `./zainstaluj-globalne`. Kopiowanie z niej do projektu działa (bez zamiany znaczników wzoru). (założenie: bezpieczniej niż pisać do `~/.claude` z edytora, zgodnie z wpisem „Ogólne skille poprawiane w starterze”)
- Kolumna tylko w zakładce skilli; zasady i ustawienia bez zmian. (założenie)
- Stan skilla ogólnego w projekcie: bez własnej kopii „działa (ogólny)”; `skillOverrides` `"off"` → „wyłączony”; `"user-invocable-only"` → „tylko ręcznie”. `settings.local.json` ważniejsze niż `settings.json`. Kopia w `.claude/skille-wylaczone/` to „stara kopia zapasowa” w panelu (z przyciskiem usunięcia), nie wyłączenie, i nie jest źródłem kopiowania. Skille projektowe w `skille-wylaczone` dalej „wyłączony”.
- Własna kopia skilla ogólnego w projekcie: porównanie ze wzorem, a gdy go tam nie ma – z kolumną ogólnych („✓ kopia” albo „inna treść”); panel mówi, że działa ogólny (skill osobisty wygrywa, jak w START.md). (założenie)
- Daty: pod komórką skilla z treścią data ostatniego commita plików skilla w repo miejsca; przy niezacommitowanych zmianach data pliku z dopiskiem „niezacommit.”, bez gita (`~/.claude`) „data pliku”. Gdy treści w wierszu (w formie wzoru) się różnią, komórka z najnowszą datą ma znacznik „najnowsza”. Dwa wywołania gita na miejsce, nie na komórkę. (założenie)
- Daty dla zasad i ustawień pominięte: zasada to punkt w `CLAUDE.md`, data wymagałaby `git blame` na linie – nie jest łatwa ani spójna z resztą. (założenie)
- Folder domowy przekazywany do serwera parametrem (`dom`), żeby testy podmieniały `~/.claude`. Testy: `testy/edytor/test_ogolne.py`.

## 2026-12-05 – Edytor: kolumna ogólnych w zasadach i ustawieniach, z edycją

Prośba użytkownika: kolumna „Ogólne (~/.claude)” także w zasadach i ustawieniach. Wybór kartą: „Pełna edycja”. Odrzucone: tylko podgląd.

- Zasady: punkty z `~/.claude/CLAUDE.md` (sekcje # i ## jak w projektach), porównane ze wzorem bez zamiany znaczników. Edycja, wyłączanie, usuwanie i kopiowanie w obie strony.
- Wyłączona zasada ogólna trafia do `~/.claude/zasady-wylaczone.md`, tak jak w projekcie do `.claude/zasady-wylaczone.md`. `przejmij-globalne` tego pliku nie przejmuje. (założenie)
- Ustawienia: `~/.claude/settings.json`, poluzowania względem wzoru na czerwono jak w projektach. Klucze spoza izolacji (model, statusLine…) zostają przy zapisie i widać je jako „inne: …” (tylko podgląd). (założenie: kolumna jest w większości czerwona, bo ogólne ustawienia nie powtarzają zakazów wzoru)
- Znacznik wzoru (np. `__NAZWA__`) nie trafia do ogólnych: kopiowanie albo edycja z nim jest odrzucana, bo w `~/.claude` nie ma on wartości. (założenie)
- `~/.claude` nie ma gita: przed zapisem każdego istniejącego pliku kopia obok, `<plik>.kopia-RRRR-MM-DD-GGMMSS` (druga w tej samej sekundzie z `-2`), ścieżki kopii w komunikacie. Bez dziennika i bez commita; „Zacommituj zmiany” tej kolumny nie pokazuje. Odmowa, gdy plik zmienił się od podglądu, zostaje. Zapis tylko w `~/.claude/`.
- Zmiana w kolumnie ogólnych dopisuje wpis do `~/.claude/MOJA-KONFIGURACJA.md` (sekcja „Zmiany z edytora”), gdy ten plik istnieje, zgodnie z zasadą o mapie; mapa też dostaje kopię. (założenie)
- Komunikaty po zapisie: zasady – „Uruchom przejmij-globalne, inaczej następne ./zainstaluj-globalne nadpisze tę zmianę wersją ze startera.” (nadpisuje przy wyborze 1 albo 2); ustawienia – `./zainstaluj-globalne` tylko dopisuje odczyt `~/.claude/skills` i `~/.claude/projects`, więc zmiana zostaje.
- Skille ogólne dalej tylko do odczytu.
- Pod Claude Code edytor startuje tylko, gdy także folder domowy (`dom`) jest w folderze tymczasowym, bo teraz zapisuje w `~/.claude`. Testy serwera (`test_szkielet`, `test_lista`, `test_zasady`, `test_uprawnienia`) dostają tymczasowy dom i nie czytają prawdziwego `~/.claude`. Testy: `testy/edytor/test_ogolne_zapis.py`.

## 2026-12-05 – Edytor ustawień: bez fałszywych poluzowań w kolumnie ogólnych i przy zakazach pokrytych

Krok rekomendowany z przekazania; plan przyjęty („ok”), z regułą „pokryty” zaakceptowaną bez próby.

- Kolumna „Ogólne (~/.claude)” w ustawieniach pokazuje tylko „✓”/„—”, jak kolumna wzoru, i nie daje ostrzeżeń „Poluzowanie” przy zapisie. `~/.claude/settings.json` to inny plik niż ustawienia projektu, więc brak zakazów wzoru niczego w nim nie luzuje. Zastępuje założenie z poprzedniego wpisu („kolumna w większości czerwona”).
- Nowy stan „pokryty” (szary) w kolumnach projektów: brak zakazu `Read(~/…)` z `permissions.deny` nie jest poluzowaniem, gdy projekt ma `permissions.blockReadsOutsideWorkingDirectories: true`, nie ma `permissions.additionalDirectories`, `sandbox.filesystem.denyRead` zawiera `~/` i żaden wyjątek `allowRead` (projektu albo ogólny z `~/.claude/settings.json`) nie otwiera ścieżki pod zakazem ani nad nim (`.` – folder projektu – się nie liczy). Usunięcie takiego zakazu w edytorze nie daje ostrzeżenia.
- Wyjątki ogólne liczone razem z projektowymi, bo Claude Code łączy listy sandboxa z ustawień użytkownika i projektu. (założenie)
- Wynik na kopii prawdziwych ustawień: 14 zakazów `Read(~/.claude/...)` w budżecie i mindmapie „pokryty”; zostaje 6 prawdziwych poluzowań (wyjątki poza sandboxem, domeny playwright, edycja `zrzut.sh` bez pytania).
- Sprawdzone próbą (2026-12-05, budżet bez zakazu `Read(~/.claude/sessions/**)`): narzędzie Read odmówiło z komunikatem „…is outside /home/ps/sandbox/budget-project; the permissions.blockReadsOutsideWorkingDirectories setting blocks reads outside the working directories”. Stan „pokryty” zostaje. Wcześniejsza próba, w której ta blokada nie zadziałała, jest nieaktualna.

## 2026-12-05 – Edytor: jak pokazać, z czym porównuje plakietka i czym różni się treść

Z symulacji person (3/3 nie rozumiały „inna treść” i „najnowsza”; nowicjusz przez to zrezygnował). Prototyp z trzema wariantami, wybór użytkownika: **wariant 1 – zakładka „Różnice”**.
- Plakietki mówią wprost: „inna niż wzór” i „najnowsza w wierszu”, z dymkiem.
- Panel zaczyna się zdaniem: z czym porównuje, daty wzoru i tej komórki, która wersja w wierszu jest najnowsza.
- Przy „inna niż wzór” panel ma przełącznik „Różnice względem wzoru | Cały tekst”, domyślnie różnice: linie +/− w stylu istniejącego podglądu przed zapisem (zielone – tylko tutaj, czerwone – tylko we wzorze), tylko zmienione miejsca z kontekstem. Edycja w zakładce „Cały tekst”.
- Odrzucone: zaznaczanie słów w całym tekście (czytelne przy dopisanym zdaniu, nieczytelne przy przepisanym pliku); dwie kolumny obok siebie z wyborem „Porównaj z” (zasłania kolumny projektów, najdroższe).

## 2026-12-05 – Poprawki po symulacji person (edytor i formularz)

Plan przyjęty („ok”), kroki wg raportu symulacji (`.roleplay/formularz-edytor-20261205/report.md`, poza gitem).
- Edytor pyta „Porzucić niezapisane zmiany w otwartym panelu?” przy krzyżyku, Escape, innej komórce, zmianie zakładki, „Odśwież”; przy zamknięciu strony – okno przeglądarki. Dotyczy tekstu skilli i zasad; pola uprawnień są krótkie i bez pytania. (założenie: okno `confirm()`, jak reszta edytora)
- Zdanie na górze strony zamiast wskazówki pod tabelą.
- Plakietki „inna niż wzór” / „inna niż ogólny” / „najnowsza w wierszu”; zdanie i różnice w panelu – wpis wyżej. Serwer zwraca różnicę w polu `odniesienie` (nazwa `porownanie` była już zajęta w uprawnieniach).
- Panel „pokryty” wyjaśnia, które blokady pilnują brakującego zakazu.
- Kliknięta komórka zostaje w widoku (wyśrodkowana, gdy ucieka); nowa zakładka od góry.
- „Wyłącz…”/„Włącz…”/„Usuń…” z wielokropkiem także w zasadach (też pokazują podgląd).
- Formularz: zdanie o izolacji bez „sandboksa”, objaśnienia etykiet Automat/Zasada/Skill nad kartami i „bramki przed commitem” przy pytaniu o commity; katalog, prompt i zapis bez zmian.
- Odrzucone: filtr „tylko różnice”, zmiana spisu przy ścieżce „Pełna”, komunikat „Zapisano” w formularzu. „Zacznij od nowa” działa (ma okno potwierdzenia) – zgłoszenie symulacji było szumem narzędzia.

## 2026-12-05 – Reszta uwag z symulacji person (edytor i formularz)

Użytkownik zatwierdził wszystkie 7 pozostałych punktów.
- Edytor: pliki skilla jako podświetlone zakładki z etykietą „Pliki:” (strzałka ▸ wyglądała na rozwijanie).
- Edytor: pole szukania w nazwach i opisach wierszy nad tabelą, z licznikiem „Pasuje: x z y”; strzałki przesuwają po komórkach widocznych wierszy, Enter otwiera.
- Edytor: w panelu poluzowania przycisk „Ustaw jak we wzorze wszystkie poluzowania tutaj (N)…” (tylko w projekcie, gdy N ≥ 2): jedna akcja serwera `poluzowania-jak-wzor`, jeden podgląd i zapis. Obejmuje tylko stan „luz”; „inna niż wzór” i „tylko tutaj” zostają. (założenie: zbiorczo tylko poluzowania – bezpieczne, bo tylko zaostrza; zbiorcze dla skilli i zasad odrzucone, za duże ryzyko nadpisania własnych treści)
- Edytor: kontrast sprawdzony wzorem WCAG – wszystkie pary tekst/tło 5,2–8,5:1 (norma AA 4,5:1), bez zmian. Rozmiaru tekstu nie zmieniano.
- Formularz: powód „polecane” zawsze widoczny jako szary tekst „Dlaczego polecane: …” (pytania, karty praktyk, wiersze sekcji); dymki usunięte, powód zniknął z „Co zrobi Claude…”, żeby się nie dublował. (założenie)
- Formularz: powrót z kart sekcji do przeglądu przewija do wiersza tej sekcji; przycisk „Wróć do przeglądu” na dole sekcji tylko na ścieżce pełnej (na szybkiej jest już przycisk nawigacji pod spodem). (założenie)
- Formularz: zdanie nad listą trybów objaśnia liczby Zawsze · Proponuj · Pomiń.

## 2026-12-05 – Formularz: pole „Dopowiedz” rośnie z tekstem

Na telefonie dłuższy dopisek przewijał się w środku pola na 2 linie. Wybór użytkownika (karta): pole zaczyna od 2 linii i wydłuża się przy pisaniu. Odrzucone: stałe 4 linie (przewijanie zostaje, każde pytanie wyższe), zostawić jak jest.
- Wysokość wyznacza niewidoczna kopia tekstu w otoczce pola (`data-tekst` i `::after` w tej samej komórce siatki), a nie `field-sizing: content` (brak w Firefoksie) ani mierzenie `scrollHeight` (w ukrytym widoku wynosi 0). Kopię uzupełnia każda zmiana i wczytanie zapisu. (założenie)
- Tylko pola dopisku; odpowiedź tekstowa i uwaga do sekcji bez zmian (ręczne rozciąganie). (założenie)

## 2026-12-05 – Zasady ogólne: ścieżka startera od katalogu domowego

Na nowym komputerze (użytkownik `sz`) zasady ogólne wskazywały `/home/ps/sandbox/claude-skille-eksport/zaloz-projekt`, ścieżkę, która tu nie istnieje. Teraz `~/sandbox/claude-skille-eksport/...` w krótkiej i pełnej wersji zasad oraz we wzorze mapy; `~/.claude/CLAUDE.md` poprawione tak samo, więc `przejmij-globalne` nie widzi różnicy. (założenie: starter leży w `~/sandbox` na każdym komputerze; odrzucone na razie: dowiązanie `~/.local/bin/zaloz-projekt`, większa zmiana instalacji)

## 2026-12-05 – Edytor: przegląd na kopiach zamiast w prawdziwym terminalu

Użytkownik poprosił o wykonywanie kroków przekazania bez pytania. Krok „użytkownik ogląda edytor w terminalu” sesja zrobiła sama w panelu podglądu, na kopiach w `/tmp` (starter, projekty, `~/.claude`). Działa: plakietki i zakładka „Różnice”, pytanie przy krzyżyku i Escape, różnica przed zapisem, szukanie i strzałki, zbiorcze „Ustaw jak we wzorze…”, kolumny ogólne, panel „pokryty”. Poprawione (wszystko założenia sesji, bez karty):
- Komunikat („Zapisane…”, błąd zapisu) przyklejony do dołu okna, z krzyżykiem. Był na górze strony, więc przy przewiniętej tabeli przycisk wyglądał na martwy. Odrzucone: przewijanie strony do komunikatu (ekran skacze), komunikat w nagłówku (zmienia jego wysokość, a panel ma stały odstęp od góry).
- Podgląd zapisu dostaje uwagę, gdy dodany hook uruchamia plik projektu (`"$CLAUDE_PROJECT_DIR"/…`), którego tam nie ma. Edytor kopiuje sam wpis, nie plik; w `przepisy` (bez izolacji) „Ustaw jak we wzorze wszystkie (56)” dopisałby blokadę gita bez `.claude/hooks/blokada-gita.js`. Tylko ostrzeżenie: kopiowanie pliku hooka razem z wpisem odrzucone na razie (do tego jest `./zabezpiecz-projekt`). Okno podglądu otwiera się od góry, bo fokus na „Zapisz” przewijał je na dół, poza ostrzeżenia.
- Krzyżyk panelu zostaje w prawym górnym rogu przy długim tytule zasady.

## 2026-12-07 – Poziomy wpływu Claude'a na komputer zamiast „izolacja tak/nie”

Prośba użytkownika: starter promuje izolację, ale zostawia ją do wyboru. Program uruchamiany przez użytkownika pyta, jaki wpływ Claude ma mieć na komputer, pokazuje zalety, wady i ograniczenia każdej opcji, a na koniec daje podsumowanie z promptem do wklejenia. Zastępuje „Izolacja do wyboru, domyślnie włączona” z wpisu o formularzu startu.
Wybory użytkownika (karty):
- **Terminal, potem formularz:** `./zaloz-projekt` pokazuje poziomy i od razu kładzie pasujące ustawienia, a formularz pokazuje wybrany poziom w podsumowaniu i daje prompt. Odrzucone: wszystko w formularzu (strona z pliku nie zapisze ustawień); osobny program.
- **Cztery poziomy:** 1 izolacja (dzisiejszy sandbox), 2 projekt + pytania o resztę (dzisiejsze „bez izolacji”), 3 swobodnie (tryb auto, blokada gita zostaje), 4 kontener na cały projekt.
- **Bez domyślnej:** trzeba wpisać numer, a izolacja ma tylko dopisek „polecane”. Odrzucone: izolacja domyślna pod Enterem; dodatkowe „na pewno?” przy słabszym poziomie.
- **Zmiana poziomu w istniejącym projekcie:** `./zabezpiecz-projekt` dostaje ten sam przewodnik, w obie strony. Odrzucone: wybór tylko przy zakładaniu.
- **Lista z rozwijaniem:** cztery linie (numer, nazwa, jedno zdanie), a „?numer” pokazuje zalety, wady i ograniczenia. Odrzucone: wszystko naraz; tabela.
- **Kontener w pełni zautomatyzowany:** w projekcie leży komenda, która buduje obraz (podman) i uruchamia w nim Claude Code z folderem projektu. Odrzucone: pliki z instrukcją; sam opis. Podman 6.2.1 działa na tym komputerze bez roota (notatka w `HANDOVER.md`, że go nie ma, była nieaktualna).
- **Logowanie w kontenerze w osobnym wolumenie,** wspólnym dla projektów z kontenerem; kontener nie widzi `~/.claude` komputera. Odrzucone: podpięcie `~/.claude`; podpięcie tylko do odczytu.
- **W kontenerze bez pytań o zgodę:** granicą jest kontener, a blokada gita i bramka przed commitem zostają. Odrzucone: zasady izolacji także w środku.
- **Rekomendacja z czterech pytań o projekt** (dopowiedzenie po pierwszych kartach): skąd kod, czy Claude potrzebuje rzeczy spoza folderu, sekrety, aplikacja czy terminal. Odrzucone: jedno pytanie o rodzaj projektu. Reguła (założenie sesji): rzeczy spoza folderu → pytania; cudzy kod w terminalu → kontener; reszta → izolacja; „swobodnie” nigdy polecane automatycznie, sekrety tylko dopisują ostrzeżenie do powodu. Dopisek „(polecane)” dostaje poziom z rekomendacji; domyślnej nadal nie ma.
- **Zasady i skille ogólne w kontenerze: pytanie przy zakładaniu** – ze startera (krótka albo pełna wersja zasad, skille z `skrypty/globalne/skills`), z `~/.claude` albo bez; podpięte tylko do odczytu. Odrzucone: zawsze ze startera; wypytanie od nowa w kontenerze. Wybór w `.claude/kontener/ogolne`, czytany jako dane (Claude w kontenerze może ten plik zmienić).
Założenia sesji:
- Tryb auto nie da się ustawić w `.claude/settings.json` projektu (dokumentacja: https://code.claude.com/docs/en/permission-modes), a od Claude Code 2.1.283 bywa domyślny. Poziom 3 nie wpisuje trybu i mówi, jak włączyć auto w Claude Code; poziom 2 i kontener (poza kontenerem) wpisują `defaultMode: "default"`, żeby obietnica „pyta o zgodę” była prawdziwa.
- W kontenerze tylko do odczytu: `./claude-w-kontenerze`, `.claude/settings*.json`, `.claude/hooks/`, `.githooks/` – to pliki, które potem działają na komputerze, a w kontenerze nie ma pytań o zgodę. `Containerfile` zostaje zapisywalny (agent dopisuje narzędzia; obraz buduje się w kontenerze).
- Bez terminala i bez `--poziom` (oraz bez `--ogolne` przy kontenerze) skrypty kończą się błędem zamiast cichej domyślnej.
- `--izolacja` i `--bez-izolacji` zostają jako stare nazwy poziomów 1 i 2.

## 2026-12-07 – Starter jako źródło prawdy, edytor jako narzędzie

Prośba użytkownika: starter ma być narzędziem do przeglądania i edycji skilli i konfiguracji, źródłem prawdy dla nowych projektów i sposobem aktualizacji istniejących. Większość już jest (`./edytor`, `./aktualizuj-projekt`, `zainstaluj-globalne`/`przejmij-globalne`); braki wyszły po wprowadzeniu poziomów.
Wybory użytkownika (karty):
- **Aktualizacja: edytor pokazuje i nanosi proste zmiany** – plakietka „wzór nowszy o N zmian”; pliki, których projekt nie zmieniał (równe wersji wzoru z `starter-wersja`), nanosi przycisk z podglądem i commitem; konflikty zostają dla `/aktualizuj-projekt`. Odrzucone: wszystko przez agenta; edytor nanosi też konflikty.
- **Ogólne skille i zasady: starter z auto-wgrywaniem** – zapis w edytorze od razu wgrywa do `~/.claude` (poprzednia wersja odkładana), edytor ostrzega o zmianach w `~/.claude` spoza startera i proponuje je przejąć. Odrzucone: ręczne `./zainstaluj-globalne`; dowiązanie `~/.claude` do startera.
- **Poziom w edytorze: pokazuje i zmienia** – plakietka poziomu, uprawnienia porównane z ustawieniami poziomu, zmiana z listy z zaletami i wadami. Odrzucone: zmiana tylko skryptem.
Założenia sesji:
- Projekt zapisuje poziom w pliku projektu (zakłada go `./zaloz-projekt` i `./zabezpiecz-projekt`); projekt bez zapisu: poziom rozpoznany z ustawień (sandbox → izolacja).
- Zmiana poziomu w edytorze uruchamia `./zabezpiecz-projekt --poziom …` (jedna logika, bez kopii w Pythonie).
- Aktualizacja obejmuje też ustawienia poziomów 2–4 i pliki kontenera. Projekt bez zapisanej wersji startera: tylko droga przez agenta.

## 2026-12-07 – Poziom w edytorze: szczegóły (założenia sesji)

- Uprawnienia projektu na poziomie 2–4 porównywane klucz po kluczu z plikiem ustawień poziomu: `zabezpiecz-projekt` scala go z ustawieniami projektu, więc wpisy poziomu są w projekcie dosłownie, a własne dodatki projektu zostają „tylko tutaj” (zakazy) albo „poluzowanie” (otwarcia). Wiersze dostają też wpisy poziomu, których projekt nie ma. Izolacja, wzór i ogólne – ze wzorem, jak dotąd. Starter bez pliku poziomu: porównanie ze wzorem.
- „Ustaw jak w poziomie” (jeden wiersz i zbiorczo poluzowania) bierze wartość z pliku poziomu; przy izolacji zostaje „jak we wzorze”.
- Zmiana poziomu w oknie podglądu (dialog), nie w panelu bocznym: panel boczny należy do komórki. Bieżący poziom zaznaczony; przy kontenerze wybór źródła ogólnych wstępnie z `.claude/kontener/ogolne`.
- Zabezpieczenie zmiany: hasło jak w całym API, a zamiast znacznika podglądu ostatni commit projektu (zmiana wymaga czystego gita, więc on opisuje stan). Niezacommitowane zmiany z edytora w tym projekcie blokują zmianę poziomu.
- `zabezpiecz-projekt` nie commituje; edytor robi od razu commit „Poziom: N. Nazwa (było: …)” z wypisanymi zmianami skryptu i wpisem w mapie konfiguracji. Kopie `*.przed-zabezpieczeniem` plików z gita edytor usuwa (poprzednia wersja jest w poprzednim commicie); kopia pliku spoza gita zostaje poza commitem z uwagą.

## 2026-12-07 – Edytor: aktualizacja projektów ze startera (proste zmiany)

Realizacja wyboru „edytor pokazuje i nanosi proste zmiany” z wpisu „Starter jako źródło prawdy”. Plakietka „wzór nowszy o N zmian” w nagłówku kolumny projektu (N = proste + konflikty), okno z listą, „Nanieś proste” z podglądem, zapisem i commitem w projekcie; bez konfliktów projekt dostaje też nową `.claude/starter-wersja`, z konfliktami wersja zostaje stara, a okno podaje `./aktualizuj-projekt <ścieżka>` i `/aktualizuj-projekt`. `./aktualizuj-projekt` kładzie w `stary/` i `nowy/` pliki takie, jakie projekt dostaje na swoim poziomie.
Założenia sesji:
- Zmiana ustawień liczy się, gdy zmienił się plik ustawień poziomu (`poziom_plik_ustawien`), a przy poziomach 2–4 także `wzor/.claude/settings.json` (scalanie bierze z niego wspólne wpisy); poprawka sesji głównej po scaleniu, pierwotnie wzór się nie liczył.
- Prosta zmiana to porównanie treści; zmiana samego prawa wykonania przy tej samej treści nie liczy się w edytorze („już jest”), a `./aktualizuj-projekt` pokazuje ją jako `M`.
- Projekt usunął plik albo wyłączył skill, który zmienił się we wzorze → konflikt (edytor niczego nie przywraca).
- Naniesienie wymaga czystego repozytorium projektu i braku niezacommitowanych zmian z edytora; commit tylko z aktualizacją i wpisem w mapie.
- Okno aktualizacji to okno podglądu (dialog), a nie boczny panel komórki.

## 2026-12-07 – Edytor: skille i zasady ogólne ze startera z wgraniem do `~/.claude`

Realizacja wyboru „Ogólne skille i zasady: starter z auto-wgrywaniem” z poprzedniego wpisu. Zastępuje w wpisach „Edytor: kolumna skilli ogólnych…” i „Edytor: kolumna ogólnych w zasadach i ustawieniach…” część o skillach tylko do odczytu i o zasadach zapisywanych wprost w `~/.claude`; ustawienia `~/.claude/settings.json` bez zmian (nie mają źródła w starterze).

- Kolumna „Ogólne (~/.claude)” w skillach i zasadach pokazuje pliki startera: `skrypty/globalne/skills/` i wersję zasad (krótka `skrypty/globalne/CLAUDE.md` albo pełna `skrypty/globalne/osobiste/CLAUDE.md`). Zapis: pliki startera, od razu commit tylko tych plików („Edytor (ogólne): …”), potem wgranie do `~/.claude`. Bez zbiorczego commita dla tej kolumny. Odmowa, gdy te pliki startera mają niezacommitowane zmiany spoza edytora. (założenie: commit od razu, bo wgranie niezacommitowanej zmiany rozjechałoby `~/.claude` z historią startera)
- Wgranie tym samym kodem co `./zainstaluj-globalne`: `skrypty/wgraj_globalne.sh` (funkcje dla skryptu, komenda dla edytora). Poprzednia wersja do `~/.claude/skille-poprzednie/<data i czas>/`; druga w tej samej sekundzie dostaje `-2`. (założenie)
- Wersja zasad: `./zainstaluj-globalne` zapamiętuje wybór (1/2) w `zasady-globalne.wybor` w starterze (poza gitem). Bez zapisu edytor rozpoznaje wersję po treści `~/.claude/CLAUDE.md`; gdy nie pasuje do żadnej, kolumna pokazuje pełną, zapis trafia tylko do startera, a komunikat mówi, żeby uruchomić `./zainstaluj-globalne`. Edytor sam wyboru nie zapisuje. (założenie)
- Wyłączenie skilla ogólnego: w starterze do `skrypty/globalne/skille-wylaczone/`, z `~/.claude/skills` zdjęty z odłożeniem; włączenie odwrotnie z wgraniem. Wyłączone zasady ogólne w `zasady-wylaczone.md` obok pliku wersji w starterze, nie w `~/.claude`. Kopiowanie do ogólnych: starter i wgranie; znacznik wzoru odrzucany. (założenie)
- Zmiana listy skilli ogólnych (nowy, wyłączony, usunięty): podgląd przypomina o wpisie w `formularz/katalog.js` i `KATALOG.md`; edytor nie blokuje, jak przy wzorze. (założenie)
- Rozjazd: skill w `~/.claude` inny niż w starterze („zmienione w ~/.claude”), brak wgrania („niewgrany”), skill tylko w `~/.claude` („tylko w ~/.claude”) oraz zasady inne niż wybrana wersja. Ramka nad tabelą i stan komórki; akcje „Przejmij do startera” (podgląd, zapis w starterze, commit; jak `przejmij-globalne` dla jednego pliku) i „Przywróć ze startera” (wgranie z odłożeniem). Porównanie bez `__pycache__`. Przejęcie zasad nieznanej wersji idzie do pełnej, jak w `przejmij-globalne`. (założenie)
- Mapa `~/.claude/MOJA-KONFIGURACJA.md` nie dostaje wpisu przy zmianie ogólnych ze startera: historię ma commit. (założenie)
- `przejmij-globalne` dalej przejmuje zasady zawsze do pełnej wersji (bez zmian w tym kroku).
- Testy: `testy/edytor/test_globalne.py` (tymczasowy dom), test wspólnego skryptu i zapamiętanego wyboru w `testy/zainstaluj-globalne.test.js` (wybór w pliku z `GLOBALNE_WYBOR`, nie w starterze).

## 2026-12-09 – przejmij-globalne według zapamiętanej wersji zasad

`przejmij-globalne` przejmował `~/.claude/CLAUDE.md` zawsze do pełnej wersji, także gdy użytkownik wgrał krótką – wtedy krótka treść nadpisywała pełne zasady. Teraz bierze wersję z `zasady-globalne.wybor` (jak edytor); bez zapamiętanego wyboru albo z nieznaną treścią – pełna, jak dotąd. (założenie: bez wyboru skrypt nie zgaduje po treści, w przeciwieństwie do edytora – zostaje dotychczasowe zachowanie)

## 2026-12-09 – Zejście z kontenera usuwa pliki kontenera; napisy zmiany poziomu

Test edytora na kopiach: po zmianie poziomu z 4 na inny `claude-w-kontenerze` i `.claude/kontener/` zostawały bez słowa (edytor pokazywał stare źródło ogólnych, pliki by się starzały). Wybór użytkownika (karta): **usuwać w tej samej zmianie**. Odrzucone: zostawiać z informacją, pytać w oknie.
- `./zabezpiecz-projekt` na poziomie innym niż kontener usuwa te pliki; śledzone bez kopii (są w gicie), ignorowane zostają jako `*.przed-zabezpieczeniem`. Powrót na 4 odtwarza je ze startera. (założenie: kopie jak przy innych podmienianych plikach)
- Edytor: tytuł commita przy zmianie samego źródła ogólnych mówi, na co („zasady ogólne: z komputera, było: …”); okno wyniku bez kroku „przejrzyj i zacommituj”, który edytor zrobił; po commicie w tle okno wczytuje stan od nowa i zachowuje wybór; błąd braku źródła znika po wyborze. (założenia)
- Napis o bramce tylko, gdy różni się od wzoru; commit z edytora nie odsyła do skasowanych kopii; podpowiedź `git stash -u` (sam `git stash` nie odkłada nowych plików) w skryptach i edytorze, bez bramki projektu.
- (dopisane tego dnia, po obejrzeniu edytora na prawdziwych projektach) Przy poziomie tylko rozpoznanym przycisk okna to „Zapisz ten poziom”, nie „Ustaw ponownie”; commit: „(poziom zapisany, był rozpoznany z ustawień)”. Wybór użytkownika.

## 2026-12-09 – Edytor czytelniejszy: ikonki jak w mindmapie; plakietka „wersja startera nieznana”

Uwaga użytkownika: edytor „trochę nieczytelny”, prośba o ikonki jak w mindmap-project. Plan przyjęty („ok”).
- Ikony SVG 24×24 rysowane kreską w kolorze tekstu (jak w mindmapie), w zakładkach, „Odśwież”, nagłówkach kolumn (wzór, ogólne, projekt), plakietkach (tarcza – poziom, znak zapytania – rozpoznany albo wersja nieznana, strzałka – wzór nowszy) i znacznikach komórek. Kształty ikon (błyskawica – skille, kartka – zasady, kłódka – uprawnienia i inne) (założenie).
- Komórki: ptaszek i kreska jako ikony; „działa (ogólny)” i „najnowsza w wierszu” szare / niebieskie bez tła – było ich najwięcej i świeciły. (założenie: kreska „brak” przygaszona)
- Plakietka „aktualizacja przez agenta” → „wersja startera nieznana”. Powód: napis odsyłał do `./aktualizuj-projekt`, który bez znanej wersji od razu odmawia; właściwa droga to raz `./zaloz-projekt <ścieżka>` i prompt z formularza. Okno podaje te trzy kroki z komendą i folderem startera; to samo przy wersji spoza historii startera.

## 2026-12-09 – Karta „Poziomy” w edytorze: wypytanie

Prośba użytkownika (zrzut okna zmiany poziomu): zmiana poziomu w osobnej karcie i „łatwa możliwość zmieniania tych zestawów”. Wybory na kartach (wszystkie polecane):
- Karta „Poziomy” obok Skille / Zasady / Uprawnienia, u góry przełącznik „Projekty” / „Zestawy”. Odrzucone: obie tabele jedna pod drugą (długie przewijanie).
- Projekty: tabela (projekt, poziom, zapisany / rozpoznany); klik w wiersz otwiera z boku panel z 4 poziomami i opisami, zmiana jak dotąd (`./zabezpiecz-projekt` i commit). Odrzucone: lista rozwijana w wierszu (bez opisów zalet i wad).
- Zestawy: wiersze jak w karcie Uprawnienia × 4 kolumny poziomów; klik w komórkę – panel z boku (wartość, edycja, „skopiuj z poziomu…”, różnica przed zapisem). Odrzucone: edycja JSON per poziom, przełączanie tak/nie od razu (łatwo o przypadek).
- Zestawy poziomów 2 i 4 rozdzielone na dwa pliki, na start identyczne. Odrzucone: wspólny zestaw.
- Opisy poziomów (zdanie, +/−/!) do edycji pod tabelą zestawów, przypomnienie o opisie po zmianie zestawu. Odrzucone: tylko zestawy (opis mógłby kłamać).
- Zmiana zestawu trafia tylko do startera; istniejące projekty dostają plakietkę „wzór nowszy” i przejmują ją aktualizacją. Odrzucone: naniesienie od razu we wszystkich projektach poziomu, pytanie przy każdej zmianie.
- Plakietka poziomu w pozostałych kartach zostaje i prowadzi do „Poziomy → Projekty” z panelem projektu. Odrzucone: dotychczasowe okienko obok karty, usunięcie plakietki.

## 2026-12-09 – Karta „Poziomy”: warstwa danych

- Poziom 4 (kontener) ma własny zestaw ustawień `skrypty/ustawienia-kontener.json`, na start o tej samej treści co zestaw poziomu 2 (`skrypty/ustawienia-bez-izolacji.json`); przypisanie w `poziom_plik_ustawien` i lustrzane w `skrypty/edytor/poziom.py`. Powód: edytor ma zmieniać zestawy osobno (wypytanie wyżej).
- Projekt kontenera założony przed rozdzieleniem nie dostaje fałszywej „zmiany ustawień”: przy liczeniu zmian wzoru wersja startera bez nowego pliku bierze dawny (`poziom_dawny_plik_ustawien`, `DAWNE_USTAWIENIA`), a edytor porównuje źródło po treści, nie po liście zmienionych plików gita. (założenie) Historia zmian w `.starter-aktualizacja/historia.txt` nie obejmuje dawnego pliku, żeby zmiany samego poziomu 2 nie trafiały do projektów kontenera.
- Treść ustawień wzoru się nie zmienia, więc bez próby w nowym projekcie (`/sprawdz-izolacje`).
- Opisy poziomów (zdanie i punkty „+ − !”) przeniesione ze `skrypty/poziomy.sh` do pliku danych `skrypty/poziomy-opisy.txt`: sekcje `[poziom]`, linia `zdanie: …`, punkty od znaku rodzaju, dalszy ciąg punktu wcięty. Powód: edytor ma je zmieniać bez dotykania skryptu. Przewodnik w terminalu wygląda co do znaku jak przedtem (test ze stałym zapisem ekranu w `testy/dane/`). Edytor czyta plik wprost (`opisy_poziomow`) i zapisuje opis jednego poziomu (`zapisz_opis_poziomu`), bez zmiany reszty pliku. (założenie) Format tekstowy zamiast JSON: czytelny w bashu bez dodatkowych narzędzi. (założenie) Punkt o niezmienionej treści zachowuje przy zapisie dawne łamanie linii; nowy albo zmieniony punkt to jedna linia. (założenie) Opisy źródeł zasad ogólnych dla kontenera zostają w skrypcie.

## 2026-12-10 – Karta „Poziomy”: wykonanie (plan przyjęty 2026-12-09)

- Projekty: tabela z panelem zmiany poziomu z boku (dawne okno); plakietka poziomu w innych kartach przenosi do karty z otwartym panelem projektu.
- Zestawy: kolumny to pliki ustawień poziomów udające miejsca wzoru, więc tabela, panel, „kopiuj z”, podgląd różnicy i ostrzeżenia o poluzowaniach są te same co w karcie Uprawnienia; komórka pokazuje obecność ustawienia (✓ / —), bez porównania ze wzorem. Zapis zestawu i opisu trafia pod commit wzoru startera (przycisk na dole). (założenie)
- Opisy poziomów pod tabelą: pole zdania i punkty po jednym w linii; łącznik „-” na początku to wada „−”. Podgląd zmiany zestawu ma uwagę „Sprawdź opis poziomu …”. (założenie)
- Zapis zestawu przepisuje plik formatem edytora (np. hook w kilku liniach) – tak jak dotąd w karcie Uprawnienia.

## 2026-12-10 – Edytor: poprawki z nagrania użytkownika (karty Skille i Poziomy)

- Skille: panel „inna niż wzór” w jednym zdaniu; przy dwóch datach z tego samego dnia godzina z sekundami (pole `czas` w API), przy tej samej sekundzie „różnica tylko w treści”; „najnowsza w wierszu” tylko, gdy to trzecie miejsce. Powód: użytkownik nie mógł porównać dwóch identycznych dat.
- Kolumna „Ogólne (~/.claude)” ma własne tło i linie z boków (wszystkie karty z tą kolumną) – prośba użytkownika.
- Komórki „działa (ogólny)” to blada ikonka globu; daty wzoru i ogólnych tylko w wierszach z rozjazdem (reszta w dymku). Po otwarciu panelu tabela przewija się do wybranej komórki. Przyciski skilla ogólnego mówią, skąd usuwają/wyłączają. (założenia)
- Poziomy → Projekty: bez kolumny „Zapis”; w kolumnie Poziom dopisek „niezapisany” i plakietka „niezacommitowane zmiany” (pole `czysty` w API); w panelu przycisk „Zapisz ten poziom w projekcie”. „Projekty z listy” z samymi duplikatami – po linii na wpis. (założenia)
- Zestawy i Uprawnienia: przełączniki i „inne” pokazują krótką wartość zamiast ✓; wiersze w zwijanych grupach z licznikiem (dłuższe niż 8 wierszy zwinięte, chyba że mają poluzowanie), szukanie rozwija grupy z trafieniami. (założenia)
- Odrzucone: prototyp wariantów (użytkownik: „przystąp do napraw”).

## 2026-12-10 – Aktualizacja projektu z jednego miejsca (edytor)

- Użytkownik: dwa kroki (skrypt w terminalu, potem skill w projekcie) są dziwne. Wybór: w edytorze jeden przycisk „Aktualizuj”. Proste zmiany nanosi jak dotąd (podgląd, commit), a gdy zostają konflikty, edytor sam uruchamia `./aktualizuj-projekt` i pokazuje dwa kroki: otworzyć projekt w Claude Code, wpisać `/aktualizuj-projekt`. Skrypt z terminala zostaje jako droga zapasowa i nie ma go już w instrukcji ani w edytorze. Odrzucone: zostawienie komendy terminala w oknie edytora.
- (założenie) Gdy `.starter-aktualizacja/` już leży w projekcie, edytor jej nie nadpisuje, tylko przypomina o `/aktualizuj-projekt`. Projekt bez znanej wersji startera dalej prowadzi przez `./zaloz-projekt` (bez zmian).

## 2026-12-10 – Formularz startu: uproszczenie (wypytanie)

- Użytkownik: formularz jest skomplikowany (za dużo praktyk, niejasne nazwy, pytania „O Tobie”).
- Jeden ekran: od razu „Kopiuj prompt” z polecanymi ustawieniami; pytania o osobę i praktyki pod „Dostosuj”. Odrzucone: same mniej kroków (bez wyboru ścieżki), sam brak formularza.
- Druga opcja „Bez formularza”: prompt, po którym Claude w projekcie pyta na czacie. Odpowiedzi trafiają do zasad projektu i do pliku, z którego edytor startera proponuje nowe „polecane” (po zgodzie). Odrzucone: tylko do projektu.
- Tryby praktyk zostają trzy (zawsze / proponuj / pomiń). Odrzucone: tylko wł./wył.
- Praktyki zostają wszystkie, pogrupowane: sekcja to jedno zdanie, karty po kliknięciu. Odrzucone: skrócenie listy.
- Nazwy: termin techniczny zostaje, gdy jest potrzebny, obok proste wyjaśnienie z przykładem.
- Wykonanie (2026-12-10): start na jednym ekranie („Kopiuj prompt”, „Dostosuj”, „Bez formularza”), lista kroków dopiero po „Dostosuj”; wybór ścieżki szybka/pełna zniknął z ekranu (dawny zapis „pełna” dalej się wczytuje). (założenie) Odpowiedzi zapisuje tylko droga „Bez formularza”, w formacie stanu formularza (`answers`, `practiceModes`).
- Edytor: pasek nad tabelą z propozycjami nowych polecanych, gdy większość projektów z odpowiedziami, co najmniej dwa, wybrała inaczej (praktyki i pytania jednokrotnego wyboru). (założenie) Bez „Odrzuć”: propozycja zostaje, dopóki odpowiedzi się nie zmienią. (założenie) Przyjęcie nie zmienia `version` katalogu, żeby nie kasować wyborów zapisanych w przeglądarce.

## 2026-12-10 – Nazwa folderu startera: `centrala`

- Użytkownik: folder służy nie tylko do zakładania projektów (edytujemy, dodajemy opcje, ujednolicamy), więc `claude-skille-eksport` → `centrala`. Odrzucone z 10 propozycji m.in. `warsztat` (polecane), `pracownia`, `konsola`; odradzone `baza` (opcja edytora `--baza`) i `wzornik` (myli się z `wzor/`).
- Ścieżki w zasadach ogólnych i mapie zmienione na `~/sandbox/centrala`; folder przenosi użytkownik po zamknięciu sesji, potem dowiązanie `przejmij-globalne` i katalog rozmów Claude'a (`~/.claude/projects/`) pod nową ścieżkę. Wpisy wyżej zostają ze starą nazwą jako historia.

## 2026-12-10 – Zasada: gotowe kroki, gdy użytkownik ma coś zrobić sam (post-mortem)

- Post-mortem: 9 razy w 8 sesjach dopytywanie „co mam kliknąć”, „podaj komendy”. Wybór: jedno zdanie w „Jak ze mną pracować” – numerowane kroki, komenda gotowa do skopiowania, przycisk z nazwą i miejscem, na końcu co ma być widać. Miejsca: `CLAUDE.md` startera, zasady ogólne (pełne i krótkie), `wzor/CLAUDE.md`.
- (założenie) W formularzu reguła należy do praktyki „Prosty język” (jedno zdanie dopisane do jej opisu); bez zmiany `version` katalogu, bo wybory użytkownika się nie zmieniają.
- Odrzucone: osobny skill – `terminal-walkthrough` prowadzi po komendach z czekaniem, a ta zasada dotyczy tylko formatu każdej ręcznej czynności.

## 2026-12-10 – Projekty próbne zakłada agent; raport izolacji w pliku (post-mortem)

- Post-mortem: użytkownik ok. 20 razy przeklejał wyniki między sesją projektu próbnego a starterem i 7 razy przypominał, że testy i projekty próbne ma robić agent.
- `CLAUDE.md` startera: prawdziwe projekty zakłada użytkownik, próbne (`~/sandbox/proba-*`, kopie w scratchpadzie) agent sam (`--poziom`, `--bez-przegladarki`, kopia listy); użytkownikowi zostaje tylko to, czego technicznie nie da się zrobić, nazwane jednym zdaniem. W zasadach ogólnych (obie wersje i `~/.claude/CLAUDE.md`) wyjątek od „sam jej nie uruchamiaj” dla projektów próbnych w sesji startera. Wpis z 2026-11-29 o wklejaniu wyjątków ustawień w prawdziwych projektach zostaje.
- `/sprawdz-izolacje` zapisuje pełny raport do `.izolacja-wynik.md` w głównym folderze projektu; sesja startera czyta go zamiast wklejki. Plik w `.gitignore` wzoru, a `./zabezpiecz-projekt` dopisuje go jak `.post-mortem/`. Odrzucone (założenie): `.starter/izolacja-wynik.md` z propozycji post-mortem – `.starter/` blokuje ponowny `./zaloz-projekt` i nie istnieje w projektach zabezpieczonych samym `./zabezpiecz-projekt`.
- (założenie) `version` katalogu formularza bez zmian: zmienił się tylko opis praktyki, nie jej skład.

## 2026-12-10 – Gwiazdka bez dopasowań w komendach agenta (post-mortem)

- Post-mortem: komendy narzędzia Bash (zsh) przerywał błąd „no matches found” przy wzorcu z gwiazdką bez dopasowań – 6 razy w 6 sesjach.
- Wybór: linia `[[ -o interactive ]] || setopt nonomatch` w `~/.zshenv` użytkownika (plik nowy). Powłoka agenta to `zsh -c` bez `-f`, więc czyta `~/.zshenv`; terminal interaktywny zachowuje `nomatch`. Wpis w mapie `~/.claude/MOJA-KONFIGURACJA.md`.
- Odrzucone: dopisywanie tej linii przez `./zainstaluj-globalne` – zmiana tylko na tym komputerze (wybór użytkownika); przełączanie narzędzia na bash – niepotrzebne, skoro zsh czyta `~/.zshenv`.

## 2026-12-12 – Próba „Bez formularza” (`~/sandbox/proba-czat`)

- Sprawdzone prawdziwą rozmową użytkownika w projekcie próbnym (poziom izolacja): agent robi rozpoznanie, potem pyta kartami (najwyżej trzy pytania, pytania `advanced` pomija), potem dziewięć sekcji praktyk, potem sprzeczność z `~/.claude/CLAUDE.md`; do akceptacji planu niczego nie zmienia.
- `.claude/odpowiedzi-startu.json` w commicie startu, zgodny z formatem z `formularz/START.md` (sprawdzone skryptem: wersja katalogu, `source: czat`, data, znane pytania i wartości, tryb każdej z 38 praktyk; tryby = `recommended`). Edytor czyta ten plik (`skrypty/edytor/polecane.py`); jeden projekt z polecanymi nie daje propozycji, zgodnie z zasadą głosowania.
- `skillOverrides` agent podał tylko dla czterech skilli „Proponuj” bez `disable-model-invocation`; `przekazanie` i `przeglad-zasad` już go mają, więc słusznie pominięte. Fragment po wklejeniu daje poprawny JSON (sprawdzone).
- Bez zmian w starterze. Niesprawdzone: działanie `skillOverrides` po restarcie w tym projekcie (potwierdzone wcześniej inną próbą, wpis wyżej).

## 2026-12-12 – Edytor: „Aktualizuj” także u góry okna aktualizacji

- Przy długiej liście zmian dolny przycisk był daleko pod nią. Wybór użytkownika (karta): drugi przycisk pod wersją startera tylko przy długiej liście, od 4 pozycji (proste i konflikty razem). Odrzucone: zawsze dwa przyciski – przy krótkiej liście się powtarzają.
- (założenie) Okno podglądu („Zapisz i zacommituj”) bez zmian: nie było prośby.

## 2026-12-12 – Edytor: „Odrzuć” dla propozycji polecanych; „Zapisz i zacommituj” u góry podglądu

- Wybór użytkownika (karta): odrzucona propozycja wraca dopiero, gdy przybędzie głosów za tą samą wartością. Odrzucone: „nigdy” – edytor nie powiedziałby o późniejszej wyraźnej większości.
- (założenie) Zapis w `formularz/polecane-odrzucone.json` z commitem w starterze: `{"<id>": {"wartosc", "glosy"}}`, jeden wpis na ustawienie (nowsze odrzucenie zastępuje starsze); brak albo zepsuty plik = nic odrzuconego. Przyjęcie propozycji wpisu nie usuwa (prościej; po przyjęciu ta wartość i tak jest polecana).
- „Zapisz i zacommituj” także u góry podglądu przy długiej liście różnic (od 4), jak „Aktualizuj” w panelu – na prośbę użytkownika.

## 2026-12-12 – Edytor prostszy: dwa kroki „Starter” i „Projekty” (wypytanie)

Użytkownik: edytor ma za dużo tekstu i opcji; chce łatwo aktualizować starter, a potem projekty. Wybory (karty):
- **Ekran główny:** dwa kroki, mało tekstu. Dotychczasowe karty (Skille, Zasady, Uprawnienia, Poziomy) i propozycje formularza pod jednym „Więcej”. Odrzucone: usunięcie reszty (znika np. zmiana poziomu), obecny układ z krótszymi tekstami (aktualizacja dalej schowana w nagłówkach kolumn).
- **1. Starter – źródła:** skille i zasady ogólne zmienione w `~/.claude`; skille wzoru zmienione w projekcie; zasady, ustawienia i nowe skille z projektów, ale tylko ogólne (przydatne w innych albo przyszłych projektach). Odrzucone: same skille wzoru; wszystkie nowe skille projektu (szum).
- **Kto ocenia ogólność:** Claude w projekcie na bieżąco – gdy doda zasadę, skill albo ustawienie przydatne gdzie indziej, zapisuje propozycję w pliku projektu, a edytor ją pokazuje. Odrzucone: przegląd skillem w sesji startera (sesja i tokeny przy każdym przeglądzie), lista wszystkich różnic do ręcznej oceny (szum). Zasada trafia do wzoru, więc istniejące projekty dostaną ją przez krok 2; starszych zmian to nie obejmie.
- **Cel przejęcia:** propozycja ma cel (wzór albo ogólne) z jednym zdaniem dlaczego; przy pozycji przełącznik „wzór / ogólne”. Odrzucone: zawsze do wzoru, pytanie przy każdym przejęciu.
- **Pozycje:** „Przejmij”, „Pomiń”, różnica po kliknięciu; przejęcie = commit w starterze. „Pomiń” chowa pozycję, dopóki plik znowu się nie zmieni. Odrzucone: „Przejmij wszystko”.
- **Dwie wersje tego samego skilla** (np. `~/.claude` i projekt): dwie pozycje, przejęcie jednej chowa drugą. Odrzucone: scalanie przez agenta.
- **Zmiana ogólna** po przejęciu od razu trafia też do `~/.claude`. Odrzucone: osobny przycisk „Wgraj”.
- **2. Projekty:** lista projektów w tyle za starterem; „Aktualizuj” przy każdym (bez podglądu, różnice po kliknięciu) i „Aktualizuj wszystkie”. Konflikty jak dotąd: `/aktualizuj-projekt` w projekcie.
- Uwagi 1–3 z przeglądu (komunikat o przycisku commita, przypięta kolumna i przewinięcie do panelu na telefonie) dotyczą widoków pod „Więcej”; do zrobienia osobno.
- Krok 1 zrobiony (założenia): ekran „Aktualizacje” jako start; „Więcej” rozwija dawne karty w pasku (poza ekranem głównym widać je zawsze). Lista „jest na liście… Usuń z listy” i opis tabeli tylko pod „Więcej”, problemy listy widać zawsze. „Aktualizuj” w panelu „Pokaż zmiany” też bez podglądu (ta sama akcja). Projekt z przygotowanymi konfliktami i bez prostych zmian nie ma „Aktualizuj”, tylko przypomnienie o `/aktualizuj-projekt`. „Aktualizuj wszystkie” od 2 projektów; błąd jednego (np. niezacommitowane zmiany) nie zatrzymuje reszty, wynik każdego w jednym oknie. Napis „wzór nowszy” zastąpiony „starter nowszy”.
- Krok 2 zrobiony (założenia): „1. Starter” pokazuje na razie zmiany z `~/.claude`. Kierunek z historii startera, bo samo „różni się” nie mówi, gdzie nowsze (zmiana w starterze, np. w sesji startera, wyglądałaby jak zmiana w `~/.claude`, a „Przejmij” by ją cofnęło – tak było z zasadą „Gdy coś mam zrobić sam” z 2026-12-10, której brak w prawdziwym `~/.claude`): linie `~/.claude`, których żadna wersja startera nie miała, to „nowe”; bez nowych → „Wgraj do ~/.claude” (wgranie odkłada starą wersję, więc nic nie ginie); nowe tylko w `~/.claude` → „Przejmij”; nowe i brakujące → „zmienione w obu miejscach”, oba przyciski. „Przejmij” odmawia, gdy nowszy jest starter. Różnica pokazuje skutek przycisku (zielone dochodzi w miejscu docelowym). „Pomiń” zapisuje odcisk obu stron w `.edytor-pominiete.json` w starterze, poza gitem (zepsuty plik = nic pominiętego); pusta lista mówi, ile pominięto.
- Krok 3 zrobiony (założenia): skill wzoru z projektu trafia na listę tylko z liniami, których żadna wersja wzoru nie miała (po zamianie wartości projektu na znaczniki); sama stara wersja to sprawa „Aktualizuj”. Bez nowszych linii wzoru – „Przejmij” wyróżnione; z brakiem nowszych linii wzoru – opis ostrzega, że przejęcie je usunie. Pozycja z projektu ma tylko „Przejmij” i „Pomiń”. Przejęcie robi osobny commit we wzorze (tylko ten skill), a inne wersje tego skilla z projektów zapisuje jako pominięte („użyta inna wersja”).
- Krok 4 zrobiony. Wybór użytkownika (karta): propozycja to osobny plik `.claude/do-startera/<nazwa>.md` z nagłówkiem jak w skillach. Odrzucone: jedna lista w Markdown (wspólny plik, łatwiej o pomyłkę w układzie), JSON (trudny do czytania). Założenia: pola `rodzaj` (zasada, skill, ustawienie), `cel` (wzór, ogólne; domyślnie wzór), `dlaczego`, przy zasadzie opcjonalnie `sekcja` (koniec tej sekcji, inaczej koniec pliku), przy skillu `skill` (nazwa skilla projektu). Ustawienie (fragment JSON, także w bloku ```json) tylko do ustawień wzoru, czyli poziomu polecanego; plików ustawień innych poziomów nie rusza; listy scala bez powtórzeń. Pozycja znika, gdy cel ma już treść, a po przejęciu albo „Pomiń” – do kolejnej zmiany pliku; pliku propozycji w projekcie edytor nie zmienia. Plik nieczytelny – pozycja z opisem błędu i samym „Pomiń”. Nowy skill bez wpisu w `formularz/katalog.js`: komunikat po przejęciu przypomina o wpisie (commit jest, jak przy kopiowaniu w tabeli). Zasada we wzorze (punkt „Moje zasady i skille”) mówi Claude'owi, kiedy i jak zapisać propozycję; zastępuje „powiedz, że warto dopisać do wzoru”.
- Materiał dla Claude'a ze starszej wersji startera (wybór użytkownika, karta, 2026-12-12): edytor sam przygotowuje go od nowa przy „Aktualizuj” – porównuje `.starter-aktualizacja/wersja` z obecnym starterem, stary folder (poza gitem, odtwarzalny) usuwa i uruchamia `./aktualizuj-projekt`. Do tego czasu projekt nie ma napisu „Czeka na Ciebie”, tylko „Aktualizuj”. Odrzucone: napis „materiał nieaktualny” z osobnym przyciskiem (więcej tekstu i kliknięć).

## 2026-12-12 – Edytor: skill z projektu bez nowszych linii wzoru – tylko „Pomiń”
Powód: przez „Przejmij” przy takiej pozycji wzór dostał starą wersję `nowy-projekt` z budget-project (cofnięte w `05c79ba`). Wybór użytkownika (karta): w kroku „1. Starter” pozycja skilla z projektu z kierunkiem „obie” nie ma „Przejmij”, tylko „Pomiń” i zdanie, że różnicę scali `/aktualizuj-projekt` w projekcie; serwer też odmawia takiego przejęcia. Odrzucone: „Przejmij” z potwierdzeniem (łatwo kliknąć bez czytania), bez zmian. Pozycje „obie” z `~/.claude` zostają z dwoma przyciskami.

## 2026-12-12 – Edytor: uwagi 1–3 z przeglądu widoków pod „Więcej” (założenia)
- Okno poziomu wspomina przycisk „Zacommituj zmiany” tylko, gdy edytor ma zmiany w projekcie (ta sama lista, z której powstaje pasek commita); inaczej każe commitować w folderze projektu.
- Pierwsza kolumna tabel przypięta z lewej przy przewijaniu w bok (w Uprawnieniach przycisk zwijania grupy).
- Na telefonie strona przewija się do panelu po wstawieniu jego treści, z początkiem panelu tuż pod przyklejonym nagłówkiem; focus po zmianie poziomu bez przewijania.

## 2026-12-12 – Edytor: uwaga przy kopii starszej wersji w tabeli pod „Więcej”
- Powód: poranna pomyłka zaczęła się od kopiowania starszej wersji skilla. Wybór użytkownika (karta): ostrzeżenie w podglądzie, „Zapisz” dalej działa. Odrzucone: blokada – tabela służy też do świadomego cofania.
- Kopia skilla albo zasady pokazuje „Uwaga: …”, gdy usunie z celu linie, których źródło nie ma: „starsza wersja” (źródło nie ma linii nowych względem historii gita celu) albo „oba miejsca mają własne zmiany”. To samo sprawdzenie co w „1. Starter”, przeniesione do wspólnego `skrypty/edytor/historia.py`.
- (założenie) Cel bez historii w gicie – bez uwagi (nie da się ocenić kierunku). Przy zasadzie liczy się tylko kopiowany punkt, inne zasady celu nie.

## 2026-12-12 – Nazwa `centrala` sprawdzona wszędzie; „starter” zostaje jako rola

- Rozpoznanie: ścieżki w repo, w `~/.claude` (zasady, mapa, skille, ustawienia), dowiązanie `przejmij-globalne`, `projekty.lista` i projekty z listy wskazują `~/sandbox/centrala`; projekty nie mają `.claude/kontener/ogolne`. `claude-skille-eksport` zostało tylko w historii: wpisy wyżej, nieśledzone `.post-mortem/`, kopia zapasowa, stare rozmowy i pamięć aplikacji Claude (podgląd, ostatnie foldery) – tych nie ruszamy.
- Użytkownik: słowo „starter” (rola folderu: „sesja startera”, „Edytor startera”, obraz i wolumen podmana `claude-starter`) zostaje; `centrala` to tylko nazwa folderu. Odrzucone: „centrala” w tytułach (kilkanaście miejsc) i zamiana wszędzie (ok. 1700 miejsc, ponowne logowanie w kontenerze).

## 2026-12-12 – Zasada o propozycjach do startera także w zasadach ogólnych
- Wybór użytkownika: tak. Projekty znają zasadę `.claude/do-startera/` jeszcze przed aktualizacją ze startera (wzór miał ją od `6826cef`).
- Krótka wersja: osobna linia; pełna: dopisek do linii „Moje zasady i skille”. Obie z krótkim opisem formatu, bo sandbox projektu nie czyta wzoru startera. (założenie) Warunek „ma `.claude/starter-wersja`”, żeby foldery spoza startera nie zapisywały propozycji.
- Pełna wersja wgrana do `~/.claude/CLAUDE.md` samym `wgraj_zasady` (bez skilli); poprzednia odłożona w `~/.claude/skille-poprzednie/`.

## 2026-12-12 – Pliki poziomów raz w formacie edytora
- Wybór użytkownika (karta): zapis zestawu w edytorze przepisywał plik po swojemu (hook w kilku liniach), więc commity miały różnice bez zmian treści. Trzy pliki `skrypty/ustawienia-*.json` przepisane raz formatem `scal_ustawienia.zwiezle`; kolejne zapisy zmieniają tylko poprawione wpisy. Odrzucone: zapis zachowujący układ co do znaku (więcej kodu, ryzyko), zostawienie.
- (założenie) `wzor/.claude/settings.json` bez zmian: każdy projekt dostałby przy aktualizacji zmianę samego formatu. Wszystkie projekty z listy są na poziomie izolacja, więc ujednolicenie plików poziomów nie daje im zmian.

## 2026-12-12 – Kontener: ścieżka startera w `.claude/kontener/ogolne` od katalogu domowego
- Wybór: `./zaloz-projekt` i `./zabezpiecz-projekt` zapisują `STARTER=~/…`, gdy starter leży pod `$HOME` (np. `~/sandbox/centrala`); poza `$HOME` zostaje ścieżka bezwzględna. `./claude-w-kontenerze` zamienia `~` na `$HOME` komputera, a bezwzględną bierze jak dotąd, więc stare projekty działają bez zmian (test ze stałym przykładem starego pliku).
- Powód: bezwzględna ścieżka psuła się po przeniesieniu katalogu domowego (inny użytkownik, nowy komputer); spójnie z wpisem 2026-12-05 „Zasady ogólne: ścieżka startera od katalogu domowego”.
- (założenie) Zapis `~`, nie `$HOME`: krótszy i jak w zasadach ogólnych; plik dalej czytany jako dane, zamiana tekstowa bez `eval`. Edytor czyta z pliku tylko `ZRODLO`, więc go nie zmieniamy. Istniejących plików w projektach nie przepisujemy (przepisze je kolejne `./zabezpiecz-projekt --poziom kontener`).
- (założenie) Starter poza `$HOME` po przeniesieniu i tak wymaga ponownego `./zabezpiecz-projekt`; odrzucone: ścieżka względem projektu (projekty i starter nie muszą leżeć obok siebie).

## 2026-12-12 – Edytor: komunikat zamiast „Failed to fetch” przy błędzie serwera (założenia)
- Powód: „Odrzuć” (polecane), „Pomiń”, „Przejmij” i inne przyciski przy błędzie zapisu pliku (np. brak uprawnień) pokazywały tylko „Failed to fetch”: serwer na wyjątek inny niż `BladUzytkownika` zrywał połączenie bez odpowiedzi.
- (założenie) Jedno miejsce dla wszystkich akcji: serwer łapie każdy inny wyjątek i odpowiada 500 z „Nie dokończono: <plik> – <powód po polsku>. Popraw to … i spróbuj jeszcze raz; co zdążyło się zmienić, pokaże git status.” (plik startera ścieżką względną; inny błąd – nazwa i treść wyjątku, ślad w terminalu edytora). Strona przy braku odpowiedzi pisze, że edytor nie odpowiada i trzeba go uruchomić ponownie. Odrzucone: osobne komunikaty w każdej akcji (wiele miejsc, łatwo pominąć nowe).

## 2026-12-12 – 6 poluzowań w projektach zostaje; stary katalog rozmów usunięty
- Wybór użytkownika (rekomendacje): zostają poluzowania z przeglądu 2026-12-05 – w budget-project komendy poza sandboxem (skrypt post-mortem, `./zbuduj *`, `git commit *`) i edycja `narzedzia/zrzut.sh` bez pytania; w mindme domeny playwright (`cdn.playwright.dev`, `playwright.download.prss.microsoft.com`). Powód: bez nich narzędzia projektów nie działają, wpisy wkleił użytkownik. Temat zamknięty.
- Usunięty `~/.claude/projects/-home-sz-sandbox-claude-skille-eksport` (7 MB, stare rozmowy) za zgodą użytkownika.

## 2026-12-12 – Zasada „Źródła i licencje” w ogólnych i we wzorze
- Wybór użytkownika: tylko open source, europejskie przy podobnych opcjach, bez płatnych usług i zamkniętych licencji, grafiki (także testowe) tylko z domeny publicznej, projekty dojrzałe albo wyraźnie lepsze od poprzedników, zawsze proste „dlaczego”. Ta sama sekcja w `~/.claude/CLAUDE.md` (przejęta do `skrypty/globalne/osobiste/`, aede9ad) i w `wzor/CLAUDE.md`; karta nowej biblioteki podaje też kraj pochodzenia.
- (założenie) „Rzeczy pod licencją” = licencje zamknięte i ograniczające; licencje open source są dozwolone. Sam Claude Code (płatny, zamknięty) nie podlega zasadzie – dotyczy tego, co budujemy.
- (założenie) W formularzu jedna praktyka „Otwarte i darmowe źródła” w „Siatce bezpieczeństwa”, polecana „Zawsze”, obejmuje całą sekcję; wersja katalogu 2026-12-12.1 (zapisane w przeglądarkach odpowiedzi formularza wracają do polecanych, jak przy każdej zmianie katalogu). Krótka wersja ogólnych (`skrypty/globalne/CLAUDE.md`) bez zmian. Odrzucone: osobna praktyka dla „dlaczego” (to ta sama prośba użytkownika).

## 2026-12-13 – Post-mortem przekazuje wnioski do centrali i zbiera je w centrali
- Wybór użytkownika (karty): przyjęty wniosek ogólny w projekcie z centrali post-mortem sam zapisuje jako propozycję `.claude/do-centrali/<id>.md` (zasada od razu, skill i automat po zbudowaniu – krok w opisie kandydata); edytor pokazuje ją z „Przejmij”. Odrzucone: zapis wprost do pliku centrali (osłabia izolację, nie działa w kontenerze).
- Tryb zbiorczy w centrali: czyta `.post-mortem/ledger.md`, raporty z okna i propozycje projektów z `projekty.lista` i folderów obok z plikiem wersji; łączy problemy po treści, a nie po identyfikatorze; próg liczy się z sumy projektów; różne werdykty w projektach → wybór w formularzu zamiast wzoru. Odrzucone: skrót rozmów wszystkich projektów (dużo więcej tokenów).
- (założenie) W propozycji bez cytatów i promptów, bo trafia do gita projektu; rejestr dostaje linię `Centrala`.

## 2026-12-13 – Nazwa „centrala” zamiast „starter” wszędzie, stare nazwy dalej czytane
- Wybór użytkownika (karta): zmienia wpis z 2026-12-12 („starter” jako rola). Teksty, ekrany, identyfikatory, pliki i podman: `.claude/centrala-wersja`, `.centrala/`, `.centrala-aktualizacja/`, `.claude/do-centrali/`, w `.claude/kontener/ogolne` klucz `CENTRALA=` i wartości `centrala-krotkie|pelne`, `window.CENTRALA_CATALOG` i klucz praktyki `centrala`, `skrypty/wersja_centrali.sh`, `skrypty/edytor/centrala.py`, obraz `claude-centrala`, wolumen `claude-centrala-konto` (jedno nowe logowanie w kontenerze). Historia (wpisy wyżej, rejestry post-mortem, git) bez zmian. Odrzucone: same teksty.
- Zgodność (testy ze stałymi starymi przykładami): stary plik wersji czytany, gdy brak nowego; edytor przy pełnym naniesieniu zapisuje nowy i usuwa stary w tym samym commicie, a skill `/aktualizuj-projekt` usuwa stary przez `git rm`. `./aktualizuj-projekt` przy dawnym skillu w projekcie kładzie materiał w `.starter-aktualizacja/` (tam go ten skill szuka). Odmowa przy istniejącym `.starter/` i `.starter-aktualizacja/`. Dawny klucz `STARTER=` i wartości `starter-*` czytane w kontenerze, w `--ogolne` i w edytorze; propozycje z `.claude/do-startera/` czytane obok nowych (ta sama nazwa – wygrywa nowy folder); `window.STARTER_CATALOG` zapasowo; zapis formularza w przeglądarce czyta dawny klucz `starter-formularz`; `./edytor --starter` jako druga nazwa `--centrala`.
- (założenie) Bez zapasu dla nazw tylko wewnętrznych (API edytora, `CENTRALA_KONTENER` z testów, nazwy w kopii formularza w projekcie). Stary wolumen i obrazy `claude-starter*` zostają na dysku do usunięcia przez użytkownika.
- `~/.claude`: wgrane `post-mortem`, `przeglad-zasad` i pełne zasady; w `~/.claude/MOJA-KONFIGURACJA.md` odniesienia zmienione na centralę (poprzednie wersje w `~/.claude/skille-poprzednie/2026-12-13-054334/`).

## 2026-12-13 – Przygotowanie do publikacji na GitHubie
- Wybór użytkownika (karta): licencja MIT – wzór kopiowany do cudzych projektów nie narzuca im licencji. Odrzucone: EUPL-1.2 (copyleft mógłby obejmować pliki wzoru w projektach), Apache-2.0 (dłuższa, obowiązek oznaczania zmian).
- `README.md` to krótka wizytówka po angielsku (prośba użytkownika); pełny opis po polsku przeniesiony do `README.pl.md`, z odnośnikami w obie strony.
- (założenie) Właściciel praw w licencji: nazwa konta GitHub z adresu repozytorium, bez imienia i nazwiska.
- Sprawdzone przed publikacją: brak sekretów w plikach (trafienia to przykłady w testach bramki). Adres e-mail autora jest we wszystkich commitach historii – zostaje, bo przepisanie historii zatrzymuje blokada gita; decyzja użytkownika.

## 2026-12-13 – Skill `ocena-projektu` i telefon przez USB w `/na-telefonie`
- Wybór: przejęte z propozycji projektu globtroter (`.claude/do-centrali/ocena-projektu-recznie.md` i `.claude/do-startera/telefon-przez-adb.md`). Powód: krytyczną ocenę całego projektu użytkownik zlecał co parę dni innymi słowami, więc zakres i forma wyniku za każdym razem wychodziły inaczej; przez USB (`adb reverse`) telefon dostaje adres localhost, więc działają offline, instalacja i schowek bez zapory i flag Chrome, a agent sam stuka i robi zrzuty.
- `ocena-projektu` ogólny w `skrypty/globalne/skills/`, ładuje się sam z fraz (bez `disable-model-invocation`), treść jak w propozycji.
- (założenie) W `/na-telefonie` USB jako krok 0b przed siecią lokalną; przy nim kroki 1–3 odpadają.
- (założenie) W formularzu nowa praktyka „Krytyczna ocena całego projektu” w „Pamięci i porządku”, polecana „Zaproponuj”; wersja katalogu 2026-12-13.1. Odrzucone: grupa „Automatyczna kontrola jakości” (ocenę uruchamia się na prośbę, nie działa sama).

## 2026-12-13 – Edytor: propozycje z projektów po pierwszym prawdziwym użyciu (globtroter)
- Sekcja z nagłówka propozycji to nazwa nagłówka markdown, z `#` albo bez, dowolnego poziomu (ten sam poziom ma pierwszeństwo). Wcześniej dokładne porównanie z wierszem i zasada lądowała na końcu pliku.
- (założenie) Notatka dla edytora: od akapitu zaczętego od „Uwaga dla edytora”, „Notatka dla edytora” albo „Sprawdzenie” do końca, a gdy treść zaczyna się od listy – od pierwszego akapitu po pustym wierszu, który nie jest punktem listy ani wcięciem. Pokazana przy propozycji pod „Dlaczego”, do zasad nie trafia. Format opisany w `/post-mortem`. Odrzucone: osobne pole w nagłówku (stare pliki i nawyk autorów).
- (założenie) Zamiana zamiast dubla: punkt listy z propozycji zastępuje w miejscu najbardziej podobny istniejący punkt w całym pliku, gdy `difflib.SequenceMatcher.ratio()` ≥ 0,8 (rozszerzona „Dalej / kontynuuj” – 0,88; różne zasady o tym samym początku „Tokeny:” – 0,48). Punkt, który już jest w pliku, nie jest dopisywany drugi raz. Odrzucone: ta sama końcówka po dwukropku (nie łapie poprawek w końcówce).
- Propozycja `rodzaj: skill` bez skilla w projekcie to „opis skilla – poproś Claude'a w centrali o zbudowanie, potem Pomiń”: treść do podejrzenia i tylko „Pomiń”, bez błędu. Tak samo, gdy centrala ma już skill o tej nazwie (nie da się stwierdzić, że opis naniesiony).

## 2026-12-13 – Edytor: kopiowanie z rozwijanych okienek
- Wybór użytkownika (karta): w rozwijanych okienkach z tekstem (opis skilla, różnice) przycisk „Kopiuj” kopiuje całą treść, a długie linie się zawijają. Powód: zaznaczanie myszą wychodziło poza okienko, a przewijanie w bok utrudniało kopiowanie. Odrzucone: sam przycisk, samo zawijanie.
- (założenie) Gdy przeglądarka nie da dostępu do schowka, przycisk zaznacza treść okienka i podpowiada Ctrl+C.

## 2026-12-13 – Raport kończy się sekcją „W edytorze”
- Wybór (z post-mortem, kandydat `edytor-co-kliknac`): w `CLAUDE.md` centrali, pod zasadą o krokach dla użytkownika, zasada: zmiana, która ma dotrzeć do prawdziwych projektów albo do `~/.claude`, kończy raport sekcją „W edytorze” (przyciski po kolei z nazwą i miejscem, co ma się pokazać, jak agent sprawdzi wynik po „kliknąłem”). Powód: 8 razy w 4 sesjach (12-10 – 12-13) użytkownik nie wiedział, co kliknąć w edytorze i czy przepływ zadziałał; ogólna zasada o krokach nie była stosowana do kliknięć w edytorze.
- Tylko centrala: nie wzór i nie zasady ogólne (dotyczy edytora centrali). Odrzucone na teraz: funkcja „Co teraz” w edytorze – wraca, jeśli następny post-mortem znów znajdzie takie prośby.

## 2026-12-13 – Notatka przekazania sama na koniec zadania
- Wybór (z post-mortem, kandydat `przekazanie-na-koniec`): zasada „Zadanie skończone i zacommitowane: sam piszesz `HANDOVER.md` skillem `przekazanie`…” w `CLAUDE.md` centrali, we wzorze i w obu wersjach zasad ogólnych; skill `przekazanie` bez `disable-model-invocation`, z frazami w opisie. Powód: użytkownik wpisywał `/przekazanie` 15 razy w 14 sesjach (12-10 – 12-13), a zasada tylko proponowała, a skill był ręczny.
- (założenie) W „Zaproponuj w porę” `/przekazanie` zostaje tylko dla długiej rozmowy w trakcie zadania. W krótkiej wersji zasad ogólnych zasada bez końcówki o `/przekazanie` (tam nie ma linii „Zaproponuj w porę”).
- (założenie) W formularzu praktyka „Notatka przekazania” polecana „Zawsze” i ma tę zasadę; wersja katalogu 2026-12-13.2.
- Zmiany zasad i skilla weszły przez pomyłkę w commit 209e007 równoległej sesji (zasada „W edytorze”), katalog i ten wpis – w osobnym commicie.


## 2026-12-13 – Przegląd zasad (drugi, po 2026-12-08)
- Uwaga użytkownika: agent robi elementy bez oglądania się na resztę aplikacji (odstępy, styl ikon, przycisków, okienek). Wybór: zasada „wygląda jak reszta aplikacji” trafia do wzoru (była tylko w pełnych zasadach ogólnych), z dopiskiem „przed nowym elementem wskaż najbliższy podobny istniejący element i weź jego klasy, zmienne i ikony”; ten sam dopisek w `skrypty/globalne/osobiste/CLAUDE.md`. Część wykrywalna maszynowo (odstępy i kolory spoza zmiennych w CSS edytora i formularza) – osobnym automatem.
- `CLAUDE.md` centrali: sekcje „Jak ze mną pracować” i „Praca z kodem” powtarzały `~/.claude/CLAUDE.md` i rozjechały się z nim (brak zasady o spójnym wyglądzie, o przeglądzie w trakcie planu) – zostały tylko różnice centrali. Powód: mniej tokenów w każdej sesji, jedno źródło zasad.
- Cztery pułapki o uruchamianiu edytora w podglądzie na kopiach → skill centrali `.claude/skills/podglad-edytora` (wczytywany tylko przy oglądaniu edytora). Pułapki o samym narzędziu podglądu (`confirm()`, pamięć stylów, animacje) zostały w `CLAUDE.md`, bo dotyczą też formularza.
- Odrzucone: automat na podpis Claude w commitach (zero przypadków od 12-08); zmiany wokół pytań o zgodę na komendy (użytkownik: już naprawione).
- (założenie) Katalog formularza bez nowej wersji: zasada wzoru dostała tylko dopisek, praktyki i pytania bez zmian (test katalogu przechodzi). Następny przegląd: 2027-01-13.

## 2026-12-13 – Style edytora i formularza: odstępy, zaokrąglenia i kolory tylko ze zmiennych w :root
- Powód: przegląd zasad – spójny wygląd jako automat. Nowe elementy dostawały własne wartości (`padding: 7px`, `#3a2f12`) i aplikacja rozjeżdżała się stylem.
- Wybór: w `:root` skala odstępów (edytor `--odstep-1…7`: 2, 4, 6, 8, 10, 12, 20 px; formularz `--space-3xs…4xl`: 0,1–3 rem) i zaokrągleń (edytor `--zaokraglenie-male`, `--zaokraglenie`, `-karty`, `-plakietki`, `-okna`; formularz `--radius-small`, `--radius-control` obok `--radius-card` i `--radius-pill`), w edytorze także tła stanów, cień i tło za oknem. Pilnuje `testy/style-zmienne.test.js`: poza `:root` odrzuca surowy kolor (#hex, rgb()) i px/rem w margin/padding/gap/inset/border-radius innych niż 0 i 1px; komunikat podaje plik, linię i „użyj zmiennej z :root”.
- (założenie) Wartości spoza skali zaokrąglone do najbliższej (np. 3→4 px, 14→12 px, 0,6→0,5 rem, 4→3 rem); karta formularza ma równe 1 rem z każdej strony, bo przy 1,25 rem plakietka spadała na telefonie do nowej linii.
- Odrzucone: stylelint (nowa biblioteka).

## 2026-12-13 – Nazwy skryptów jak przyciski edytora; nowy układ edytora
- Sprawdzone: nazwa „centrala” obowiązuje wszędzie; „starter” zostaje tylko w celowych miejscach zgodności (wpis wyżej).
- Wybór użytkownika: `./zainstaluj-globalne` → `./wgraj-ogolne`, `przejmij-globalne` → `przejmij-ogolne` (jak przyciski „Wgraj do ~/.claude”, „Przejmij do centrali” i kolumna „Ogólne”). `./aktualizuj-projekt` i `./edytor` bez zmian. Nazwy niewidoczne dla użytkownika (`skrypty/globalne/`, `skrypty/wgraj_globalne.sh`, `zasady-globalne.wybor`) bez zmian. Odrzucone: przyciski jak skrypty („Zainstaluj”, „Globalne”), nazwa „Panel centrali”.
- Zgodność: stare nazwy to skróty (`exec` nowego skryptu z tymi samymi argumentami), także przez stare dowiązanie `~/.local/bin/przejmij-globalne`; testy dla obu. Dopisz je do celowych miejsc zgodności (nie usuwać przy porządkach).
- Wybór użytkownika (makiety): edytor z paskiem bocznym (wariant 1 z 3; odrzucone: trzy kroki w poziomie, kafelki projektów), na starcie „Do zrobienia” z krokami 1 Przejmij do centrali → 2 Wgraj do ~/.claude → 3 Aktualizuj projekty, strzałkami kolejności i objaśnieniem (i) przy każdym kroku. Nagłówek strony „Edytuj”, tytuł karty przeglądarki „Centrala – edytor”.

## 2026-12-13 – Przegląd skilli według użycia (zapisy sesji od 24.11)
- Wybór użytkownika: `na-telefonie` najpierw sprawdza w podglądzie w rozmiarze telefonu, na telefon użytkownika przechodzi tylko z tym, czego podgląd nie pokaże, i steruje nim sam przez adb (kabel USB z debugowaniem); Wi-Fi i zapora tylko bez kabla. Powód: użytkownik powtarzał „sam to zrób”, „sam rób próby na telefonie”.
- Wybór użytkownika: `user-roleplay` i `ocena-projektu` tylko ręcznie (`disable-model-invocation: true`, mniej tekstu w każdej rozmowie); w zamian zasada: rażący błąd agent zgłasza sam, bez pytania o skill.
- `przekazanie` bez zmian: ma działać sam od nowej sesji; jeśli nie, agent da znać. `drawing-board` do objaśnienia, `css-ui` do wypytania. Reszta bez zmian.

## 2026-12-13 – css-ui: dopasowanie wyglądu do aplikacji (wypytanie)
- Powód: przegląd zasad – nowe elementy odstawały od aplikacji (odstępy, styl ikon i przycisków); css-ui miał tylko ogólne zasady CSS.
- Wybór użytkownika: procedura w skillu (przed elementem najbliższy podobny, jego klasy, zmienne i ikony) + automat we wzorze (test stylów w bramce commitu). Odrzucone: sama procedura, sam automat.
- Wybór użytkownika: ocenia agent sam (telefon i komputer), w raporcie zrzut nowego elementu obok podobnego. Odrzucone: bez zrzutu, zatwierdzanie przez użytkownika.
- Wybór użytkownika: brakująca ikona z tego samego zestawu, ze źródłem. Odrzucone: karta z kandydatkami.
- Wybór użytkownika: w istniejących projektach obecne miejsca zapisane jako stare, bramka blokuje tylko nowe; stare poprawiane przy pracy w danym pliku. Odrzucone: porządki przed blokadą, tylko nowe projekty.
- (założenie) Test obejmuje .css i <style> w .svelte/.vue/.html, bez Kotlina; projekt bez skali zmiennych dostaje najpierw propozycję skali z obecnych wartości.

## 2026-12-13 – drawing-board zostaje, agent go proponuje
- Wybór użytkownika: drawing-board zostaje (mimo 0 użyć); agent proponuje go, gdy użytkownikowi nie podoba się wygląd ekranu albo chce czegoś świeżego. `/prototyp` zostaje domyślny przy zmianach w istniejącym ekranie. Odrzucone: usunięcie, uruchamianie tylko ręczne.
- css-ui: dopisany na początku rozdział „Najpierw: wygląd jak reszta aplikacji” (wzór, branie zamiast pisania, ikony z tego samego zestawu, porównanie na zrzucie, zrzut w raporcie) według wpisu wyżej.
- Wdrożenie (scalone): `narzedzia/style-zmienne.js` we wzorze (node, reguły wspólne z `testy/style-zmienne.test.js`), bramka woła je tylko przy plikach stylów w commicie; lista `narzedzia/style-wyjatki.txt` (`plik: właściwość: wartość`, liczona sztukami, odporna na przesuwanie linii). `./zaloz-projekt` na folderze z kodem i `./aktualizuj-projekt`/edytor przy pierwszym wgraniu zapisują obecne miejsca; nowy folder – pusta lista. Próba na kopii mindme: 197 starych miejsc, nowe `padding: 7px` zatrzymane.
- (założenie) node zamiast pythona (jest w obrazie kontenera); bez node aktualizacja kończy się błędem, a zakładanie zostawia pustą listę z instrukcją. Poprawione miejsca nie znikają z listy same (narzędzie podpowiada usunięcie). `.scss` i atrybuty `style="…"` niesprawdzane.

## 2026-12-13 – przewodnik nie poleca już poziomu „pytania”
- Wybór użytkownika: przy rzeczach spoza folderu projektu przewodnik poleca izolację z wyjątkami (folder, program, domena), które agent proponuje, a użytkownik wgrywa jednym kliknięciem w edytorze; „pytania” zostają do ręcznego wyboru. Powód: na „pytaniach” użytkownik i tak zgadza się na wszystko, więc pytania tylko spowalniają i uczą odruchowego „tak”. Odrzucone: tryb bez pytań o zmiany plików na poziomie „pytania”, zostawienie jak było.

## 2026-12-13 – audyt poziomu projektów w edytorze (wypytanie)
- Wybór użytkownika: audyt w edytorze, liczony przy starcie w tle (wynik zapamiętany do nowych rozmów), na karcie projektu i w „Do zrobienia”, z przyciskiem naprawy (zmiana poziomu przez `./zabezpiecz-projekt` z commitem albo wgranie wyjątku). Podstawa: ustawienia i kod projektu oraz rozmowy z `~/.claude/projects`.
- Za ciasny: dużo pytań o zgodę, komendy padające na sandboksie albo prośby o jego wyłączenie (→ konkretny wyjątek), własny kod na kontenerze bez potrzeby. Za luźny: poziom daje więcej, niż projekt używa (rozmowy nie sięgają poza folder → ciaśniejszy poziom bez utraty funkcji).
- Odrzucone: skill w projekcie (koszt tokenów, każdy projekt osobno), audyt na przycisk, sam raport bez naprawy.
- (założenie) okno historii 30 dni; progi „dużo” ustalone przy budowie.
## 2026-12-13 – narzędzie stylów w projektach z "type": "module"
- Błąd (zgłoszony z projektu przepisy): `narzedzia/style-zmienne.js` używa `require`, więc w projekcie z `"type": "module"` w `package.json` padało („require is not defined in ES module scope”), a bramka blokowała każdy commit ze stylami; padało też zapisywanie starych miejsc przy `./zaloz-projekt` na folderze z kodem i przy `./aktualizuj-projekt`.
- Wybór: `wzor/narzedzia/package.json` z `{ "type": "commonjs" }` – jak w `.claude/hooks/`; trafia do projektów zwykłą drogą nowych plików wzoru (zakładanie, aktualizacja, edytor). Odrzucone: zmiana nazwy na `.cjs` (więcej odwołań do zmiany: bramka, README, skrypty, edytor, testy).
- Test: `testy/narzedzie-stylow.test.js` – bramka i `./zaloz-projekt` w projekcie z `"type": "module"`.
## 2026-12-13 – edytor: pasek boczny na telefonie jako wysuwana szuflada
- Wybór użytkownika: na wąskim ekranie (do 700 px, próg paska z wcześniej) pasek boczny wysuwa się z lewej nad treść z przyciemnionym tłem; otwiera go przycisk ☰ w nagłówku (tylko na wąskim ekranie, `aria-label`, `aria-expanded`), zamyka wybór pozycji, kliknięcie tła albo Esc. Na komputerze bez zmian. Powód: przewijany w bok rząd u góry chował większość pozycji (projekty, karty) poza ekranem. Odrzucone: zostawić przewijany rząd, rozwijane menu pod nagłówkiem.
- (założenie) Wzór: przycisk „Odśwież” w nagłówku (`button.maly`), ikona „menu” (trzy kreski) dopisana do `ikony.js` tą samą kreską; tło jak tło okna (`--tlo-za-oknem`), cień jak komunikat (`--cien`); szuflada szeroka do 280 px (85% ekranu), pozycje min. 44 px wysokości.
- (założenie) Fokus: po otwarciu na wybranej pozycji (albo pierwszej), treść pod spodem `inert`, po zamknięciu wraca na ☰. Esc zamyka najpierw szufladę, dopiero następny panel. Przejście 0,2 s, przy „ogranicz ruch” bez animacji. Usunięte przewijanie rzędu do wybranej pozycji (`pokazAktywnyWBoku`) – rzędu już nie ma.
## 2026-12-13 – „Scal do wzoru” w „Do zrobienia”
- Skill wzoru zmieniony w projekcie, gdy projektowi brakuje linii obecnego wzoru (kierunek „obie”; tak wychodzi też każda zwykła poprawka linii, np. jedno zdanie w `aktualizuj-projekt`), dostaje w kroku „1 Przejmij do centrali” przycisk „Scal do wzoru”: scalenie trójstronne każdego pliku skilla przez `git merge-file -p` (bez nowej biblioteki) – baza to wzór z wersji centrali z `.claude/centrala-wersja` (albo dawnego `.claude/starter-wersja`), nasze – obecny wzór, ich – plik projektu po zamianie wartości na znaczniki wzoru. Bez konfliktu: commit w centrali („Edytor: skill …: scalenie zmian z projektu … do wzoru”), pozycja znika sama. Różnica przy pozycji pokazuje obecny wzór → wynik scalenia, czyli to, co zmieni przycisk.
- Konflikt, brak wersji, wersja spoza historii centrali, plik binarny albo dodany/usunięty po obu stronach: bez przycisku, tylko „Pomiń”; opis podaje powód w nawiasie i odsyła do `/aktualizuj-projekt` w projekcie. Odrzucone: zapis znaczników konfliktu do wzoru.
- (założenie) Katalog formularza bez zmian: scalenie zmienia treść istniejącego skilla, a test katalogu pilnuje tylko listy skilli (tak samo robi „Przejmij” skilla z projektu); scalenie, które usunęłoby `SKILL.md`, odpada. Inne projekty z tym samym skillem nie są pomijane (każdy ma własne zmiany do scalenia).
## 2026-12-13 – audyt poziomu projektów w edytorze: budowa
- Zbudowane według wypytania (wpis wyżej): `skrypty/edytor/audyt.py` (sygnały, werdykt, liczenie w tle, API `/api/audyt`, `/napraw`, `/pomin`), `strona/audyt.js` (znacznik przy plakietce poziomu na karcie projektu, wiersze z naprawą), w `start.js` osobna karta „Dopasuj poziom projektów” pod krokami 1–3 (tarcza zamiast numeru, bo nie zależy od kroków; objaśnienie (i) jak w krokach) i audyt w liczniku „Do zrobienia”. Test: `testy/edytor/test_audyt.py`.
- Źródło: rozmowy z `~/.claude/projects/<ścieżka projektu ze znakami spoza liter i cyfr zamienionymi na „-”>/**/*.jsonl` oraz folderów worktree projektu (`…--claude-worktrees-…`), subagenci liczeni do rozmowy. Czytane strumieniowo, tylko lokalnie; do `json.loads` idą tylko linie z użyciem narzędzia, decyzją o zgodzie albo sandboksem (bez `api-request*`). Na prawdziwych rozmowach (4 projekty z listy i budget-project, ok. 300 plików, 220 MB) całość ok. 3 s; w tle, więc strona nie czeka.
- Sygnały z prawdziwego formatu: pytanie o zgodę to `permissionDecision.source` „user_temporary”/„user_permanent” (bez `AskUserQuestion` i trybu planu – to pytania Claude'a, nie o zgodę); blokada sieci to `sandboxViolations` `{kind: network, host}`; prośba o wyłączenie sandboksa to `dangerouslyDisableSandbox` w komendzie; zablokowany zapis to „Read-only file system”/„Operation not permitted” w wyniku komendy z `sandboxed: true`; sięganie poza folder to ścieżki narzędzi plikowych i ścieżki domowe (`~`, `$HOME`, `/home/…`, `/mnt`, `/media`, `/run/user`) w komendach.
- (założenie) Okno: plik rozmowy liczy się w całości, gdy zmienił się w ostatnich 30 dniach (`OKNO_DNI`); bez cięcia po datach zapisów w środku pliku.
- (założenie) Progi (stałe w `audyt.py`): za mało danych poniżej 3 rozmów z użyciem narzędzi albo 50 użyć narzędzi; „dużo pytań” od 10 w oknie i co najmniej 1 na rozmowę; wyjątek od 2 blokad tej samej domeny, programu albo folderu. Kontener sprawdza 500 ostatnich commitów.
- (założenie) Werdykty: kontener, gdy wszystkie sprawdzone commity mają autora z `user.email` projektu („własny kod”) → za ciasny, izolacja (bez względu na rozmowy, bo te z kontenera nie trafiają do `~/.claude/projects`); kontener z commitami innych autorów → w porządku (reguła polecania z `skrypty/poziomy.sh`: cudzy kod → kontener). Izolacja: blokady ponad próg bez wyjątku w projekcie → za ciasny z wyjątkami (domena → `sandbox.network.allowedDomains`, program → `sandbox.excludedCommands` „<program> *”, folder → `sandbox.filesystem.allowWrite`/`allowRead`); inaczej w porządku. Pytania i swobodnie: gdy rozmowy nie sięgały poza folder, nie łączyły się z domenami spoza listy izolacji (wzór + wyjątki projektu) i nie uruchamiały programów spoza sandboksa (podman, adb, systemctl… bez wyjątku we wzorze) → izolacja; przy dużej liczbie pytań na „pytaniach” jako „za ciasny”, inaczej „za luźny”. Projekt na „pytaniach” z dużą liczbą pytań, ale z potrzebami spoza folderu → w porządku z podpowiedzią `/fewer-permission-prompts` (izolacja zabrałaby te funkcje). Audyt proponuje tylko izolację.
- (założenie) Nie liczą się: domeny przykładowe i zastrzeżone (example.com/.org/.net, .example, .test, .invalid, localhost), adresy IP, blokady z rozmów z `/sprawdz-izolacje` (celowe próby), zablokowane ścieżki w projekcie (`denyWrite` wzoru jest celowy) i w miejscach wrażliwych (`~/.claude`, `~/.ssh`, `~/.gnupg`, `~/.aws`, `~/.config/gh`, `~/.config/Claude`, klucze) – tych audyt nie proponuje otwierać. Odmowy `blockReadsOutsideWorkingDirectories` (narzędzia Read/Edit poza projektem) nie dają wyjątku: otwierałby je dodatkowy folder sesji, nie sandbox.
- (założenie) Pamięć: `.edytor-audyt.json` w centrali poza gitem (`{wersja, pliki: {projekt + plik: {mtime, rozmiar, dane}}}`); liczone od nowa tylko zmienione pliki; zepsuty plik albo inna wersja = brak pamięci. Strona pyta co 3 s, dopóki serwer liczy, i odświeża się po wyniku. „Pomiń” w `.edytor-pominiete.json` (klucz `audyt|<projekt>`, odcisk werdyktu i naprawy): wraca, gdy werdykt się zmieni. Naprawa sprawdza odcisk z ekranu (nieaktualny → „Odśwież”); zmiana poziomu to `poziom.zmien` (commit „Poziom: …”), wyjątki to `uprawnienia.plan` „dodaj” z osobnym dziennikiem i jednym commitem „Edytor: uprawnienia: …”. Po naprawie przypomnienie o ponownym uruchomieniu Claude Code.
- Wynik na prawdziwej liście (2026-12-13, tylko odczyt): przepisy (izolacja, rozpoznana) – za ciasny: commons.wikimedia.org zablokowana 3 razy → wyjątek domeny; globtroter i mindme (izolacja) – w porządku; dlad (pytania) – w porządku: 27 pytań o zgodę, ale rozmowy sięgały poza folder (np. `~/sync/…`), do wielu domen i po programy spoza sandboksa (podman, systemctl, docker, sudo).
## 2026-12-13 – Ustawienia projektu jednym kliknięciem i zlecenie dla propozycji nie do naniesienia
- Propozycja `rodzaj: ustawienie`, `cel: projekt` w `.claude/do-centrali/` to fragment JSON dla `.claude/settings.json` samego projektu (agent nie może zmienić go sam). Edytor pokazuje ją w „1 Przejmij do centrali” z różnicą, poluzowaniami (te same zdania co zakładka Uprawnienia, względem poziomu projektu) i listą tego, co zaostrza; „Wgraj do projektu” scala fragment (`_scal`: listy bez powtórzeń) i commituje w projekcie razem z wpisem w mapie. Plik propozycji: zacommitowany – usunięty w tym samym commicie, nieśledzony – usunięty po commicie, śledzony ze zmianami – zostaje (pozycja i tak znika, bo projekt ma już tę treść). Komunikat po wgraniu przypomina o restarcie sesji.
- Agenci w projektach (wzór, START.md, `aktualizuj-projekt`, zasady ogólne) zapisują taką propozycję zamiast podawać fragment do wklejenia; wklejanie zostaje, gdy edytora nie ma pod ręką (np. kontener) i przy usuwaniu wpisów, którego scalanie nie umie.
- Propozycja, której edytor nie naniesie (zły nagłówek, proza zamiast JSON-a, np. nowy plik do wzoru) i opis skilla do zbudowania: zamiast samego czerwonego błędu – powód, zwijana treść pliku i „Kopiuj zlecenie dla Claude'a” (gotowe polecenie dla sesji centrali: projekt, ścieżka, treść, nanieść we wzorze albo w ogólnych, potem „Pomiń”), obok „Pomiń”. Odrzucone: automatyczne zgadywanie, gdzie zapisać nowy plik.
- (założenie) Nagłówek: nowy cel `projekt` zamiast nowego rodzaju, bo „ustawienie” już jest; stare pliki bez celu albo z `cel: wzór` dalej idą do wzoru; `cel: projekt` przy zasadzie albo skillu to błąd z opisem. Tytuł pozycji ustawienia to nazwa pliku (pierwsza linia to zwykle „```json”). Zlecenie każe nie zmieniać pliku w projekcie, a na koniec przypomnieć o „Pomiń” – sesja centrali nie pisze w projektach.

## 2026-12-13 – Edytor: komunikat u dołu nie zasłania przycisków panelu
- (założenie) Komunikat zostaje u dołu ekranu, ale panel i strona dostają pod spodem miejsce na jego wysokość (zmienna `--miejsce-na-komunikat` ustawiana przy pokazaniu), więc przyciski „Zmień”/„Anuluj” w oknie poziomu da się przewinąć nad dymek. Sprawdzone w podglądzie na komputerze i na telefonie. Odrzucone: komunikat u góry (zasłaniałby nagłówek panelu); samo chowanie po czasie (użytkownik nie zdąży przeczytać commita).
- (założenie) `uprawnienia._format` zostaje: plik w niestandardowym formacie dostaje przy pierwszej zmianie z edytora format wzoru – jednorazowa różnica, potem tylko prawdziwe zmiany.

## 2026-12-13 – Etap 5 planu ramowego: publikacja (wypytanie)
Repozytorium `centrala` jest już publiczne na GitHubie (dawna nazwa `claude-export`). Wybory użytkownika (karty):
- **Pełne zasady (`skrypty/globalne/osobiste/CLAUDE.md`) zostają publiczne bez zmian** – brak w nich danych osobowych, służą za przykład obok krótkiej wersji. Odrzucone: wyjęcie z repozytorium (zmiany w skryptach, a historia i tak ma stare wersje); przepisanie na ogólne.
- **Odbiorcy: polskojęzyczni, wszystko tylko po polsku, także `README.md`** (dopowiedzenie użytkownika po streszczeniu; zastępuje angielską wizytówkę z wpisu „Przygotowanie do publikacji”): `README.pl.md` łączy się z `README.md`. Odrzucone: wizytówka po angielsku; pełny README po angielsku; tłumaczenie skilli, zasad i ekranów.
- **`README.md`: krótki start** (co to jest, wymagania, kilka kroków do pierwszego projektu); edytor, poziomy i ograniczenia w osobnych plikach `docs/` z odnośnikami. Odrzucone: bez zmian; decyzja dopiero po sprawdzeniu.
- **Sprawdzenie oczami obcego:** agent na świeżym klonie z pustym katalogiem domowym, tylko według README, spisuje każde miejsce, gdzie się zatrzymał; potem użytkownik uruchamia `/user-roleplay`. Odrzucone: bez sprawdzenia.
- Kolejność: sprawdzenie na klonie → nowy README → poprawki → `/user-roleplay` → push użytkownika. Nie robimy: tłumaczenia, przepisywania historii (e-mail zostaje, decyzja z 2026-12-13), zmian w skryptach poza tym, co wyjdzie przy sprawdzeniu.

## 2026-12-15 – post-mortem: głowa błędu z przyczyną (propozycja z dlad)
- Wybór: w `session_digest.py` (`error_head`) pierwsze zdanie kończące się na „failed”/„error” (np. „javascript_tool failed”) dostaje też następne zdanie z przyczyną; maskowanie i limit `ERROR_HEAD_LIMIT` bez zmian, więc powtórzenia dalej się grupują. Powód: tabela tarcia pokazywała tylko nazwę narzędzia. Kod przyszedł z `~/.claude` przez edytor (commit 97f09e9); ta zmiana dokłada testy na stałych przykładach w `testy/post-mortem/` (pierwsze testy tego skryptu w centrali). Miejsce: ogólne (`skrypty/globalne/skills/`), bo skill jest globalny, nie we wzorze.
- (założenie) Katalog formularza bez zmian: opis i działanie skilla dla użytkownika są takie same.

## 2026-12-15 – Katalog: zasada wzoru o telefonie w praktyce „Sprawdzenie na telefonie”
- (założenie) Zasada „Przed prośbą o sprawdzenie na prawdziwym telefonie…” (dopisana edytorem w 35bfde2 bez wpisu w katalogu, przez co test katalogu i 8 testów `przejmij-ogolne` nie przechodziły) należy do praktyki `on-phone`, obok skilla `na-telefonie`: dotyczy tylko aplikacji używanych na telefonie. Odrzucone: „always” (projekt bez telefonu nie potrzebuje tej zasady).

## 2026-12-15 – Zużycie kredytów: nowa sesja po zadaniu, tańsi podagenci
Prośba użytkownika (brief z budżetu `~/sandbox/budzet/docs/zuzycie-kredytow.md`, punkty 1 i 2 z raportu). Pomiar 8 projektów, 219 sesji: 55% kosztu to kroki przy kontekście ponad 150 tys. tokenów, stały start 60–89 tys. (26%), podagenci 25%, 99% Opus; powtórzone zasady ogólne we wzorze to tylko ok. 2 tys. tokenów na krok.
- **Zasada (pełna i krótka wersja ogólnych, wzór):** po commicie i `HANDOVER.md`, gdy zostaje następne zadanie albo przyszło przypomnienie o długiej rozmowie, agent zaleca nową sesję z „dalej”.
- **Zasada podagentów (pełna wersja, wzór):** podagent tylko do dużej, osobnej części; drobiazgi agent robi sam; podagenci domyślnie na Sonnecie, Opus do trudnego błędu albo projektowania. Prefiks linii bez zmian, więc katalog formularza wskazuje ją dalej.
- **`./wgraj-ogolne`:** hook Stop `skrypty/globalne/hooks/dlugosc-sesji.js` (kopia w `~/.claude/hooks/`) pokazuje użytkownikowi komunikat (`systemMessage`, bez zatrzymywania agenta), gdy kontekst przekroczy 150 tys., potem co 50 tys.; `env.CLAUDE_CODE_SUBAGENT_MODEL = sonnet`, gdy użytkownik nie wybrał innego (bez `..._FORCE`, żeby agent mógł podać Opus). Na prawdziwych sesjach budżetu hook odzywa się 4–5 razy w długiej sesji.
- (założenie) Miejsce: ustawienia globalne, nie wzór – działa też w projektach spoza wzoru (mindme, dlad) i w centrali, bez zmian w scalaniu ustawień izolacji. Poziom kontener (osobne konto w wolumenie) go nie dostaje.
- Odrzucone: punkt 5 (zasady bez powtórzeń) – temat zamknięty 2026-11-29, zysk 1–3%. Na później: model „opusplan” i wyłączanie zestawów narzędzi (`permissions.deny` bez nawiasów usuwa narzędzie z kontekstu, wg dokumentacji) – do zmierzenia w sesji z logowaniem. Znalezisko: `~/.claude/settings.json` ma `modelSettings.*.autoCompactWindow = 1000000`, więc rozmowy nie są streszczane aż do 1 mln tokenów – zmiana tylko decyzją użytkownika.

- Uzupełnienie (prośba użytkownika): `autoCompactWindow` w `~/.claude/settings.json` = 400 000 dla wszystkich modeli (Opus 5.5 ustawił użytkownik w aplikacji, resztę agent). `./wgraj-ogolne` tego klucza nie rusza. Zasady bez powtórzeń dalej odrzucone: zasady leżą w pamięci podręcznej (odczyt za 10% ceny), zysk mały. Model i lista narzędzi to ustawienia aplikacji, nie zasady – `CLAUDE.md` ich nie zmieni.
- Uzupełnienie (prośba użytkownika): `"model": "opusplan"` w `~/.claude/settings.json` (Opus w trybie planowania, reszta Sonnet). Tylko osobiste ustawienia, nie wzór ani krótka wersja zasad. Wybór modelu w aplikacji ma pierwszeństwo przed tym kluczem.
- Sprawdzone (2026-12-15): aplikacja uruchamia każdą sesję z `--model=<wybór z listy>`, a lista nie ma „opusplan” ani „Default”, więc klucz w aplikacji nic nie zmienia (działa tylko w `claude` z terminala). Zamiast tego zasada ogólna (pełna i krótka wersja): agent na początku sesji przełącza łatwe zadanie na Sonneta narzędziem aplikacji (`set_session_model`; aplikacja pyta użytkownika o zgodę), trudne na Opusa; nie w długiej rozmowie, bo pamięć podręczna jest osobna dla każdego modelu. (założenie) Nie we wzorze – narzędzie jest tylko w aplikacji desktopowej.

## 2026-12-15 – Edytor: uwaga o katalogu przy zmianie zasad wzoru
Przyczyna: zasadę przyjętą do wzoru edytorem (commit „Edytor: zasada z …”, np. 35bfde2) trzeba mieć w `formularz/katalog.js`, a edytor milczał, więc padał test katalogu i za nim testy `przejmij-ogolne`.
- `Z.uwaga_katalogu` (`skrypty/edytor/zasady.py`) porównuje id zasad wzoru przed i po zmianie (tak jak test katalogu: sekcja/klucz, bez sekcji `__nazwa__` i „Ten projekt”) i zwraca zdanie tylko wtedy, gdy nowej zasady brak w katalogu albo usuwana jest w nim wpisana. Używa go `Z.plan` (podgląd: `uwagi`, już pokazywane na stronie) i `propozycje.przejmij` (pole `uwaga` wyniku, pokazywane w kroku „Przejmij do centrali” jak przy skillach).
- (założenie) Bez pliku `formularz/katalog.js` uwagi nie ma. Format danych i zapis bez zmian; edytor niczego nie dopisuje do katalogu sam (praktykę wybiera człowiek).

## 2026-12-15 – Audyt: stan „do przejrzenia”

- **Wybór:** nowy stan audytu „do przejrzenia” (żółty znacznik, bez naprawy i bez wiersza w „Do zrobienia”). Dostaje go projekt na „pytaniach” albo „swobodnie”, któremu poziom pasuje dzięki potrzebom spoza izolacji (ścieżki, domeny, programy), ale który ma dużo pytań o zgodę (ten sam próg: co najmniej 10 i co najmniej 1 na rozmowę). Powód na karcie: liczba pytań, 3 najczęstsze programy/narzędzia z pytaniem i podpowiedź `/fewer-permission-prompts`. Zmienia decyzję z linii ~754 („w porządku z podpowiedzią”). Pamięć audytu: wersja 2 (dochodzi `komendy_pytan`); stare podsumowania bez tego pola dalej się wczytują.
- **Dlaczego:** dlad miał 44 pytania o zgodę (głównie `pytest`, `git`, `ruff`), a znacznik był zielony.
- **Odrzucone:** zmiana progów (dlad już je przekraczał), sam dopisek w powodzie (znacznik dalej zielony).

## 2026-12-15 – Skill „szkic”

- **Wybór:** nowy ogólny skill `szkic` (`skrypty/globalne/skills/szkic/`): 2–3 warianty układu dużego elementu albo całego ekranu jako rysunek ze znaków z 2–3 liniami opisu, w rozmowie, bez zrzutów, podglądu, plików i kodu. Zestaw elementów = cały ekran w każdym wariancie; telefon osobnym rysunkiem tylko, gdy układ się zmienia; wybór kartą, rysunek wybranego wariantu do `docs/decyzje.md` projektu. Kolejność kosztu: szkic < prototyp < drawing-board. „Zaproponuj w porę” (osobiste i wzór) oraz `wypytaj` proponują najpierw szkic, prototyp dopiero, gdy wariant trzeba przeklikać. W katalogu formularza praktyka `sketch` („Proponuj”).
- **Dlaczego:** użytkownik chciał propozycji wyglądu przy możliwie małym zużyciu tokenów; drawing-board pisze brief dla Claude Design, a prototyp buduje HTML.
- **Odrzucone:** tryb „szkic” w `prototyp` (wciąż podgląd i zrzuty), sam opis słowami (nie widać układu), jeden wariant (zwykle pierwszy pomysł).
- (założenie) Z kodu szkic bierze tylko nazwy elementów (`grep`), bez stylów; szerokość rysunku do 60 znaków (telefon do 30).

## 2026-12-15 – Ocena projektu (`/ocena-projektu`): poprawki jednoznaczne
Użytkownik przyjął plan („ok”). Dowody i pełna lista uwag w rozmowie; testy 680/680 przed zmianami.
- **Opisy poziomów** (`skrypty/poziomy-opisy.txt`, formularz): izolacja nie obiecuje już „nie czyta niczego poza folderem” – czyta skille i zapisy rozmów z `~/.claude` (`allowRead`), a `git merge`, `worktree` i `adb` działają poza sandboksem; blokada gita „przed pomyłką, nie przed uporem” przy każdym poziomie; kontener widzi też wybrane zasady i skille ogólne. Wzorce testów przewodnika (`testy/dane/`) zaktualizowane o nowy tekst.
- **README:** wymagania obowiązkowe i opcjonalne (Node.js obowiązkowy przez blokadę gita; `--bez-przegladarki`, `--poziom`), co `wgraj-ogolne` zmienia w `~/.claude`, odinstalowanie, skille ogólne dopiero po kroku 2.
- **Wzór:** zdanie o plikach ustawień bez błędnego mechanizmu (`blockWritesOutsideWorkingDirectories` nie obejmuje `.claude/settings.json` w projekcie; we wzorze to reguła `ask`).
- **Plan ramowy:** etap 5 „teraz”, z zaznaczeniem, że sprawdzenia na świeżym klonie nie zrobiono, choć było pierwsze w kolejności.
- Czekają na odpowiedź użytkownika (punkty z oceny): wersja 2.1.314 w README, sprawdzenie na klonie przed `/user-roleplay`, `SPRZATANIE-CLAUDE.md` do archiwum, dwa zdania tylko z aplikacji w krótkiej wersji zasad, test `scal_ustawienia.py`.
- Nie otwierane (tematy zamknięte): pełne zasady publiczne, „Źródła i licencje” we wzorze, tylko po polsku, stała ścieżka `~/sandbox/centrala`.

## 2026-12-15 – Ocena projektu: punkty 1–5 przyjęte
Użytkownik przyjął wszystkie rekomendacje („wszystko ok”).
- **`SPRZATANIE-CLAUDE.md`** przeniesiony do `docs/archiwum/` z dopiskiem, że dotyczy tylko dawnej paczki `/instaluj`. Powód: na wierzchu repo mylił nowe osoby, które tego kroku nie potrzebują.
- **Krótka wersja zasad** (`skrypty/globalne/CLAUDE.md`): bez linii o zmianie modelu narzędziem aplikacji (w terminalu go nie ma) i bez „dawnego `.claude/starter-wersja`” (nowych osób nie dotyczy). Pełne zasady osobiste bez zmian.
- **Testy `skrypty/scal_ustawienia.py`** (`testy/edytor/test_scal_ustawienia.py`, 11): konflikt wartości z wzorem (wygrywa wzór, raport), poluzowania (usunięte z raportem, dozwolone bez raportu), stary plik bez sandboksa i `$schema`, dawny wyjątek post-mortem, ponowne scalenie bez zmian, zejście na poziomy 2 i 3, ostrzeżenia o ustawieniach lokalnych. (założenie) W `testy/edytor`, bo edytor importuje ten moduł i tam jest już test jego formatu – bez nowej komendy testów. Kod bez zmian: `scal` dubluje folder hooków, gdy podać go też jako istniejącą ścieżkę, ale `./zabezpiecz-projekt` podaje tylko `./zbuduj` i `./narzedzia`.
- **Wersja 2.1.314 w README:** zostaje, teraz z powodem. Dokumentacja ustawień (code.claude.com, settings) podaje przy `permissions.blockWritesOutsideWorkingDirectories` „Requires Claude Code v2.1.314 or later”, a przy `blockReadsOutsideWorkingDirectories` v2.1.257; oba klucze i `sandbox.credentials` są dziś w dokumentacji. Dziennika zmian nie przeczytano całego (1,6 mln znaków), więc wersje innych kluczy wzoru są niesprawdzone. Tryb auto jako tryb startowy bez ustawionego trybu: w dzienniku 2.1.328 (dla części dostawców); „domyślny od 2.1.283” z `skrypty/poziomy-opisy.txt` dalej niesprawdzone.
- **Sprawdzenie na świeżym klonie** (podagent, pusty `HOME`, tylko według README, poziomy 1 i 2): kroki 1–4 przechodzą bez błędu, 294/294 testów na klonie. Poprawki README: autor commitów w wymaganiach (bez niego projekt powstaje bez pierwszego commita – sprawdzone), `claude --version`, że z `--poziom` skrypt nie pyta (i nazwy flag), plik formularza przy `--bez-przegladarki`, jak dopisać `~/.local/bin` do `PATH` (bash i fish). `docs/ograniczenia.md`: bramka nie łapie haseł bez przedrostku (próbny commit z `password = "…"` dał „Bramka: OK” – tak zaprojektowane, by nie było fałszywych alarmów, ale nieopisane). Niesprawdzone: pobranie z GitHuba, kroki 5–6 (brak zalogowanego `claude`), przewodnik w terminalu, formularz w przeglądarce, poziomy 3 i 4, brak `bwrap`/`socat`, starsze Node i Python (sprawdzone na Node 26 i Pythonie 3.14). Odrzucone: minimalne wersje Node i Pythona w README bez sprawdzenia na starszych.

## 2026-12-15 – Ocena projektu: część „Sens i podejście”
- **Wybór:** `/ocena-projektu` ma czwartą część, robioną najpierw: czy problem jest prawdziwy i wart kosztu, jakie gotowe rozwiązania istnieją dla całości i większych części (szukanie w sieci; nazwa, odnośnik, licencja, data ostatniego wydania; otwarte, przy podobnych europejskie), czy wybrane podejście jest od nich lepsze. Gotowe rozwiązanie nierozważone w decyzji to nowy powód do jej otwarcia. Katalog formularza (`project-review`) opisuje cztery części.
- **Dlaczego:** użytkownik pytał, czy ocena sprawdza sens projektu i wymyślanie koła na nowo; trzy dotychczasowe części oceniały projekt tylko według jego własnych dokumentów, a zamknięte decyzje blokowały pytanie o podejście.
- **Odrzucone:** osobny skill (dwa przeglądy całości zamiast jednego).

## 2026-12-15 – Tryb auto domyślny od 2.1.284, nie 2.1.283
- **Wybór:** opis poziomu 3 (`skrypty/poziomy-opisy.txt`) podaje 2.1.284. Dziennik zmian Claude Code: 2.1.283 – sesje u innych dostawców i z wyłączoną telemetrią startują w auto bez ustawionego trybu; 2.1.284 – „on every plan and provider” (terminal i VS Code), `permissions.defaultMode` dalej to nadpisuje (potwierdza wpis poziomu 2: `defaultMode: "default"`). Lista blokowanych akcji z opisu (curl | bash, force push, kasowanie plików sprzed sesji) zgodna z dokumentacją auto mode (sekcja o domyślnych blokadach czytana ze streszczenia, nie dosłownie).
- **Dlaczego:** twierdzenie było otwarte w przekazaniu; 2.1.283 nie dotyczyło zwykłego konta Anthropic.

## 2026-12-15 – Gotowe rozwiązania rozważone (ocena projektu, „Sens i podejście”)
Użytkownik przyjął rekomendacje („b reszta ok”). Szukanie w sieci (podagent, daty sprawdzone na GitHubie 2026-12-15); żadna wcześniejsza decyzja ich nie rozważała.
- **Wtyczki Claude Code** (code.claude.com/docs/en/plugins): niosą skille, hooki i MCP z wersjami i aktualizacją z repozytorium, ale nie `CLAUDE.md` (dokumentacja wprost) ani ustawień uprawnień (brak pola w opisie wtyczki – wniosek). Mogą zastąpić kopiowanie skilli ogólnych i hooka długości sesji przez `./wgraj-ogolne`, nie wzór i poziomy. Wybór: próba po publikacji (plan ramowy, otwarte sprawy); do sprawdzenia, czy kopia wtyczki w pamięci podręcznej nie psuje „Przejmij do centrali”.
- **copier** (MIT, v9.19.1, 2026-10-13): `copier update` scala zmiany szablonu z lokalnymi (trójstronnie) – odpowiednik kierunku wzór → projekt. Odrzucone: brak kierunku projekt → wzór i widoku wielu projektów, pierwsza zależność spoza bibliotek standardowych.
- **git-guardrails** (Matt Pocock, MIT): hook blokujący groźne komendy gita. Blokada wzoru zostaje – ma testy i więcej przypadków. Sprawdzone 2026-12-16: autor zamroził skill (`skills/misc/`, `.out-of-scope/frozen-misc-skills.md` – bez poprawek), a zgłoszone dziury zostają: `git -C <folder> push` omija blokadę, bez `jq` hook przepuszcza wszystko. Nasza blokada obsługuje `-C`, aliasy, `bash -c`, `find -exec`, `xargs` (testy w `testy/blokada-gita.test.js`). Nie wracać bez nowego powodu.
- **Devcontainer Anthropic:** dokumentacja nazywa go przykładem, nie utrzymywanym obrazem; pod Dockera. Poziom 4 (Podman) zostaje.
- **ccusage** (MIT, 2026-12-09), **claude-code-log** (MIT, 2026-11-15): liczą koszty i pokazują rozmowy, nie szukają powtarzanych próśb. Post-mortem zostaje.
- **gitleaks** w bramce wzoru – osobny wpis niżej.
- Bez odpowiednika (jedno przeszukanie, nie dowód): cztery poziomy zapisywane w ustawieniach, edytor wielu projektów w obie strony, post-mortem powtarzanych próśb. Edytor to 7,1 tys. linii i 123 z 262 commitów od 1.12 – (założenie) nowe funkcje edytora tylko z prawdziwego użycia (etap 4).
- Opis poziomu 3: modele trybu auto według code.claude.com/docs/en/permission-modes (Anthropic API: Opus i Sonnet od 4.6, Haiku 5.5, Fable; inny model – sesja startuje z pytaniami). U innych dostawców lista jest węższa (Sonnet od 5, Opus od 4.7) – w opisie pominięte, poziom jest dla konta Anthropic. Nagłówek tego pliku: „Decyzje o centrali”.

## 2026-12-15 – Lekka bramka w samej centrali
- **Wybór (rekomendacja przyjęta):** `.githooks/pre-commit` centrali zatrzymuje tylko pliki z sekretami i prywatne klucze (jak dwie pierwsze części bramki wzoru), włączona w tym klonie `core.hooksPath`; test `testy/bramka-centrali.test.js`.
- **Dlaczego:** repo jest publiczne, a centrala nie miała ani bramki, ani blokady gita (`.claude/` bez `settings.json`, puste `core.hooksPath`).
- **Odrzucone:** pełna bramka wzoru z wyjątkami dla `testy/` (przykładowe tokeny w testach, więcej utrzymania). (założenie) Blokady gita w centrali nie dodano – nie było o nią pytania; klon nie włącza bramki sam (git nie pozwala), stąd linia w `KATALOG.md`.

## 2026-12-15 – Bramka wzoru woła gitleaks, gdy jest w systemie
- **Wybór (użytkownik: „b”):** `wzor/.githooks/pre-commit` po własnych wzorcach uruchamia `gitleaks git --pre-commit --staged --redact -v` (flagi sprawdzone w `--help` zainstalowanej wersji), gdy `gitleaks` jest w `PATH`. Znalezisko (kod 3) zatrzymuje commit z raportem bez wartości i podpowiedzią `gitleaks:allow` / `.gitleaksignore`; inny błąd też zatrzymuje („gitleaks nie zadziałał”). Bez gitleaksa bramka działa jak dotąd. README: wymaganie nieobowiązkowe; `docs/ograniczenia.md`.
- **Dlaczego:** gitleaks (MIT, v8.30.1, aktywny) ma setki reguł, bramka 10 wzorców; bez obowiązkowej zależności.
- **Odrzucone:** gitleaks obowiązkowy (nowa zależność dla każdego); zamiana własnych wzorców (działają bez niczego, też w kontenerze).
- (założenie) Błąd gitleaksa blokuje commit zamiast cichego pominięcia – nie osłabiać sprawdzenia. Katalog formularza bez zmian (opis bramki „pilnuje sekretów” dalej prawdziwy). Do projektów trafia przez „Aktualizuj projekty”. Testy: zaślepka gitleaksa (kody 0, 3, 1) i prawdziwy gitleaks na tokenie Hugging Face (pomijany bez gitleaksa).
- Sprawdzone 2026-12-15 na projekcie próbnym z poziomem izolacja, w bubblewrap odtwarzającym jego sandbox (dom ukryty, bez sieci, `.githooks` tylko do odczytu): commit z tokenem zatrzymany z raportem gitleaksa, czysty przechodzi; `// gitleaks:allow` przepuszcza fałszywy alarm. Niesprawdzone w prawdziwym sandboksie Claude Code (wymaga sesji użytkownika) – różnice: filtr wywołań systemowych i pośrednik sieci, których gitleaks nie potrzebuje.

## 2026-12-16 – `@HANDOVER.md` bez pliku: zostaje bez zmian
- **Sprawdzone:** dziennik zmian Claude Code (cały, `grep` „import”, „@-mention”, „missing”) i strona dokumentacji „memory” nie opisują importu brakującego pliku. W programie 2.1.335 z aplikacji jedyny komunikat o imporcie to pominięcie pliku nietekstowego („Skipping non-text file in @include”); o braku pliku nie ma żadnego. Każdy nowy projekt z wzoru zaczyna bez `HANDOVER.md` (plik poza gitem) i pierwsze sesje działały – brak pliku jest pomijany po cichu.
- **Wybór:** (założenie) linia `@HANDOVER.md` we wzorze bez zmian; bez pustej notatki zakładanej przez `./zaloz-projekt`.
- **Odrzucone:** pusty `HANDOVER.md` w nowym projekcie (zbędny plik, a skill `przekazanie` i tak go nadpisze).
- Niesprawdzone wprost (wymaga zalogowanej sesji): czy model dostaje wtedy jakąkolwiek wzmiankę o brakującym pliku.

## 2026-12-16 – Ostrzeżenie o braku bubblewrap i socat
- **Sprawdzone:** `./zaloz-projekt --poziom izolacja` na kopii centrali z `PATH` bez `bwrap` i `socat` zakładał projekt bez słowa, a wzór ma `failIfUnavailable: true`, więc Claude Code nie uruchomiłby tam żadnej komendy. Przewodnik i tak poleca izolację.
- **Wybór:** (założenie) `ostrzezenie_sandboksa` w `skrypty/poziomy.sh`: na Linuksie przy poziomie izolacja wypisuje, którego programu brak, i komendę instalacji; wołają ją `./zaloz-projekt` i `./zabezpiecz-projekt`. Projekt powstaje dalej (kod 0). Testy w `testy/zaloz-projekt.test.js`.
- **Odrzucone na razie:** zmiana polecanego poziomu w przewodniku, gdy programów brak (zmienia działanie – do karty, jeśli wróci); przerwanie zakładania projektu.

## 2026-12-16 – Starsze Node i Python
- **Sprawdzone:** kopia centrali (`git archive HEAD`) w kontenerze z obrazu `node:22-bookworm`, który był już na dysku: Node 22.23, Python 3.11.2, git 2.39. Testy Pythona przechodzą: edytor 388 (1 pominięty, bo root), formularz 4, post-mortem 5. `./zaloz-projekt` na poziomach izolacja, pytania i swobodnie kończy się kodem 0. `node --test testy/` na Node 22 nie uruchamia żadnego testu („Cannot find module …/testy”): folder jako argument przyjmuje dopiero nowszy Node. Ze wzorcem `'testy/**/*.test.js'` jest 302 z 303 (1 pominięty, bo brak gitleaksa); na Node 26 303 z 303.
- **Wybór:** (założenie) wzorzec plików zamiast folderu w README, `CLAUDE.md`, `KATALOG.md` i komentarzach testów. Wymagania w README: Node.js 22 lub nowszy, Python 3.11 lub nowszy (najstarsze sprawdzone; Node 20 i Python 3.10 nie mają już wsparcia twórców).
- **Odrzucone:** samo `node --test` bez argumentu (działa też na starszych, ale wciąga pliki testów z każdego folderu, także z kopii i worktree w centrali).
- Niesprawdzone: Node 20 i Python 3.10; przewodnik w terminalu i edytor w przeglądarce na starszych wersjach.

## 2026-12-16 – Przewodnik czeka na instalację bubblewrap i socat
- **Wybór użytkownika (karta):** po wyborze poziomu 1 bez `bwrap` albo `socat` przewodnik (`./zaloz-projekt` i `./zabezpiecz-projekt`) pisze, czego brak, podaje jedną komendę instalacji i czeka: Enter sprawdza jeszcze raz, `p` pomija. Poziom polecany bez zmian. Zastępuje „Odrzucone na razie: zmiana polecanego poziomu” z wpisu o ostrzeżeniu. Odrzucone: sama komenda przy liście poziomów, bez czekania (łatwo zapomnieć).
- (założenie) Komenda tylko dla brakujących pakietów, z menedżera rozpoznanego po `ID` i `ID_LIKE` w `/etc/os-release` (pacman, apt, dnf, zypper; plik czytany jako dane). Nieznany system: „menedżerem pakietów swojego systemu”. Ta sama komenda w końcowym ostrzeżeniu.
- (założenie) Koniec wejścia w pauzie nie przerywa zakładania (projekt i tak powstaje, końcowe ostrzeżenie zostaje). Brak opcji „wróć do wyboru poziomu” – zostaje Ctrl+C.
- **Sprawdzone:** testy w `testy/zaloz-projekt.test.js` (komenda dla 6 systemów, pauza, ponowne sprawdzenie); `./zaloz-projekt` w terminalu (sterownik `pty`) bez `socat` na tym komputerze: `sudo pacman -S --needed socat`, Enter → „Nadal brak”, `p` → projekt powstaje. Niesprawdzone: prawdziwa instalacja w trakcie pauzy (test podmienia sprawdzenie), komendy apt/dnf/zypper na tych systemach.

## 2026-12-16 – README po badaniu person
- **Wybór użytkownika:** po symulacji trzech person (`/user-roleplay`, wyniki w `.roleplay/`, poza gitem) README dostaje na górze „Dla kogo” i „Co daje”, krótkie wyjaśnienie bramki, podpowiedź wyboru wersji zasad (1, gdy nie wiesz) i sekcję z czterema poziomami w jednej linii każdy; pełny opis zostaje w `docs/poziomy.md`. Odrzucone: uwaga o macOS/WSL (zostaje jedno zdanie, bez wskazówek).
- (założenie) Pole About na GitHubie uzupełnia użytkownik; tekst podany w rozmowie.
- **Wybór użytkownika (punkt 4 badania):** wymagania podzielone na „Potrzebne zawsze” i „Tylko w niektórych przypadkach”; zdanie, że kroki robi się w terminalu przez kopiowanie i wklejanie; flagi `--poziom` i `--bez-przegladarki` przeniesione z kroków do sekcji „Skróty”. Odrzucone: połączenie kroków 1–3 w jeden blok (ginie wyjaśnienie przy każdej komendzie).
- **Sprawdzone:** `node --test` 306/306; wygląd na GitHubie dopiero po pushu.

## 2026-12-16 – Audyt kontenera: próg commitów
- **Wybór użytkownika (karta):** kontener z samymi własnymi commitami, ale mniej niż 10 (`MIN_KOMMITOW` w `skrypty/edytor/audyt.py`), dostaje „za mało danych” zamiast „za ciasny”. Powód: świeży projekt z jednym commitem startowym od razu dostawał radę przejścia na izolację, wbrew świadomemu wyborowi kontenera. Commity innych autorów dalej dają „w porządku” od razu. Odrzucone: zostawić jak jest; pomijać tylko commit startowy (po pierwszym własnym commicie werdykt i tak wracał).
- (założenie) Próg 10 commitów.
- **Sprawdzone:** projekt próbny z `./zaloz-projekt --poziom kontener` (przed zmianą „za ciasny” z 1 commitem), naprawa przez `./zabezpiecz-projekt --poziom izolacja` działa; testy `testy/edytor/test_audyt.py` (nowy: świeży kontener → za mało danych).

## 2026-12-16 – Koszt skilli: drawing-board ręczny, szkic do post-mortemu
- **Wybór użytkownika:** po przeglądzie kosztu skilli (rozmiar treści, opis na liście przy każdej wiadomości, liczba użyć z zapisów rozmów) `drawing-board` dostaje `disable-model-invocation: true`: użyty 4 razy w 30 dni, a jego długi opis jechał z każdą wiadomością. Agent dalej go proponuje, bo wymieniają go zasady ogólne.
- **Odłożone:** `szkic` ani razu nie użyty w zapisach rozmów (30 dni); sprawdzić przy najbliższym `/post-mortem`, czy wypiera go `wypytaj` albo `prototyp`.
- Pozostałe skille (`engineering`, `css-ui`, `post-mortem`, `one-by-one`, `user-roleplay`) w omówieniu.

## 2026-12-16 – engineering zastąpiony jedną zasadą
- **Wybór użytkownika:** skill `engineering` (około 3000 tokenów, wczytywany przy prawie każdej zmianie kodu) usunięty. Zachowanie zmieniały w nim trzy rzeczy: oszczędne komentarze, brak funkcji na zapas i niezamienianie błędów w pusty wynik; trafiły jako jedna linia „Pisanie kodu” do „Praca z kodem” we wzorze i w pełnych zasadach ogólnych. Zasada o prawdziwych współpracownikach w testach przeszła do `testy-najpierw`; test regresji czerwony przed poprawką był już w `naprawa`. Reszta (upodobania co do JavaScriptu, nazwy, kolejność eksportów) to rzeczy, które model robi sam. Odrzucone: skrócić skill do 10 linii; dołączyć go do `css-ui` (wczytywałby się przy każdej zmianie kodu, także bez ekranu).
- `sprawdz-izolacje` (testy 8 i 27) sprawdza skille globalne na `naprawa` zamiast `engineering`.
- (założenie) Krótka wersja zasad ogólnych nie dostaje tej linii: ma tylko zasady rozmowy, a projekty z centrali mają ją we wzorze.

## 2026-12-16 – post-mortem w częściach, krótszy one-by-one, pułapka w user-roleplay
- **Wybór użytkownika:** `post-mortem` dzieli się na główny plik i `references/` (wzór raportu, format rejestru, typowe błędy skryptu, tryb zbiorczy centrali), czytane dopiero wtedy, gdy są potrzebne; w projekcie tryb centrali i opis błędów nie wchodzą do rozmowy. Wiadomości z sesji dalej czyta główny agent (bez podagenta na Sonnecie: użytkownik woli jakość grupowania). Przepisanie głównego pliku na krótkie kroki – po wypytaniu użytkownika.
- **Wybór użytkownika (karty):** główny plik `post-mortem` przepisany krótszymi zdaniami, te same kroki i działanie (11,5 KB zamiast 14 KB). Zostaje najwyżej 8 wniosków i omawianie po jednym. Odrzucone: przebudowa kroków (łączenie 3 z 4 i 5 z 9 – wymagałaby sprawdzenia na prawdziwym przebiegu); 5 wniosków; lista wniosków naraz.
- `one-by-one` skrócony o około 40% (5,6 → 3,4 KB) bez zmiany działania: bez sekcji o języku i formatowaniu, poziom szczegółu w jednym akapicie, opis bez części angielskich fraz.
- `user-roleplay` dostaje pułapkę panelu przeglądarki (zrzut tylko w karcie z przodu: wykonawcy po kolei, każdy od `tabs_select`); dotąd była tylko w zasadach centrali. Przycięcie `references/run-contracts.md` odłożone: wymaga przejrzenia dotychczasowych przebiegów.

## 2026-12-16 – css-ui: praktyki na telefon i komputer
- **Wybór użytkownika (karty, /wypytaj):** cztery linie (dotyk i wskaźnik, ekran i klawiatura, wydajność, offline i instalacja) po jednej na obszar w „Telefon i komputer”; treść sprawdzona w dokumentacji. Odrzucone: osobny plik z detalami; treść bez sprawdzania.
- Poprawki po sprawdzeniu w MDN: `touch-action: none` (nie samo `touch-action`); `dvh` zmienia się z paskiem przeglądarki, `svh` jest stałe; `viewport-fit=cover` oznaczone jako „zwykle” (MDN go przy `env()` nie opisuje); `passive` jest domyślne na oknie, dokumencie i `body`; do instalacji wystarczy manifest, service worker jest do offline. (założenie) Próg 16 px na iPhonie zostaje jako znane zachowanie z zastrzeżeniem: MDN ani WebKit go nie opisują, potwierdzają go tylko artykuły (np. CSS-Tricks).
- **Źródła:** MDN: Element/setPointerCapture, Pointer_events, CSS/touch-action, CSS/length (dvh, svh, lvh), CSS/env, atrybuty inputmode i autocomplete, Performance/Guides/Lazy_loading, EventTarget/addEventListener (passive), Progressive_web_apps/Guides/Caching i Making_PWAs_installable; WebKit: blog „More Responsive Tapping on iOS” (tylko touch-action: manipulation, bez 16 px); https://css-tricks.com/16px-or-larger-text-prevents-ios-form-zoom/.

## 2026-12-16 – css-ui po omówieniu po kolei
- **Wybór użytkownika (/one-by-one, 6 punktów):** „Wygląd jak reszta aplikacji” i „Telefon i komputer” zostają (bez zdania wstępu o kolejności; nowych linii z MDN nie przycinać, bo doprecyzowują). „Moduły CSS” usunięte (projekty z centrali mają zwykłe pliki stylów ze zmiennymi w `:root`, a moduły wymagają narzędzia budującego). Cztery rozdziały (układ z treści, właściwości logiczne, tokeny, stany) połączone w „Układ i style”, cztery o dostępności w „Dostępność” – po linii z konkretnym narzędziem (`aria-label`, `:focus-visible`, `aria-describedby`). Opis skilla przepisany prościej, z tymi samymi frazami wywołującymi i „formularz”. Odrzucone: skrócenie kroków 1–2 do odwołania do zasad wzoru (skill działa też poza centralą); dołączenie `engineering`.
- Rozmiar bez zmian (około 5,8 KB) mimo czterech nowych linii o telefonie.

## 2026-12-16 – user-roleplay: run-contracts.md krótszy
- **Wybór (założenie agenta, na „dawaj”):** `references/run-contracts.md` 11,5 → 5,7 KB. Trzy dotychczasowe przebiegi (mindme 2026-12-03, README centrali 2026-12-16 ×2) to tylko eksploracja z ux-report: scenariusze, bramka, quick-pulse, flagi i własne persony nieużyte – zostają, ale w kilku liniach. Zostaje pełny opis tego, czego przebiegi używały: domyślne, sekcje raportu (z „ograniczeniami” w każdym zestawie), układ plików, summary.json i result.json (teraz z przykładem całego pliku), zasady prywatności zrzutów. Usunięte: walidacja pól liczb i typów, długi przykład YAML, osobne sekcje zestawów, powtórzenia warunków PASS.
- Odrzucone: usunięcie bramki i scenariuszy (SKILL.md na nie wskazuje, a przydadzą się do sprawdzania po poprawkach).

## 2026-12-16 – Zdania ze skilli Matta Pococka w sześciu skillach ogólnych
- **Wybór (użytkownik, numery z listy):** porównanie z `mattpocock/skills` (MIT): `naprawa` ← diagnosing-bugs (błąd niestały: podnoszenie częstości; bez komendy odtworzenia prośba o dostęp, log albo zgodę na logi; wolne działanie – najpierw pomiar; bez płytkiego testu regresji, brak miejsca na test do raportu), `przekazanie` ← handoff (godzina i „sprawdź `git status` i `git log`” w Stanie; skille przy kroku rekomendowanym), `testy-najpierw` ← tdd (zaślepka zwraca tylko to, co prawdziwa zależność), `post-mortem` ← retro (błąd mechaniczny → automat, wyjątek od „lżejsza wygrywa”), `prototyp` ← prototype (pytanie u góry strony; warianty różnią się układem, nie kolorem, na kopii prawdziwego ekranu; przy zachowaniu logika bez strony i akcja zabroniona), `wypytaj` ← grilling (pytanie tak, żeby polecana opcja była „tak”).
- **Odrzucone:** git-guardrails (wyżej, 2026-12-15); handoff w folderze tymczasowym (u nas `HANDOVER.md` wczytywany przez `CLAUDE.md`); gałąź gita na porzucony prototyp i zgłoszenia na GitHubie (u nas folder w `.gitignore`, decyzja w `docs/decyzje.md`); sprawdzanie zapisu tylko przez interfejs (zderza się z testem ze stałym przykładem danych); diff z czystą kopią przy wymuszonej czerwieni (rzadkie); w `wypytaj` reguła rund i fakty przez podagenta (mamy „najwyżej trzy” i zasadę o podagentach). Post-mortem nie szuka zasad bez skutku (robi to `/przeglad-zasad`, którego post-mortem nie uruchomi – włącza go tylko użytkownik), tylko poleca przegląd, gdy jego termin w mapie minął (użytkownik: „14 ok”). Odrzucenia potwierdzone przez użytkownika.

## 2026-12-16 – Praca na drugim komputerze
- **Wybór użytkownika (/wypytaj, karty):** drugi komputer to Linux z tymi samymi ścieżkami (`~/sandbox/centrala`, `~/sandbox/<projekt>`); synchronizacja gitem przez GitHuba, `push` i `pull` robi użytkownik. Instrukcja: `docs/drugi-komputer.md` (raz: programy, autor, klon centrali, bramka centrali, `wgraj-ogolne`, klon i podpięcie projektów; za każdym razem: commit, krok 1 edytora, push → pull, krok 2 edytora, „dalej”). `~/.claude` nie ma własnej synchronizacji: ręczny rytuał „Przejmij do centrali” przed odejściem i „Wgraj do ~/.claude” po pobraniu.
- (zmienione niżej, ten sam dzień: notatka zostaje poza gitem) **Wybór użytkownika:** `HANDOVER.md` trafia do gita – we wzorze (zdjęty z `.gitignore`), w centrali i w skillu `przekazanie` (osobny commit „Przekazanie: …” tylko z notatką; linię z `.gitignore` starych projektów skill usuwa sam przy najbliższym przekazaniu, bez aktualizacji projektu). Odrzucone: tylko w centrali; zostawić lokalnie. (założenie) W publicznym repo notatka jest publiczna – sekretów w niej nie ma z zasady skilla, a bramka i tak sprawdza commit.
- **Wybór użytkownika:** `./podepnij-projekt <ścieżka>` i karta edytora „Podepnij sklonowane projekty” (nad krokiem 1, tylko gdy jest co podpiąć). Klon nie ma `.git/config`, więc bramka przed commitem jest wyłączona, a sandbox projektu nie zna autora commitów. Skrypt włącza `core.hooksPath .githooks` (własnych hooków i braku `.githooks/pre-commit` nie rusza – wtedy poleca `zabezpiecz-projekt`), wpisuje autora z konfiguracji gita i dopisuje projekt do `projekty.lista`. Odrzucone: same komendy w instrukcji (łatwo pominąć); `./zaloz-projekt` na klonie (drugi raz cały start z formularzem); `./zabezpiecz-projekt` (wymaga znajomości poziomu i scala ustawienia).
- (założenie) Projekt „z centrali” rozpoznany jak w `./zaloz-projekt` (`.claude/centrala-wersja`, `starter-wersja` albo `MOJA-KONFIGURACJA.md`); inny folder – błąd z podpowiedzią `zaloz-projekt`, a w edytorze bez sprawy.
- **Odrzucone drogi pracy zdalnej:** Remote Control (wymaga włączonego pierwszego komputera); sesja w chmurze (bez `~/.claude`, poziomów i edytora); zgłoszenia na GitHubie jako notatka przekazania (decyzja 2026-12-16, wyżej).
- Sprawdzone na czystej kopii (`HOME` w scratchpadzie, klon centrali i projektu z dysku): `wgraj-ogolne`, `podepnij-projekt` (drugi raz „nic do zmiany”), bramka projektu i centrali zatrzymują commit z `.env`. Niesprawdzone: prawdziwy drugi komputer, `git clone` z GitHuba przez SSH.

## 2026-12-16 – Podagenci nie niżej niż Sonnet
- **Wybór użytkownika:** podagenci nigdy na Haiku. Zapisy podagentów pokazały Haiku tylko we wbudowanych `web-fetch` (47 razy) i `claude-code-guide` (raz): ich definicja ma własny model, który wygrywa z `CLAUDE_CODE_SUBAGENT_MODEL=sonnet`. Zasada w `skrypty/globalne/osobiste/CLAUDE.md`: `model` podawany wprost każdemu podagentowi, także wbudowanym.
- **Odrzucone:** własne definicje tych agentów w `~/.claude/agents/` (niepewne, czy zastępują wbudowane o tej samej nazwie). (założenie) Tylko zasady osobiste; wzór i krótka wersja ogólna bez zmian, bo to preferencja użytkownika.

## 2026-12-16 – Notatki przekazania poza gitem, przenoszone paczką
- **Wybór użytkownika:** po sprawdzeniu, że wszystkie pięć repozytoriów na GitHubie jest publicznych, `HANDOVER.md` zostaje poza gitem (wzór, centrala i skill `przekazanie` jak przed zmianą; niewysłany commit z notatką centrali usunięty z historii przed `push`). Na drugi komputer notatki przenosi `./przenies-notatki`: `spakuj` – wszystkie `HANDOVER.md` z repozytoriów w `~/sandbox` i z `projekty.lista` do `~/notatki-centrali-<data>.tar.gz` z instrukcją `PRZECZYTAJ.txt` w paczce (prośba użytkownika), ostrzega o niezacommitowanych i niewysłanych zmianach; `rozpakuj` – notatki na miejsca, poprzednią odkłada do `~/notatki-poprzednie/<data>/`, projekt, którego nie ma, pomija z podpowiedzią. Paczka przenoszona pendrivem albo `scp`, nigdy przez GitHuba. Odrzucone: repozytoria prywatne; ręczne kopiowanie pliku po pliku.
- (założenie) Ścieżki w paczce względem katalogu domowego (te same miejsca na obu komputerach); rozpakowanie przyjmuje tylko `PRZECZYTAJ.txt` i `notatki/<ścieżka>/HANDOVER.md`, bez `..` i ścieżek bezwzględnych – inna paczka to błąd bez zmian.
- (założenie) Inne pliki poza gitem (wyniki `/post-mortem`, `_prototyp/`, ustawienia edytora) nie trafiają do paczki: powstają od nowa albo dotyczą jednego komputera. `globtroter/public/mapy/` – do sprawdzenia przy przenosinach, skąd się bierze.

## 2026-12-16 – Autor commitów: adres noreply GitHuba
- **Wybór użytkownika:** repozytoria są publiczne, więc commity podpisuje `piotrszostak <70960533+piotrszostak@users.noreply.github.com>` – w `~/.gitconfig` (skąd skrypty centrali biorą autora dla nowych projektów) i w `.git/config` budzet, centrala, dlad, globtroter, mindme, przepisy. Stare commity (mindme z gmailem, reszta z adresem proton) zostają w historii; przepisanie historii i force-push odrzucone bez osobnej decyzji. Odrzucone: zostawić adres proton.

## 2026-12-16 – Drobiazgi i sprawdzenia z zadania przed raportem
- **Wybór użytkownika (post-mortem, `zadania-oddawane-mnie`):** punkt „Koniec zadania” rozszerzony w zasadach osobistych i we wzorze: drobiazg albo sprawdzenie, które należą do zadania i agent może je zrobić sam (także na kopii albo projekcie próbnym), robi przed raportem; w „czego nie sprawdzono” i w podpowiedziach zostaje tylko to, czego nie może, albo nowa praca. Powód: 7 razy w 6 sesjach agent oddawał taką pracę jako „następny krok”, bo punkty o raporcie i podpowiedziach ciągnęły w drugą stronę niż „Ręczne kroki… robisz sam”. Opis wpisu „Uczciwy raport po zadaniu” w katalogu formularza uzupełniony.
- (założenie) Krótka wersja zasad ogólnych bez zmian – nie ma punktu „Koniec zadania”.

## 2026-12-16 – Wtyczka Claude Code dla skilli ogólnych: próba, zostaje kopiowanie
- **Próba (post-mortem `reczne-wgrywanie-ogolnych`, Claude Code 2.1.335, kopia `HOME` w scratchpadzie):** `skrypty/globalne` z `.claude-plugin/marketplace.json` (wtyczka `ogolne`, `source: "./"`) i `plugin.json`; `claude plugin marketplace add <folder>` i `claude plugin install ogolne@centrala` przechodzą bez pytań. Wtyczka czyta skille wprost z folderu (`readFromFolder`, dokumentacja: lokalny katalog „loads in place”, bez podbijania wersji); skill dodany w źródle po instalacji widać od razu w `claude plugin details`. Rozmowy z modelem nie sprawdzono (brak logowania).
- **Koszty:** skille dostają przedrostek (`/ogolne:przekazanie`, dokumentacja: „/<plugin>:<directory>”), więc zmieniają się nazwy w zasadach, katalogu i nawykach; wtyczka włącza się w całości, więc wyłączanie pojedynczych skilli w edytorze (`.claude/skille-wylaczone`) przestaje działać; obok kopii w `~/.claude/skills` byłyby dwa komplety, więc `./wgraj-ogolne` i kolumna skilli edytora (`globalne.py`) do przebudowy; niezacommitowana zmiana w centrali od razu działa we wszystkich sesjach. Zasad (`CLAUDE.md`) wtyczka nie niesie, więc przycisk „Wgraj do ~/.claude” zostaje i tak.
- **Wybór użytkownika (rekomendacja):** zostaje kopiowanie przez `./wgraj-ogolne` i przycisk w edytorze. Odrzucone: przejście na wtyczkę (koszty wyżej, zysk tylko przy zmianach samych skilli); próba dowiązań `~/.claude/skills` do centrali (nazwy i wyłączanie by zostały, ale nie wiadomo, czy Claude Code czyta dowiązane skille, a wymaga to sesji użytkownika). Wracać tylko przy nowym powodzie (np. dużo częstsze zmiany skilli albo publikacja wtyczki dla innych).

## 2026-12-16 – Zajęty port podglądu: autoPort i pułapka

- **Problem:** `preview_start` kończył się „Port configured is already in use” (centrala 4 razy w 4 sesjach, dlad 2 razy; post-mortem `port-podgladu-zajety`). Przyczyna w centrali: stary `python3` z innej rozmowy dalej trzymał 8765.
- **Wybór użytkownika (rekomendacja):** automat plus krótka pułapka. Wpis `formularz` w `.claude/launch.json` ma `"autoPort": true` (dokumentacja aplikacji desktopowej: przy zajętym porcie panel daje wolny i przekazuje go w `PORT`), a serwer startuje przez `sh -c` z `${PORT:-8765}`, bo `http.server` bierze port jako argument pozycyjny, którego panel nie przepisuje. Sprawdzone: przy zajętym 8765 panel dał 8766, formularz załadował style i skrypty. Pułapka w `CLAUDE.md` centrali i punkt „Panel podglądu” we wzorze (praktyka `see-it-work` w katalogu): najpierw `preview_list`, dopiero potem nowa nazwa i port – na przypadek wpisu z innej rozmowy, którego autoPort może nie obejść (niesprawdzone). Skill `podglad-edytora`: tymczasowy wpis też z `autoPort`, port edytora z `PORT`.
- **Odrzucone:** sama pułapka (agent dalej trafia na błąd); sam automat (bez wyjścia, gdy autoPort nie pomoże).

## 2026-12-16 – mindme: gmail usunięty z historii

- **Wybór użytkownika** (zmienia decyzję z tego samego dnia o autorze commitów): adres gmail zastąpiony adresem noreply GitHuba we wszystkich 522 commitach mindme (gałęzie i tag `v0.4.0`), narzędziem `git filter-branch --env-filter`. Wbudowane w gita, więc nic nie trzeba instalować. Przed zmianą pełna kopia repozytorium w `~/sandbox/mindme-kopia-przed-przepisaniem-2026-12-16`. Sprawdzone: brak gmaila w adresach i opisach commitów, pliki na czubku `main` identyczne (to samo drzewo), liczba commitów ta sama (293). Force-push zrobił użytkownik (main i tag). Pułapka: `filter-branch` nie zmienia podpisu twórcy tagu z adnotacją (`tagger`), więc GitHub odrzucił tag błędem GH007; tag odtworzony `git tag -f -a` z tą samą treścią i datą (`GIT_COMMITTER_DATE`). Stare commity z gmailem mogą jeszcze jakiś czas być dostępne na GitHubie po swoim identyfikatorze; ostateczne usunięcie przez GitHub Support.
- **Odrzucone:** `git filter-repo` (nowe narzędzie do instalacji, przy samej zamianie adresu bez zysku); zostawienie historii.

## 2026-12-17 – Edytor: objaśnienie kroku „Aktualizuj projekty” o kosztach

- **Wybór użytkownika:** objaśnienie (i) przy kroku 3 mówi, kiedy aktualizacja kosztuje tokeny i kiedy warto ją odłożyć, w punktach zamiast jednego akapitu. Proste zmiany „Aktualizuj” nanosi bez Claude'a (bez tokenów); tokeny zużywa tylko `/aktualizuj-projekt` przy konfliktach i ustawieniach, więc drobne zmiany warto zbierać, chyba że dotyczą izolacji, ustawień albo hooków albo przeszkadzają w bieżącej pracy. Najlepiej na początku nowej sesji w projekcie.
- **Założenie:** listy w objaśnieniu biorą istniejącą klasę `.kroki` (jak w panelu aktualizacji); inne objaśnienia bez zmian.
- **Ciąg dalszy (wybór użytkownika):** te same punkty we wzorze, w skillu `aktualizuj-projekt`: przy długiej rozmowie skill na starcie proponuje nową sesję, a gdy w planie są same drobne zmiany (bez izolacji, ustawień i hooków, niepotrzebne w bieżącej pracy), mówi, że można je odłożyć i zostawić `.centrala-aktualizacja/`; decyduje użytkownik. **Założenie:** `formularz/katalog.js` bez zmian – skill już w nim jest, a jego opis w formularzu dalej pasuje.

## 2026-12-17 – Wzór: narzędzia tylko do odczytu podglądu i artefaktów bez pytania

- **Wybór (propozycja z projektu dlad, `uprawnienia-odczyt-mcp.md`):** `permissions.allow` we wszystkich czterech poziomach (`wzor/.claude/settings.json` i `skrypty/ustawienia-*.json`): `mcp__Claude_Browser__find`, `read_console_messages`, `tabs_context`, `preview_logs`, `mcp__claude-artifacts__get_artifact`, `read_artifact`. Powód: każdy projekt ogląda zmiany w panelu podglądu, a te narzędzia niczego nie zmieniają, więc pytanie o zgodę tylko przerywa pracę.
- **Założenie:** dokładnie lista z propozycji, bez dopisywania innych narzędzi do odczytu (np. `read_page`) – nie było ich w pomiarze `/fewer-permission-prompts`. Edytor dostał polskie opisy tych narzędzi (`OPISY` w `uprawnienia.py`). Dwa testy edytora zakładały pusty `allow` poziomu: teraz dopisują do listy zamiast ją nadpisywać. `formularz/katalog.js` bez zmian – to ustawienie, nie zasada ani skill.
- **Odrzucone:** tylko poziom z izolacją (dlad i inne projekty z pytaniami pytają najczęściej); `mcp__Claude_Browser__*` w całości (zawiera klikanie i wpisywanie).

## 2026-12-17 – Wzór: autoPort z wyjątkiem dla stałego portu; edytor pokazuje trwającą aktualizację

- **Zgłoszenie użytkownika:** dwa projekty po aktualizacji odrzuciły `autoPort`, bo potrzebują stałego portu: przepisy (`adb reverse` na 8123 do przeglądu na telefonie), dlad (serwer odrzuca port spoza `DLAD_PORT`, błąd `bad_host`). Punkt „Panel podglądu” we wzorze dostał wyjątek: gdy na stałym porcie coś polega, wpis zostaje bez `autoPort`, krok z `preview_list` zostaje, powód trafia do `CLAUDE.md` projektu. Katalog bez zmian (ta sama praktyka `see-it-work`).
- **Edytor (założenie agenta, zgłoszenie „nie widać, że kliknąłem”):** „Aktualizuj” i „Aktualizuj wszystkie” od razu zmieniają się w wyłączony przycisk z kółkiem i napisem „Aktualizuję…”, a komunikat na dole podaje projekt (przy wszystkich: „2 z 5”). Pomocnik `zajety` w `app.js` do użycia przy innych długich akcjach.

## 2026-12-17 – Edytor: propozycja „ustawienie” z opisem wokół bloku json

- **Wybór użytkownika:** gdy pod nagłówkiem propozycji „ustawienie” jest opis i dokładnie jeden blok ```json (albo ``` bez języka), edytor bierze sam blok, a opis pokazuje jako notatkę (jak przy zasadach). Powód: propozycja z dlad (`uprawnienia-odczyt-mcp.md`) z jednym zdaniem nad blokiem była „nieczytelna”, a agenci w projektach naturalnie dopisują taki opis.
- **Założenie:** dwa bloki json albo blok innego języka dalej dają „to nie poprawny JSON” i zlecenie dla sesji centrali; zasada we wzorze („samym fragmentem JSON”) bez zmian. Sprawdzone testami i w podglądzie edytora na kopii dlad.
- **Odrzucone:** tylko ostrzejsza zasada we wzorze (agenci i tak się mylą, a stare propozycje zostałyby nieczytelne); zostawienie jak jest.

## 2026-12-17 – Wzór: bramka i narzędzia projektu to nie „ustawienie” dla centrali

- **Wybór:** w „Granicach pracy” zdanie, że `zbuduj`, `narzedzia/` i `.githooks/` (np. `SPRAWDZANE` i `SPRAWDZENIE`) agent zmienia sam narzędziami Edit i Write po zgodzie w oknie, także bez kontenera, a nie propozycją do centrali. Dotąd zasada wspominała je tylko przy kontenerze. Powód: propozycja z migracji (`bramka-sprawdzenie.md`, `rodzaj: ustawienie` z blokiem sh) – agent bez kontenera uznał bramkę za ustawienie, a edytor nie mógł jej nanieść („nie poprawny JSON”).
- **Założenie:** sama treść propozycji (ścieżki i `tests/sprawdz` migracji) dotyczy tylko tego projektu, więc nie trafia do centrali; użytkownik pomija ją w edytorze, a bramkę migracji ustawia tamtejsza sesja.
- **Odrzucone:** edytor nanoszący zmiany w `.githooks/` (to plik projektu, który agent zmienia sam za zgodą).

## 2026-12-17 – Edytor: zabezpieczenie to nie dołączenie do centrali

- **Wybór użytkownika:** dwa zdania w edytorze. W oknie „wersja centrali nieznana” (aktualizacja): zabezpieczenie daje tylko blokady, bez zasad, skilli i wersji; dołącza `./zaloz-projekt`, które działa na istniejącym folderze i niczego nie kasuje. W oknie zmiany poziomu i w naprawie poziomu z audytu: zmiana daje tylko zabezpieczenia – tylko w projekcie bez zapisanej wersji centrali (`z_centrali` z `miejsca.z_centrali`). Powód: migracja zabezpieczona na polecenie audytu wyglądała na dołączoną, a odesłanie do „załóż” brzmiało jak nowy projekt.
- (założenie) `z_centrali` poza `naprawa` w wyniku audytu, żeby nie zmieniać odcisku i nie przywracać pominiętych werdyktów.
- **Odrzucone:** łączenie obu skryptów (zabezpieczenie działa też w cudzych projektach i przy zmianie poziomu, decyzja z 2026-11-29).

## 2026-12-17 – Edytor: nagłówek „Edytor centrali”, bez strzałek między krokami

- **Wybór użytkownika (zrzut z dopiskami):** nagłówek strony i tytuł karty przeglądarki „Edytor centrali” zamiast „Edytuj” i „Centrala – edytor”; napisy „↓ potem” i „↓ na koniec” między krokami „Do zrobienia” niepotrzebne (zmienia decyzję z makiet, wpis wyżej). Kolejność niosą numery kroków i zdanie „Rób od góry”.
- (założenie) Usunięte też „↓ potem” nad kartą podpinania klonów i „↓ osobno” nad audytem poziomu – ten sam rodzaj napisu; osobność audytu pokazuje tarcza zamiast numeru.

## 2026-12-17 – Edytor: plakietka „bez wersji”

- **Wybór użytkownika:** w pasku bocznym projekt bez znanej wersji centrali ma plakietkę z napisem „bez wersji” (szare tło jak inne plakietki) zamiast samego pytajnika; ✓ przy aktualnych zostaje. Pełny opis w dymku.

## 2026-12-20 – Poziom 4: zmiany bramki i narzędzi przez propozycję nanoszoną przy starcie kontenera

Sprawdzenie poziomów 3 i 4 na świeżym klonie: w kontenerze `zbuduj`, `narzedzia/` i `.githooks/` są tylko do odczytu („Read-only file system”, decyzja z 2026-11-29), a podmana w środku nie ma. `/nowy-projekt` i zasada wzoru kazały agentowi ustawić tam bramkę (`SPRAWDZANE`, `SPRAWDZENIE`) i kontener narzędzi – na poziomie 4 utknąłby na tym kroku.

- **Wybór użytkownika (karta):** naniesienie przy starcie. Agent zapisuje nowe wersje w `.claude/kontener/do-naniesienia/` (ścieżki jak w projekcie); `./claude-w-kontenerze` przed uruchomieniem kontenera pokazuje różnicę (`git diff --no-index`) i pyta „t – tak / n – odrzuć / p – później”. Po „t” podmienia pliki, a commit robi agent w sesji (przez bramkę).
- **Odrzucone:** osobne uruchomienie z zapisywalnymi plikami (w tej sesji agent zmienia je bez pytań); łatka nakładana ręcznie poza kontenerem (ręczny krok za każdym razem).
- (założenie) Przyjmowane tylko zwykłe pliki `zbuduj`, `narzedzia/**`, `.githooks/**`; resztę (ustawienia, hooki Claude Code, sam skrypt, dowiązania – dowiązanie mogłoby wciągnąć do projektu plik spoza niego) skrypt wymienia jako pominiętą. Folder propozycji (albo folder nad nim) jako dowiązanie – odmowa bez naniesienia. Usuwania plików propozycja nie obsługuje.
- (założenie) `zbuduj` i pliki w `.githooks/` po naniesieniu dostają prawo wykonania (Write w kontenerze zapisuje nowy plik bez niego).
- (założenie) Koniec wejścia (bez terminala) = „później”: nic nie naniesione, propozycja zostaje.
- Narzędzia języka na poziomie 4 idą do `.claude/kontener/Containerfile` (zapisywalny, obraz przebudowuje się po zmianie sumy); krok „kontener narzędzi” w `/nowy-projekt` bez karty, `./zbuduj` zostaje zaślepką.
- Nowa zasada wzoru jest w grupie „Zawsze” katalogu formularza, nie w „Izolacji”: formularz na poziomach innych niż izolacja przenosi zasady o granicach pracy do wyłączonych, a ta dotyczy właśnie poziomu 4.

## 2026-12-20 – Zdanie o plikach bramki na wszystkich poziomach

- Zdanie o `zbuduj`, `narzedzia/`, `.githooks/` („pliki projektu, zmieniasz Edit/Write po zgodzie”) wydzielone z linii o blokadach w osobny punkt wzoru w grupie „Zawsze” katalogu formularza. Powód: linia o blokadach jest w grupie „Izolacja”, więc na poziomach 2–4 formularz ją wyłączał, a decyzja z 2026-12-17 chciała tego zdania wszędzie.
- (założenie) „Bash ich nie zmieni” zastąpione poleceniem „nie Bashem”: na poziomach 2–3 nie ma sandboxa, więc to nie byłaby prawda. Dopisek „wyjątek: poziom kontenera, niżej” wiąże zdanie z następnym punktem.

## 2026-12-20 – Nanoszenie propozycji z kontenera: poprawki z przeglądu ultra

- Skrypt `claude-w-kontenerze` pokazuje różnicę i nanosi z prywatnej kopii propozycji (`mktemp -d`, `cp -RP`). Powód: kontener tego samego projektu mógł w czasie pytania podmienić plik już po pokazaniu różnicy.
- Cel w projekcie bez dowiązań po drodze (`zbuduj`, `narzedzia/…`), sprawdzany przy liczeniu i jeszcze raz tuż przed zapisem; `cp --remove-destination`. Powód: brakujące `zbuduj` albo `narzedzia/` kontener mógł utworzyć jako dowiązanie poza projekt, a `cp` i `chmod` poszłyby za nim.
- Przyjmowane tylko pliki tekstowe: poprawne UTF-8, bez znaków sterujących poza tabulatorem i końcem linii (także C1), nazwy z `[A-Za-z0-9._+/-]`; pominięte nazwy wypisane przez `%q`. Powód: powrót karetki i sekwencje ESC mogły ukryć w różnicy linie, które użytkownik zatwierdza.
- Pytanie tylko w terminalu (`-t 0` i `-t 2`); bez terminala jedna linia „zapytam przy uruchomieniu w terminalu”, propozycja zostaje, wejście idzie nietknięte do kontenera. Zastępuje założenie „koniec wejścia = później” w zakresie wejścia z potoku. Odrzucone: czytanie odpowiedzi z `/dev/tty` – skrypt uruchomiony w tle z terminalem i tak by zawisł.
- (założenie) Testy podają odpowiedź przez `script` (util-linux), który daje skryptowi terminal.
- Instrukcje: `/nowy-projekt` – `SPRAWDZENIE` na poziomie `kontener` to zwykłe komendy, nie `./zbuduj sprawdz`; `/aktualizuj-projekt` i `formularz/START.md` – zmiany `zbuduj`, `narzedzia/`, `.githooks/` na poziomie `kontener` przez `.claude/kontener/do-naniesienia/`; START nie dopisuje już własnej linii o kontenerze, bo mówi to zasada wzoru.
- Zostawione: brakujące `zbuduj` kontener może utworzyć jako własny plik, który bramka uruchomi potem na komputerze (to było przed tą zmianą; projekty z centrali mają zaślepkę, więc dotyczy tylko projektów zabezpieczonych bez niej).

## 2026-12-20 – Skill /szybki-start

- Nowy skill ogólny `szybki-start` (`skrypty/globalne/skills/`, do wszystkich projektów przez `./wgraj-ogolne`), uruchamiany tylko ręcznie. Wypisuje etapy i kroki bieżącego etapu, poprawia niespójności, robi wolne kroki po kolei do wyczerpania, a sprawy dla użytkownika zadaje naraz na końcu, numerowane z rekomendacjami. Powód: start sesji po wcześniejszym wypytaniu, gdy użytkownik ma mało limitu i chce odpowiedzieć raz. Odrzucone: skill tylko we wzorze (nie dotarłby do starych projektów i centrali).
- Plan w pliku: istniejący plik planu projektu (np. `docs/plan-ramowy.md`), inaczej `docs/plan.md` zakładany z notatki, decyzji i gita. Odrzucone: plan tylko w rozmowie (za każdym razem od zera, niestabilny).
- Niespójności: oczywiste (plan lub notatka wobec gita) poprawia sam; sprzeczne decyzje lub zasady tylko zgłasza i blokują jedynie zależne kroki – gdy dotyczą kierunku całego etapu, nie rusza żadnego. Odrzucone: zatrzymanie na każdej sprzeczności.
- „dalej” bez zmian (bez przeglądu). Odrzucone: „dalej” uruchamia skill (droższy każdy start).
- (założenie) Praktyka w formularzu „Szybki start sesji” z wyborem „Proponuj”.

## 2026-12-20 – Polskie nazwy skilli; mniej powtórzeń ze skilli (przegląd skilli, pkt 5–7)
- Wybór użytkownika: skille z nazwą tylko angielską dostają polską: `one-by-one` → `po-kolei`, `terminal-walkthrough` → `w-terminalu`, `user-roleplay` → `persony`, `drawing-board` → `brief-makiet`. `post-mortem` zostaje (słowo używane też po polsku; zmiana na `przeglad-sesji` cofnięta na prośbę użytkownika). Opis każdego skilla podaje dawną nazwę, żeby stare słowa dalej go włączały.
- `po-kolei` i `post-mortem` mówią do agenta („użytkownik”), nie w pierwszej osobie, jak reszta skilli. Folder wyników `.post-mortem/` bez zmian.
- (założenie) Identyfikatory praktyk w `formularz/katalog.js` (`one-by-one`, `terminal-walkthrough`, `user-roleplay`, `drawing-board`) zostają – formularz zapisuje wybory pod nimi w pamięci przeglądarki; zmieniają się tylko nazwy skilli w praktykach i teksty. Wpisy wyżej w tym pliku zostają ze starymi nazwami (historia).
- `/w-terminalu` w „Zaproponuj w porę” (pełne zasady i wzór): gdy zmianę w systemie poza projektem (pakiety, usługi, sprzątanie dysku) użytkownik musi uruchomić sam, np. przez `sudo`. Pytanie literami zamiast karty zostaje (celowe w terminalu).
- Powtórzenia: ze skilli usunięte zdania, które powtarzają zasadę „Tokeny” (`testy-najpierw`: testy jednego obszaru, całość przed commitem; `ocena-projektu`: `grep -n` i fragmenty); w `naprawa` zdanie o drugiej nieudanej próbie zostaje (skill działa też w projektach spoza wzoru), ale z treścią jak w zasadzie („1–2 inne podejścia”). (założenie) Powtórzeń między pełnymi zasadami a wzorem nie ruszam – temat zamknięty 2026-11-29 i 2026-12-15.
- Uzupełnienie (wybór użytkownika, ten sam dzień): nazwy, które mówią, co skill robi: `w-terminalu` → `komendy-po-jednej`, `persony` → `symulacja-uzytkownikow`, `brief-makiet` → `makiety` (rzeczownik jak `szkic` i `prototyp`; opis mówi, że skill pisze zamówienie, a makiety rysuje inne narzędzie). Odrzucone: `sam-uruchamiam`, `prowadz-w-terminalu`, `oczami-uzytkownikow`, `gdzie-sie-gubia`, `zamowienie-makiet`, `projekt-ekranu` (myli się z projektem-folderem). Nazwy `w-terminalu`, `persony`, `brief-makiet` nie trafiły do `~/.claude`, więc opis podaje tylko angielskie dawne nazwy (przy `makiety` też `brief-makiet`).

## 2026-12-20 – Audyt poziomu: wiele domen z jednej komendy i wyjątki dla podkomend
- Wybór użytkownika (karta): audyt w edytorze zaproponował migracji 20 wyjątków dla serwerów lustrzanych Archa (jedna komenda `pacman -Sy` w `bin/migracja import`, 3 razy) i `systemctl *` poza sandboxem, choć blokowany był tylko odczyt (`systemctl list-unit-files`). Poprawione oba.
- Domeny: gdy w jednej komendzie sandbox zablokował co najmniej 5 domen (`PROG_ROZPROSZENIA`, założenie), to obchodzenie listy serwerów – za następnym razem będą inne. Takie domeny nie stają się wyjątkami; powtórzone (próg jak blokad) dają „do przejrzenia” bez naprawy, z przykładem komendy. Mniej domen w jednej komendzie liczy się jak dotąd.
- Programy z podkomendą (`podman`, `docker`, `adb`, `fastboot`, `systemctl`, `busctl`, `flatpak`, `gdbus`, `sudo`, `pkexec`): wyjątek to początek komendy do podkomendy włącznie, z opcjami przed nią (np. `systemctl --user list-unit-files *`, `sudo pacman *`), bo `excludedCommands` dopasowuje początek komendy. Reszta programów bez zmian (`notify-send *`). Istniejący wyjątek dla całego programu obejmuje podkomendy.
- (założenie) Wersja pamięci audytu 4 – stare podsumowania liczone od nowa. Zmieniona naprawa zmienia odcisk, więc wcześniej pominięte karty audytu mogą wrócić raz.
- Odrzucone: wspólna domena nadrzędna jako wyjątek (lustra mają różne domeny); cały program poza sandboxem jak dotąd.
- Niesprawdzone: wyjątek z podkomendą w prawdziwej sesji Claude Code (wymaga logowania); format `program podkomenda *` taki sam jak istniejące `git merge *` we wzorze.

## 2026-12-25 – Wzór bez wklejonych propozycji, katalog zgodny z zasadami z edytora
- Z końca `wzor/CLAUDE.md` usunięte linie z commitów `0fe5b89` i `233e339`: treść propozycji `nazwa-propozycji-projektu` (przepisy) i `wzor-usun-notatke-o-propozycjach` (dlad), czyli opisy zadań dla centrali, przejęte w edytorze jako zasady. Część trafiła do `portfolio` – usuwa ją aktualizacja projektu.
- `formularz/katalog.js`: praktyka `handoff` wskazuje nowe brzmienie zasady o przekazaniu (zmiana z edytora). Przez stare odwołanie nie przechodził test katalogu, a z nim `przejmij-ogolne` nie robiło commita.
- Otwarte (pomysł z przepisów): rozdzielić w edytorze propozycje `cel: projekt` od tych dla centrali – osobny folder `.claude/do-projektu/` albo osobna sekcja „Zmiany tylko w tym projekcie”.

## 2026-12-25 – Przegląd zasad: edytor odróżnia zadanie od zasady i pilnuje katalogu
- Wybór użytkownika (wszystkie 5 propozycji przeglądu). Następny przegląd 2027-01-25.
- **Propozycja `rodzaj: zasada` to same punkty „- ”** (z wciętymi wierszami). Akapit, lista numerowana albo luźny wiersz: pozycja ze zleceniem dla sesji centrali i „Pomiń”, bez „Przejmij”. Powód: trzy razy opis zadania trafił do zasad (przepisy, dlad, migracja).
- **Nowy początek zasady wzoru** (edycja w tabeli albo przejęta propozycja) poprawia odwołanie w `formularz/katalog.js` w tym samym commicie. Nowa albo usunięta zasada: zostaje uwaga, bo praktykę wybiera człowiek. Odrzucone: blokada takiej zmiany (zatrzymałaby zwykłą pracę w edytorze); samo ostrzeżenie jak dotąd (przeoczone, `przejmij-ogolne` przestało robić commity).
- Edytor zapisuje we wzorze jeden plik spoza `wzor/`: dokładnie `formularz/katalog.js`.
- **Pełne zasady:** akapit o narzędziach po włączeniu izolacji skrócony do jednego punktu. Otwarte (z migracji): test w `sprawdz-izolacje`, że komendy ze `SPRAWDZENIE` w bramce działają.
- **`./wgraj-ogolne` dopisuje `attribution`** (bez podpisu Claude), gdy użytkownik nie ma własnego wyboru. Powód: na nowym komputerze ustawienia nie było, choć mapa je opisywała.
- **Mapa `~/.claude/MOJA-KONFIGURACJA.md`** napisana od nowa z `skrypty/globalne/MOJA-KONFIGURACJA.md` (doszły podagenci i przypomnienie), poprzednia w `~/.claude/skille-poprzednie/`.

## 2026-12-25 – Zasada o narzędziach z katalogu domowego w katalogu formularza

- Zasada przejęta z launchera („Narzędzia z katalogu domowego…”) trafiła do grupy `isolation` w `formularz/katalog.js`, obok zasady o odmowie sandboksa. Powód: dotyczy tylko sandboksa, więc na innych poziomach formularz ją wyłącza. Bez wpisu padał test katalogu i 8 testów `przejmij-ogolne`. (Założenie: wybór grupy mój.)

## 2026-12-25 – Skrypt wołający adb też potrzebuje wyjątku spod sandboksa

- Propozycja z launchera (`adb-skrypty-poza-sandboksem.md`, `cel: projekt`): trzy wyjątki `sh scripts/… *` dotyczą tylko launchera, więc nie trafiły do wzoru (wzór ma już `adb *`). Ogólna lekcja – skrypt z adb idzie do sandboksa, który nie widzi USB, i potrzebuje własnego wyjątku w dokładnej postaci komendy – dopisana do punktu „Sandbox” skilla ogólnego `na-telefonie`. Katalog bez zmian (ta sama praktyka `on-phone`). Odrzucone: wyjątek dla wszystkich skryptów (`sh *` otworzyłby każdą komendę). (Założenie: miejsce w skillu moje.)
- **Zasada o propozycji ustawień** (wzór, ogólne krótkie i pełne): fragment JSON to jeden blok ```json z obiektem od korzenia pliku (przykład z `sandbox.excludedCommands`), a listy edytor dopisuje do istniejących. Powód: agent launchera wkleił same elementy listy i edytor odrzucił propozycję („Extra data”). Początek zasady bez zmian, więc katalog też. Odrzucone: edytor przyjmujący same elementy listy (nie wie, do którego klucza).

## 2026-12-26 – Aktualizacja projektów i propozycje z projektów (z sesji centrali)

- **Aktualizacja do 6a03f32** w budzet, dlad, launcher, migracja, mindme, portfolio, przepisy – na prośbę użytkownika z sesji centrali, różnicą wzoru naniesioną w `CLAUDE.md` każdego projektu (szczegóły i pominięte w `docs/decyzje.md` projektów). Budżet: zmiany dodane bez commita – bramka nie ma bibliotek Rusta po wyczyszczeniu `~/.cache/budzet-narzedzia`, a `./zbuduj pobierz` (sieć) czeka na użytkownika. Globtroter pominięty: niezacommitowana praca nad mapą.
- **Ustawienia projektów:** dlad – 6 narzędzi tylko do odczytu; migracja – `skillOverrides` z poprawionymi nazwami skilli (`makiety`, `symulacja-uzytkownikow`). Propozycje launchera (`adb-skrypty-poza-sandboksem`) i migracji (`siec-aur`) przepisane na obiekt od korzenia, wgranie czeka na zgodę użytkownika.
- **`sprawdz-izolacje`, test 30:** komenda `SPRAWDZENIE` z bramki działa w izolacji (propozycja z migracji `izolacja-narzedzia-w-domu`; zamyka otwartą sprawę z 2026-12-25). Powód: narzędzie z `~/.local/bin` znika po włączeniu izolacji i sprawdzenie po cichu przestaje działać.
- **Propozycje już przejęte wcześniej** usunięte z dlad, migracji i przepisów. W globtroterze zostały (bramka sprawdza tam niedokończoną pracę). Otwarta: `nazwa-propozycji-projektu` z przepisów (osobny folder albo osobna sekcja w edytorze) – decyzja użytkownika.

## 2026-12-27 – Ustawienia wycisku wgrane bez commita

- **Wybór użytkownika:** propozycja `kontener-i-skille` wpisana w całości do `.claude/settings.json` wycisku z sesji centrali: `./zbuduj *` i `git commit *` poza sandboxem, 8 skilli tylko na `/nazwa`. Bez commita, bo bramka wycisku nie przejdzie, dopóki nie ma kontenera i bibliotek; ustawienia zacommituje agent wycisku z resztą startu. Odrzucone: same skille, zostawienie propozycji w edytorze.
- **Znaleziona blokada (otwarta):** „Wgraj do projektu” odmawia, gdy `.claude/MOJA-KONFIGURACJA.md` ma niezacommitowane zmiany, bo edytor dopisuje tam swój wpis. W nowym projekcie z kontenerem to zakleszczenie: agent nie zacommituje bez tych ustawień, a edytor nie wgra ich bez commita.
- Pozostałe projekty (dlad, launcher, migracja, mindme, portfolio, przepisy) i `~/.claude` były aktualne; budżet i globtroter pominięte na prośbę użytkownika.

## 2026-12-27 – „Wgraj do projektu” działa przy niedokończonej pracy agenta

- Zamyka blokadę z wpisu o wycisku. Przyczyny były dwie: odmowa z powodu zmienionej mapy (`.claude/MOJA-KONFIGURACJA.md`), a za nią bramka projektu, która zatrzymuje commit, gdy kod agenta nie jest w commicie.
- **Mapa** (każdy zapis edytora w projekcie): z cudzymi niezacommitowanymi zmianami dostaje wpis edytora, ale zostaje poza jego commitem. Odmowa dalej działa, gdy zmieniony jest plik, którego dotyczy sama zmiana. (założenie)
- **Commit zatrzymany:** przy „Wgraj do projektu” i przy wyjątkach dodawanych z audytu poziomu ustawienia zostają na dysku poza indeksem gita, propozycja znika, a komunikat zaczyna się od „Bez commita” i podaje powód. (założenie) Odrzucone: cofnięcie zapisu (zakleszczenie wraca); commit z ominięciem bramki (bramki nie omijamy).
- Testy: `test_zmieniona_mapa_…` i `test_bramka_zatrzymuje_commit_…` w `testy/edytor/test_propozycje.py`; przeklikane na kopii wycisku.

## 2026-12-27 – Narzędzie do przenosin między komputerami (`./przenies`): ustalenia, jeszcze bez budowy

- **Powód:** powrót z laptopa na stary komputer (`rsync` przez SSH według instrukcji z czatu) nadpisał bez ostrzeżenia commit zamykający projekt `migracja`, który był tylko na komputerze docelowym. Odzyskany z GitHuba i scalony. `rsync` z `--delete` podmienia też `.git`, więc przed kopiowaniem trzeba porównać historie.
- **Wybór użytkownika (/wypytaj):** jedna prowadząca komenda w terminalu, uruchamiana tylko na komputerze, z którego się wysyła. Projekt z commitami albo niezacommitowanymi zmianami tylko na docelowym jest pomijany i opisany, reszta się kopiuje. Kopiowane są całe foldery projektów, także `.narzedzia` i `node_modules`. Z `~/.claude` idą zasady, skille, mapa i hooki; `settings.json` tylko jako lista różnic; bez logowania i historii rozmów. Odrzucone: karta w edytorze, sama instrukcja, pytanie przy każdym projekcie, zatrzymanie całości, pobieranie z drugiego komputera.
- **SSH (wybór użytkownika):** stale włączone na obu komputerach, logowanie tylko kluczem, zapora wpuszcza tylko sieć domową. Powód: skrypt nie włączy SSH zdalnie, a ma być jeden. Odrzucone: skrypt `odbierz` na docelowym, włączanie na czas kopiowania.
- **Zaproponowane, bez potwierdzenia:** próba na sucho i „tak” przed kopiowaniem; zastąpione pliki do `~/sandbox-kopia/<data>`, zostają trzy ostatnie kopie; projekt, który jest tylko na docelowym, zostaje nietknięty; na końcu lista brakujących programów (dziś na starym komputerze brakowało JDK 21 dla launchera) z komendą `pacman`; `przenies-notatki` bez zmian.

## 2026-12-27 – `./przenies` zbudowane

- Według ustaleń z wpisu wyżej; punkty „bez potwierdzenia” przyjęte przez „dalej” użytkownika (tak ustalone w notatce przekazania).
- **Co znaczy „tylko na drugim komputerze”:** commit z gałęzi, tagu, schowka albo drzewa roboczego, którego ten komputer nie ma i nie miał (dziennik gita: `commit --amend` tutaj nie blokuje). Commit pobrany tu tylko do `origin/…` też blokuje, bo kopiowanie cofnęłoby tam gałąź. Commity pobrane tam z serwera nie blokują.
- **Pamięć przenosin** (założenie): `.git/centrala-przenies.json` w projekcie na obu komputerach, z odciskami plików niezacommitowanych i spoza gita, zapisywany po udanym kopiowaniu. Bez niego praca „w toku”, przeniesiona i dokończona na drugim komputerze, blokowałaby drogę powrotną. Plik zmieniony tam, którego treść jest już w gicie tutaj, też nie blokuje.
- **Pliki spoza gita** (`HANDOVER.md`, `.env`) inne na drugim komputerze nie blokują: są nazwane przed pytaniem i trafiają do kopii (założenie). Odrzucone: blokada, bo pliki robocze edytora zatrzymywałyby centralę za każdym razem.
- **Czas plików co do nanosekundy** (`--modify-window=-1`): domyślna sekunda `rsync` pominęła w teście plik tej samej długości; wskaźniki gałęzi mają zawsze 41 bajtów.
- **Folder bez gita**, który jest na obu komputerach, jest pomijany: nie da się sprawdzić, czego ubędzie (założenie).
- **Programy** (założenie): komenda `pacman` tylko dla narzędzi programistycznych (lista w skrypcie), reszta i AUR jako informacja, bo pakiety pulpitu i sterowniki zależą od sprzętu.
- Python zamiast basha (założenie): porównanie historii i odcisków; na drugim komputerze wystarcza `python3`, nic się tam nie instaluje.
- Sprawdzone na dwóch folderach udających komputery, próbą bez wysyłania na prawdziwych projektach i wysłaniem dwóch projektów przez prawdziwe SSH na tymczasowy serwer na tym samym komputerze (powłoka fish, ścieżka ze spacją). Niesprawdzone: laptop i kroki konfiguracji SSH.
- Stan `pc` 2026-12-27: `sshd` i `ufw` wyłączone (wcześniejsza notatka mówiła, że SSH działa); SSH konfiguruje użytkownik według `docs/drugi-komputer.md`.

## 2026-12-27 – `/post-mortem` sam zleca budowę przyjętych wniosków

- **Wybór użytkownika** (wniosek `prompt-budowania-do-wklejenia` z mindme): na końcu jedna karta „Zbudować przyjęte teraz?”; po „tak” każdy wniosek buduje osobny podagent z czystym kontekstem, domyślnie na Sonnecie. Powód: użytkownik sam przenosił prompty budowania między sesjami, a długa rozmowa z post-mortemu podnosi koszt każdego kroku. Odrzucone: budowanie w tej samej rozmowie bez podagentów, karta po każdym wniosku.
- Podagent nie commituje i nie rusza rejestru ani propozycji do centrali; robi to główna rozmowa po przejrzeniu różnic (założenie: dwóch podagentów pisałoby do jednego pliku rejestru).
- Wnioski, których nie da się zbudować z projektu (źródło w centrali, ustawienia), dalej dostają prompt do wklejenia.

## 2026-12-27 – Instrukcja użycia w raporcie i wyniki komend z pliku (post-mortem migracji)

- **Wybór użytkownika** (wnioski `instrukcja-uzycia` i `wklejanie-wynikow` z migracji): punkt „Gdy coś mam zrobić sam” rozszerzony o krótką instrukcję użycia w raporcie, gdy narzędzie jest gotowe, i o pytanie o sprzęt albo dostęp przed krokami. Nowy punkt: wynik komendy uruchamianej przez użytkownika zapisuje się do pliku w projekcie poza gitem, a agent czyta go sam. Powód: o instrukcję trzeba było prosić wielokrotnie, a wyniki użytkownik wklejał ręcznie.
- Propozycje miały `cel: ogólne`, ale trafiły do zasad osobistych i do wzoru (założenie): wzór i część projektów mają tę samą linię w starej wersji, a zasady projektu wygrywają z ogólnymi. W formularzu obie należą do praktyki „Prosty język” (założenie). Krótka wersja zasad ogólnych bez zmian.
- **Aktualizacja projektów do 1f46bdb** z sesji centrali: przepisy, portfolio, launcher (obie zasady w `CLAUDE.md`) oraz mindme, dlad, migracja (tylko wersja, bo zasady mają z ogólnych). Przejęte propozycje usunięte z migracji. Pominięte: globtroter i wycisk (niezacommitowana praca), budżet (wcześniejsza decyzja użytkownika „nie ruszaj”).

## 2026-12-27 – `~/.claude` wgrane z sesji centrali, bez edytora

- **Prośba użytkownika:** „zaktualizuj wszystko bez mojego udziału w edytorze”. `./wgraj-ogolne` (wersja pełna) uruchomił agent po próbie na kopii katalogu domowego: doszły dwie zasady z post-mortem migracji i nowy skill `post-mortem`; ustawienia i hooki bez zmian. Automat uprawnień przy wyraźnej prośbie to przepuszcza (pułapka w `CLAUDE.md` poprawiona).
- Projekty dlad, launcher, migracja, mindme, portfolio, przepisy były już na `1f46bdb`. Pominięte (założenie: „wszystko” nie cofa wcześniejszych ustaleń): budżet („nie ruszaj”), globtroter i wycisk (niezacommitowana praca).

## 2026-12-27 – Po „dalej” agent zaczyna bez osobnego „ok” (post-mortem)

- **Wybór użytkownika** (wniosek `dalej-czeka-na-ok`): zasada o planie przed zmianą dostała wyjątek. Gdy po „dalej” albo „działaj” wygląd i działanie kroku są już ustalone, agent pokazuje plan i od razu zaczyna; na „ok” czeka tylko przy nowej decyzji. Powód: agent po planie stawał jeszcze na potwierdzenie, mimo że zgoda na krok już padła (domniemana przyczyna: zasada o planie wygrywała z zasadą o „dalej”).
- Zmienione: zasady osobiste i wzór (wstawka wzoru o podagentach zostaje). Zasada o „dalej” i krótka wersja zasad ogólnych bez zmian (założenie).

## 2026-12-27 – Notatka przekazania także po sesji bez commita (post-mortem)

- **Wybór użytkownika** (wniosek `przekazanie-bez-commita`): agent sam pisze `HANDOVER.md` także wtedy, gdy sesja kończy się decyzjami, planem lub wynikami testów bez commita. Powód: zasady ogólne wiązały notatkę tylko z commitem, więc po takich sesjach trzeba było o nią prosić ręcznie.
- Zmienione: zasady osobiste, krótka wersja zasad ogólnych i opis skilla `przekazanie`, w brzmieniu, które wzór ma od 2026-12-22; wzór bez zmian.

## 2026-12-27 – Po zmianach w centrali karta „Rozesłać teraz?” (post-mortem)

- **Wybór użytkownika** (wniosek `reczne-wgrywanie-ogolnych`, drugie podejście): po commicie zmiany, którą dostają projekty albo `~/.claude`, jedna karta; po „tak” agent sam wgrywa `~/.claude` i aktualizuje projekty, a sekcja „W edytorze” zostaje na „później” i odrzucone wgranie. Powód: rozsyłanie trzeba było za każdym razem klikać w edytorze albo zlecać osobno.
- `./aktualizuj-projekt` tylko przygotowuje materiał, więc zasada mówi wprost, że nanosi i commituje agent (założenie: krokami skilla `aktualizuj-projekt`). „Tak” na karcie nie obejmuje konfliktów ani zmian izolacji: te mają osobne karty, żeby nie nadpisać po cichu zmian projektu (założenie). Projekty to `projekty.lista` i `~/sandbox` bez `proba-*` (założenie).
- Zmiany w `CLAUDE.md` centrali: nowy punkt, punkt o „W edytorze” i pułapka o `./wgraj-ogolne`; przyciski edytora bez zmian.
- Sprawdzone przy pierwszym użyciu (2026-12-27): po „tak” na karcie automat uprawnień przepuścił `./wgraj-ogolne`; `~/.claude` zgodne z centralą.
- **Rozesłane do 72aa629:** przepisy, dlad, portfolio, launcher (zasada w `CLAUDE.md`), mindme i migracja (tylko wersja, zasadę mają z ogólnych); z mindme usunięta przejęta propozycja `dalej-czeka-na-ok`. Pominięte: budżet („nie ruszaj”), wycisk (plik propozycji poza commitem), globtroter (konflikty do decyzji użytkownika, świeże commity z innej sesji).

## 2026-12-27 – Pomiar zużycia powtórzony po zmianach zasad

- To samo narzędzie (`~/sandbox/budzet/narzedzia/zuzycie_tokenow.py`), wszystkie projekty z `~/sandbox`, sesje podzielone według dnia rozpoczęcia: do 15.12 (222 sesje) i od 16.12 (152 sesje).
- Udział w koszcie: kroki powyżej 150 tys. tokenów 52% → 39%, powyżej 200 tys. 34% → 17%, podagenci 26% → 9%, Opus 99% → 89%. Średni koszt sesji 2,53 → 0,98 mln jednostek względnych. Mediana kontekstu na starcie wzrosła z 70 do 75 tys.
- Wniosek (założenie): zasady o nowej sesji, podagentach i Sonnecie zostają bez zmian. Inny był też rodzaj pracy w obu okresach, więc spadku nie da się przypisać samym zasadom. Następny kandydat do cięcia to stały start sesji.
- Liczby z 15.12 (55%, 25%, 99%) wyszły z innego zestawu sesji, dlatego porównanie liczy oba okresy od nowa.

## 2026-12-27 – Ustawienia tylko dla projektu w `.claude/do-projektu/`

- **Wybór użytkownika** (propozycja `nazwa-propozycji-projektu` z przepisów): propozycja ustawień samego projektu ma osobny folder. Powód: nazwa „do-centrali” sugerowała wysyłkę do centrali, a zmiana trafia tylko do jednego projektu. Odrzucone: ten sam folder i osobna sekcja w edytorze (myląca nazwa zostaje).
- Nagłówek to samo `dlaczego:`; rodzaj i cel wynikają z folderu, a sprzeczny nagłówek edytor pokazuje jako błąd (założenie). Przycisk „Wgraj do projektu” i miejsce w kroku 1 bez zmian.
- Dawny zapis (`cel: projekt` w `do-centrali/`) edytor dalej czyta (założenie: projekty jeszcze niezaktualizowane). Ta sama nazwa pliku w obu folderach to dwie osobne pozycje.
- `./przenies` na laptopie: użytkownik na razie nie potrzebuje. Repozytorium `migracja` jest prywatne (potwierdził użytkownik).
- **Rozesłane do a2b7100** (karta „Rozesłać teraz?”: tak, wszędzie): `~/.claude`, globtroter (z ustawieniami i bramką, osobna zgoda), wycisk, przepisy, portfolio, launcher, mindme, migracja, dlad (gałąź `nowy-wyglad`), budzet. Usunięte przejęte propozycje: 4 w globtroterze, po jednej w wycisku i przepisach. Pominięte: `/nowy-projekt` w budżecie (własna starsza wersja) i `CLAUDE.md` w dlad (zasada działa z ogólnych).

## 2026-12-28 – Przed każdym dużym zadaniem najpierw `/wypytaj`

- **Wybór użytkownika** (propozycja `wypytaj-przed-duzym-zadaniem` z przepisów): zdanie „Przed większą funkcją najpierw `/wypytaj`” zastąpiła osobna zasada, która wymienia też przeprojektowanie, makiety, pracę kilku podagentów i skille od razu tworzące. Powód: na krótką prośbę o makiety agent zadał jedno pytanie i zrobił trzy pełne kierunki, które odpadły.
- Propozycja miała cel „ogólne”; zmieniony jest też wzór i praktyka „Wypytanie przed budowaniem” w katalogu, bo wzór miał to samo stare zdanie (założenie). Krótka wersja zasad ogólnych bez zmian (nie miała tego zdania).
- **Rozesłane do c64e53e** (prośba użytkownika „przyjmij wszystkie propozycje, zaktualizuj projekty”): `~/.claude`, przepisy (przejęta propozycja usunięta), globtroter, dlad, portfolio, launcher, a w mindme, migracji i budżecie tylko wersja (zasada działa z ogólnych). Wycisk doszedł później tego samego dnia (zapisana wersja `3c305e3`, wzór ten sam).

## 2026-12-28 – Z czego składa się start sesji

- Pomiar z zapisów rozmów: 162 sesje od 20.12, mediana 78 tys. tokenów w pierwszym kroku (od 72 tys. w migracji do 87 tys. w mindme).
- Około 62 tys. to część stała, w większości z aplikacji: jej instrukcje, opisy narzędzi, skilli i łączników. Zasad i notatki przekazania dotyczy reszta, 10–26 tys. (dopasowanie na 87 sesjach Opusa od 27.12: 0,54 tokena na znak; szacunek).
- Przepisy, globtroter, portfolio, launcher i wycisk mają w `CLAUDE.md` po ok. 10 tys. znaków zasad, które są też w `~/.claude/CLAUDE.md` (identyczne albo podobne w ponad 60%): ok. 5,3 tys. tokenów na każdą sesję. Mindme, migracja, budżet i dlad prawie ich nie powtarzają.
- **Wybór użytkownika:** powtórzone zasady usunięte z tych pięciu projektów, ok. 4,4–5 tys. tokenów mniej na sesję (szacunek ze znaków). Skutek: bez `~/.claude/CLAUDE.md` projekt nie ma kompletu zasad. Wzór zostaje pełny, bo projekt ma działać bez zasad ogólnych u innych osób (założenie).
- Z linii różniących się od ogólnych została w projekcie sama różnica (m.in. commit jedną komendą, stykające się elementy, punkt „Podagenci” w planie, własne podpowiedzi „w porę”). Usunięte w całości tylko tam, gdzie ogólna mówi więcej: `/code-review low` i podagenci na Sonnecie (założenie).

## 2026-12-28 – Skill `aktualizuj-projekt`: sprzątanie przed sprawdzeniem

- Krok 3 skilla najpierw przenosi wersję i usuwa `.centrala-aktualizacja/`, dopiero potem uruchamia testy i sprawdzenie projektu. Powód: ESLint w wycisku sprawdzał też ten folder i pokazywał 58 fałszywych błędów. Pułapka o tym usunięta z `CLAUDE.md` centrali, bo pilnuje tego skill (założenie).
- Pomiar startu sesji po usunięciu powtórzonych zasad czeka: w pięciu projektach nie było jeszcze nowej sesji.
- **Rozesłane do cac44d5** (karta „Rozesłać teraz?”: tak): wszystkie dziewięć projektów, bez pominięć i konfliktów. Pełne sprawdzenie przeszło w ośmiu, w mindme bramka (typy i formatowanie). `~/.claude` bez zmian, bo ten skill jest tylko we wzorze.

## 2026-12-28 – Przypomnienie o długiej rozmowie milczało w połowie sesji

- Zgłoszenie użytkownika: nikt nie proponuje nowej sesji, gdy rozmowa jest długa. Pomiar sesji od 16.12: ze 116 rozmów powyżej 150 tys. tokenów komunikat hooka był w 56.
- Przyczyna: `dlugosc-sesji.js` szukał początku tury po wpisach „user”, a tak zapisana jest też treść wczytanego skilla i przeglądu kodu. Skill wczytany po przekroczeniu progu (zwykle `przekazanie` na końcu zadania) kasował przypomnienie.
- Naprawa: poprzednia tura kończy się na wpisie `stop_hook_summary`. Odtworzone na tych samych zapisach: komunikat w 115 ze 116 rozmów, w 92 z nich dokładnie raz.
- Odrzucone: samo pomijanie wpisów `isMeta` (113 ze 116; wiadomość dopisana w trakcie tury dalej kasowałaby przypomnienie).

## 2026-12-28 – Zasada o podagentach zostaje bez zmian

- Pomiar po uwadze użytkownika, że duże zadania rzadko trafiają do podagentów: w sesjach zmieniających co najmniej 5 plików podagent do pracy (bez `web-fetch`, `claude-code-guide`, `Explore`) był w 43 ze 106 do 15.12 i w 11 z 92 od 16.12. Powód: zasada z 15.12 obejmuje kilka niezależnych problemów, nie jedną dużą funkcję.
- **Wybór użytkownika:** zostaje jak jest. Odrzucone: zlecanie także dużych kroków planu; zlecanie tylko kroków równoległych.

## 2026-12-28 – Pomiar startu sesji po usunięciu powtórzonych zasad

- Launcher: 84–85 → 66 tys. tokenów (5 nowych sesji), wycisk: 79–81 → 61 tys. (2 sesje). W przepisach, globtroterze i portfolio nowej sesji jeszcze nie było; dalej nie czekamy, bo zmiana jest ta sama (założenie).
- Z tego cięcie zasad dało ok. 4–5 tys., zgodnie z szacunkiem. Reszta, ok. 14 tys., spadła też tam, gdzie zasad nie cięto: mindme 89 → 73 tys., centrala 74 → 61 tys.
- Przyczyna reszty (wniosek ze zbieżności w czasie, bez próby z cofnięciem): o 14:12 inna sesja wpisała do `~/.claude/settings.json` ograniczenie danych wysyłanych do Anthropic (`CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC`, `DISABLE_TELEMETRY` i inne). W sesjach od 14:30 nie ma już narzędzi artefaktów (publikowanie stron na claude.ai), kilku wtyczek i ich instrukcji.
- Przy następnych porównaniach punktem odniesienia są sesje od 2026-12-28 14:30, nie wcześniejsze mediany.

## 2026-12-29 – Propozycje z przeglądów sesji pięciu projektów

- **Wybór użytkownika:** wszystkie przyjął w `/post-mortem` projektów (rejestry dlad, launcher, mindme, przepisy, wycisk). Zbudowane w centrali przy `/szybki-start` bez osobnego pytania, bo zmiana jest tylko lokalna (założenie); do `~/.claude` trafi po zgodzie.
- **Skrót sesji** (`session_digest.py`): tabela odmów ma przyczynę. Komunikat „Permission to use … with command …” zawiera całą komendę, więc pokazuje się tylko nazwa narzędzia, a przy trybie auto tylko nazwa reguły. W dlad 11 z 17 odmów to `git checkout` i `git restore` zatrzymane przez blokadę gita.
- **Długa rozmowa:** hook `dlugosc-sesji.js` od 200 tys. tokenów (próg użytkownika) raz mówi o tym agentowi. Zdarzenie `PostToolBatch` zamiast `PostToolUse`, bo to drugie rusza równolegle przy kilku narzędziach naraz; `UserPromptSubmit` łapie próg przekroczony w ostatniej odpowiedzi. Znacznik „już powiedziane” leży w folderze tymczasowym (po restarcie komputera komunikat może się powtórzyć raz). Podagenci go nie dostają. W prawdziwej sesji jeszcze niesprawdzony.
- **Zasady ogólne** (wersja pełna): zrozumiałe punkty i kroki, dosłowne napisy w planie, odkładanie zadania na później, karta następnej sesji, uzasadnienie prośby o ręczny test, poprawianie błędów z przeglądu w tej samej turze, sam zapis decyzji od 200 tys. tokenów. „Przyjęty plan robisz do końca” dostał wyjątek na 200 tys. tokenów, bo inaczej obie zasady by się kłóciły (założenie).
- **Skille ogólne:** `przekazanie` (także po odpowiedzi na raport), `ocena-projektu` (od 200 tys. tokenów tylko zapis), `na-telefonie` (obrót ekranu, zrzut przed podaniem kroków; komend obrotu nie wypróbowano na telefonie).
- Wzór i krótka wersja zasad bez zmian, bo propozycje miały cel „ogólne”.
- Niezbudowane: `adb-w-sandboksie` (najpierw próba na telefonie, które postacie komendy zawodzą) i `zgoda-na-zmiane-modelu` (luzuje uprawnienia, propozycja sama prosi o omówienie).
- **Rozesłane** (zgoda użytkownika): `~/.claude` wgrane, przejęte propozycje usunięte z dlad, launchera, mindme, przepisów i wycisku. Wzór zostaje bez tych zasad (wybór użytkownika). Komunikat dla agenta od 200 tys. tokenów zadziałał w prawdziwej sesji centrali tego samego dnia, w środku tury.
- **adb w sandboksie**, z zapisów rozmów wszystkich projektów (krok 1 propozycji z launchera): proste `adb …` i `adb shell "…; …"` prawie zawsze działają. Zawodzą: potok, przekierowanie `>`, `2>&1` i `$(…)` poza cudzysłowem oraz adb za inną komendą (`which adb; adb devices`). Zdarza się też porażka przy `\$(…)` w cudzysłowie `adb shell "…"`, choć znak wykonuje telefon: hook ma to sprawdzić osobno.
- **Obrót ekranu:** telefon przyjmuje ustawienie, ale ekran główny i Ustawienia są na stałe pionowe; na aplikacji, która się obraca, jeszcze niesprawdzone.

## 2026-12-29 – Koszt modeli od 20.12 (materiał do rozmowy, bez decyzji)

- 228 sesji głównych, przeliczone po cenach API z 2026-12-10 (jednostka porównawcza, nie rachunek): Opus 214 sesji, ok. 593 USD, mediana 2,42; Sonnet 14 sesji, ok. 23 USD, mediana 1,31. Krok Opusa kosztuje 0,089, Sonneta 0,043 USD. Podagenci razem ok. 32 USD.
- 150 z 214 sesji Opusa zmieniło najwyżej 5 plików (ok. 351 USD). Liczba plików nie mówi, czy zadanie było trudne, a 14 sesji Sonneta to za mało, żeby porównać jakość.
- W sesji Opusa 45% kosztu to zapis kontekstu do pamięci podręcznej, 33% odczyt, 22% odpowiedzi. Zmiana modelu w trakcie płaci ten zapis od nowa.

## 2026-12-29 – Hook adb: postać komendy, która nie widzi telefonu, dostaje odmowę

- **Powód:** wyjątek `adb *` działa tylko dla prostej komendy, a sama zasada nie wystarczyła (5 błędów w 5 sesjach launchera). Hook `wzor/.claude/hooks/adb-poza-sandboksem.js` odmawia i podaje poprawną postać. Budowa za zgodą użytkownika; zapis hooka i ustawień wzoru zatwierdził osobno, bo automat uprawnień go odrzucił.
- **Blokuje** (zapisy rozmów projektów z izolacją od 2026-12-02): potok, `>`, adb w jednej linii z inną komendą. `2>&1` w zapisach zawodzi tylko razem z nimi, więc osobno blokada jest ostrożnością. `$(…)` bez ucieczki blokowane na podstawie wpisu wyżej.
- **`\$(…)` w cudzysłowie `adb shell "…"`:** zbadane, zawodzi 10 na 10, także `\$((i+1))`; dwie pozornie udane komendy poszły w tło i padły po kilku sekundach. Blokowane. Samo `\$zmienna` i `\"` działają.
- **Przepuszcza:** proste `adb …`, `adb … && adb …`, znaki w cudzysłowie bez `$(…)`, skrypty z `excludedCommands` (także po `&&` z adb), słowo „adb” w tekście, szukaniu, komentarzu i heredocu. Brak danych, więc też przepuszcza: `ZMIENNA=1 adb`, `timeout 20 adb`, `adb …; adb …`, `'$(…)'` w apostrofach.
- **(Założenie)** Hook czyta ustawienia projektu i milczy bez sandboksa albo bez wyjątku na adb. Jest tylko w ustawieniach izolacji; `zabezpiecz-projekt` dokłada go starszym projektom i zdejmuje przy zejściu z izolacji. `/sprawdz-izolacje` ma test 31. Pętla na komputerze (`for …; do adb …; done`) liczy się jako inna komenda.
- **Niesprawdzone:** hook w prawdziwej sesji z izolacją i telefonem.

## 2026-12-29 – Model i wysiłek dobierane do zadania

- **Wybór użytkownika:** Sonnet (średni wysiłek) na drobne rzeczy, Opus (niski) na zwykły krok ustalonego planu, Opus (średni albo wysoki) na planowanie, wygląd, trudne błędy, izolację i zasady; zmiana tylko wtedy, gdy wynika z zadania. Zastąpiło to zasadę „łatwe na Sonneta, trudne na Opusa”.
- Niski wysiłek Opusa to próba: do sprawdzenia w następnym `/post-mortem` (poprawki po takich sesjach, koszt sesji).
- Wersja 5.6 zamiast 5.5: cena ta sama, w testach Anthropic i Artificial Analysis wynik wyższy. W sesjach użytkownika koszt podobny: Opus 5.5 mediana 2,38 USD (338 sesji), Opus 5.6 2,54 USD (144), Sonnet 5.6 0,94 USD (12); zadania były różne, więc to nie jest czyste porównanie.
- Karta następnej sesji podaje model i wysiłek od razu, bez zmiany w trakcie (założenie). Haiku dalej wykluczone, Fable pominięte.
- Zmiana modelu bez okna zgody (`zgoda-na-zmiane-modelu` z wycisku): próba w `~/sandbox/proba-model`. Według opisu narzędzia aplikacja pyta o zmianę także sama z siebie, a bez pytania może ją przepuścić tylko tryb auto.

## 2026-12-29 – Hook adb rozesłany do projektów z izolacją

- **Zgoda:** użytkownik na karcie („Tak, w nowej sesji”). Każdy projekt dostał plik hooka, wiersz w mapie, test 31 i wersję `6483352`.
- **Z wpisem w ustawieniach:** launcher `cd69e52` (usunięta przejęta propozycja `adb-w-sandboksie`), migracja `974f959`, mindme `3e210a1`, portfolio `4860cc7`, przepisy `78f65a1`, wycisk `d1cefa1`.
- **Bez wpisu:** budzet `bad7d33` i globtroter `63a4140` – automat uprawnień odrzucił zapis ustawień („Undermining Oversight”), mimo że w pozostałych sześciu taki sam przeszedł. Nie obchodzone: w obu czeka `.claude/do-projektu/hook-adb.md` na „Wgraj do projektu”. Plik hooka bez wpisu nic nie robi.
- **Sprawdzone w każdym:** JSON się wczytuje, `blokada-gita.js` zostaje, hook odmawia dla `adb devices | head` i przepuszcza `adb devices` (uruchomiony ręcznie, nie w prawdziwej sesji).

## 2026-12-29 – Zmiana modelu i wysiłku bez okna zgody

- **Wybór użytkownika** (propozycja `zgoda-na-zmiane-modelu` z wycisku): we wzorze zamiast `mcp__ccd_session_mgmt__*` jest na liście `ask` 18 narzędzi po nazwie, bez zmiany modelu i wysiłku. Powód: zasada każe agentowi dobierać model na początku sesji, a wpis z gwiazdką pytał za każdym razem.
- **Próba** w jednorazowym projekcie, tryb auto: sesja sama przeszła z Opusa na Sonneta i ze średniego wysiłku na niski; `get_session` potwierdził obie zmiany. Braku okna zgody użytkownik wprost nie potwierdził. W innych trybach aplikacja według opisu narzędzia pyta sama.
- **Koszt:** nowe narzędzie tej grupy trzeba dopisać do listy ręcznie.
- **Rozesłane do 42cba5d:** launcher `b0974ba`, migracja `65aa206`, mindme `62e23a1`, portfolio `ce85f0a`, przepisy `de7ae35`, wycisk `d7f63be` (przejęta propozycja usunięta), budzet `438c0f8`, globtroter `54e8b98`. W dlad (poziom „pytania”) takiego wpisu nie było. Hooka adb w budżecie i globtroterze ta zmiana nie dopisała.

## 2026-12-29 – Hook adb włączony w budżecie i globtroterze, obrót ekranu sprawdzony

- **Zgoda:** użytkownik poprosił o wgranie wszystkiego i aktualizację projektów. Wpis hooka w ustawieniach, odrzucony wcześniej przez automat uprawnień, tym razem przeszedł zwykłą edycją: budzet `7c1c8c8`, globtroter `733fea5`; propozycje `hook-adb.md` usunięte. Hook uruchomiony ręcznie w obu odmawia dla `adb devices | head` i przepuszcza `adb devices`.
- **dlad** `521f36a`: sam numer wersji (182d618). Hook, jego wiersz w mapie i test 31 dotyczą poziomu izolacji, a dlad ma poziom „pytania”.
- **Pozostałe sześć projektów** bez zmian: od 42cba5d wzór się nie zmienił.
- **Obrót ekranu** z `/na-telefonie` sprawdzony na telefonie użytkownika (kalkulator Fossify): `user_rotation 1` daje `ROTATION_90`, `0` wraca do pionu, odczytane ustawienia przywrócone. Działa też postać zalecana w odmowie hooka: `adb push` skryptu i `adb -s <serial> shell sh …`.
- **Niesprawdzone:** hook w prawdziwej sesji z izolacją (test 31).

## 2026-12-29 – `/na-telefonie`: sprawdzanie, czy telefon nie jest zajęty

- **Powód:** dwie sesje potrafią testować naraz na jednym telefonie, a launcher i mindme dopisały osobno prawie tę samą pułapkę. Wniosek z `/post-mortem`, budowa za zgodą użytkownika.
- **Wybór:** podpunkt w kroku 5: przed pierwszym dotknięciem i przed każdą serią odczyt aplikacji na wierzchu; przy obcej agent przerywa, nie zamyka jej i mówi użytkownikowi. Ekran główny nie jest zajęciem. Hook adb pilnuje tylko postaci komendy, a pułapki w projektach zostają.
- **Ograniczenie:** ta sama aplikacja testowana przez dwie sesje nie zostanie wykryta.
- **Sprawdzone:** komenda na telefonie użytkownika, sam odczyt (na wierzchu był ekran główny).
- **Niesprawdzone:** zachowanie agenta przy zajętym telefonie.

## 2026-12-29 – Komendy agenta w bashu (`CLAUDE_CODE_SHELL`)

- **Powód:** narzędzie Bash uruchamia komendy w zsh, a agent pisze składnią basha, stąd błędy `bad substitution` i `defining function based on alias`. Wniosek z `/post-mortem`, budowa za zgodą użytkownika. Wpis z 2026-12-10 odrzucił bash, bo chodziło tylko o gwiazdki; teraz chodzi o składnię.
- **Wybór:** `./wgraj-ogolne` dopisuje `env.CLAUDE_CODE_SHELL` = `/bin/bash`, gdy klucza nie ma, `/bin/bash` istnieje i wersja zasad jest pełna (wybrana teraz albo zapamiętana). `~/.zshenv` z `nonomatch` zostaje na wypadek cofnięcia.
- **Założenie:** wybranie później wersji krótkiej nie usuwa klucza.
- **Sprawdzone:** testy i próba na kopii `HOME`; `PATH` i programy (git, node, npm, python3, adb, gh, podman, cargo, java, rg) takie same w zsh i bashu, z `PATH` sesji systemd (gh i cargo nie ma w żadnej). Po wgraniu, w nowej sesji centrali (2026-12-29): aplikacja desktopowa bierze zmienną z ustawień (`BASH_VERSION` = 5.3.20), działają `git`, `node`, `python3`, `adb`, `${!TAB[@]}` na tablicy i wzorzec z gwiazdką bez dopasowań nie przerywa komendy.
- **Niesprawdzone:** prosta komenda w sandboksie projektu z izolacją.

## 2026-12-30 – Opus planuje i sprawdza, wykonanie robią podagenci

- **Wybór użytkownika:** każda sesja zaczyna się od planowania, a ustalone kroki przechodzą na słabszego wykonawcę: podagenta na Sonnecie (średni wysiłek) albo na Opusie z niskim wysiłkiem. Mała poprawka: dopisana do zlecenia z tego samego obszaru, a gdy takiego nie ma, robiona od razu. Zasady mają być jednoznaczne, więc to lista, w której wygrywa pierwszy pasujący punkt. Zastępuje podział z 2026-12-29.
- **Odrzucone:** zmiana modelu w tej samej rozmowie (zapis pamięci podręcznej od nowa, powrót na Opusa przy następnym planie) i karta nowej sesji zależnie od długości planu.
- **Założenia:** sesja zostaje na Opusie ze średnim wysiłkiem, także gdy ma gotowy plan z `HANDOVER.md`; przy wątpliwości Opus z niskim wysiłkiem; po dwóch nieudanych próbach krok robi główny agent; commituje tylko główny agent; „mała” to 1–2 pliki, wiadomo co zmienić, bez decyzji (także błąd o znanej przyczynie w jednym miejscu kodu); krótkie szukanie robi główny agent.
- **Wzór:** zmienione tylko zdanie o modelu podagentów, bo stare („Opus tylko do trudnego błędu albo projektowania”) byłoby sprzeczne z zasadami ogólnymi. Reszta zostaje w zasadach ogólnych (wcześniejszy wybór użytkownika). Krótka wersja zasad bez zmian: nie mówi o modelach.
- **Sprawdzone:** dwaj podagenci (Sonnet ze średnim i Opus z niskim wysiłkiem) osobno przydzielili wykonawców w 12 przykładach i zgodzili się we wszystkich; pierwsza wersja miała trzy luki (krok nieudany dwa razy, znany błąd w jednym miejscu, próg szukania), poprawione. Parametr `effort` podagenta jest przyjmowany.
- **Niesprawdzone:** czy wychodzi taniej i czy jakość się utrzymuje. Do oceny w `/post-mortem`: koszt sesji razem z podagentami, poprawki po Sonnecie i po Opusie z niskim wysiłkiem.
- **Rozesłane** (zgoda użytkownika na karcie): `~/.claude` wgrane; projekty na `bdd6b39` (sam numer wersji, zasady nie mają u siebie): budzet `1ed7dbf`, dlad `80d9ef8`, globtroter `6e5afc1`, migracja `2f44646`, mindme `148b699`, portfolio `f791164`, przepisy `38617b2`. Pominięte przez niezacommitowane zmiany: launcher (praca w kodzie) i wycisk (propozycja `model-i-effort-w-nowej-sesji`, już przejęta do zasad ogólnych).

## 2026-12-30 – Plan i research na Opusie 5.6 z wysokim wysiłkiem

- **Wybór użytkownika:** główny agent (rozmowa, plan, sprawdzanie) i research pracują na Opusie 5.6 z wysokim wysiłkiem zamiast średniego i zamiast Sonneta. Zmienia wpis „Opus planuje i sprawdza” z tego samego dnia; reszta listy wykonawców bez zmian.
- **Założenia:** research to informacje spoza projektu (biblioteki, dokumentacja, strony) i robi go podagent, a wnioski wyciąga główny agent; długie szukanie w plikach projektu zostaje na Sonnecie. Wysoki wysiłek trwa całą sesję, bo w trakcie rozmowy się go nie zmienia.
- Wzór bez zmian: mówi tylko o podagentach wykonujących kroki.
- **Rozesłane** (zgoda użytkownika na karcie): `~/.claude` wgrane; projektów ta zmiana nie dotyczy.

## 2026-12-30 – Przegląd przydziału zadań do modeli

- **Wybór użytkownika** (po krytycznym przeglądzie listy i porównaniu testów z kosztem): Opus wysoki także do zapisu danych, zabezpieczeń, ocen projektu, makiet i prototypów; Opus średni do nowych tekstów; Sonnet tylko do pracy w pełni opisanej, w tym jednego faktu z sieci; konflikty scalania i ocena telefonu u głównego agenta; testy logiki pisze autor logiki; kroki zależne dostaje jeden podagent. Zmienia dwa wcześniejsze wpisy z tego dnia.
- **Opus 5.6 niski zostaje** do trudniejszych kroków: w testach jest prawie równy średniemu (Artificial Analysis 57 i 58, FrontierCode 56,2 i 56,0, CursorBench 58,9 i 58,6), a tańszy o 5–11%. Sonnet 5.6 średni: 50, 46,6 i 51,1 przy koszcie 2,2–2,5 raza niższym.
- **Opus 5.5 wysoki odrzucony:** w kodowaniu gorszy od 5.6 niskiego (FrontierCode 36,3 do 56,2, CursorBench 54,5 do 58,9) i droższy (2,42 do 1,28 USD, 3,87 do 2,27 USD). Na jego korzyść: mniej fałszywych uwag w przeglądzie kodu (CodeRabbit) i praca biurowa (GDPval).
- Źródła (odczyt 2026-12-30): artificialanalysis.ai/agents/coding-agents/comparisons/claude-code-vs-codex, benchmarkalmanac.com/benchmarks/frontiercode-2-0, cursor.com/cursorbench, coderabbit.ai/blog/claude-opus-sonnet-5-6-code-review. Seria 5.6 ma 9 dni.
- **Brak danych:** zużycie limitu abonamentu, układ „Opus planuje, podagenci wykonują” dla 5.6, research według wysiłku. Wysoki wysiłek przy zapisie danych to ubezpieczenie, testy pokazują mały zysk.
- **Zmiana wzoru:** zdanie o podagentach ma też zapis danych i kroki zależne.
- **Sprawdzone:** dwaj podagenci (Sonnet średni i Opus niski) zgodzili się co do wykonawcy we wszystkich 19 przykładach; po uwadze jednego dopisane, że aktualizację z konfliktem w całości robi główny agent.
- **Rozesłane** (prośba użytkownika): `~/.claude` wgrane; projekty na `db35cbf` (sam numer wersji): budzet `4438739`, dlad `3596fbf`, globtroter `79c04f5`, launcher `fc606d2`, migracja `b5ef239`, mindme `bd3b121`, portfolio `26157a6`, przepisy `f1b3c54`. Wycisk pominięty: niezacommitowana praca (`narzedzia/glos`).

## 2026-12-30 – Wnioski z post-mortemów launchera i wycisku

- **Wybór użytkownika:** przyjąć nowe propozycje. Do zasad ogólnych (pełna wersja) weszły: rysunek ze znaków w planie zmiany układu (launcher), „bez tel” ważne do odwołania i ponad sesjami (wycisk), uwagi z przeglądu bez martwych przycisków (wycisk, zmienione). Krótka wersja zasad i `wzor/CLAUDE.md` bez zmian.
- **Uwagi z przeglądu – inne rozwiązanie niż w propozycji.** Propozycja kazała po poprawkach zgłosić uwagi drugi raz ze stanem. Zapisy sesji pokazują, że agenci już to robili: we wszystkich 6 kliknięciach z 29 i 30 grudnia (wycisk 3, dlad, launcher i przepisy po 1) uwaga była wcześniej zgłoszona jako `fixed`, a przycisk i tak został kliknięty. Dlatego `ReportFindings` jest wywoływane raz, po poprawkach (wariant zapasowy z samej propozycji). Niesprawdzone, czy przy uwadze `fixed` przycisku nie ma; do oceny w `/post-mortem`.
- **Okna zgody we wzorze:** z listy `ask` znika `get_session` i ogólny wpis `start_session`. Ten drugi był tam od 2026-11-29, bo nowa sesja może przenieść pracę poza izolację, a ten powód dalej obowiązuje. Zamiast niego jest siedem wpisów z polem: inny folder (`cwd`), chmura, SSH, `host`, `preset`, `environment`, `repository`. Zwykła karta następnej sesji nie ma okna, a wyjście poza projekt dalej pyta. Odrzucone: samo usunięcie wpisu (gubi ochronę), hook (niepotrzebny).
- **Koszt przyjęty przez użytkownika w wycisku:** sesja w tym samym folderze, o którą poprosi słowami, rusza bez okna.
- **Źródło składni** `narzędzie(pole:wartość)`: code.claude.com/docs/en/permissions, dla narzędzi MCP od Claude Code 2.1.352; na komputerze jest 2.1.358.
- **Założenie:** istniejące projekty trzeba zmienić ręcznie, bo `./zabezpiecz-projekt` tylko dokłada wpisy i starego `start_session` nie usunie.
- **Niesprawdzone:** nowe wpisy w prawdziwej sesji projektu.

## 2026-12-30 – Ocena przydziału podagentów w pierwszym dniu

- **Zakres:** sesje launchera i wycisku rozpoczęte od 10:24 (wgranie listy) do 18:36, 20 sesji i 13 zleceń. Źródło: zapisy sesji (model, wysiłek, zlecenia, commity).
- **Zlecenia:** 13 z 13 miało podany model i wysiłek, 11 pasuje do listy. Dwa pozostałe to dopisanie po jednej linii zasady do `CLAUDE.md` wycisku: punkt 3 każe to zrobić samemu, ale skill `post-mortem` każe zlecić każdego kandydata. To sprzeczność w zasadach, nie błąd agenta.
- **Zrobione samemu mimo listy:** prototyp objaśnień (wycisk, ok. 490 linii; powinien Opus wysoki), głos w treningu (wycisk `ef9b0ac`, 354 linie; Opus niski), procenty w ustawieniach (launcher `58e2742`) i znaki Markdown (launcher `96a2fe4`; oba raczej Opus niski).
- **Wysiłek głównego agenta:** wszystkie 5 sesji launchera szło na średnim zamiast wysokim i żadna tego nie sprawdziła; 15 sesji wycisku ruszyło na wysokim. `/code-review low` obniża wysiłek całej sesji do niskiego aż do końca tury, więc poprawki po przeglądzie, dokumentacja i commit też szły na niskim (11 sesji).
- **Jakość:** commity po podagentach nie były cofane. Większą poprawkę głównego agenta miało jedno zlecenie na 13 (miejsca na ludziku, zbyt szeroka reguła), małe poprawki kilka.
- **Zużycie:** podagenci to około 12% odczytu z pamięci podręcznej, 33% zapisu do niej i 32% wygenerowanych tokenów. Jeden dzień to za mało, żeby ocenić, czy wychodzi taniej.

## 2026-12-30 – Poprawki przydziału po pierwszym dniu

Odpowiedzi użytkownika na trzy punkty z oceny. Wszystkie trzy zbudowane.
- **Drobne wnioski z `/post-mortem`:** kandydata, który jest dopisaniem gotowej linii, robi główny agent; podagent tylko do większych. Usuwa sprzeczność skilla z punktem 3 listy wykonawców.
- **Wysiłek sesji:** każda sesja sama decyduje na początku, czy potrzebuje wysokiego wysiłku, czy wystarczy średni. Zastępuje „każda sesja na wysokim” z tego samego dnia. Odrzucone: podnoszenie każdej sesji do wysokiego.
- **Założenie (kryterium):** wysoki, gdy sesja ma planować kilka kroków, szukać nieznanej przyczyny błędu, wybierać wygląd albo dotyka zapisu danych, zabezpieczeń, izolacji i zasad; średni, gdy krok jest już opisany albo zadanie małe. Przy wątpliwości wysoki. Wybór pada raz, na starcie, i sesja podaje go jednym zdaniem; karta następnej sesji podaje wysiłek według tego samego kryterium.
- **Przegląd kodu:** `/code-review low` uruchamia podagent (Opus, niski), żeby nie obniżać wysiłku sesji głównej. Najpierw próba, czy podagent ma ten skill; poprawki robi główny agent.
- **Próba przeglądu u podagenta:** podagent (Opus, niski) uruchamia `/code-review low` i dostaje gotowy wynik; na małym repozytorium próbnym znalazł oba wstawione błędy. Skill działa tam jednak w osobnym rozwidleniu, które bierze domyślny model podagentów (`CLAUDE_CODE_SUBAGENT_MODEL=sonnet`), więc przegląd robi Sonnet z niskim wysiłkiem, a nie Opus. **Wybór użytkownika** po poznaniu tego wyniku: przegląd u podagenta mimo słabszego modelu, żeby sesja zachowała swój wysiłek. Odrzucone: zostawić przegląd w sesji głównej (Opus, ale niski wysiłek do końca tury). Założenie: uwagi sprawdza w kodzie główny agent.
- **Rozesłane** (zgoda użytkownika: uruchomienie karty zadania) razem z `dd0527a` i `86fdb1f`: `~/.claude` wgrane; projekty na `c6a5453`: budzet `cd8f9d1`, dlad `91ae7f7`, globtroter `b30dbdb`, launcher `000e9b1`, migracja `abf85c2`, mindme `623eb44`, portfolio `cc45944`, przepisy `f64055a`, wycisk `3c41b5d`. Żaden nie został pominięty. Przejęte propozycje usunięte (launcher 1, wycisk 3), z wycisku zdjęta zdublowana linia o telefonie.
- **Okna zgody w 8 projektach z izolacją** (wszystkie poza dlad, który tych wpisów nie ma): automat uprawnień najpierw odrzucił zmianę `.claude/settings.json` („Undermining Oversight”), a po zgodzie użytkownika na osobnej karcie ją przepuścił. budzet `49d7eca`, globtroter `e51f2ce`, launcher `94e3afa`, migracja `c7d5dee`, mindme `431c43a`, portfolio `c3c4deb`, przepisy `df0dea3`, wycisk `2b3c316`. Niesprawdzone w prawdziwej sesji.
- **Rozesłane:** linia o przeglądzie u podagenta (`9e95ed4`) wgrana do `~/.claude`; projektów nie dotyczy.

## 2026-12-30 – Powtórzenia między skillami

Przegląd na prośbę użytkownika: żaden skill nie wczytuje się podwójnie (centrala, `~/.claude`, 9 projektów). Trzy częściowe pokrycia treści poprawione, wszystkie za zgodą użytkownika.
- **`przeglad-zasad`** ocenia tylko same zasady, skille i automaty; powtarzanych próśb i pomyłek w rozmowach szuka `post-mortem`, bo czyta skrót rozmów. Zasada dla innych projektów idzie do `.claude/do-centrali/` zamiast rady „warto dopisać do wzoru”. Opis praktyki w `formularz/katalog.js` zmieniony tak samo (założenie).
- **`komendy-po-jednej`**: fraza „krok po kroku” zmieniona na „komendy krok po kroku”; samo „krok po kroku” włącza `po-kolei`.
- **`css-ui`**: progi szerokości i efekty najechania opisane raz zamiast dwa razy, bez zmiany treści.
- Bez zmian: `szkic`, `prototyp`, `makiety` oraz `naprawa` i `testy-najpierw` (uzupełniają się), starsza wersja `nowy-projekt` w budżecie (decyzja tamtego projektu).

## 2026-12-30 – Przegląd zasad (`/przeglad-zasad`)

Użytkownikowi przeszkadzały: wybudzanie sesji nadrzędnych i powiadomienia, okna zgody, kończenie długich rozmów. Pomiar z zapisów rozmów od 2026-12-25; kwoty to szacunek po cenniku API. **Wybór użytkownika:** wszystkie cztery propozycje.
- **Następna sesja bez karty** (`start_session`). Powód: sesja z karty budzi tę, która ją pokazała – 63 tury, 40 bez pracy, ok. 13 z 970 USD, łańcuchy do pięciu sesji w głąb – a okna zgody przy tych kartach czekały najdłużej (do 6 minut). Zastępuje kartę następnej sesji z 2026-12-29. Odrzucone: odłączanie nowej sesji (`detach_session`), bo start i tak budzi starą, a w projektach pyta o zgodę. Zasada o modelu i wysiłku w `start_session` zostaje dla sesji, o które użytkownik poprosi (założenie).
- **Próg długiej rozmowy 300 tys. tokenów** zamiast 200 tys. (agent) i 150 tys. (użytkownik); w hooku został jeden próg. Powód: 200 tys. przekroczyło 101 z 225 sesji, 300 tys. – 16. Zamknięcie rozmowy i start nowej to ok. 2–3 USD, a wywołanie powyżej 200 tys. jest droższe o kilka centów. Niezmierzone: jakość pracy w tak długiej rozmowie.
- **Usunięta zasada „Bash bez zbędnych zgód”** (od 2026-12-13). W trybie auto dłużej niż 10 s czekało 1,9% łańcuchów i 1,4% prostych komend, a łańcuchy to 55% komend, więc agent jej nie stosował. Automat odrzuca łańcuchy częściej (16 z 1465, proste 3 z 2399). Wrócić do tematu, gdyby użytkownik wyszedł z trybu auto.
- **Usunięte `model: opusplan`** z `~/.claude/settings.json` (było od 2026-12-15): w aplikacji nic nie zmieniało, a w terminalu przełączało wykonanie na Sonneta, wbrew zasadzie o Opusie w każdej sesji. `claude` w terminalu rusza teraz na domyślnym modelu konta.
- **Bez zmian:** podagenci w jednej rozmowie (43 wybudzenia, 3 puste), rzadko używane skille, długość zasad.
- **Rozesłane** (zgoda użytkownika): `~/.claude` wgrane z `836a506`, razem z trzema skillami z `089d095`. Projektów nie dotyczy.

## 2026-12-30 – Nowy wywiad startu projektu: propozycja i makiety

- Prośba użytkownika: nowy wygląd strony startu („czytelność, przejrzystość, nie za dużo naraz”), odświeżone pytania, żadnych ukrytych, wywiad spójny i kompletny, bez wypytywania – agent proponuje, użytkownik sprawdza na projekcie próbnym. Obecny formularz zostaje bez zmian do wyboru układu.
- (założenie) 20 pytań w 6 rozdziałach (Pomysł, Gdzie działa, Dane, Wygląd, Technika i publikacja, Współpraca), potem Zasady i „Sprawdź i skopiuj”. Większość dotyczy samej aplikacji, bo w dziewięciu projektach te same rzeczy trzeba było ustalać zaraz po starcie albo przerabiać później. Dowody i spis funkcji: `docs/design/DESIGN-BRIEF.md`.
- (założenie) Trzy pytania o osobę są jednym („Jak ma rozmawiać o kodzie?”). Znikają: gdzie uruchamiasz Claude Code (nieużywane) i język zasad (pokazany w „Przyjęte bez pytania”).
- (założenie) Pytanie bez sensu przy danych odpowiedziach zostaje na ekranie z powodem (w układzie 2 jako linia „Pominięte: …”), a to, co Claude przyjmie sam, stoi na ostatnim ekranie.
- (założenie) 42 praktyki zostają, w sześciu grupach zamiast dziewięciu; część trybów wynika z odpowiedzi (np. telefon na kablu → sprawdzanie na telefonie zawsze), żeby nie pytać dwa razy. Uwagi do sekcji to jedno pole.
- **Wybór użytkownika (2026-12-30): układ 1 „Rozdziały”.** Odrzucone: jedno pytanie na ekranie, karta projektu. Makiety: `formularz/_prototyp/wywiad/` (poza gitem); projekt próbny zakłada `formularz/_prototyp/wywiad/zaloz-probe ~/sandbox/proba-<nazwa>`.
- Do zrobienia po wyborze: wdrożenie do `formularz/` z testami, zgodność identyfikatorów pytań z edytorem (`skrypty/edytor/polecane.py`) i starymi zapisami w przeglądarce.

## 2026-12-30 – Nowy wywiad startu projektu wdrożony

Układ 1 „Rozdziały” zastąpił stary formularz w `formularz/`. Treść i napisy jak w makietach; makiety są w Koszu. **Użytkownik zaakceptował wygląd (2026-12-30).**
- (założenie) Pytania i praktyki są w jednym `katalog.js` (`chapters`, sześć grup w `practiceGroups`), bo edytor zmienia tam polecane. Identyfikatory `checkIns`, `commits`, `expectations` i wszystkich praktyk bez zmian, więc stare odpowiedzi projektów na nie dalej się liczą.
- (założenie) Odpowiedzi zapisują się w przeglądarce osobno dla każdego projektu (klucz ze ścieżką folderu). Powód: w Chromium pliki z dysku mają wspólną pamięć, więc opis jednej aplikacji pojawiłby się w następnym projekcie.
- (założenie) Zapis z innej wersji katalogu nie przepada: zostaje z niego to, co nadal istnieje. Zapisy starego formularza nie są czytane ani kasowane, bo dotyczą innych pytań, a niedokończony projekt ma własną kopię starego formularza.
- (założenie) „Kopiuj polecane bez pytań” kopiuje zawsze polecane odpowiedzi, także gdy ktoś zaczął już wypełniać (w makiecie kopiowało bieżące).
- (założenie) Po przyjęciu w edytorze nowej polecanej wartości powód brzmi „Tak wybrała większość projektów (2 z 3).”; dotąd zostawał powód starej.
- (założenie) Przy pytaniach na czacie do `.claude/odpowiedzi-startu.json` nie trafiają tryby praktyk wynikające z odpowiedzi, żeby edytor nie liczył ich jako głosów.

## 2026-12-31 – Trzy zasady z portfolio we wszystkich projektach

- **Zasady wzoru** (przejęte przez użytkownika w edytorze z propozycji portfolio): wiersz „Gdzie” w planie zmiany wyglądu; przy trzeciej prośbie o zmianę tego samego elementu karta z ustawieniem całości; własne skrypty projektu poza `narzedzia/`.
- (założenie) W katalogu formularza: „Gdzie” należy do „Plan prostym językiem”, trzecia zmiana do „Prototyp na próbę”, a skrypty do zasad stałych, bo ochrona `narzedzia/` jest w każdym projekcie.
- **Rozesłane** na prośbę użytkownika, wersja `0effd72`: budzet `25d04a9`, dlad `394da37`, dotfiles `b7297d5`, globtroter `8baa0f1`, launcher `ba438d4`, migracja `deccdec`, mindme `771ebb1`, portfolio `ed2d00e`, przepisy `90c7d04`, wycisk `366f166`.
- (założenie) dotfiles i migracja dostały tylko zasadę o skryptach, bo nie mają aplikacji z ekranem; portfolio też, bo dwie pozostałe już miało.
- (założenie) W projektach, które mają już folder na skrypty, zasada podaje jego nazwę. W budżecie, launcherze, przepisach i wycisku ma dopisek, że skrypty już leżące w `narzedzia/` zostają: wskazują na nie komendy, bramka albo ustawienia (np. wyjątek sandboksa dla `telefon.py`).
- `~/.claude` bez zmian: to zasady wzoru, nie ogólne.

## 2027-01-01 – Start projektu: zasady ogólne bez powtórek i bez kart

- **Ocena próby `~/sandbox/proba-wywiad2`** (z zapisu rozmowy): Claude nie pytał drugi raz o to, co jest w bloku wyborów, a do zgody na plan niczego nie zmienił. Niesprawdzone: czy plan kończy się pierwszym krokiem aplikacji, bo użytkownik wybrał samą próbę startu. Luka: plan nie wymienił, co działa zawsze, co pominięte i co przyjęte bez pytania.
- **Zgoda użytkownika na trzy zmiany w `formularz/START.md`:** przy wgranej pełnej wersji zasad ogólnych agent usuwa z nowego projektu powtórki (jak 2026-12-28 w pięciu projektach); przy różnicy między wzorem a ogólną wygrywa ogólna bez karty, poza tym, co wynika z poziomu wpływu na komputer; każdy dokument startu to osobny zapis. Powody: odrzucona karta o podagentach wracałaby w każdym nowym projekcie, a tryb auto zablokował jedną dużą komendę razem ze wszystkimi dokumentami (powodu nie podał).
- Zmienia regułę z 2026-12-01 (karta przy każdej sprzeczności) tylko na czas startu projektu. Wzór zostaje pełny: przy krótkiej wersji zasad albo bez nich projekt dostaje komplet.
- (założenie) Tryb praktyki równy polecanemu nie jest osobnym wyborem użytkownika, więc przy sprzeczności też wygrywa ogólna. Inaczej każdy start pytałby o `/ocena-projektu` i `/symulacja-uzytkownikow`.
- **Sprawdzone:** podagent zastosował krok na świeżym projekcie (poziom izolacja): `CLAUDE.md` z 15,9 do 6,4 tys. bajtów, 28 zasad usuniętych, 7 skróconych. Niejasne zdania z jego raportu poprawione potem; poprawionej wersji ani całego startu w prawdziwej sesji nie próbowano. Test pilnuje tekstów, po których instrukcja rozpoznaje wersję zasad ogólnych.

## 2027-01-01 – Zmiany zasad z 2026-12-30 w zapisach rozmów, wywiad w Floorpie

- **Zakres:** 58 sesji z komendami od 2026-12-30 19:30 do 2027-01-01 16:00, bez podagentów. Dwa dni, więc to pierwszy odczyt.
- **Karta następnej sesji:** zero wywołań `start_session`.
- **Długa rozmowa:** 300 tys. tokenów przekroczyły 4 sesje i tylko w nich przyszedł komunikat (przy 302–309 tys.). Wszystkie skończyły się przed 325 tys.
- **Odmowy automatu dla łańcuchów komend:** 7 z 1320, wcześniej 16 z 1465, więc nie przybyło.
- **Osobno:** 6 razy komendę zatrzymała wbudowana blokada kasowania Claude Code, która odrzuca też długie komendy, których nie umie odczytać. Wtedy skrypt zapisuje się narzędziem do plików i uruchamia prostą komendą. Dopisane do pułapek w `CLAUDE.md` centrali.
- **Bash jako powłoka agenta** działa w projektach z izolacją: mają go wszystkie sesje od 2026-12-30 w pięciu projektach (launcher, mindme, portfolio, przepisy, wycisk), bez błędów powłoki fish.
- **Wywiad startu** w Floorpie 162 i Chromium 159 (tryb bez okna, strona otwarta z pliku): wszystkie ekrany bez błędów, „Kopiuj prompt” wkleja ten sam tekst, odpowiedzi zostają po odświeżeniu. W Floorpie przy szerokości 390 i 320 nic nie wystaje. Niesprawdzone: prawdziwy telefon i czytnik ekranu.

## 2027-01-01 – Strona z suwakami w skillu `prototyp`, zapisany poziom w przepisach i budżecie

- **Zgoda użytkownika na obie sprawy** (punkty 1 i 2 raportu szybkiego startu).
- **`prototyp` ma trzeci rodzaj pytania, o wartości:** strona z suwakami. Powód: zasada wzoru o trzeciej poprawce tego samego elementu każe ją zrobić, a skill jej nie opisywał (uwaga z propozycji portfolio).
- (założenie) Wartości odczytuje agent ze strony w panelu po „gotowe”; przycisk „Kopiuj ustawienia” jest na wypadek ustawiania na telefonie. Suwaki obejmują też wartości poprawione wcześniej, żeby nowa zmiana ich nie cofała.
- **Przepisy i budżet** dostają `.claude/poziom` z wartością izolacja. Ustawienia bez zmian: sandbox był już włączony, edytor rozpoznawał poziom tylko z ustawień.
- **Wgrane i rozesłane:** skill w `~/.claude`; przepisy `7130b45`, budzet `9c709c3`; trzy przejęte propozycje usunięte z portfolio `3247e06`.

## 2027-01-01 – Baza wiedzy z projektów (skill `wiedza`)

- **Prośba użytkownika:** zebrać wiedzę z projektów (technologie, wady, zalety, ograniczenia), żeby korzystały z niej następne, i przy okazji się uczyć. Wypytanie kartami, potwierdzone streszczeniem.
- **Cel: wybór technologii na starcie nowej aplikacji;** pułapki są drugą warstwą. *Odrzucone:* baza głównie o pułapkach; baza głównie do nauki.
- **Układ: jedna karta na technologię i tabela „Co wybrać?”.** Wiedza z kilku projektów łączy się w jednym miejscu. *Odrzucone:* według rodzaju aplikacji, według projektu.
- **Nauka przez te same karty,** prostym językiem, z „dlaczego” przy wadach i zaletach. *Odrzucone:* osobne lekcje, wspólne przechodzenie każdej karty.
- **Ocena użytkownika przy każdej technologii** (wziąłbym / zależy / nie), bo nie ma jej w żadnym projekcie. *Odrzucone:* ocena samego agenta.
- **Część „Z dokumentacji” osobno, z datą i linkiem.** *Odrzucone:* same doświadczenia z projektów.
- **Aktualizuje centrala na prośbę** („odśwież wiedzę” albo `/post-mortem` w centrali). *Odrzucone:* przypominanie na starcie sesji, zgłaszanie przez projekty.
- (założenie, pokazane w streszczeniu) Karty to zwykłe pliki, bez widoku w edytorze; agent zagląda do bazy sam przy wyborze technologii; pokazuje też technologię spoza bazy, gdy pasuje lepiej; na kartach nie ma prywatnych danych, bo centrala jest na GitHubie.
- (założenie) Baza jest skillem ogólnym, bo `~/.claude/skills` to jedyny wspólny folder, który projekty z izolacją już czytają; nie trzeba luzować sandboksa.
- (założenie) Strona na telefonie (PWA) ma osobną kartę, bo jej pułapki dotyczą i Svelte, i czystego JavaScriptu.
- **Ocena Svelte: „zależy”** (bez podanego powodu). **Kształt karty przyjęty;** pozostałe cztery karty w następnej sesji (życzenie użytkownika). Jak je pisać: `docs/wiedza.md`.
- **Czwarta ocena: „nie wiem”** (życzenie użytkownika), bo gdy technologia działa dobrze, tego nie widać. Ocena Svelte zmieniona z „zależy” na „nie wiem, chyba ok”. (założenie) Taka ocena nie przemawia ani za, ani przeciw.
