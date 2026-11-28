---
name: prototyp
description: Prototyp na próbę – warianty wyglądu albo zachowania do przeklikania, zanim powstanie właściwy kod. Użyj, gdy użytkownik zgodzi się na prototyp albo poprosi o warianty.
---

Prototyp to kod do wyrzucenia, który odpowiada na jedno pytanie. Najpierw zapisz to pytanie jednym zdaniem.

- **Pytanie o wygląd:** 2–3 wyraźnie różne warianty na jednym ekranie, przełączane przyciskami albo klawiszami 1–3, każdy podpisany.
- **Pytanie o zachowanie:** jedna strona z przyciskami akcji; po każdej akcji widać cały stan danych.

Zasady:

- Pliki w `_prototyp/<temat>/` w katalogu, który serwuje podgląd projektu (dokładne miejsce może podawać `CLAUDE.md` projektu). Folder musi być w `.gitignore`; dopisz go, jeśli go tam nie ma.
- Prototyp jest samodzielny: własny HTML, CSS i JS. Może kopiować fragmenty aplikacji, ale niczego w niej nie zmienia.
- Bez testów, bez dopracowania, bez zapisu danych.
- Pokazujesz warianty w panelu podglądu, mówisz, czym się różnią, i prosisz o wybór kartą decyzji.
- Po wyborze: decyzja do `docs/decyzje.md`, właściwa zmiana małymi krokami w kodzie aplikacji, folder prototypu usuwasz.
