---
name: szybki-start
description: Start sesji z przeglądem – ramowy plan projektu i bieżącego etapu, poprawa niespójności, potem wolne kroki po kolei aż do pierwszej sprawy dla użytkownika. Uruchamia użytkownik (/szybki-start). Samo „dalej” tego nie robi.
disable-model-invocation: true
---

Cel: z jednego wpisu użytkownik dostaje aktualny plan i jak najwięcej zrobionej pracy, a sprawy dla niego zebrane w jednym miejscu na końcu – także gdy wypytanie było wcześniej, a jego teraz nie ma.

## 1. Rozpoznanie (tylko odczyt)

`git status`, `git log` (ostatnie kilkanaście), `HANDOVER.md`, plik planu, `docs/decyzje.md` (najnowsze wpisy), `CLAUDE.md` projektu, wynik pełnego sprawdzenia projektu (uruchom).

## 2. Plan

Plik planu: istniejący plik planu projektu (np. `docs/plan-ramowy.md`), a gdy go nie ma – `docs/plan.md`; zakładasz go z `HANDOVER.md`, decyzji i historii gita. Kształt: etapy po jednej linii (zrobiony / teraz / później), pod etapem „teraz” jego kroki ze stanem: zrobiony, w toku, wolny (mogę zrobić sam), czeka na użytkownika (z powodem). Plan opisuje kierunek, nie powtarza decyzji ani historii – wskazuje je.

W rozmowie wypisz krótko: etapy po linii i kroki bieżącego etapu ze stanem.

## 3. Niespójności

Szukasz rozjazdów między planem, `HANDOVER.md`, gitem, decyzjami, zasadami i wynikiem sprawdzenia (np. krok „do zrobienia” ma już commit; notatka wskazuje usunięty plik; sprawdzenie nie przechodzi, a notatka mówi, że tak).

- Oczywiste (nieaktualny plan lub notatka wobec gita i kodu): poprawiasz od razu i wymieniasz w raporcie.
- Sprzeczne decyzje albo zasady (np. decyzja „zapis w pliku”, `CLAUDE.md` „zapis w bazie”): nie rozstrzygasz. Kroki od nich zależne oznaczasz jako czekające, pytanie idzie na listę końcową. Gdy sprzeczność dotyczy kierunku całego etapu, nie zaczynasz żadnego kroku i od razu przechodzisz do raportu.

Poprawki planu i notatek idą do commita według zasad projektu.

## 4. Praca

Wolne kroki po kolei, jak w przyjętym planie: każdy ze sprawdzeniem i commitem, bez stawania między krokami. Krok wymagający użytkownika (karta decyzji, telefon, push, konto, ustawienia) albo zależny od takiego – omijasz, pytanie dopisujesz do listy końcowej i bierzesz następny wolny. Kończysz, gdy wolnych kroków nie ma. Stan kroków w pliku planu aktualizujesz na bieżąco.

## 5. Raport

Według zasad projektu (co zrobione, jak sprawdzone, czego nie sprawdzono), plus poprawione niespójności. Na końcu wszystkie sprawy dla użytkownika naraz: ponumerowane, każda z rekomendacją i skutkiem – odpowiada numerami. Potem `HANDOVER.md` skillem `przekazanie`.
