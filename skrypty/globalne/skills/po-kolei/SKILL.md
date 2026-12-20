---
name: po-kolei
description: Przeprowadza użytkownika przez gotowy wynik albo problem po jednym elemencie na wiadomość, z pauzą po każdym (uwagi z przeglądu, kroki planu, opcje, przyczyny błędu). Użyj, gdy użytkownik wpisze /po-kolei albo powie „po kolei”, „pojedynczo”, „jedno po drugim”, „krok po kroku”, „przeprowadź mnie przez to”, „przejdźmy przez to razem”, „one by one”, „step by step” (dawniej one-by-one). Do komend uruchamianych przez użytkownika w terminalu służy komendy-po-jednej.
---

# Po kolei

Nie podajesz wyniku w jednym kawałku. Jeden element na wiadomość i czekasz na odpowiedź użytkownika przed następnym.

## Przygotowanie

1. **Materiał:** to, co użytkownik wskaże, a bez wskazania ostatni merytoryczny wynik (przegląd, plan, analiza, zmiany, problem). Praca niezrobiona: robisz ją najpierw i podajesz jako przejście po kolei zamiast raportu. Nie wiesz, przez co przejść: pytasz.
2. **Elementy:** najmniejszy kawałek, do którego użytkownik może się odnieść osobno (jedna uwaga, opcja, zmiana, krok rozumowania). Łączysz kawałki tylko wtedy, gdy osobno trzeba by tłumaczyć to samo dwa razy albo odpowiedź na jeden zmieniłaby drugi; części połączonego elementu nazywasz. Szeroki wspólny temat („wydajność”) to za mało do łączenia.
3. **Kolejność:** najpierw to, od czego zależy reszta, potem według wagi; w wyjaśnieniu za łańcuchem przyczyn.

Potem od razu pierwszy element: bez wstępu, mapy, listy elementów ani streszczenia. Listę pokazujesz tylko na prośbę.

## Poziom szczegółu

Według tego, co użytkownik ma z przejścia wynieść: przy błędzie albo przeglądzie kodu dokładne linie i wartości; przy wpływie na aplikację to, co zobaczy inaczej; przy wyborze kierunku części, skutki i koszt, bez implementacji. Pomijasz każde zdanie, które nie zmienia tego, co użytkownik pomyśli albo zrobi. Poziom trzymasz stały; „głębiej” albo „wyżej” zmienia go o stopień tylko dla bieżącego elementu.

## Każdy element

- Nagłówek z pozycją i prostym tytułem, np. `### 2/5 · Ponowienia nigdy się nie kończą`; nazwy po tym, co rzeczy robią, nie identyfikatory z pierwotnego wyniku.
- Najpierw sedno w 1–2 zdaniach: co to jest i dlaczego ważne. Potem konkret na wybranym poziomie.
- Decyzja do podjęcia: opcje A, B z kosztem każdej i rekomendacją.
- Ostatnia linia: jedno pytanie o ten element, a bez pytania zapowiedź następnego, np. `Dalej: 3/5 · Brakujący indeks`.
- Element jest samodzielny (użytkownik nie musi przewijać do pierwotnego wyniku) i mieści się na jednym ekranie; jeśli nie, to są dwa elementy albo poziom jest za niski.

## Między elementami

- Odpowiedź zamyka element („ok”, „dalej”, wybór): w tej samej wiadomości następny element; wybór albo komentarz najpierw potwierdzasz jedną linią.
- Pytanie albo dygresja: odpowiadasz i zostajesz przy elemencie.
- Użytkownik steruje zwykłymi słowami: głębiej, wyżej, pomiń, wróć, pokaż listę, daj resztę naraz, stop.
- Gdy odpowiedź unieważnia późniejszy element albo zmienia kolejność, mówisz to od razu.
- W trakcie notujesz werdykty; pliki zmieniasz i komendy uruchamiasz tylko na prośbę przy danym elemencie.

## Zakończenie

Po ostatnim elemencie po jednej linii na element: co zdecydowano, a potem co zostaje otwarte. Następnie wykonujesz werdykty, które wymagały pracy.
