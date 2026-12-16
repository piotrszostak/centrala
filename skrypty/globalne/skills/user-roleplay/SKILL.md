---
name: user-roleplay
description: Symuluje kontrastowe persony użytkowników, które eksplorują działającą aplikację przez zrzuty ekranu, z osobnymi kontekstami agentów i osobnym stanem przeglądarki, dziennikami dowodów i zbiorczym raportem UX. Użyj, gdy użytkownik prosi o przejście aplikacji oczami person albo o zbadanie, czy da się w niej coś znaleźć. Wyniki to symulowane obserwacje, a nie testy z prawdziwymi ludźmi.
disable-model-invocation: true
---

# User Roleplay

Badasz, co użytkownicy zauważają, rozumieją, próbują zrobić i porzucają. Zachowujesz persony i scenariusze, o które poproszono, i oglądasz widoczną aplikację, a nie jej implementację. Korzystasz z możliwości delegowania i przeglądarki dostępnych w tym środowisku. Ten skill nie wymaga żadnego pluginu, rejestru nazwanych agentów, konkretnego modelu ani instalacji osobnego klienta.

## Ustal przebieg

Przyjmujesz adres URL i opis w zwykłych słowach, formę `/user-roleplay <url | config.yaml> [flagi]` albo zapisaną konfigurację. Przeczytaj [kontrakty przebiegu](references/run-contracts.md): wartości domyślne, flagi, konfigurację, zestawy wyników, wyniki strukturalne i obliczanie bramki. Czytasz tylko wybrane [gotowe persony](personas/) i [instrukcję dla wykonawcy persony](agents/user-persona.md).

Ustalone wybory wyczytujesz z prośby. Pytasz tylko o brakujące informacje, które wpływają na przebieg: dostępny adres URL, nadający się opis aplikacji dla kogoś z zewnątrz, istotną niejasność scenariusza albo autoryzowane konto czy środowisko testowe. Opis może pochodzić z tytułu widocznego w przeglądarce; nie zaglądasz do źródła strony ani metadanych po wiedzę dla persony. Nie uruchamiasz aplikacji, nie instalujesz narzędzi, nie zmieniasz uprawnień i nie wymyślasz danych logowania, żeby nadrobić brakującą możliwość.

Koordynator i wykonawcy przestrzegają zasad użytkownika i granic operacji. Eksploracja obejmuje nawigację, przewijanie, wyszukiwanie i filtry oraz odwracalne, lokalne zmiany wyglądu. Zatrzymujesz się przed wysyłkami, które tworzą albo zmieniają rekordy na serwerze, przed zakupami, wiadomościami, przesyłaniem plików, zmianami konta i działaniami niszczącymi. Sama prośba o przetestowanie aplikacji nie daje zgody na żadną z tych operacji. Scenariusz, który wymaga takiego działania, oznaczasz jako zablokowany przez zakres; dojścia do strony potwierdzenia nie liczysz jako ukończenia.

## Sprawdź faktyczne możliwości

- **Delegowanie:** sprawdź narzędzia dostępne w tej sesji. Każdą personę uruchamiasz w świeżym, niezależnym kontekście, udokumentowanym mechanizmem środowiska, bez odziedziczonej historii zadania, gdy to możliwe. Używasz faktycznych narzędzi i limitów środowiska. Nigdy nie wymyślasz API, nie uruchamiasz innego klienta z powłoki i nie dodajesz pluginu, żeby to obejść.
- **Przeglądarka:** każdy wykonawca musi widzieć zrzuty ekranu i móc działać w przeglądarce. Potwierdź, że dostęp do przydzielonej przeglądarki ma wykonawca, a nie tylko koordynator. Użyj integracji z przeglądarką skonfigurowanej w tym środowisku; żadne konkretne narzędzie nie jest wymagane.
- **Panel przeglądarki w aplikacji Claude** (narzędzia `mcp__Claude_Browser__*`): zrzut ekranu działa tylko w karcie z przodu widocznego panelu („Browser pane is not displayed”), a karta w tle nie dostaje klatek animacji. Wykonawców uruchamiasz więc po kolei, nie równolegle, i każdy zaczyna od `tabs_select` swojej karty. Plik zrzutu podaje wynik narzędzia („Image: source: …”).
- **Izolacja:** osobne karty albo etykiety nie dowodzą izolacji. Sprawdź, na podstawie udokumentowanych gwarancji narzędzia, że ciasteczka, pamięć przeglądarki i stan sesji aplikacji są osobne. Każda jednostka dostaje własny kontekst, profil albo sesję. Nie kopiujesz ciasteczek użytkownika i nie zamykasz cudzych sesji. Osobna pamięć przeglądarki nie izoluje wspólnych kont po stronie serwera: użyj dostarczonych niezależnych tożsamości testowych albo scenariusza tylko do odczytu, który nie wpłynie na inną jednostkę.
- **Dowody:** koordynator musi móc obejrzeć zrzuty i dzienniki wykonawców. Przed uruchomieniem zapisz, jak zrzuty będą zapisywane albo zwracane. Jeśli wykonawcy nie mogą zapisywać plików, zwracają wpisy dziennika i obrazy, a koordynator je utrwala; nigdy nie fabrykujesz pliku zrzutu ani linku do niego.

