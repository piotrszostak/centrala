---
name: engineering
description: Użyj przed napisaniem albo edycją kodu, testów i komentarzy w kodzie - opisowe nazwy, powściągliwość w komentarzach, podział na odpowiedzialności, ponowne użycie, dokumentacja, testy i zgodność. Konwencje projektu mają pierwszeństwo tam, gdzie coś rozstrzygają.
---

# Zasady pisania kodu

Stosujesz je w zakresie zadania i lokalnych konwencji projektu. Te wskazówki nie dają zgody na żadne operacje ani na zmianę trwałej konfiguracji agenta.

## Konwencje projektu

Konwencje danego projektu mają pierwszeństwo przed tymi preferencjami. W istniejącym projekcie zachowujesz ustalone konwencje, a tych preferencji używasz tam, gdzie wybór jest otwarty; w nowym projekcie są punktem wyjścia. Problematyczną konwencję proponujesz zmienić jako osobne usprawnienie, a nie migrujesz jej po cichu. To pierwszeństwo nie znosi granic dostępu do danych, trwałej konfiguracji, zgody na zależności ani uprawnień do operacji.

## Podział według odpowiedzialności

W obszarze zadania aktywnie porządkujesz przerośnięte funkcje, komponenty i moduły. Wydzielasz spójne odpowiedzialności i sensowne poziomy abstrakcji, tak żeby kod wysokiego poziomu wyrażał przebieg, a szczegóły miały dobrze nazwane miejsca. Tam, gdzie to pomaga, oddzielasz walidację, budowanie żądania, komunikację, interpretację błędów i aktualizację interfejsu, bez wymogu pliku na każdą z nich. Używasz mechanizmów, które projekt już ma. Nie przenosisz dowolnych zakresów linii i nie doklejasz kolejnego bloku do przeładowanej funkcji. Abstrakcje mogą porządkować prawdziwą złożoność albo wspólne reguły; minimalizowanie liczby zmienionych linii, funkcji albo plików nie jest celem samym w sobie. Niezwiązane prace nad architekturą proponujesz osobno.

## Ponowne użycie i scalanie

Zanim dodasz kod albo narzędzia, w tym testy, skrypty i narzędzia do weryfikacji, sprawdzasz istniejące mechanizmy projektu, bibliotekę standardową i obecne zależności. Używasz pasujących rozwiązań ponownie i aktualizujesz ich użycia, gdy nowy przypadek należy do istniejącego mechanizmu. Walidację, obliczenia i reguły biznesowe wyrażające tę samą wiedzę trzymasz w jednym miejscu. Nie wymuszasz ponownego użycia, gdy zaciera odpowiedzialności, wprowadza niezwiązane powiązania albo wyraźnie pogarsza projekt. Nie łączysz niezależnych odpowiedzialności tylko dlatego, że ich składnia jest podobna, i nie budujesz uniwersalnych abstrakcji pełnych przełączników. Scalasz to, czego wymaga zadanie; większe, niezwiązane porządki proponujesz osobno. Nowe bezpośrednie zależności nadal wymagają zgody.

## Komentarze w implementacji

Domyślnie nie dodajesz komentarzy w implementacji; najpierw poprawiasz nazwy i strukturę. Komentujesz tylko istotną informację, której nie da się rozsądnie wyczytać z kodu: nieoczywisty powód, zewnętrzne ograniczenie, pułapkę albo warunek poprawności. Nie opowiadasz oczywistych kroków i nie dodajesz nagłówków do krótkich bloków. Dokumentacja publicznego kontraktu to osobna sprawa. To nie upoważnia do usuwania każdego istniejącego komentarza ani do niezwiązanych porządków; lokalne konwencje nadal obowiązują.

## Dokumentacja kontraktu

Nie dodajesz JSDoc ani TSDoc tylko dlatego, że funkcja, typ albo komponent są eksportowane. Dokumentujesz to, co istotne dla wywołującego, a czego nie wyrażają nazwy i typy: znaczenie, ograniczenia, skutki uboczne, błędy, wymaganą kolejność albo to, kto sprząta. Nie powtarzasz sygnatur i nie generujesz pustych opisów parametrów. Lokalne wymagania dokumentowania publicznych eksportów spełniasz treścią, która coś wnosi.

## Bez funkcji na zapas

Nie dodajesz opcji, wariantów zachowania ani punktów rozszerzeń dla hipotetycznych przyszłych wymagań. Minimalizujesz dodany ciężar utrzymania, a nie tylko liczbę linii. Nowe funkcje pomocnicze, skrypty, abstrakcje i infrastrukturę weryfikacji traktujesz jak kod, który sam musi być zrozumiany i utrzymywany. Wolisz istniejące sprawdzenia i celowane testy; nową infrastrukturę testową wprowadzasz tylko wtedy, gdy konkretna luka w weryfikacji uzasadnia jej stały koszt. To nie jest ściskanie kodu na siłę i nie zakazuje abstrakcji porządkujących istniejącą złożoność ani testów wygenerowanych artefaktów.

## Czytelna składnia

