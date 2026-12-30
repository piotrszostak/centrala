# Brief: nowy wygląd startu projektu w przeglądarce

Stan na 2026-12-30. Makiety do przeklikania powstają w `formularz/_prototyp/wywiad/` (poza gitem); ten plik jest umową, czego nie wolno zgubić.

## Kontekst

Po założeniu projektu w terminalu (`./zaloz-projekt`) otwiera się lokalna strona. Osoba odpowiada na pytania, kopiuje gotowy prompt i wkleja go w Claude Code. Claude pokazuje plan i ustawia projekt. Odbiorca nie czyta kodu, zakłada kolejny projekt co kilka dni i chce szybko dojść do pierwszej wersji.

## Słowa użytkownika

- „zaktualizuj pytania; bez ukrytych pytań; mogą być nowe pytania, ale sam wybierz na podstawie tego, co chciałem i potrzebowałem w projektach”
- „wywiad spójny i kompletny”
- „kierunek makiet – czytelność, przejrzystość, nie za dużo naraz”
- wcześniej (2026-12-10): formularz jest skomplikowany – za dużo praktyk, niejasne nazwy, pytania „O Tobie”

## Diagnoza

Fakty (obecny formularz, okno 1280×900):

| Ekran | Wysokość | Słów | Kontrolek |
|---|---|---|---|
| O Tobie | 2,6 ekranu | 394 | 33 |
| Praktyki | 5,1 ekranu | 1030 | 39 |
| Jedna sekcja praktyk | 3,9 ekranu | ok. 800 | 36 |

- 53 zwinięte miejsca, w tym 3 pytania pod „Więcej pytań (3), nieobowiązkowe”.
- Karta projektu z opisem poziomu (ok. 50 słów) powtarza się nad każdym ekranem.
- Te same tematy pytane dwa razy (kiedy pytać – karty – plan – wypytanie), więc odpowiedzi potrafią sobie przeczyć.
- O aplikację nie ma ani jednego pytania.
- Jedna odpowiedź („Gdzie uruchamiasz Claude Code?”) do niczego nie służy: instrukcja dla Claude'a jej nie używa.

Hipoteza: 42 praktyki przyjmuje się bez czytania. W pięciu projektach z zapisaną szybką ścieżką (dlad, launcher, migracja, portfolio, wycisk) przyjęto polecane i niczego nie pominięto.

## Skąd nowe pytania

Dzienniki decyzji dziewięciu projektów: co i tak trzeba było ustalić zaraz po starcie albo przerabiać później.

| Pytanie | Dowód |
|---|---|
| Co ma robić, co w pierwszej wersji | zakres pierwszej wersji ustalany osobno w globtroterze, portfolio, wycisku i budżecie |
| Kto korzysta | „tylko właściciel, bez kont” w budżecie, globtroterze, mindme i wycisku |
| Co już masz | makiety (globtroter, portfolio, wycisk), wyciągi z banku (budżet), cudzy projekt (launcher) |
| Na czym działa | strona: mindme, globtroter, wycisk, przepisy, portfolio; Android: budżet, launcher; serwer z ekranem: dlad; terminal: migracja |
| Bez internetu | od początku w wycisku i budżecie; w globtroterze osobny etap |
| Na jakim telefonie | przeglądarka na telefonie ustalona w globtroterze dopiero po pierwszym teście |
| Gdzie dane, czy na kilku urządzeniach | osobne wypytania w budżecie, globtroterze, wycisku i przepisach |
| Czy są dane prywatne | w budżecie zmyślone wyciągi i szukanie prywatnych danych w bramce dodane później |
| Od czego wygląd | w launcherze wygląd wybrany z opisu, przerabiany po obejrzeniu |
| Jasny czy ciemny | ciemny dorabiany w globtroterze, przepisach i dladzie |
| Język napisów | w dladzie angielski dokładany do gotowej aplikacji; w portfolio oba od razu |
| Kto wybiera technologię, gdzie narzędzia | osobne karty w każdym projekcie |
| Gdzie trafi kod | osiem z dziewięciu ma repozytorium na GitHubie; w budżecie i mindme trzeba było zmieniać historię |

Zostają: kiedy pytać, kto robi commity, oczekiwania własnymi słowami. Trzy pytania o osobę (doświadczenie, ile rozumieć, jak tłumaczyć) są jednym: jak rozmawiać o kodzie. Odchodzą dwa: gdzie uruchamiasz Claude Code (nieużywane) i język zasad (zawsze polski, pokazany w „Przyjęte bez pytania”).

