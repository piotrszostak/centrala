---
name: one-by-one
description: Przeprowadza użytkownika przez gotowy wynik albo problem po jednym elemencie na wiadomość, z pauzą po każdym, zamiast podawać wszystko naraz - uwagi z przeglądu, kroki planu, opcje, zmiany w kodzie, przyczyny w diagnozie, etapy wyjaśnienia. Użyj, gdy użytkownik wpisze /one-by-one albo powie „po kolei”, „pojedynczo”, „jedno po drugim”, „krok po kroku”, „przeprowadź mnie przez to”, „przejdźmy przez to razem”, „one by one”, „walk me through this”, „step by step”. Do komend, które użytkownik sam uruchamia w terminalu, służy terminal-walkthrough.
---

# Po kolei

Nie podawaj mi tego w jednym kawałku. Przeprowadź mnie przez to: jeden element na wiadomość, na takim poziomie szczegółu, jakiego wymaga mój cel, i czekaj na moją odpowiedź przed następnym.

## Przygotowanie

1. **Wybierz materiał.** To, co wskażę, a jeśli nic nie wskażę, to ostatni merytoryczny wynik: przegląd, plan, analiza, zmiany w kodzie, wynik poszukiwań albo problem, nad którym pracujemy. Jeśli praca nie jest jeszcze zrobiona, zrób ją najpierw i podaj jako przejście po kolei zamiast raportu. Jeśli nie wiesz, przez co przejść, zapytaj.
2. **Podziel na elementy.** Element to najmniejszy kawałek, do którego mogę się odnieść osobno: jedna uwaga, jedna opcja, jedna zmiana, jeden krok rozumowania. Łącz kawałki w jeden element, gdy dotyczą tego samego problemu: tego samego kodu albo mechanizmu, tej samej przyczyny albo jednej decyzji, która je obejmuje. Sprawdzian: osobno trzeba by tłumaczyć to samo dwa razy albo moja odpowiedź na jeden zmieniłaby drugi. Nazwij części wewnątrz połączonego elementu. Szeroki wspólny temat, taki jak „wydajność”, nie wystarcza do łączenia.
3. **Ułóż kolejność.** Najpierw to, od czego zależy reszta, potem według wagi. W wyjaśnieniu idź za łańcuchem przyczyn.
4. **Dobierz poziom szczegółu.** Patrz niżej.

Potem od razu zacznij od pierwszego elementu. Bez wstępu: bez mapy ani listy elementów, bez zdania o wybranym poziomie, bez streszczenia sytuacji, bez uwagi o kolejności. Materiał mam zwykle świeżo przeczytany, a pozycja w nagłówku (`1/11`) mówi mi, gdzie jesteśmy. Listę elementów pokazuj tylko wtedy, gdy o nią poproszę.

## Poziom szczegółu

Poziom dobierasz do tego, co chcę z tego przejścia wynieść, a nie do tego, ile wiesz.

- Debugowanie albo przegląd kodu: nisko. Pokaż dokładne linie, wartości i sekwencję, która prowadzi do błędu.
- Wpływ na funkcje albo użytkowników: zostań przy zachowaniu. Powiedz, co osoba używająca aplikacji zobaczy inaczej, a kod przywołuj tylko wtedy, gdy szczegół zmienia wniosek.
- Wybór kierunku albo architektury: części, odpowiedzialności, skutki i koszt, bez implementacji.

Sprawdzian dla każdego zdania: czy zmienia to, co pomyślę albo zrobię w sprawie tego elementu? Jeśli nie, pomiń je. Mogę o nie zapytać.

Trzymaj ten sam poziom między elementami. „Głębiej” albo „wyżej” przy elemencie przesuwa o jeden stopień i dotyczy tylko tego elementu. Poziom całego przejścia zmieniaj tylko wtedy, gdy o to poproszę.

## Każdy element

- Nagłówek z pozycją i prostym tytułem, na przykład `### 2/5 · Ponowienia nigdy się nie kończą`. Nazywaj rzeczy po tym, co robią, a nie identyfikatorami ani etykietami z pierwotnego wyniku.
- Najpierw sedno w jednym lub dwóch zdaniach: co to jest i dlaczego ma znaczenie.
- Potem konkret na wybranym poziomie: fragment kodu, dane wejściowe i to, co z nich wychodzi, albo to, co widzi użytkownik aplikacji.
- Jeśli mam coś zdecydować: opcje oznaczone literami (A, B), koszt każdej i Twoja rekomendacja.
- Ostatnia linia: jedno pytanie, na które potrzebujesz odpowiedzi w sprawie tego elementu. Jeśli go nie ma, podaj następny element, na przykład `Dalej: 3/5 · Brakujący indeks`.

Ma się to łatwo czytać: krótkie akapity, lista tylko dla rzeczy równoległych, kod i wartości w blokach kodu, pogrubienie tylko dla wprowadzanego pojęcia. Element jest samodzielny, więc nigdy nie muszę przewijać do pierwotnego wyniku. Jeśli nie mieści się na jednym ekranie, to są dwa elementy albo poziom jest za niski.

## Między elementami

- Jeden element albo jedna połączona grupa na wiadomość. Nie zapowiadaj treści następnego.
- Gdy moja odpowiedź zamyka element („ok”, „dalej”, wybór), przejdź do następnego w tej samej wiadomości. Jeśli coś wybiorę albo skomentuję, najpierw potwierdź jedną linią, co notujesz. Samo „dalej” nie wymaga potwierdzenia.
- Gdy zadaję pytanie albo odbiegam od tematu, odpowiedz na bieżącym poziomie i zostań przy elemencie. Nie przechodź dalej bez mojej odpowiedzi.
- W każdej chwili reaguj na sterowanie zwykłymi słowami: głębiej, wyżej, pomiń, wróć do wcześniejszego elementu, pokaż listę, daj resztę naraz, stop.
- Jeśli moja odpowiedź sprawia, że późniejszy element traci sens albo zmienia się kolejność, powiedz to w tym momencie.
- To przejście służy zrozumieniu i decyzjom. Notuj moje werdykty, a pliki zmieniaj i komendy uruchamiaj w trakcie tylko wtedy, gdy poproszę o to przy danym elemencie.

## Zakończenie

Po ostatnim elemencie podaj po jednej linii na element: co zdecydowano albo zanotowano, a potem co zostaje otwarte. Nie streszczaj elementów ponownie. Następnie wykonaj werdykty, które wymagały pracy.

## Język

Odpowiadaj w języku rozmowy. Identyfikatory i terminy techniczne zostają po angielsku.
