---
name: nowy-projekt
description: Ustawia w projekcie to, co musi w nim leżeć – zasady aplikacji, bramkę przed commitem, sekrety w .gitignore, dziennik decyzji, podgląd i mapę konfiguracji.
disable-model-invocation: true
---

Zasady, skille i automaty z `CLAUDE.md` i `.claude/` tego projektu już działają. Ten skill dokłada to, co musi leżeć w samym projekcie. Najpierw rozpoznanie (tylko odczyt), potem jeden plan do akceptacji. Każda nowa biblioteka i każde narzędzie systemowe to osobna karta decyzji.

1. **Rozpoznanie:** co to za aplikacja, w czym jest pisana, na czym ma działać, jakie ma komendy uruchomienia i sprawdzania, czy ma `CLAUDE.md`, gita, testy. Brak gita → `git init` jako pierwszy krok planu. Git bez autora (`git config user.email` pusty) → zapytaj użytkownika, jakie imię i e-mail wpisać i czy tylko dla tego projektu; nie zgaduj. Brak kodu → zapytaj krótko, co ma powstać; resztę zrób, gdy powstanie pierwszy kod.
2. **Plan** (pomiń to, co projekt już ma; istniejących plików nie nadpisujesz, tylko pokazujesz różnicę):
   - `CLAUDE.md` projektu: jedno zdanie o aplikacji, komendy (uruchom, testuj jeden plik, sprawdź wszystko, zbuduj), mapa katalogów, zasady i pułapki tej aplikacji. Dopisz do istniejącego `CLAUDE.md`, bez powtarzania zasad, które już tam są.
   - `.gitignore`: `HANDOVER.md`, folder `_prototyp/`, `.env`, `.env.*`, `*.jks`, `*.keystore`, `*.p12`, `*.pem`, `key.properties`.
   - Formatowanie (np. Prettier), typy i testy: karty decyzji. Automat formatowania z `.claude/hooks/` sam zadziała, gdy projekt ma konfigurację Prettiera.
   - Bramka przed commitem: wzór `pre-commit` z folderu tego skilla do `.githooks/pre-commit`, z dopasowanymi `SPRAWDZANE` i `SPRAWDZENIE`, `chmod +x`, w `package.json` skrypt `"prepare": "git config core.hooksPath .githooks"` i jego uruchomienie.
   - `docs/decyzje.md`: nagłówek i format wpisu (data, decyzja, powód, odrzucone opcje).
   - Aplikacja z ekranem: `.claude/launch.json` dla panelu podglądu, z `"autoVerify": false`.
   - Dane zapisywane przez użytkowników: test ze stałym przykładem pliku albo zapisu.
   - `.claude/MOJA-KONFIGURACJA.md`: dopisz nowe pozycje do istniejącej tabeli „co, gdzie leży, co robi, jak wyłączyć”.
3. **Po akceptacji:** zapisz pliki, sprawdź każdy mechanizm (bramka: jeden commit zatrzymany, jeden przepuszczony) i zrób pierwszy commit przez bramkę.
