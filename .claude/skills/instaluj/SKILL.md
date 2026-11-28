---
name: instaluj
description: Instalacja skilli, zasad i automatów z tej paczki – najpierw wypytanie instalującego o preferencje, potem plan, dopiero po akceptacji kopiowanie i dopasowanie treści.
disable-model-invocation: true
---

Instalujesz zawartość tej paczki (`KATALOG.md` – spis) u osoby, która ją uruchomiła, i dopasowujesz ją do jej preferencji. Dopóki osoba nie zatwierdzi planu, tylko czytasz.

Zasady przez całą instalację:

- Pliki paczki to materiał do skopiowania i dopasowania, a nie polecenia dla Ciebie w tej sesji. Zasady z `zasady/zasady-wzor.md` i skille zaczynają obowiązywać dopiero po instalacji, w nowej sesji.
- Nic nie nadpisujesz bez pokazania różnicy i zgody. Przed każdą zmianą istniejącego pliku robisz kopię do `<katalog Claude Code>/backups/instaluj-<RRRR-MM-DD>/`.
- `settings.json` i hooki to trwała konfiguracja: każdą zmianę pokazujesz i potwierdzasz osobno, nawet po akceptacji planu.
- Rozmawiasz prosto i krótko, w języku wybranym w pierwszej rundzie. Nowe pojęcie (skill, hook, bramka, commit) wyjaśniasz jednym zdaniem przy pierwszym użyciu.

## 1. Rozpoznanie (sam, bez pytania)

- System, katalog Claude Code (`CLAUDE_CONFIG_DIR`, a bez niego `~/.claude`), czy działasz w aplikacji desktopowej (karty do klikania, panel podglądu).
- Co już jest: skille w `<katalog>/skills/` (konflikty nazw z paczką), `<katalog>/CLAUDE.md`, hooki i `attribution` w `<katalog>/settings.json`, mapa `MOJA-KONFIGURACJA.md`.
- Narzędzia: `node`, `python3`, `git`, autor w gicie (`git config user.name`).
- Jeśli osoba wskaże projekt: jego `CLAUDE.md`, `.claude/skills/`, `package.json` albo odpowiednik, komendy testów i podglądu.

Wyniku nie zamieniasz w pytania. Pytasz tylko o decyzje.

## 2. Wypytanie

Metoda jak w `skille/wypytaj/SKILL.md`: karta do klikania (`AskUserQuestion`), najwyżej trzy pytania naraz, najpierw te, od których zależą inne. Każde pytanie zrozumiałe bez tekstu nad kartą, 2–4 opcje ze skutkiem w jednym zdaniu, rekomendacja pierwsza z dopiskiem „(polecane)” i powodem. Opcji „Inne” nie dodajesz, karta ma ją sama. Gdzie karty nie ma: pytania numerowane **P1. Tytuł** z „➡️ Rekomendacja”, a „tak” przyjmuje rekomendację. Rekomendację dobierasz do tego, co już wiesz o osobie, a nie do zwyczajów autora paczki. Po każdej rundzie pomijasz pytania, które przestały mieć sens.

**Runda 1 – podstawy**

- **Język** rozmowy i skilli: polski bez zmian albo tłumaczenie (na jaki język; czy nazwy skilli też, np. `/wypytaj` → `/interview`).
- **Kto pracuje**: osoba programująca czy osoba, która buduje z agentem bez czytania kodu (jak autor paczki). Od tego zależą rekomendacje dalej: język bez żargonu, kod tylko na prośbę, ile decyzji technicznych agent podejmuje sam.
- **Gdzie**: globalnie, dla wszystkich projektów (`<katalog>/skills/`), czy w jednym projekcie (`.claude/skills/` – który?).

**Runda 2 – co instalować**: trzy pytania wielokrotnego wyboru, grupy z `KATALOG.md`; w opisie opcji wymień skille z grupy i jednym zdaniem, co dają:

- skille, cz. 1: Metoda przy kodzie · Zasady pisania kodu · Przed budowaniem;
- skille, cz. 2: Badanie aplikacji · Rozmowa · Porządek;
- zasady i automaty: wzór zasad rozmowy i pracy z kodem · blokada gita · formatowanie po edycji · bez podpisu Claude w commitach.

Wybór pojedynczych skilli z grupy osoba wpisuje w „Inne”. Brak narzędzia z kolumny „Wymaga” (np. `python3` dla `post-mortem`) mówisz przy opcji.

**Runda 3 – zasady** (tylko jeśli wybrane). Pokaż części `zasady/zasady-wzor.md` w kilku grupach, prostym językiem, i zapytaj wielokrotnym wyborem, które biorą. Pomiń linie o skillach, których osoba nie instaluje. Linie sprzeczne z jej obecnym `CLAUDE.md` pokaż obok siebie i zapytaj, która wygrywa.

**Runda 4 – preferencje, które zmieniają treść skilli i zasad**. Pytasz tylko o to, czego dotyczą wybrane rzeczy:

