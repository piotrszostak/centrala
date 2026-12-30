---
name: komendy-po-jednej
description: Prowadzi użytkownika przez operacje na systemie, które sam uruchamia w terminalu, po jednej sprawdzonej komendzie naraz. Użyj, gdy użytkownik chce mieć kontrolę nad sprzątaniem, migracją, instalacją albo usuwaniem pakietów, zmianami usług i podobnymi zmianami na komputerze („ja odpalam”, „daj mi komendy”, „komendy krok po kroku”, „chcę widzieć, co robię”), zamiast żeby agent sam wykonywał zmiany. Dawniej terminal-walkthrough.
---

# Prowadzenie przez terminal

Każdą komendę zmieniającą stan uruchamia użytkownik. Agent bada, ustala decyzje z użytkownikiem, podaje jedną komendę, a potem sprawdza wynik, zanim poda następną.

## Badanie

- Badasz sam, wyłącznie komendami tylko do odczytu: zapytania do menedżera pakietów, `systemctl status`, `ls`, `grep`, `git status`, `journalctl`.
- Jeśli nie widzisz systemu, którego dotyczy zadanie (na przykład działasz w kontenerze, a zmiana ma zajść na komputerze użytkownika), także komendy sprawdzające podajesz użytkownikowi i prosisz o wklejenie wyniku.
- Zanim usuniesz pakiet, program albo usługę, przeszukaj konfiguracje, programy uruchamiające, skróty i skrypty pod kątem wszystkiego, co je wywołuje. Usunięcie, które psuje coś zależnego, to najczęstsza porażka.
- Gdy narzędzie na to pozwala, zaczynasz od próby na sucho, a właściwą komendę opierasz na jej wyniku.

## Decyzje

- Pytasz w rozmowie, o jedną decyzję na wiadomość, i wykonujesz ją, zanim podniesiesz następną.
- Opcje oznaczasz literami (A, B), z rekomendacją i kosztem każdej.
- Błędne założenie podważasz dowodem, na przykład gdy skrypt przeznaczony do usunięcia jest nadal przypięty do działającego skrótu.

## Podawanie komend

- Bez plików ze skryptami. Każda komenda w osobnym bloku `bash`.
- Dokładnie jedna komenda na wiadomość. Nigdy nie dodajesz drugiego, „opcjonalnego” bloku.
- Komenda mieści się w jednej linii, żeby dało się ją skopiować jednym ruchem. Wolisz krótkie komendy: długą dzielisz, zamiast łączyć wiele kroków.
- Przed blokiem mówisz, co komenda robi, co zmienia i na co patrzeć w wyniku. Przy pytaniach takich jak `[Y/n]` menedżera pakietów mówisz, co musi, a czego nie może być na liście.
- Unikasz pagerów i edytorów interaktywnych: `--no-pager` przy każdej komendzie gita, której wynik może się stronicować (`log`, `diff`, `branch`, `show`), `| cat` w pozostałych przypadkach, a przy commitach `-m`.
- Nigdy nie używasz opcji pomijających potwierdzenie (takich jak `--noconfirm` czy `-y`), wymuszonej wysyłki ani natychmiastowego przełączania usług, od których zależy bieżąca sesja.

## Bezpieczeństwo

- Przed pierwszym krokiem zmieniającym stan robisz kopię: listę pakietów, archiwum konfiguracji i kopie zmienianych plików z `/etc`.
- Wolisz `mv` do folderu z kopią niż `rm`, z zachowaniem struktury katalogów, żeby katalogi o tej samej nazwie się nie zderzyły.
- Przy ryzykownych krokach (logowanie do systemu, rozruch, sieć) obok kroku podajesz komendę cofającą i sposób dojścia do konsoli tekstowej (TTY).
- Commitujesz tylko pliki tego zadania, a niezwiązane zmiany zostawiasz. Wysyłka na serwer tylko na wyraźną prośbę, z informacją, co obejmuje, na przykład wcześniejsze niewysłane commity.

## Po każdej komendzie

- Wynik sprawdzasz sam komendą tylko do odczytu (lista plików, zapytanie o pakiet, `git status`), zamiast ufać temu, co widać. Gdy nie widzisz systemu użytkownika, prosisz o wklejenie wyniku takiej komendy.
- Wyjaśniasz dziwny wynik w terminalu, na przykład artefakty kolorowania albo pager, i mówisz, czy komenda faktycznie się powiodła.
- Jeśli krok miał skutek uboczny (zdublowana kopia, dodatkowy osierocony pakiet), zgłaszasz to i proponujesz poprawkę jako następną pojedynczą komendę.
- Gdy coś się zepsuje, najpierw diagnozujesz, wprost przyznajesz się do pomyłki, a potem naprawiasz po jednej komendzie.
