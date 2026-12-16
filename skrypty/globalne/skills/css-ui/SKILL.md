---
name: css-ui
description: Stosuj do układu w CSS, podziału odpowiedzialności za style i zachowania dostępnego interfejsu, z zachowaniem systemu projektowego projektu i obsługiwanych platform – także do ekranów, nawigacji i animacji, które mają działać spójnie na telefonie i komputerze (dotyk, klawiatura ekranowa, offline). Użyj też przy każdym nowym dymku, panelu, oknie, pasku czy menu i gdy coś ma „pasować stylem do aplikacji”, być „dostosowane designowo”, mieć spójny wygląd albo spójne animacje, odstępy od krawędzi ekranu i zaokrąglone rogi jak reszta.
---

# Zasady CSS i interfejsu

Stosujesz je w zakresie zadania i lokalnych konwencji projektu. Te wskazówki nie dają zgody na żadne operacje ani na zmianę trwałej konfiguracji agenta.

## Najpierw: wygląd jak reszta aplikacji

Ten rozdział idzie przed wszystkimi innymi. Nowy albo zmieniany element ma wyglądać jak część aplikacji, a nie jak dobry CSS w próżni.

1. **Wzór.** Przed pierwszą linią stylu wskaż najbliższy podobny istniejący element (nowy przycisk paska → istniejący przycisk tego paska; nowe okno → istniejące okno) i powiedz użytkownikowi jednym zdaniem, na którym się wzorujesz.
2. **Bierzesz, nie piszesz.** Klasy, komponenty, zmienne z `:root` (kolory, odstępy, zaokrąglenia, cienie, czasy animacji) i ikony bierzesz ze wzoru. Nowa wartość tylko jako nowa zmienna w skali, gdy żadna istniejąca nie pasuje – i mówisz o tym w raporcie. Projekt bez skali zmiennych: najpierw zaproponuj skalę z wartości, które już są.
3. **Ikona, której nie ma:** z tego samego zestawu co istniejące (ta sama grubość linii i styl), ze źródłem zapisanym w projekcie.
4. **Porównanie.** Po zrobieniu: zrzut nowego elementu obok wzoru w panelu podglądu, na telefonie i na komputerze. Sprawdzasz wysokość, odstępy od sąsiadów i krawędzi, zaokrąglenia, rozmiar i grubość ikony, kolory i stany (najechanie, wciśnięcie, wyłączony, fokus). Różnice poprawiasz sam, potem kolejny zrzut.
5. **Raport:** zrzut nowego elementu obok wzoru. Bramka commitu z testem stylów zatrzyma surowy kolor albo odstęp poza zmiennymi – poprawiasz styl, nie dopisujesz wyjątku.

## Moduły CSS

Tam, gdzie projekt zostawia sposób stylowania otwarty, wolisz pliki `.module.css` należące do komponentu. Zachowujesz istniejące systemy stylów, celowe style globalne i tokeny oraz uzasadnione mosty dla wartości ustalanych w trakcie działania. Nie instalujesz narzędzi i nie migrujesz projektu tylko z powodu tej preferencji.

## Układ wynikający z treści

Dla zwykłych układów wolisz rozmiary i zawijanie wynikające z treści i dostępnego miejsca. Zapytań media i container używasz przy faktycznych zmianach kompozycji. Uzasadnione lokalne przewijanie w dwóch wymiarach i stała geometria pozostają poprawne.

## Telefon i komputer

