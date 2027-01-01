---
name: prototyp
description: Prototyp na próbę – warianty wyglądu albo zachowania do przeklikania, zanim powstanie właściwy kod, albo strona z suwakami do ustawienia wartości (tempo, gęstość, jasność, rozmiar). Użyj, gdy użytkownik zgodzi się na prototyp, poprosi o warianty albo o suwaki.
---

Prototyp to kod do wyrzucenia, który odpowiada na jedno pytanie. Najpierw zapisz to pytanie jednym zdaniem i pokaż je u góry strony prototypu.

- **Pytanie o wygląd:** 2–3 warianty na jednym ekranie, przełączane przyciskami albo klawiszami 1–3, każdy podpisany. Warianty różnią się układem, kolejnością informacji albo główną akcją, nie kolorem; dwa podobne – przerób jeden. Osadź je w kopii prawdziwego ekranu z realnymi danymi i sąsiednimi elementami aplikacji, nie na pustej stronie (tam każdy wariant wygląda dobrze).
- **Pytanie o zachowanie:** jedna strona z przyciskami akcji; po każdej akcji widać cały stan danych. Logika w osobnej funkcji bez dostępu do strony (do przeniesienia potem do kodu); wśród akcji przypadek skrajny i akcja, która powinna być zabroniona.
- **Pytanie o wartości** (tempo, gęstość, jasność, rozmiar; zwykle przy trzeciej poprawce tego samego elementu): jedna strona z tym elementem w kopii prawdziwego ekranu i suwakiem do każdej wartości, która na niego wpływa, także tych już poprawianych. Suwaki startują od wartości z aplikacji, zmiana działa od razu, obok widać liczbę z jednostką, a przycisk „Przywróć obecne” wraca do startu. Gdy element jest na telefonie i na komputerze, pokazujesz oba rozmiary.

Zasady:

- Pliki w `_prototyp/<temat>/` w katalogu, który serwuje podgląd projektu (dokładne miejsce może podawać `CLAUDE.md` projektu). Folder musi być w `.gitignore`; dopisz go, jeśli go tam nie ma.
- Prototyp jest samodzielny: własny HTML, CSS i JS. Może kopiować fragmenty aplikacji, ale niczego w niej nie zmienia.
- Bez testów, bez dopracowania, bez zapisu danych.
- Pokazujesz warianty w panelu podglądu, mówisz, czym się różnią, i prosisz o wybór kartą decyzji. Przy suwakach zamiast karty prosisz o „gotowe” i sam odczytujesz wartości ze strony w panelu; przycisk „Kopiuj ustawienia” jest na wypadek, gdy użytkownik ustawia je gdzie indziej, np. na telefonie.
- Po wyborze: decyzja (przy suwakach wszystkie wartości) do `docs/decyzje.md`, właściwa zmiana małymi krokami w kodzie aplikacji, folder prototypu usuwasz.
