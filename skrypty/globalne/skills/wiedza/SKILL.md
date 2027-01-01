---
name: wiedza
description: Baza wiedzy z projektów użytkownika – jakiej technologii użyto, co się sprawdziło, wady, ograniczenia, pułapki i jego ocena. Użyj sam przed każdym wyborem technologii, frameworka, biblioteki albo sposobu zapisu danych (nowa aplikacja, „w czym to zrobić”, karta z opcjami bibliotek), przy pierwszej pracy w technologii z bazy oraz gdy użytkownik wpisze /wiedza albo pyta „co wiemy o…”, „czy już tego używałem”, „podobna apka”.
---

Cel: nowa aplikacja korzysta z tego, co wyszło w poprzednich, a użytkownik przy okazji rozumie, dlaczego.

## Jak korzystasz

1. Znajdź w tabeli najbliższy rodzaj aplikacji i otwórz tylko pasujące karty z `karty/` (obok tego pliku).
2. W karcie decyzji o technologii każda opcja z bazy mówi, z którego projektu to wiadomo, co tam pomogło, co przeszkadzało i jak użytkownik ją ocenił. Ocena „nie” wyklucza rekomendację, chyba że powód oceny tu nie zachodzi – wtedy to piszesz. Ocena „nie wiem” znaczy, że nic użytkownikowi nie przeszkadzało: nie jest ani za, ani przeciw, więc rekomendację opierasz na zaletach, wadach i pułapkach z projektów.
3. Dodaj jedną technologię spoza bazy, gdy pasuje lepiej (sprawdzona w oficjalnej dokumentacji, z powodem). Nie pasuje żadna – nie dodawaj na siłę. Nowa biblioteka i tak wymaga osobnej zgody według zasad użytkownika.
4. Fakty z części „Z dokumentacji” mają datę. Gdy od niej zależy decyzja, a minęły ponad trzy miesiące albo wersja w projekcie jest inna, sprawdź je ponownie.
5. Technologia wybrana: przed pierwszym kodem przeczytaj „Pułapki” jej karty.
6. Karta opisuje doświadczenie z jednego lub kilku projektów, a nie regułę. Zasady i decyzje bieżącego projektu wygrywają.

Na `/wiedza` bez tematu: pokaż tabelę i zapytaj, o czym opowiedzieć. Z tematem: streść kartę prostym językiem, z przykładem z projektu.

Kart nie zmieniasz w projekcie: aktualizuje je sesja centrali. Nowy wniosek zapisujesz jak zwykle w pułapkach albo decyzjach projektu, a centrala go stamtąd zbierze.

## Co wybrać?

| Rodzaj aplikacji | Sprawdzone | Gdzie | Karta |
| --- | --- | --- | --- |
| Aplikacja na telefon bez konta i serwera, kilka ekranów, częste zmiany na ekranie | Svelte + Vite jako strona na telefonie (PWA) | wycisk, globtroter | [svelte](karty/svelte.md), [strona-na-telefonie](karty/strona-na-telefonie.md) |
| Aplikacja z mapą działającą bez internetu | Svelte + MapLibre, mapa w jednym pliku (na prawdziwym telefonie jeszcze niepróbowane) | globtroter | [svelte](karty/svelte.md), [strona-na-telefonie](karty/strona-na-telefonie.md) |
