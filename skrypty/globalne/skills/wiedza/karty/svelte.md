# Svelte

- **Użyte w:** globtroter (planer podróży z mapą, działa bez internetu) i wycisk (prowadzi przez trening w domu, na telefon). Obie to PWA: strony, które dodaje się do ekranu telefonu jak aplikację.
- **Wersje:** Svelte 5.60 i Vite 8.4 (globtroter), Svelte 5.63 i Vite 8.4 (wycisk), w obu TypeScript 6.0 i Vitest 5.1.
- **Licencja:** MIT (Svelte, Vite i Vitest).
- **Jak długo:** krótko. Kod globtrotera powstawał w 3 dni (12, 13 i 27.12.2026), wycisku w 4 dni (27–30.12.2026). Nie wiadomo jeszcze, jak się to utrzymuje po miesiącach.
- **Przejrzane do:** globtroter 8baa0f1, wycisk 366f166 (2027-01-01).

## W skrócie

Svelte służy do budowania ekranów, które same się zmieniają, gdy zmieniają się dane: w wycisku po „Zrobione” numer serii, zegar i pasek u góry odświeżają się bez osobnego polecenia dla każdego z nich. Vite to program, który z plików projektu składa gotową stronę. Sięgnij po ten zestaw, gdy aplikacja ma kilka ekranów z częstymi zmianami i ma działać w przeglądarce, także na telefonie bez internetu.

## Do czego się nadaje / do czego nie

- **Tak:** aplikacja na telefon bez konta i serwera, z danymi w przeglądarce. Oba projekty próbowano na Androidzie, w przeglądarce Brave; mapy globtrotera na telefonie jeszcze nie.
- **Tak:** dużo małych, powtarzalnych części ekranu. Wycisk ma 41 plików ekranów i ich części, razem 5,9 tys. linii.
- **Ostrożnie:** wersja do sklepu z aplikacjami. Globtroter planuje ją przez Capacitor (opakowuje stronę w aplikację), ale nikt tego jeszcze nie spróbował.
- **Nie:** budzik albo przypomnienie, gdy aplikacja jest zamknięta. Strona bez serwera tego nie zrobi; oba projekty wybrały wpis do kalendarza telefonu (plik `.ics`; gotowy tylko w wycisku).
- **Raczej nie:** jeden prosty ekran. Svelte wymaga budowania i setek cudzych pakietów, a zysk jest wtedy mały (wniosek).

## Z moich projektów

### Zalety

- **Układ, działanie i wygląd części ekranu są w jednym pliku.** Pasek „Jest nowa wersja” to 35 linii razem ze stylem. Dlaczego to pomaga: styl z pliku działa tylko w nim, więc zmiana jednego przycisku nie psuje innego ekranu (wniosek). Skąd: kod globtrotera; w wycisku tak samo.
- **Mało ręcznego odświeżania.** W wycisku 132 wartości liczą się same z innych danych, a tylko 8 miejsc mówi „gdy to się zmieni, zrób tamto”. Dlaczego: Svelte zapamiętuje, co od czego zależy (wniosek z policzenia w kodzie).
- **Mała gotowa aplikacja.** Cały wycisk bez nagrań głosu to 281 KB kodu, a 97 KB po spakowaniu. Dlaczego: oprócz Svelte i czcionki nie trafiła do niego żadna cudza biblioteka. W globtroterze jest 1,3 MB, głównie przez bibliotekę mapy (wniosek).
- **Logikę da się trzymać osobno.** Obliczenia i zapis obu aplikacji są w zwykłych plikach TypeScript, bez Svelte. Dlaczego: kod ma przejść do wersji natywnej, czyli instalowanej jak zwykła aplikacja (powód zapisany w globtroterze), a testy nie potrzebują przeglądarki (wniosek).
- **Łączy się z bibliotekami, które nic o Svelte nie wiedzą.** Mapa MapLibre działa w globtroterze na zwykłym ekranie. Koszt: jej filtry i pinezki trzeba odświeżać ręcznie.

