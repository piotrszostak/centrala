---
name: naprawa
description: Naprawa błędu metodą zamiast zgadywania. Użyj, gdy użytkownik zgłasza błąd, coś działa inaczej, niż powinno, albo test nagle przestaje przechodzić.
---

Kolejność jest obowiązkowa. Fazę pomijasz tylko z podanym powodem.

1. **Odtworzenie jedną komendą.** Zbuduj sygnał, który robi się czerwony dokładnie na tym błędzie, najlepiej test w narzędziu testowym projektu, odtwarzający objaw opisany przez użytkownika. Uruchom go i pokaż wynik. Błąd, który wychodzi tylko czasem: podnoś częstość, aż komenda jest wiarygodna (wyzwalacz powtórzony ~100 razy, stała data, stałe ziarno losowości). Bez takiej komendy nie przechodzisz dalej i nie zgadujesz przyczyn: wypisz, co próbowałeś, i poproś użytkownika o dostęp, zapis (log, zrzut) albo zgodę na tymczasowe logi. Gdy błąd widać tylko na urządzeniu albo potrzebny jest człowiek, prowadź użytkownika krok po kroku (jeśli projekt ma `/na-telefonie`, użyj go) i zapisuj każdy wynik. Wolne działanie: najpierw pomiar (czas, profiler), a nie logi.
2. **Zawężenie.** Usuwaj po jednym elemencie przykładu (dane, kroki, ustawienia), aż każdy pozostały będzie potrzebny, żeby błąd wystąpił.
3. **Hipotezy.** 3–5 możliwych przyczyn, od najbardziej prawdopodobnej, każda z przewidywaniem: „jeśli przyczyną jest X, to zmiana Y usunie błąd”. Pokaż je użytkownikowi prostym językiem i sprawdzaj dalej, nie czekając na odpowiedź.
4. **Sprawdzanie.** Jedna zmienna naraz. Tymczasowe logi oznaczasz `[DEBUG-…]`, żeby łatwo je potem znaleźć.
5. **Test i poprawka.** Zawężony przykład staje się testem regresji: najpierw czerwony, potem poprawka, potem zielony. Test idzie prawdziwą drogą błędu; jeśli takiego miejsca na test nie ma, nie piszesz płytkiego (daje fałszywy spokój), tylko zapisujesz ten brak w raporcie. Na koniec jeszcze raz komenda z kroku 1.
6. **Sprzątanie.** Usuń logi `[DEBUG-…]` i pliki tymczasowe. W raporcie i w opisie commita: przyczyna, poprawka i test, który pilnuje, żeby błąd nie wrócił.

Po drugiej nieudanej próbie tej samej poprawki zatrzymaj się: podsumuj próby i zaproponuj kartą powrót do ostatniego commita albo 1–2 inne podejścia.
