---
name: drawing-board
description: Użyj, gdy użytkownik chce briefu projektowego albo promptu do wklejenia agentowi projektującemu makiety, dla interfejsu, którego jeszcze nie ma, albo dla zagraconego prototypu do przemyślenia - „prompt dla Claude Design”, „prompt pod mockupy”, „brief do makiet”, „makiety UI”, „design brief for mockups”. Pisze krótki, samodzielny brief, który mówi, co produkt robi, jakie ma widoki, funkcje i dane, jaki jest kierunek stylu i jakie są ograniczenia platformy, bez narzucania tokenów, czcionek, rozmiarów i układów. Przy przeprojektowaniu najpierw spisuje każdą istniejącą możliwość, żeby żadna funkcja nie zniknęła po cichu.
disable-model-invocation: true
---

# Drawing Board: brief projektowy do makiet

Użytkownik robi makiety z agentem projektującym, takim jak Claude Design, i potrzebuje promptu do wklejenia. Agent projektujący nie ma dostępu do kodu ani do działającej aplikacji, więc brief jest wszystkim, co wie. Brief mówi, co produkt robi i co musi być pokazane; sam projekt to zadanie agenta projektującego.

Wybierz ścieżkę:

- **Nowy interfejs:** ekranów jeszcze nie ma (nowe widoki, panel, ekran ustawień). Idź według „Ścieżki nowego interfejsu”.
- **Przeprojektowanie:** działający prototyp zrobił się zagracony. Idź według „Ścieżki przeprojektowania”.

Gdy prośba obejmuje jedno i drugie, przejdź ścieżkę przeprojektowania dla istniejących ekranów i dodaj nowe jako widoki w tym samym briefie.

## Zostaw projekt otwarty

Obie ścieżki opisują problem, a rozwiązanie zostawiają agentowi projektującemu:

- bez tokenów motywu, wartości kolorów, nazw czcionek, rozmiarów i odstępów;
- bez układów, wyboru komponentów i rozmieszczenia elementów;
- styl jako kierunek w kilku słowach, słowami użytkownika.

Jedyne twarde ograniczenia to granice docelowej platformy (na czym interfejs działa i czego nie odtworzy) oraz zachowania nie do negocjacji (dostępność, urządzenia mobilne, ograniczony ruch). Obecny wygląd (tokeny, typografię) dodajesz tylko wtedy, gdy użytkownik mówi, że ma zostać.

## Ścieżka nowego interfejsu

Nie ma działającego interfejsu do przeglądu i nie ma czego diagnozować. Zbierz fakty od użytkownika, z kodu i z modelu danych, a potem napisz krótki brief:

1. **Co to jest:** co aplikacja albo ekran robi i dla kogo, w kilku zdaniach.
2. **Widoki:** każdy ekran albo stan do zaprojektowania.
3. **Funkcje na widok:** co użytkownik musi móc tam zrobić albo przeczytać.
4. **Pokazywane dane:** pola z realistycznymi przykładowymi wartościami, a nie zrzut schematu.
5. **Kierunek stylu:** kilka słów, zacytowanych z użytkownika.
6. **Ograniczenia platformy:** twarde ograniczenia z sekcji „Zostaw projekt otwarty”.
7. **Załączniki:** każdy plik z pełną ścieżką i opisem tego, co pokazuje (zrzuty działającej aplikacji, materiały odniesienia).
8. **Co ma powstać:** 2-3 rozbieżne kierunki, każdy z jednolinijkową filozofią, które widoki w każdym kierunku i jaki poziom dopracowania.

Dostarczasz tak jak w kroku 6 ścieżki przeprojektowania.

## Ścieżka przeprojektowania

Prototypy obrastają interfejsem: każda funkcja ląduje tam, gdzie najłatwiej było ją dokręcić, i pewnego dnia właściciel mówi „jest zagracone”. Naiwne przeprojektowanie zawodzi w ten sposób, że czysta makieta po cichu GUBI połowę funkcji. Ta ścieżka zaczyna od dwóch artefaktów, które temu zapobiegają: diagnozy opartej na skardze i pełnego spisu funkcji, a potem składa oba w prompt, na którym agent projektujący może pracować bez dostępu do kodu i działającej aplikacji.

### 1. Zapisz skargę dosłownie

Zacytuj słowa użytkownika, w oryginalnym języku, na górze briefu. Nie wygładzaj „chaosu” w „nieoptymalną architekturę informacji”: słowa kierunkowe, takie jak minimalny, czysty albo spokojny, to wymagania projektowe, a nie szum.

### 2. Przejrzyj działający interfejs

