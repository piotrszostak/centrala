---
name: wypytaj
description: Wypytanie przed budowaniem. Użyj przed funkcją albo zmianą, która zmienia wygląd lub działanie aplikacji, oraz gdy użytkownik prosi „wypytaj mnie”.
---

Cel: zanim powstanie kod, ustalić z użytkownikiem wszystko, co inaczej trzeba by zgadywać.

1. Fakty z kodu, testów i dokumentacji sprawdzasz sam. Pytasz tylko o decyzje.
2. Najpierw pytania, od których zależą inne. Zadajesz te, na które da się odpowiedzieć teraz, najwyżej trzy naraz, w karcie do klikania (`AskUserQuestion`):

   - pytanie prostym językiem, z przykładem z tego projektu, tak sformułowane, żeby polecana opcja była odpowiedzią „tak”, zrozumiałe bez tekstu nad kartą (karta może go zasłaniać); w nagłówku krótki tytuł;
   - 2–3 opcje, każda z jednym zdaniem skutku; rekomendacja pierwsza, z dopiskiem „(polecane)” i powodem w opisie;
   - opcji „Inne” nie dodajesz – karta ma ją sama, tam użytkownik dopisuje swoje.

   Pytanie o miejsce albo wygląd czegoś na ekranie ma szkic przy każdej opcji (pole podglądu), z tymi samymi nazwami co w pytaniu. Kilka wariantów układu – od razu `/szkic` zamiast opisu słowami; `/prototyp` dopiero, gdy wariant trzeba przeklikać.

   Gdzie karty nie ma: pytania ponumerowane **P1. Tytuł** z „➡️ Rekomendacja” i szkicem tekstowym; „tak” przyjmuje rekomendację.

3. Po odpowiedziach sprawdzasz, co się wyjaśniło i jakie pytania doszły. Typowe obszary: co widać na ekranie, mysz, klawiatura i dotyk, przypadki puste i skrajne, cofanie, zapis danych, czego nie robimy.
4. Kończysz, gdy nic nie zostało do zgadywania: streszczasz ustalenia w kilku punktach i prosisz o potwierdzenie kartą („Zgadza się” ze streszczeniem w podglądzie / „Popraw”). Dopiero potem plan albo kod.
5. Decyzje użytkownika dopisujesz do `docs/decyzje.md` projektu.