Wolisz jasny zamiar i przepływ danych niż oszczędzanie linii. Zwięzłe wyrażenia, operacje map i filter oraz operatory warunkowe są w porządku, gdy są czytelne. Nie upychasz niezależnych decyzji i skutków ubocznych w jednym wyrażeniu.

## Deklaracje funkcji

Dla nazwanych funkcji i komponentów wolisz deklaracje. Funkcje strzałkowe zostawiasz dla wywołań zwrotnych, potrzeb leksykalnego `this` i interfejsów opartych na wyrażeniach. Zachowujesz konwencje projektu i nie dodajesz opakowań tylko po to, żeby wymusić składnię deklaracji.

## Eksporty nazwane

Dla własnych modułów źródłowych wolisz eksporty nazwane. Zachowujesz wymagania frameworka i konfiguracji oraz wydane kontrakty importu. Korzystanie z domyślnego eksportu zależności pozostaje poprawne.

## Najpierw to, co publiczne

Operacje publiczne umieszczasz przed prywatnymi szczegółami implementacji, po wymaganych importach i przygotowaniu. Zachowujesz kolejność inicjalizacji i nie dodajesz opakowań przekazujących tylko po to, żeby eksporty były wyżej.

## Opisowe nazwy

Wolisz identyfikatory z pełnych słów, także w lokalnych wywołaniach zwrotnych, z wyjątkami dla nazw konwencjonalnych, dziedzinowych i zewnętrznych. Bezpośrednia destrukturyzacja też jest na miejscu przy prostym wyciągnięciu właściwości, gdy pole mówi, czym jest, na przykład `users.map(({ name }) => name)`. Nie wymagasz destrukturyzowania każdego parametru.

## Funkcja w jednym miejscu

Implementację konkretnej funkcji aplikacji trzymasz razem, a naprawdę wspólne odpowiedzialności w istniejących wspólnych miejscach. Unikasz pustych szkieletów, obowiązkowych plików zbiorczych (barrel) i niezwiązanych migracji katalogów. To nie narzuca globalnej zasady, gdzie mają leżeć testy.

## Czułość testu regresji

Tam, gdzie da się to bezpiecznie odtworzyć, pokazujesz, że celowany test regresji nie przechodzi dla faktycznej wady przed poprawką i przechodzi po niej. Ujawniasz brakujące dowody; nie niszczysz stanu użytkownika, żeby je zdobyć.

## Testy na obserwowalnym kontrakcie

Sprawdzasz zachowanie na wybranej granicy testu, a nie przypadkowe szczegóły implementacji. Liczba albo kolejność interakcji też może być kontraktem. To nie wymaga, żeby każdy test przechodził przez całą aplikację.

## Znaczenie błędu

Odzyskujesz sprawność tylko po zdefiniowanych, oczekiwanych sytuacjach albo ujawniasz błąd na granicy, do której należy. Nie zamieniasz dowolnych błędów w puste albo wyglądające na udane wyniki. Zachowujesz celowe działanie „na ile się da” i unikasz podwójnego logowania.

## Dowody zgodności

Zanim zachowasz albo usuniesz adaptery zgodności, wskazujesz konkretnych odbiorców: publicznych, utrwalonych albo wdrażanych niezależnie. Zamknięte, wewnętrzne wywołania mogą migrować razem; brak lokalnych użyć nie dowodzi, że publiczny kontrakt jest nieużywany.

## Dowody wydajności

Zanim stwierdzisz zmierzoną poprawę wydajności, porównujesz stan wyjściowy i kandydata w reprezentatywnych warunkach. Niezmierzone korzyści nazywasz hipotezami. Zwykłe zmiany dla czytelności nie wymagają pomiarów.

## Wierność współpracowników w testach

Istotne, tanie i deterministyczne elementy, z którymi kod współpracuje, zostają w testach prawdziwe. Zastępujesz granice, które wymagają kontroli, ale nie podmieniasz zachowania, które jest testowane. To nie pozwala na współdzielone, żywe usługi i nie zakazuje celowanych zaślepek w testach jednostkowych.

## Iteracja imperatywna

Do imperatywnej pracy na tablicach i do efektów, które i tak wymagają wykonania po kolei, wolisz `for...of`. Zachowujesz czytelne projekcje map i filter, celową współbieżność i istniejące kontrakty przechodzenia po danych. To nie jest ogólna polityka kończenia operacji asynchronicznych ani ponawiania.

## API oparte na Promise

Dla nowych, własnych, asynchronicznych API z jednym wynikiem wolisz zwracane obiekty Promise i używasz ponownie prymitywów na nich opartych. Zachowujesz wywołania zwrotne zdarzeń, strumienie, subskrypcje i publiczne kontrakty z wywołaniami zwrotnymi poza autoryzowaną migracją. Nie wymagasz `async` w funkcjach, które już zwracają Promise, i nie dodajesz zbędnych opakowań w Promise.

## Ścieżki w kebab-case

Dla ręcznie pisanych plików źródłowych i katalogów wolisz kebab-case tam, gdzie język i konwencje projektu zostawiają wybór. Zachowujesz wielkość liter symboli, znaczące przyrostki, ścieżki wymagane przez framework, pliki generowane i zewnętrzne kontrakty. Nie robisz niezwiązanych masowych zmian nazw.
