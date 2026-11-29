---
name: nowy-projekt
description: Dopasowuje świeżo założony projekt – wypytanie o preferencje, opis aplikacji w CLAUDE.md, kontener narzędzi dobrany do języka, bramka przed commitem, podgląd i mapa konfiguracji.
disable-model-invocation: true
---

Projekt powstał ze startera (`./zaloz-projekt`) i ma już komplet: zasady w `CLAUDE.md`, skille, automaty i izolację w `.claude/settings.json`. Ten skill dopasowuje go do osoby i do aplikacji. Najpierw rozpoznanie (tylko odczyt), potem wypytanie, potem jeden plan do akceptacji. Każda nowa biblioteka i każde narzędzie systemowe to osobna karta decyzji.

Zmiana `zbuduj`, `narzedzia/`, `.githooks/` i `.claude/hooks/` wymaga zgody w oknie Claude Code (strażnik izolacji). Przy zakładaniu to normalne: uprzedź o tym jednym zdaniem przed planem. Plików ustawień (`.claude/settings.json`) nie możesz zmieniać wcale: każdą potrzebną zmianę podajesz użytkownikowi jako dokładny fragment do wklejenia i przypominasz o restarcie.

## 1. Rozpoznanie (sam, bez pytania)

Co już jest: kod, język, testy, `package.json` albo odpowiednik, sekcja „Ten projekt” w `CLAUDE.md`, autor w gicie (`git config user.email`; pusty → zapytaj, jakie imię i e-mail wpisać i czy tylko dla tego projektu; nie zgaduj). Wyniku nie zamieniasz w pytania.

## 2. Wypytanie o preferencje

Karta do klikania (`AskUserQuestion`), najwyżej trzy pytania naraz. Pierwsza opcja to ustawienie autora startera, z dopiskiem „(jak autor startera)”. Skutek każdej opcji w jednym zdaniu. Gdzie karty nie ma: pytania numerowane, a „tak” przyjmuje pierwsze opcje. Gdy osoba napisze „jak autor”, pomiń wypytanie i weź wszystkie pierwsze opcje.

**Runda 1:**
- **Język** rozmowy, zasad i skilli: polski bez zmian · tłumaczenie (na jaki; czy nazwy skilli też, np. `/wypytaj` → `/interview`).
- **Kto pracuje**: buduje z agentem bez czytania kodu (język bez żargonu, kod tylko na prośbę, drobiazgi techniczne agent rozstrzyga sam) · programuje.
- **Commity**: agent commituje sam po przejściu bramki · pyta przed każdym commitem · nie commituje.

**Runda 2:**
- **Decyzje**: karta do klikania · ponumerowane pytania w tekście.
- **Dziennik decyzji**: `docs/decyzje.md` · inne miejsce · bez dziennika.
- **Skille**: wszystkie · bez niektórych (lista z `name` i jednym zdaniem; usuwasz foldery niewybranych i odwołania do nich zmieniasz na warunkowe albo usuwasz).

Dopasowanie: zmieniasz tylko linie, których dotyczy odpowiedź, reszta zostaje słowo w słowo. Tłumaczysz całość razem z `description` i frazami wywołującymi. Przy „pyta przed commitem” albo „nie commituje” zmień linię o commitach w `CLAUDE.md` i w skillach `naprawa`, `przekazanie`, `terminal-walkthrough`.

## 3. Aplikacja

Brak kodu → zapytaj krótko, co ma powstać, w czym i na czym ma działać. Język programowania nieznany → kontener (punkt 4) zostaw na później i powiedz, że wrócisz do niego przy pierwszym kodzie.

## 4. Kontener narzędzi (gdy znany jest język)

Karta decyzji:
- **Kontener Podmana według wzoru** (polecane): narzędzia języka w kontenerze bez sieci, sieć tylko przy pobieraniu, z raportem połączeń i wyłączoną telemetrią. Koszt: pierwsza budowa pobiera obraz i narzędzia (z siecią, za zgodą).
- **Narzędzia z systemu, w sandboxie**: bez kontenera. Koszt: każda ścieżka narzędzi w katalogu domowym (np. `~/.cargo`, `~/.nvm`) to wyjątek w `sandbox.filesystem.allowRead`, który użytkownik wkleja sam, a sieć dla pobierania idzie przez sandbox.
- **Później**.

Przy kontenerze: `kontener/zbuduj` z folderu tego skilla do `./zbuduj` (z prawem wykonania), `Containerfile` i `polaczenia.py` do `narzedzia/`, i dopasuj miejsca `# DOPASUJ:` według `kontener/README.md`. Obraz bazowy, pakiety i zmienne telemetrii sprawdź w oficjalnej dokumentacji dla wersji z projektu i powiedz, co sprawdzone. Pierwszą budowę (`./zbuduj odbuduj-narzedzia`) uruchamiasz dopiero po zgodzie, a potem pokazujesz raport połączeń.

## 5. Plan reszty

Pomiń to, co projekt już ma. Istniejących plików nie nadpisujesz, tylko pokazujesz różnicę.
- `CLAUDE.md`, sekcja „Ten projekt”: jedno zdanie o aplikacji, komendy (uruchom, testuj jeden plik, sprawdź wszystko, zbuduj; z kontenerem przez `./zbuduj`), mapa katalogów, zasady i pułapki tej aplikacji.
- Formatowanie (np. Prettier), typy i testy: karty decyzji. Automat formatowania sam zadziała, gdy projekt ma konfigurację Prettiera.
- Bramka przed commitem: `pre-commit` z folderu tego skilla do `.githooks/pre-commit`, z dopasowanymi `SPRAWDZANE` i `SPRAWDZENIE` (z kontenerem `./zbuduj sprawdz`), `chmod +x`, `git config core.hooksPath .githooks` (z kontenerem robi to `./zbuduj`, bez niego np. skrypt `prepare` w `package.json`).
- Aplikacja z ekranem: `.claude/launch.json` dla panelu podglądu, z `"autoVerify": false`.
- Dane zapisywane przez użytkowników: test ze stałym przykładem pliku albo zapisu.
- `.claude/MOJA-KONFIGURACJA.md`: data dziś, przegląd za miesiąc, wiersze dla tego, co doszło.
- Odpowiedzi z wypytania jako wpis w dzienniku decyzji (data, wybór, odrzucone).

## 6. Po akceptacji

Zapisz pliki, sprawdź każdy mechanizm (bramka: jeden commit zatrzymany, jeden przepuszczony; `./zbuduj sprawdz` przechodzi) i zrób commit przez bramkę. Na koniec zaproponuj `/sprawdz-izolacje`.