- Zrób zrzut KAŻDEGO odrębnego trybu, ekranu i stanu (komputer i telefon; pusty, w trakcie działania i zakończony). Użyj automatyzacji przeglądarki dostępnej w środowisku, a jeśli jej nie ma, poproś użytkownika o zrzuty; kopie zapisz obok briefu (`docs/design/current/`). Agent projektujący nie uruchomi lokalnej aplikacji, więc zrzuty SĄ wspólną rzeczywistością.
- Policz, co jest jednocześnie widoczne w najbardziej zatłoczonym stanie: strefy, kontrolki, konkurujące akcenty wizualne. Liczby zamieniają „za dużo naraz” w coś konkretnego i sprawdzalnego.

### 3. Spis funkcji

Wymień WSZYSTKO, co prototyp potrafi, po jednej linii, z oznaczeniem:

- **core:** powód istnienia produktu; makiety muszą trzymać to na widoku
- **secondary:** musi przetrwać, ale może trafić za stopniowe odsłanianie
- **debatable:** kandydat do schowania, połączenia albo usunięcia; wyraźnie wskaż go projektantowi

Uwzględnij możliwości niewidoczne (skróty klawiszowe, bezpośrednie linki, zachowania automatyczne): to pierwsze ofiary przeprojektowań. Spis jest kontraktem: makieta, która gubi nieoznaczoną funkcję, jest zepsuta, a nie minimalna.

### 4. Diagnoza

Przypisz każdej skardze konkretne, obserwowalne przyczyny (na przykład „3 zawsze otwarte panele”, „9 kontrolek w jednym rzędzie paska narzędzi”, „4 konkurujące akcenty”). Oddziel zaobserwowane fakty od hipotez i oznacz hipotezy. NIE przepisuj rozwiązania: to zadanie agenta projektującego, a narzucanie układów w briefie zawęża przestrzeń rozwiązań.

### 5. Złóż prompt projektowy

Jeden samodzielny dokument, który użytkownik wkleja agentowi projektującemu. Zawiera:

- kontekst produktu, odbiorców i zadanie, które ekran wykonuje (2-4 zdania)
- dosłowną skargę i słowa kierunkowe
- spis funkcji z oznaczeniami
- diagnozę (fakty, potem hipotezy)
- twarde ograniczenia: tylko te nazwane w sekcji „Zostaw projekt otwarty”
- co ma powstać: 2-3 ROZBIEŻNE kierunki (nazwane, każdy z jednolinijkową filozofią), które ekrany w każdym kierunku, poziom dopracowania oraz wymóg, żeby każdy kierunek mówił, gdzie trafia każda pozycja core i secondary ze spisu
- kryteria oceny, którymi użytkownik będzie się kierował (na przykład „czas do pierwszego zachwytu”, „liczba elementów widocznych jednocześnie”, „czy główna powierzchnia dominuje”)
- załączniki: każdy zrzut z pełną ścieżką i opisem tego, co pokazuje

### 6. Dostarcz

- Zapisz `docs/design/DESIGN-BRIEF.md` (albo w miejscu wskazanym przez użytkownika) ze wszystkim powyżej.
- Powiedz użytkownikowi, gdzie jest brief, co dokładnie wkleić i załączyć oraz co przynieść z powrotem (wybrany kierunek i makiety), żeby wdrożenie mogło ruszyć według spisu funkcji albo, przy nowym interfejsie, według briefu.

## Częste błędy

- **Spis z pamięci.** Przejdź faktyczny interfejs i kod; prototypy mają funkcje, o których autor zapomniał. Zrzuty i przegląd szablonów oraz kodu, a nie wspomnienia.
- **Prompt niesamodzielny.** Agent projektujący nie ma repozytorium, lokalnej aplikacji ani historii rozmowy. Jeśli czegoś nie ma w briefie albo na zrzutach, to dla niego nie istnieje.
- **Jeden kierunek.** Prośba o jedną makietę daje ładniejszą wersję tego samego układu. Proś o naprawdę rozbieżne kierunki z nazwanymi filozofiami.
- **Ciche gubienie funkcji.** Każda pozycja core i secondary musi dać się umieścić w każdym kierunku; tylko „debatable” wolno usunąć, a usunięcie pozostaje decyzją użytkownika.
- **Podsuwanie rozwiązań.** „Przenieś odznaki złożoności do szuflady” należy do uwag do makiety, a nie do briefu. To samo dotyczy listy ograniczeń: obecne tokeny, czcionki, rozmiary i układy to wybory projektowe, a nie ograniczenia.