### Wady

- **Sam Svelte nie ma przechodzenia między ekranami.** Dlaczego: to zadanie SvelteKit albo osobnej biblioteki. Wycisk ma własne, na adresach z `#`, i musiał naprawiać przycisk „wstecz”. Globtroter pamięta tylko otwarty ekran, więc „wstecz” w telefonie nie wróci do poprzedniego (wniosek z kodu).
- **Składnia starzeje się szybko.** Między wersją 5.60 a 5.63 dwa zapisy używane w globtroterze stały się przestarzałe. Dlaczego to boli: sprawdzenie przed commitem traktuje ostrzeżenia jak błędy, więc podniesienie wersji zatrzyma tam commit, dopóki się ich nie zamieni – 7 miejsc (wniosek).
- **Narzędzia wokół nie nadążają.** Oba projekty stoją na TypeScript 6.0, bo sprawdzanie ekranów w globtroterze nie obsługuje 7.0 (dopiero 7.1), a dodatek TypeScript do ESLinta w wycisku niczego od 6.1. Dlaczego: oba korzystają z TypeScriptu od środka, więc każdą jego nową wersję muszą osobno obsłużyć (wniosek).
- **Zwykłe testy nie widzą zepsutych przycisków i okien.** W wycisku okno „Zakończyć trening?” samo zmieniło się w „Odrzucić sesję?”, a testy przeszły. Dlaczego: sprawdzały gotowy tekst ekranu, bez klikania. Pomogła dopiero udawana przeglądarka w testach.
- **Potrzebne jest zaplecze do budowania.** Folder pakietów ma 206 MB w wycisku i 283 MB w globtroterze. Dlaczego: przeglądarka nie rozumie plików `.svelte`, trzeba je najpierw przerobić.

### Pułapki

Svelte:
- **Stare zapisy:** od początku pisz `{const x = $derived(…)}` zamiast `{@const x = …}` i `class={{ nazwa: warunek }}` zamiast `class:nazwa`. Stare dają ostrzeżenie, które zatrzymuje bramkę (wycisk).
- **Dane do zapisu w bazie przeglądarki (IndexedDB):** trzymaj je w `$state.raw` albo zapisuj `$state.snapshot(…)`. Zwykłe `$state` owija dane w pośrednika, a baza nie umie go skopiować (globtroter).
- **Formularz z wartościami startowymi:** owiń go w `{#key …}` z nazwą edytowanej rzeczy. Bez tego po przejściu do następnej zostają pola poprzedniej i można je zapisać w złym miejscu (globtroter).
- **Listy z kluczem:** klucz musi być niepowtarzalny, także gdy lista rośnie z danych. Dwa takie same zatrzymują ekran błędem (globtroter).
- **Szybkie zmiany jedna po drugiej:** najpierw zmień stan na ekranie, potem zapisuj po kolei. Gdy ekran czekał na zapis, druga zmiana liczyła się od starej wersji i kasowała pierwszą (globtroter).

Testy i sprawdzanie:
- **Testy klikania:** w `vite.config.ts` ustaw dla testów `resolve.conditions: ['browser']`. Inaczej Vitest bierze serwerową wersję Svelte, która nie pokaże ekranu (wycisk).
- **Własne zdarzenie w teście:** dodaj `bubbles: true`. Svelte nasłuchuje na górze strony, więc bez tego zdarzenie nie dociera, a test nie zgłasza błędu (wycisk).
- **Animacje w happy-dom:** nie ma ich, więc włącz w teście ograniczenie ruchu i obsłuż je w aplikacji (wycisk).
- **Ekran bez skryptu:** włącz `allowJs` i `checkJs` w `tsconfig.json`, bo svelte-check traktuje go jak JavaScript i zgłasza błąd (wycisk).

## Z czym to łączyć

