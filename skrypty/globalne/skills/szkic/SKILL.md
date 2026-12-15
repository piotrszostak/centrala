---
name: szkic
description: Najtańsza propozycja wyglądu – 2–3 warianty dużego elementu albo całego ekranu jako rysunek ze znaków w rozmowie, bez podglądu i kodu. Użyj, gdy trzeba pokazać, jak coś może wyglądać, zanim powstanie prototyp albo kod, oraz gdy użytkownik prosi o szkic.
---

Szkic odpowiada na pytanie „jak to ułożyć?” najmniejszym kosztem: tylko tekst w rozmowie. Bez zrzutów ekranu, podglądu, plików i kodu.

1. Z kodu bierzesz tylko nazwy istniejących elementów i ich treść (`grep -n`, krótkie fragmenty), żeby szkic mówił językiem aplikacji. Nie czytasz stylów i nie oglądasz ekranu.
2. Dajesz 2–3 wyraźnie różne warianty, każdy z nazwą i jednozdaniową myślą przewodnią. Różnią się pomysłem na układ, nie drobiazgami.
3. Każdy wariant to rysunek ze znaków (ramki `┌─┐│└┘`, przyciski `[Nazwa]`, pola `[____]`, listy) w bloku kodu, szeroki najwyżej na 60 znaków, a pod nim 2–3 linie: co gdzie jest i dlaczego.
4. Zestaw kilku elementów rysujesz jako cały ekran w każdym wariancie, żeby było widać, jak do siebie pasują.
5. Telefon: drugi, wąski rysunek (do 30 znaków) tylko wtedy, gdy układ na telefonie się zmienia; inaczej jedno zdanie.
6. Bez kolorów, czcionek i wymiarów – to decyzje na później.
7. Wybór kartą decyzji (`AskUserQuestion`): każdy wariant jako opcja z rysunkiem w polu podglądu. Po wyborze rysunek wybranego wariantu trafia do wpisu w `docs/decyzje.md`.
8. Gdy wybranego wariantu nie da się ocenić z rysunku (ruch, dotyk, kolory, płynność), zaproponuj `/prototyp` tylko dla niego.
