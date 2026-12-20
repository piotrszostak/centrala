---
name: makiety
description: Pisze brief do wklejenia agentowi projektującemu makiety (np. Claude Design) – dla interfejsu, którego jeszcze nie ma, albo dla zagraconego prototypu. Użyj przy „prompt dla Claude Design”, „brief do makiet”, „makiety UI”. Przy przeprojektowaniu najpierw spisuje wszystkie funkcje, żeby żadna nie zniknęła po cichu. Sam nie rysuje: makiety powstają w tamtym narzędziu. Dawniej drawing-board (i brief-makiet).
disable-model-invocation: true
---

# Drawing Board: brief do makiet

Użytkownik robi makiety z agentem projektującym i potrzebuje promptu do wklejenia. Ten agent nie ma kodu ani działającej aplikacji, więc brief jest całą jego wiedzą. Brief mówi, co produkt robi i co trzeba pokazać; projekt robi agent projektujący.

Wybierz ścieżkę:

- **Nowy interfejs:** ekranów jeszcze nie ma. Idź według „Nowy interfejs”.
- **Przeprojektowanie:** działający prototyp jest zagracony. Idź według „Przeprojektowanie”.

Gdy jest jedno i drugie: przeprojektowanie dla istniejących ekranów, a nowe dodaj jako widoki w tym samym briefie.

## Nie narzucaj rozwiązania

Opisujesz problem, rozwiązanie zostaje agentowi projektującemu:

- bez tokenów motywu, kolorów, czcionek, rozmiarów i odstępów;
- bez układów, wyboru komponentów i rozmieszczenia;
- styl to kilka słów użytkownika.

Twarde ograniczenia to tylko: granice platformy (na czym działa i czego nie odtworzy) oraz wymagania nie do negocjacji (dostępność, telefony, ograniczony ruch). Obecny wygląd dodajesz tylko wtedy, gdy użytkownik mówi, że ma zostać.

## Nowy interfejs

Nie ma czego diagnozować. Zbierz fakty od użytkownika, z kodu i modelu danych, potem napisz krótki brief:

1. **Co to jest:** co aplikacja albo ekran robi i dla kogo (kilka zdań).
2. **Widoki:** każdy ekran albo stan do zaprojektowania.
3. **Funkcje na widok:** co użytkownik musi tam zrobić albo przeczytać.
4. **Dane:** pola z realistycznymi przykładowymi wartościami, nie zrzut schematu.
5. **Styl:** kilka słów użytkownika, w cudzysłowie.
6. **Ograniczenia platformy:** tylko twarde, z poprzedniej sekcji.
7. **Załączniki:** każdy plik z pełną ścieżką i opisem, co pokazuje.
8. **Co ma powstać:** 2-3 rozbieżne kierunki, każdy z jednolinijkową filozofią, listą widoków i poziomem dopracowania.

Zapisz i przekaż jak w kroku 6 przeprojektowania.

## Przeprojektowanie

Prototyp obrasta interfejsem, aż właściciel mówi „jest zagracone”. Naiwna czysta makieta po cichu gubi połowę funkcji, dlatego robisz dwie rzeczy: diagnozę z opisem problemu i pełny spis funkcji. Potem składasz z nich prompt.

### 1. Skarga dosłownie

Zacytuj słowa użytkownika w oryginale na górze briefu. Nie przerabiaj „chaosu” na język specjalistów. Słowa typu „minimalny”, „czysty”, „spokojny” to wymagania.

### 2. Przegląd działającego interfejsu

- Zrób zrzut każdego trybu, ekranu i stanu (komputer i telefon; pusty, w trakcie, gotowy). Użyj przeglądarki z sesji, a bez niej poproś użytkownika o zrzuty. Zapisz je obok briefu (`docs/design/current/`): agent projektujący widzi tylko je.
- Policz, co jest widoczne naraz w najbardziej zatłoczonym stanie: strefy, kontrolki, konkurujące akcenty. Liczby zamieniają „za dużo” w coś sprawdzalnego.

### 3. Spis funkcji

Wypisz wszystko, co prototyp potrafi, po jednej linii, z oznaczeniem:

- **główna:** powód istnienia produktu; makiety trzymają ją na widoku
- **dodatkowa:** musi zostać, ale może trafić za rozwijanie
- **do dyskusji:** kandydat do schowania, połączenia albo usunięcia; wskaż go projektantowi wprost

Dopisz funkcje niewidoczne (skróty klawiszowe, bezpośrednie linki, zachowania automatyczne): giną pierwsze. Spis jest umową: makieta, która gubi nieoznaczoną funkcję, jest błędna, a nie minimalna.

### 4. Diagnoza

Do każdej skargi przypisz konkretne, widoczne przyczyny (np. „3 zawsze otwarte panele”, „9 kontrolek w jednym rzędzie”, „4 konkurujące akcenty”). Odróżnij fakty od hipotez i hipotezy oznacz. Nie pisz rozwiązania.

### 5. Prompt

Jeden samodzielny dokument do wklejenia:

- kontekst: produkt, odbiorcy, zadanie ekranu (2-4 zdania)
- skarga dosłownie i słowa kierunkowe
- spis funkcji z oznaczeniami
- diagnoza (fakty, potem hipotezy)
- twarde ograniczenia (tylko te z sekcji „Nie narzucaj rozwiązania”)
- co ma powstać: 2-3 rozbieżne kierunki z nazwami i jednolinijkową filozofią, ekrany w każdym, poziom dopracowania; każdy kierunek ma powiedzieć, gdzie trafia każda funkcja główna i dodatkowa
- kryteria oceny dla użytkownika (np. „czas do pierwszego zachwytu”, „liczba elementów widocznych naraz”, „czy główna powierzchnia dominuje”)
- załączniki: każdy zrzut z pełną ścieżką i opisem

### 6. Zapis i przekazanie

- Zapisz całość w `docs/design/DESIGN-BRIEF.md` (albo tam, gdzie wskaże użytkownik).
- Powiedz, gdzie jest brief, co wkleić i załączyć oraz co przynieść z powrotem (wybrany kierunek i makiety), żeby wdrożenie szło według spisu funkcji albo briefu.

## Częste błędy

- **Spis z pamięci.** Przejdź interfejs i kod; prototypy mają funkcje, o których autor zapomniał.
- **Prompt niesamodzielny.** Czego nie ma w briefie ani na zrzutach, dla agenta projektującego nie istnieje.
- **Jeden kierunek.** Daje ładniejszą wersję tego samego układu. Proś o naprawdę różne kierunki.
- **Ciche gubienie funkcji.** Każda główna i dodatkowa musi mieć miejsce w każdym kierunku; tylko „do dyskusji” wolno usunąć, i to decyduje użytkownik.
- **Podsuwanie rozwiązań.** „Przenieś odznaki do szuflady” to uwaga do makiety, nie do briefu. Obecne tokeny, czcionki, rozmiary i układy to wybory projektowe, nie ograniczenia.
