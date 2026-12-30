---
name: przeglad-zasad
description: Przegląd zasad, skilli i automatów – co pomaga, co przeszkadza, co poprawić.
disable-model-invocation: true
---

1. Zbierz materiał: `.claude/MOJA-KONFIGURACJA.md` projektu (data przeglądu), `git log` od ostatniego przeglądu, `HANDOVER.md`, `docs/decyzje.md`. Zapytaj użytkownika jednym pytaniem, które zasady, skille albo automaty przeszkadzały.
2. Oceniasz same zasady, skille i automaty: które przeszkadzały, nie były używane, niczego nie zmieniają, powtarzają się, są sprzeczne albo nieaktualne. Których skilli nikt nie używa, pokaże użytkownikowi `/skill-doctor`. Powtarzanych próśb i pomyłek agenta w rozmowach nie szukasz – to robi `/post-mortem`.
3. Każde znalezisko przypisz:
   - da się wykryć maszynowo → automat (test, hook, bramka), a nie nowa zasada;
   - wymaga oceny → jedna linia w `CLAUDE.md` projektu; jeśli przyda się też innym projektom, a projekt jest z centrali – propozycja w `.claude/do-centrali/<krótka-nazwa>.md` (format w zasadach ogólnych);
   - nieużywane albo niezmieniające zachowania → do usunięcia.
4. Pokaż najwyżej 5 propozycji, od najważniejszej: co zmienić, w którym pliku i dlaczego. Zmieniasz tylko te, które użytkownik zaakceptuje.
5. Zaktualizuj mapę projektu: zmienione pozycje, datę tego przeglądu i termin następnego (domyślnie za miesiąc).
