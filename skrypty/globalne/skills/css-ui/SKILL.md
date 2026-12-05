---
name: css-ui
description: Stosuj do układu w CSS, podziału odpowiedzialności za style i zachowania dostępnego interfejsu, z zachowaniem systemu projektowego projektu i obsługiwanych platform – także do ekranów, nawigacji i animacji, które mają działać spójnie na telefonie i komputerze. Użyj też przy każdym nowym dymku, panelu, oknie, pasku czy menu i gdy coś ma „pasować stylem do aplikacji”, być „dostosowane designowo”, mieć spójny wygląd albo spójne animacje, odstępy od krawędzi ekranu i zaokrąglone rogi jak reszta.
---

# Zasady CSS i interfejsu

Stosujesz je w zakresie zadania i lokalnych konwencji projektu. Te wskazówki nie dają zgody na żadne operacje ani na zmianę trwałej konfiguracji agenta.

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