- Decyzje projektu (np. `docs/decyzje.md`) wygrywają z tym rozdziałem; to punkt wyjścia tylko tam, gdzie projekt czegoś nie ustalił. Ustalonej nawigacji, progów szerokości ani czasów animacji nie przerabiasz pod te wskazówki.
- Ta sama treść i te same funkcje na obu; zmienia się układ. Komputer dostaje dodatki (najechanie myszką, skróty, przeciąganie), ale każda funkcja ma też drogę bez nich.
- Zaczynasz od wąskiego ekranu. Progi szerokości bierzesz z projektu; nowy dodajesz tylko przy prawdziwej zmianie kompozycji.
- Myszkę i dotyk rozróżniasz po wskaźniku (`@media (hover: hover)`, `(pointer: coarse)`), nie po szerokości.
- Cele do kliknięcia i dotknięcia mają co najmniej 44 px.
- Animujesz przesunięcie i przezroczystość, nie rozmiar ani położenie w układzie. Czasy i krzywe bierzesz z tokenów projektu; bez nich: na komputerze krócej niż na telefonie, podświetlenie po najechaniu krótsze niż przejścia.
- Systemowe „ogranicz ruch” (`prefers-reduced-motion`) obsługujesz od początku, a kliknięcie w trakcie animacji ją płynnie zatrzymuje albo odwraca, bez przeskoku.
- Dotyk i wskaźnik: mysz, palec i pióro jedną obsługą (Pointer Events, przechwycenie wskaźnika `setPointerCapture`) zamiast osobnych zdarzeń myszy i dotyku; przy przeciąganiu `touch-action: none` na elemencie, żeby strona się nie przewijała; efekty najechania tylko w `@media (hover: hover)`.
- Ekran i klawiatura: wysokość ekranu w `dvh` (zmienia się z paskiem przeglądarki) albo `svh` (stała, zawsze się mieści) zamiast `100vh`, który na telefonie bywa wyższy niż widoczny ekran; odstępy od wycięcia ekranu z `env(safe-area-inset-*)` (zwykle wymaga `viewport-fit=cover` w meta viewport); pola z właściwym `type`, `inputmode` i `autocomplete`; tekst w polach co najmniej 16 px (iPhone zwykle powiększa stronę po wejściu w pole z mniejszym tekstem; to znane zachowanie, ale bez oficjalnego opisu w MDN i WebKit).
- Wydajność: obrazy z `width`/`height` (bez skoku układu), `loading="lazy"` tylko poza pierwszym ekranem i w rozmiarze dla ekranu (`srcset`/`sizes`); nasłuchiwanie `touchstart`, `touchmove` i `wheel` jako `passive` (na oknie, dokumencie i `body` przeglądarka robi to sama, na innych elementach ustawiasz sam); poprawę wydajności mierzysz (np. spowolniony procesor w narzędziach przeglądarki), nie zgadujesz.
- Offline i instalacja (tylko gdy aplikacja ma działać bez sieci albo dać się zainstalować): manifest (instalacja; sam service worker do instalacji nie jest wymagany) i service worker z jasną strategią pamięci podręcznej (np. najpierw pamięć, najpierw sieć) oraz sprzątaniem starych wersji pamięci; sprawdzasz tryb samolotowy i przejście na nową wersję.

## Właściwości logiczne

Dla znaczeń zależnych od kierunku czytania wolisz właściwości CSS względne wobec przepływu tekstu. Właściwości fizyczne zostawiasz dla prawdziwych współrzędnych fizycznych i zachowujesz ograniczenia obsługiwanych platform.

## Zakres tokenów znaczeniowych

Tokenami robisz naprawdę wspólne albo zależne od motywu role wizualne, przez istniejący system, a nie każdą wartość. Decyzje dotyczące jednego komponentu zostają lokalne i nie wiążesz ról tylko dlatego, że ich obecne wartości się zgadzają.

## Wyrażanie stanów w stylach

Skończone stany wizualne wyrażasz selektorami, klasami albo atrybutami używanymi w projekcie. Wartości inline albo własności niestandardowe (custom properties) zostawiasz dla prawdziwych pomiarów konkretnej instancji w trakcie działania. Nie fałszujesz ARIA i nie powielasz natywnych stanów na potrzeby stylów.

## Natywna semantyka

Do nawigacji wybierasz linki, do działań przyciski, a poza tym odpowiednie natywne albo ustalone w projekcie dostępne kontrolki. Własne widżety i tak potrzebują pełnego kontraktu interakcji.

## Dostępne nazwy

Trafne dostępne nazwy trzymasz w zgodzie z widocznymi etykietami. Nazywasz kontrolki złożone z samej ikony i oddzielasz opisy od nazw. Teksty zastępcze w polach i podpowiedzi widoczne tylko po najechaniu to nie jest pełna strategia etykietowania.

## Widoczny fokus

Zachowujesz natywne oznaczenie fokusu albo dajesz odpowiednie zastępstwo, z uwzględnieniem nawigacji klawiaturą, przycinania, nakładających się treści i obsługiwanych trybów wysokiego kontrastu.

## Informacja o błędach formularza

Wykryte błędy wiążesz z ich polami i podajesz bezpieczną, znaną wskazówkę poprawy. Unikasz przedwczesnego stanu błędu, zachowujesz powiązania z tekstem pomocy i używasz ustalonej strategii komunikatów i fokusu.
