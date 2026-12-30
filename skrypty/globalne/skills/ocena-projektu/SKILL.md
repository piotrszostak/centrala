---
name: ocena-projektu
description: Krytyczna ocena całego projektu – sens i podejście (czy nie wymyśla koła na nowo), merytoryka, technika i plan – z listą poprawek do przyjęcia. Użyj, gdy użytkownik wpisze /ocena-projektu albo powie „oceń projekt”, „oceń krytycznie”, „przeczytaj projekt i oceń”, „oceń merytorycznie i technicznie”, „zaproponuj zmiany/poprawki”, „przegląd projektu”. Nie do przeglądu samego diffu (to /code-review) ani samych zasad (to /przeglad-zasad).
disable-model-invocation: true
---

Cel: uczciwa ocena tego, co już jest w projekcie, zawsze w tym samym zakresie i formie, zakończona poprawkami do przyjęcia.

1. Tylko odczyt: niczego nie zmieniasz przed „ok”. Zaczynasz od `CLAUDE.md`, `HANDOVER.md`, `docs/decyzje.md` i planu rozwoju, potem kod i dane.
2. Zakres zawsze ten sam, w czterech częściach:
   - **Sens i podejście** (najpierw, zanim przejmiesz punkt widzenia dokumentów projektu): czy problem jest prawdziwy i wart kosztu; jakie gotowe rozwiązania już istnieją – dla całości i dla każdej większej części (szukasz w sieci; każde z nazwą, odnośnikiem, licencją i datą ostatniego wydania, otwarte, przy podobnych europejskie); czy wybrane podejście jest od nich lepsze i dlaczego, a jeśli nie – co przejąć albo z czego zrezygnować. Gotowe rozwiązanie, którego decyzja nie rozważyła, to nowy powód do jej otwarcia.
   - **Merytoryka**: czy dane, rady i teksty w aplikacji są prawdziwe, mają źródło i datę; czy aplikacja robi to, czego użytkownik potrzebuje; czego brakuje albo co jest zbędne.
   - **Technika**: kod, testy (czy sprawdzają to, co ważne), zasady projektu i pułapki z `CLAUDE.md` – czy są przestrzegane, bramka, zależności (wersje, licencje).
   - **Plan**: `HANDOVER.md`, `docs/decyzje.md`, plan rozwoju – co nieaktualne, czego brakuje, czy kolejność ma sens.
   Niezależne części możesz zlecić osobnym subagentom (`model: opus`, `effort: high`); wynik i tak składasz w jedną ocenę.
3. Tematów zamkniętych w `docs/decyzje.md` nie otwierasz bez nowego powodu; jeśli go widzisz, podajesz go wprost.
4. Każda uwaga ma dowód: plik i linię, cytat danych albo wynik komendy. Bez dowodu – nie ma uwagi. Nie zgadujesz faktów, których źródło nie podaje.
5. Wynik:
   - najpierw 3–5 najważniejszych spraw, każda jednym zdaniem z „dlaczego ważne”;
   - potem numerowane uwagi w czterech częściach (Sens i podejście, Merytoryka, Technika, Plan), każda z rekomendacją;
   - jednoznaczne poprawki od razu jako krótki plan do „ok” (co zobaczę, kroki, jak sprawdzisz, czego nie ruszasz);
   - niejasne – numerowane punkty z rekomendacją, użytkownik odpowiada numerami. Kartę dajesz tylko przy pojedynczej decyzji.
6. Po „ok”, gdy rozmowa ma ponad około 200 tys. tokenów, zapisujesz tylko decyzje i plan, robisz commit i `przekazanie`; poprawki robi nowa sesja. W krótszej naprawiasz od razu według zwykłych zasad projektu: małe kroki, testy, sprawdzenie, commit. Decyzje dopisujesz do `docs/decyzje.md`.

Sąsiedzi: `/code-review` patrzy tylko na diff i błędy w kodzie; `/wypytaj` pyta przed nową funkcją; `/przeglad-zasad` przegląda same zasady (ocena sprawdza tylko, czy są przestrzegane).
