---
name: testy-najpierw
description: Testy logiki pisane przed kodem. Użyj przed zmianą logiki aplikacji (model danych, zapis i odczyt, obliczenia, operacje użytkownika, cofanie) i przed poprawką błędu w logice.
---

Pętla: jeden test → uruchom i zobacz, że nie przechodzi z właściwego powodu → najmniejszy kod, który go zalicza → następny test. Porządki dopiero, gdy wszystko jest zielone.

- Test sprawdza zachowanie widoczne z zewnątrz: wynik funkcji, zapisane dane, to, co widać na ekranie. Nie sprawdza szczegółów, które mogą się zmienić bez zmiany działania.
- Tanie i przewidywalne elementy, z którymi kod współpracuje, zostają w teście prawdziwe; zaślepką zastępujesz tylko granicę (sieć, czas, urządzenie), nigdy sprawdzane zachowanie. Zaślepka zwraca tylko to, co prawdziwa zależność naprawdę daje (według dokumentacji albo nagranej odpowiedzi), a nie to, co wygodne dla testu.
- Wartość oczekiwana pochodzi z przykładu wpisanego ręcznie, nigdy z tego samego wyliczenia co w kodzie.
- Narzędzie, miejsce testów i komendę dla jednego pliku bierzesz z `CLAUDE.md` projektu. Projekt bez testów: najpierw karta decyzji z narzędziem.
- Kod bez testów: najpierw test, który zapisuje obecne zachowanie zmienianego fragmentu, dopiero potem zmiana.
- Granice testów wybierasz sam. Użytkownikowi mówisz jednym zdaniem, co test łapie, na przykładzie z projektu.
- W trakcie pracy uruchamiasz testy jednego obszaru; całość przed commitem (robi to bramka, jeśli projekt ją ma).
- Nie osłabiasz ani nie usuwasz testu po to, żeby przeszedł. Jeśli test jest zły, mówisz to wprost i pytasz.
