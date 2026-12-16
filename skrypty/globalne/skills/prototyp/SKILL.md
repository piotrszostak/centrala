---
name: prototyp
description: Prototyp na próbę – warianty wyglądu albo zachowania do przeklikania, zanim powstanie właściwy kod. Użyj, gdy użytkownik zgodzi się na prototyp albo poprosi o warianty.
---

Prototyp to kod do wyrzucenia, który odpowiada na jedno pytanie. Najpierw zapisz to pytanie jednym zdaniem i pokaż je u góry strony prototypu.

- **Pytanie o wygląd:** 2–3 warianty na jednym ekranie, przełączane przyciskami albo klawiszami 1–3, każdy podpisany. Warianty różnią się układem, kolejnością informacji albo główną akcją, nie kolorem; dwa podobne – przerób jeden. Osadź je w kopii prawdziwego ekranu z realnymi danymi i sąsiednimi elementami aplikacji, nie na pustej stronie (tam każdy wariant wygląda dobrze).
- **Pytanie o zachowanie:** jedna strona z przyciskami akcji; po każdej akcji widać cały stan danych. Logika w osobnej funkcji bez dostępu do strony (do przeniesienia potem do kodu); wśród akcji przypadek skrajny i akcja, która powinna być zabroniona.

Zasady:

- Pliki w `_prototyp/<temat>/` w katalogu, który serwuje podgląd projektu (dokładne miejsce może podawać `CLAUDE.md` projektu). Folder musi być w `.gitignore`; dopisz go, jeśli go tam nie ma.
- Prototyp jest samodzielny: własny HTML, CSS i JS. Może kopiować fragmenty aplikacji, ale niczego w niej nie zmienia.
- Bez testów, bez dopracowania, bez zapisu danych.
- Pokazujesz warianty w panelu podglądu, mówisz, czym się różnią, i prosisz o wybór kartą decyzji.
- Po wyborze: decyzja do `docs/decyzje.md`, właściwa zmiana małymi krokami w kodzie aplikacji, folder prototypu usuwasz.