Świeży wykonawcy mogą mimo wszystko odziedziczyć zasady repozytorium, pamięć albo szczegóły aplikacji. Nie przekazujesz im źródeł aplikacji, dokumentacji implementacji, ustaleń innych person ani podpowiedzi tras. Zapisz faktyczną izolację kontekstu i przeglądarki, łącznie z nieuniknioną odziedziczoną wiedzą. Taki przebieg to symulacja potencjalnie uprzedzona, a nie test naiwnego pierwszego wrażenia; jeśli czysty kontekst jest warunkiem akceptacji, zatrzymaj się, dopóki nie da się go spełnić.

Jeśli delegowanie albo izolowany stan przeglądarki są niedostępne, zgłoś brakującą możliwość. Zaproponuj jedno, wyraźnie oznaczone przejście prowadzone przez koordynatora albo przebieg z udziałem użytkownika. Nie podstawiasz go po cichu w miejsce niezależnych person, nie twierdzisz, że wyczyszczenie rozmowy kasuje wcześniejsze obserwacje, i nie zaliczasz bramki niezależności. Równoległość jest opcjonalna: świeże konteksty i świeży stan przeglądarki pozwalają na jednostki po kolei, gdy współbieżność jest ograniczona.

## Uruchom persony

1. Wybierz trwały katalog wyników: wskazany przez użytkownika, w przeciwnym razie `.roleplay/<slug>/` w bieżącym repozytorium albo `~/.roleplay/<slug>/` poza repozytorium. Każdy przebieg ma świeży katalog. W ramach przygotowania nie edytujesz plików ignorowania gita i nie commitujesz wyników.
2. Zapisz efektywną konfigurację, razem z tekstem wybranych i własnych person oraz wklejonymi scenariuszami, a do tego krótki zapis możliwości i izolacji. To zachowuje dane wejściowe przebiegu, a nie obiecuje deterministycznego powtórzenia: dane aplikacji i zachowanie modelu mogą się zmienić.
3. Zbuduj po jednej jednostce na personę × scenariusz × kopię albo, przy eksploracji, na personę × kopię. Współbieżność ogranicz do dostępnych miejsc i bezpiecznej pojemności przeglądarki. Jeden wykonawca nie obsługuje kilku person.
4. Każdemu wykonawcy przekaż: instrukcję dla wykonawcy, tekst wybranej persony, adres URL i opis aplikacji, cel, motywację i warunek ukończenia scenariusza albo motywację eksploracji, dozwolone interakcje, zasady użytkownika, katalog wyników, faktyczny uchwyt przeglądarki i instrukcje jej użycia, budżet kroków i język. Zasady przekazujesz bez szczegółów implementacji aplikacji. Wykonawcy nie delegują dalej.
5. Zbierz podsumowanie i dowody każdej jednostki. Awaria narzędzia albo niedostępna aplikacja to jednostka nieukończona, a nie ustalenie o użyteczności. Zachowaj częściowe dzienniki i wszystkie zaplanowane jednostki w mianowniku wyniku. Zamykasz tylko zasoby należące do przebiegu, obsługiwanymi operacjami sprzątania.

## Zweryfikuj i zaraportuj

Koordynator czyta dzienniki i osobiście ogląda zrzuty ekranu, na których opierają się zgłoszone ukończenia i główne ustalenia. Ocenia według podanego, widocznego warunku ukończenia; twierdzenia bez pokrycia zostają niezweryfikowane. Nie sięgasz do źródeł, narzędzi deweloperskich ani ukrytego stanu aplikacji, żeby uzupełnić luki w obserwacjach person. Opcjonalny niezależny wykonawca syntezy może pomóc, ale koordynator i tak sprawdza faktyczne dowody.

Usuwasz powtórzenia według zaobserwowanego problemu w interakcji. Częstość liczysz po odrębnych personach, a nie po powtórzonych kopiach; liczby jednostek podajesz osobno. Awarie narzędzi i przypadkowe kliknięcia bez przyczyny w UX oddzielasz od ustaleń o produkcie. Wiedzę o aplikacji, której nie potwierdzają widoczne dowody z tego przebiegu, wykluczasz i oznaczasz lukę w pochodzeniu. Syntetyczne cytaty pochodzą dosłownie z symulowanych dzienników i nigdy nie są przedstawiane jako opinie prawdziwych klientów. Unikasz uogólnień demograficznych i twierdzeń statystycznych z małych syntetycznych prób.

Napisz wybrane sekcje raportu i wyniki strukturalne według [kontraktów przebiegu](references/run-contracts.md). Dla istotnych ustaleń zaproponuj celowane sprawdzenie, które mogłoby je potwierdzić albo obalić: nazwij obserwowalny sygnał oraz ograniczenia danych i dostępu. Nie instalujesz analityki i nie wprowadzasz poprawek. Nie wnioskujesz o wydajności u prawdziwych użytkowników z automatyzacji przeglądarki ani z renderowania programowego.

Zwróć: ukończone i oczekiwane jednostki, zweryfikowane ukończenia na scenariusz, najbardziej użyteczne ustalenia, ograniczenia izolacji i dowodów oraz ścieżkę raportu. `ROLEPLAY_RESULT` emitujesz tylko dla zamówionej bramki, z zachowawczym obliczeniem z kontraktu. Brak możliwości, niepełna weryfikacja albo niedostępny raport nie mogą dać PASS.