- **Aplikacja na telefon i bez internetu:** przeczytaj też kartę [Strona na telefonie (PWA)](strona-na-telefonie.md): praca bez internetu, zapis danych, dźwięk, kopie.
- **Testy: Vitest (oba).** Używa tych samych ustawień co Vite. Do klikania happy-dom, udawana przeglądarka (wycisk); odrzucono jsdom, bo nie otwierał okien dialogowych i miał 29 pakietów zamiast 9. Globtroter testów klikania nie ma.
- **Formatowanie i szukanie pomyłek – projekty wybrały różnie.** Globtroter: Oxfmt i Oxlint, bo szybkie i z jednego źródła. Wycisk: Prettier i ESLint, bo ESLint ma oficjalny dodatek Svelte i sprawdza też układ ekranu, a Oxlint go pomija. Do nowego projektu raczej zestaw wycisku, bo widzi więcej (wniosek). Typy w ekranach w obu sprawdza svelte-check.
- **Mapa: MapLibre z jednym plikiem regionu (globtroter).** Odrzucono Leaflet: dodatek do takich map wydawany rzadko, rysowanie wolniejsze. Plik mapy trzymaj pod tym samym adresem co aplikację, bo z wydań GitHuba i Codeberga strona go nie pobierze.
- **Animacje:** wbudowane były powodem wyboru Svelte w wycisku, ale kod ich nie używa. Ruch robią CSS i funkcje przeglądarki, bo przejście musi dać się cofnąć pod palcem (powód: wniosek).
- **Odrzucone zamiast Svelte:** Preact i Expo, Dioxus w języku Rust (globtroter); Preact, pisanie bez biblioteki (wycisk).

## Z dokumentacji (sprawdzone: 2027-01-01)

- **Svelte a SvelteKit:** Svelte rysuje ekrany, a SvelteKit dokłada resztę aplikacji: przechodzenie między stronami, pracę bez internetu, przygotowanie stron na serwerze ([opis](https://svelte.dev/docs/kit/introduction)). Autorzy polecają zaczynać od SvelteKit; przy samym Vite zwykle trzeba dobrać bibliotekę do przechodzenia między ekranami ([start](https://svelte.dev/docs/svelte/getting-started)). Oba projekty użyły samego Vite i nie zapisały, dlaczego.
- **SvelteKit bez serwera też działa**, ale pusta strona startowa spowalnia pierwsze otwarcie i szkodzi w wyszukiwarkach; przy treści do znalezienia w sieci lepiej przygotować strony z góry ([SPA](https://svelte.dev/docs/kit/single-page-apps)).
- **Telefon:** droga do aplikacji to Tauri albo Capacitor. Svelte Native (ekrany z prawdziwych elementów telefonu) nie obsługuje obecnie Svelte 5 ([FAQ](https://svelte.dev/docs/svelte/faq)).
- **Przestarzałe od 5.62:** `class:`, `use:`, `{@const}` i cały dawny tryb z czasów Svelte 4 ([lista zmian](https://github.com/sveltejs/svelte/blob/main/packages/svelte/CHANGELOG.md)). Przykłady z sieci często mają stary zapis (wniosek).
- **Vite nie sprawdza typów**, tylko przerabia kod, więc potrzebne jest osobne sprawdzenie ([funkcje](https://vite.dev/guide/features)).
- **Starsze telefony:** Vite 8 domyślnie celuje w Chrome 111, Firefox 114 i Safari 16.4 albo nowsze ([budowanie](https://vite.dev/guide/build)).
- **Oxlint w plikach `.svelte` czyta tylko część ze skryptem**, nie układ ekranu ([opis](https://oxc.rs/docs/guide/usage/linter)).

## Ocena użytkownika

**Zależy** (2027-01-01, pytanie o podobną aplikację na telefon jak wycisk albo globtroter). Powodu użytkownik nie podał. Przy wyborze pokaż Svelte obok innych możliwości i wyjaśnij różnicę, bez stawiania go z góry na pierwszym miejscu.