## Spis funkcji

**Główne** (zawsze na widoku)
- odpowiedzi na 20 pytań w 6 rozdziałach; polecana opcja oznaczona, z powodem; skutek przy opcji
- postęp: ile pytań za Tobą, czego brakuje
- podsumowanie wszystkich odpowiedzi z przejściem do zmiany
- „Kopiuj prompt” i trzy kroki, co dalej (folder projektu; na poziomie kontenera komenda `./claude-w-kontenerze`)

**Dodatkowe** (muszą zostać)
- nazwa projektu, folder i poziom wpływu na komputer, z opisem poziomu i tym, jak go zmienić
- dopisek własnymi słowami przy każdym pytaniu wyboru; pole rośnie z tekstem
- 42 praktyki w trybach Zawsze / Proponuj / Pomiń, z opisem, „Daje”, „Kosztuje”, powodem polecenia, warstwą (automat, zasada, skill), źródłami i tym, co zrobi Claude
- przywrócenie polecanych i pominięcie całej grupy zasad
- skąd wziął się tryb zasady: polecany, z odpowiedzi, zmieniony ręcznie
- uwagi do zasad własnymi słowami
- stałe części projektu i izolacja (do wglądu, bez wyboru)
- „Wolę odpowiadać na czacie” (krótki prompt) i skrót „polecane bez pytań”
- podgląd całego promptu
- „Zacznij od nowa” z potwierdzeniem
- zapis odpowiedzi w przeglądarce, powrót po przerwie, informacja, że nic nie wychodzi do sieci
- komunikat, gdy nie wczyta się katalog albo nie ma JavaScriptu; działanie bez danych projektu (podgląd w centrali)

**Niewidoczne**
- adres z numerem ekranu (wstecz w przeglądarce działa), fokus na nagłówku po przejściu, link „Przejdź do treści”
- gdy schowek nie działa: tekst zaznaczony i podpowiedź Ctrl+C
- jasny i ciemny motyw według systemu, obsługa klawiaturą, czytnik ekranu, ograniczony ruch

**Do dyskusji** (rozstrzygnięte w propozycji)
- uwagi do każdej z dziewięciu sekcji osobno → jedno pole pod zasadami
- dziewięć sekcji praktyk → sześć grup
- osobna lista „co znaczą etykiety” → znaczenie przy samej etykiecie

## Reguła „bez ukrytych pytań”

- Żadne pytanie nie jest zwinięte ani „dodatkowe”; ich liczba jest znana od pierwszego ekranu.
- Pytanie, które nie ma sensu przy danych odpowiedziach, zostaje na swoim miejscu z powodem („Skrypt w terminalu nie ma ekranu do zaprojektowania.”).
- To, co Claude przyjmie bez pytania, stoi na ostatnim ekranie.
- Rozwijać wolno objaśnienia, nigdy pytania.

## Twarde ograniczenia

- Strona otwierana z pliku (`file://`), bez sieci, bibliotek i budowania; zwykły HTML, CSS i JavaScript.
- Telefon od 360 px szerokości, kontrast WCAG AA, pełna obsługa klawiaturą, `prefers-reduced-motion`, jasny i ciemny motyw.

## Co powstaje: trzy kierunki

1. **Rozdziały** (polecany) – jeden temat na ekran, trzy albo cztery krótkie pytania, spis rozdziałów zawsze pod ręką.
2. **Jedno pytanie** – na ekranie tylko jedno pytanie, Enter przyjmuje odpowiedź i prowadzi dalej.
3. **Karta projektu** – jeden dokument z gotowymi odpowiedziami; zmienia się tylko to, co ma być inne.

Każdy ma ekrany: start, pytania, zasady, sprawdzenie z kopiowaniem. Każdy zawiera wszystkie funkcje główne i dodatkowe.

## Jak ocenić

- Czy od razu widać, co zrobić teraz i ile zostało?
- Ile słów i kontrolek widać naraz (cel: najwyżej jedna trzecia obecnych na ekranie pytań)?
- Czy po ostatnim ekranie wiadomo, co Claude zrobi, bez czytania promptu?
- Czy prompt wystarcza, żeby Claude w nowym projekcie nie pytał drugi raz o to samo?

## Załączniki

- `docs/design/current/start.jpg` – obecny ekran startowy
- `docs/design/current/o-tobie.jpg` – obecne pytania „O Tobie”
- `docs/design/current/praktyki.jpg` – obecna lista praktyk
