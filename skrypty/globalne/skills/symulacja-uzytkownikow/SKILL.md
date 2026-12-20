---
name: symulacja-uzytkownikow
description: Przechodzi działającą aplikację oczami kontrastowych person (osobny agent i osobna przeglądarka na każdą), na podstawie zrzutów ekranu, i składa raport UX z dowodami. Użyj, gdy użytkownik prosi o przejście aplikacji oczami person albo o sprawdzenie, czy da się w niej coś znaleźć. To symulacja, nie test z prawdziwymi ludźmi. Dawniej user-roleplay.
disable-model-invocation: true
---

# User Roleplay

Sprawdzasz, co użytkownicy zauważają, rozumieją, próbują i porzucają. Oglądasz widoczną aplikację, nie jej kod. Używasz tylko narzędzi dostępnych w sesji: nie instalujesz pluginów, nie uruchamiasz aplikacji i nie zmieniasz uprawnień.

## Przygotowanie

Wejście: `/symulacja-uzytkownikow <url | config.yaml> [flagi]`, adres z opisem własnymi słowami albo zapisana konfiguracja. Przeczytaj [kontrakty przebiegu](references/kontrakty-przebiegu.md) (domyślne wartości, flagi, wyniki, bramka). Z gotowych [person](personas/) czytasz tylko wybrane, a dla wykonawców masz [instrukcję](agents/wykonawca-persony.md).

Wybory wyczytaj z prośby. Pytaj tylko o to, bez czego nie ruszysz: adres URL, opis aplikacji dla osoby z zewnątrz (wystarczy tytuł strony; nie czytaj źródła ani metadanych), niejasny scenariusz, konto albo środowisko testowe. Nie wymyślaj danych logowania.

Zakaz dla Ciebie i wykonawców: wysyłanie formularzy tworzących lub zmieniających dane na serwerze, zakupy, wiadomości, przesyłanie plików, zmiany konta i usuwanie. Wolno nawigować, przewijać, wyszukiwać, filtrować i zmieniać lokalny wygląd. Prośba o test nie jest zgodą na zakazane operacje. Scenariusz, który ich wymaga, oznacz „zablokowany przez zakres”; dojście do strony potwierdzenia to nie ukończenie.

## Sprawdź możliwości

- **Delegowanie:** każdą personę uruchom w osobnym agencie, bez historii zadania, narzędziem dostępnym w sesji. Nie wymyślaj API ani nie odpalaj innego klienta z powłoki.
- **Przeglądarka:** wykonawca sam musi widzieć zrzuty ekranu i sterować przeglądarką; sprawdź to, nie zakładaj.
- **Panel przeglądarki Claude** (`mcp__Claude_Browser__*`): zrzut działa tylko w karcie z przodu widocznego panelu („Browser pane is not displayed”). Uruchamiaj persony po kolei, nie równolegle, a każda zaczyna od `tabs_select` swojej karty. Ścieżkę zrzutu podaje wynik narzędzia („Image: source: …”).
- **Izolacja:** osobne karty nie wystarczą. Upewnij się, że ciasteczka, pamięć przeglądarki i stan sesji są osobne dla każdej jednostki. Nie kopiuj ciasteczek użytkownika i nie zamykaj cudzych sesji. Konta wspólne na serwerze nie są izolowane: daj osobne konta testowe albo scenariusz tylko do odczytu.
- **Dowody:** przed startem ustal, jak trafią do Ciebie zrzuty. Gdy wykonawca nie zapisuje plików, zwraca obrazy i wpisy dziennika, a Ty je zapisujesz. Nie zmyślaj pliku zrzutu ani linku.

Wykonawca może odziedziczyć zasady repozytorium, pamięć albo wiedzę o aplikacji. Nie dawaj mu kodu aplikacji, dokumentacji, ustaleń innych person ani podpowiedzi tras. Zapisz, jaka była izolacja i co mogło się odziedziczyć: taki przebieg jest symulacją z możliwym uprzedzeniem, nie testem „pierwszego wrażenia”. Jeśli użytkownik wymaga czystego kontekstu, a nie da się go zapewnić, zatrzymaj się.

Bez delegowania albo osobnej przeglądarki powiedz, czego brakuje, i zaproponuj jedno wyraźnie oznaczone przejście przez Ciebie albo przebieg z użytkownikiem. Nie podstawiaj tego po cichu, nie udawaj niezależności i nie zaliczaj bramki.

## Uruchomienie

1. Wybierz katalog wyników: wskazany przez użytkownika, inaczej `.roleplay/<slug>/` w repozytorium albo `~/.roleplay/<slug>/` poza nim. Każdy przebieg dostaje nowy katalog. Nie edytujesz plików ignorowania gita i nie commitujesz wyników.
2. Zapisz konfigurację przebiegu (teksty person i scenariuszy) oraz krótki opis możliwości i izolacji.
3. Zbuduj jednostki: persona × scenariusz × kopia (przy eksploracji persona × kopia). Jeden wykonawca = jedna persona.
4. Każdemu wykonawcy daj: instrukcję, tekst persony, adres i opis aplikacji, cel, motywację i warunek ukończenia (albo motywację eksploracji), dozwolone interakcje, zasady użytkownika, katalog wyników, dostęp do przeglądarki, limit kroków i język. Bez szczegółów implementacji. Wykonawcy nie delegują dalej.
5. Zbierz podsumowania i dowody. Awaria narzędzia albo niedziałająca aplikacja to jednostka nieukończona, nie wniosek o UX. Zachowaj częściowe dzienniki; każda zaplanowana jednostka zostaje w mianowniku. Zamykaj tylko zasoby tego przebiegu.

## Weryfikacja i raport

Przeczytaj dzienniki i sam obejrzyj zrzuty, na których stoją zgłoszone ukończenia i główne ustalenia. Oceniaj według widocznego warunku ukończenia; co nie ma dowodu, jest niezweryfikowane. Nie zaglądaj do kodu, narzędzi deweloperskich ani ukrytego stanu, żeby uzupełnić luki.

- Scalaj ustalenia według problemu w interakcji. Częstość liczysz po różnych personach, nie po kopiach.
- Awarie narzędzi i przypadkowe kliknięcia bez przyczyny w UX trzymaj osobno od ustaleń o produkcie.
- Wiedzę, której nie potwierdzają zrzuty z tego przebiegu, wyklucz i opisz jako lukę.
- Cytaty bierz dosłownie z dzienników i zawsze oznaczaj jako symulowane. Nie uogólniaj na grupy ludzi ani nie wyciągaj statystyk z małej próby.
- Raport i `result.json` pisz według [kontraktów](references/kontrakty-przebiegu.md). Do ważnych ustaleń zaproponuj sprawdzenie (jaki sygnał obserwować, jakie ograniczenia). Nie instaluj analityki i nie poprawiaj aplikacji. Z automatyzacji przeglądarki nie wnioskuj o wydajności u prawdziwych użytkowników.

Na koniec podaj: ile jednostek ukończono z ilu, zweryfikowane ukończenia na scenariusz, najważniejsze ustalenia, ograniczenia izolacji i dowodów oraz ścieżkę raportu. `ROLEPLAY_RESULT` wypisz tylko przy zamówionej bramce, liczonej zachowawczo według kontraktu. Brak możliwości, niepełna weryfikacja albo brak raportu = nie PASS.