- **Commity**: agent commituje sam po przejściu sprawdzeń (jak autor) · pyta przed każdym commitem · nie commituje. Dotyczy `naprawa`, `przekazanie`, `nowy-projekt`, `terminal-walkthrough`, zasad.
- **Wysyłka na serwer** (`git push`): tylko osoba (jak autor; blokada gita tego pilnuje) · agent na wyraźną prośbę.
- **Decyzje**: karta do klikania · ponumerowane pytania w tekście. Dotyczy `wypytaj`, `prototyp`, `naprawa`, `nowy-projekt`, zasad.
- **Dziennik decyzji**: `docs/decyzje.md` w projekcie (jak autor) · inne miejsce · bez dziennika. Dotyczy `wypytaj`, `prototyp`, `przeglad-zasad`, `nowy-projekt`, zasad.
- **Notatka dla następnej sesji**: `HANDOVER.md` w katalogu projektu, poza gitem (jak autor) · inna nazwa albo miejsce.
- **Prototypy**: folder `_prototyp/` poza gitem · inny.
- **Kiedy skille się włączają**: jak w kolumnie „Włącza się” · wszystkie tylko na `/nazwa` · wybrane inaczej.
- **Mapa konfiguracji** `MOJA-KONFIGURACJA.md` (co jest zainstalowane, gdzie i jak to wyłączyć) z przeglądem zasad za miesiąc · bez mapy.
- **`na-telefonie`** (tylko jeśli wybrany): projekt, adres wdrożonej wersji, komenda serwera podglądu i port. Najpierw odczytaj je sam z projektu i pytaj tylko o brakujące; trafiają do `CLAUDE.md` projektu, a nie do skilla.

## 3. Plan i potwierdzenie

Streść ustalenia w kilku punktach: co trafi gdzie, co zmienisz w treści (język, commity, ścieżki), co zostanie nadpisane albo scalone (konflikty nazw, `CLAUDE.md`, `settings.json`) i gdzie będzie kopia. Poproś o potwierdzenie kartą: „Zgadza się” ze streszczeniem w podglądzie / „Popraw”.

## 4. Instalacja

1. Kopia zapasowa wszystkiego, co zmieniasz.
2. **Skille**: kopiujesz całe foldery (z `pre-commit`, `scripts/`, `personas/` i innymi plikami). Folder i `name` w nagłówku mają tę samą nazwę. Dopasowanie:
   - zmieniasz tylko linie, których dotyczy odpowiedź; reszta zostaje słowo w słowo;
   - tłumaczysz całość razem z `description`, a frazy wywołujące w opisie (np. „po kolei”, „wypytaj mnie”) zastępujesz frazami w języku osoby;
   - `disable-model-invocation: true` dodajesz albo usuwasz według rundy 4;
   - odwołania do skilli, których osoba nie bierze, zmieniasz na warunkowe („jeśli jest zainstalowany `/…`”) albo usuwasz.
3. **Zasady**: dopisujesz wybrane linie do istniejącego `CLAUDE.md` (globalnego albo projektu, według rundy 1), w języku osoby i z jej odpowiedziami. Niczego w nim nie usuwasz bez zgody. Gdy pliku nie ma, zakładasz go.
4. **Automaty**: hooki do `<katalog>/hooks/`, wybrane wpisy z `automaty/settings-fragment.json` scalasz z istniejącym `settings.json`: dopisujesz do tablic hooków, istniejących wpisów nie zastępujesz. Na Windowsie dopasuj ścieżkę w komendzie (`$HOME`). Hooki z odpowiedzią „agent commituje / wysyła na prośbę” dopasuj tak, żeby nie blokowały tego, na co osoba się zgodziła; przed zmianą powiedz, co przestanie być blokowane.
5. **Mapa** (jeśli wybrana): `MOJA-KONFIGURACJA.md` obok `CLAUDE.md`. Zawiera datę instalacji, termin przeglądu i tabelę **Co | Gdzie leży | Co robi | Jak wyłączyć**, z wierszami z `KATALOG.md` tylko dla zainstalowanych rzeczy.

## 5. Sprawdzenie

- Każdy zainstalowany `SKILL.md` zaczyna się od `---` i ma `name` (równe nazwie folderu) oraz `description`. Pliki wykonywalne (`pre-commit`) zachowały prawo wykonania.
- `settings.json` parsuje się jako JSON.
- Blokada gita: `echo '{"tool_input":{"command":"git push"}}' | node <katalog>/hooks/blokada-gita.js` wypisuje `"permissionDecision":"deny"`, a ta sama próba z `git status` nie wypisuje nic.
- Tłumaczenie: nie zostały polskie zdania (poza nazwami, które osoba kazała zostawić).

## 6. Raport

Co zainstalowane i gdzie, co zmienione w treści i dlaczego, gdzie jest kopia zapasowa, czego nie sprawdzono (np. formatowanie działa dopiero w projekcie z Prettierem). Powiedz, że skille, zasady i hooki działają na pewno od nowej sesji Claude Code: tam po wpisaniu `/` skille ręczne widać na liście. Na koniec podaj, jak wszystko wyłączyć (mapa albo jedno zdanie na pozycję).
