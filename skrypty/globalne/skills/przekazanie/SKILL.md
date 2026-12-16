---
name: przekazanie
description: Notatka przekazania w HANDOVER.md, żeby nowa sesja zaczęła tam, gdzie skończyła ta. Użyj sam, gdy zadanie jest skończone i zacommitowane, oraz gdy użytkownik wpisze /przekazanie albo powie „przekazanie”, „handover”, „zapisz na następną sesję”.
---

Zapisz `HANDOVER.md` w katalogu projektu i zrób z nim osobny commit „Przekazanie: <krok rekomendowany>” (tylko ten plik, z `.gitignore`, gdy go zmieniasz), żeby sesja na innym komputerze zaczęła od niego po `git pull`. Jest w `.gitignore` – usuń tę linię. Bez commita, gdy użytkownik powiedział, że nie commitujemy. Nadpisz poprzednią wersję, przenosząc z niej sprawy wciąż otwarte. Najwyżej około 40 linii.

- **Stan:** data z godziną i dopisek „przed działaniem sprawdź `git status` i `git log` – od zapisu mogło się zmienić”, gałąź, ostatni commit, czy pełne sprawdzenie projektu przechodzi (uruchom, jeśli nie wiesz).
- **W toku:** co zaczęte i na czym skończono.
- **Dalej:** najpierw jeden krok oznaczony „(rekomendowany)”. Od niego nowa sesja zaczyna na „dalej” albo „działaj”, bez karty wyboru; przy nim skille do użycia (np. `/naprawa`, `/testy-najpierw`). Pod nim najwyżej kilka alternatyw.
- **Otwarte sprawy:** decyzje czekające na użytkownika i rzeczy do sprawdzenia na prawdziwym urządzeniu.
- **Nowe pułapki:** w notatce tylko te na bieżącą pracę. Pułapkę wartą pamiętania na stałe dopisz od razu, bez pytania, do pułapek w `CLAUDE.md` projektu (styl istniejących linii; brak sekcji – załóż ją) i zrób z nią commit według zasad projektu. W odpowiedzi wymień każdą jedną linią; na „usuń” – usuń.

Nie powtarzasz tego, co jest w `CLAUDE.md`, `docs/decyzje.md` i historii gita, tylko wskazujesz plik. Żadnych sekretów.

Jeśli użytkownik napisał, czym zajmie się następna sesja, dopasuj do tego notatkę. Na końcu powiedz, że w nowej sesji wystarczy napisać „działaj” albo od razu zadanie, jeśli `CLAUDE.md` projektu wczytuje notatkę sam (`@HANDOVER.md`); w innym projekcie – „Przeczytaj HANDOVER.md”.
