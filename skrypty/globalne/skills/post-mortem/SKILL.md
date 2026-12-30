---
name: post-mortem
description: Analizuje wcześniejsze sesje i szuka próśb, które użytkownik wpisuje w kółko (kandydaci na skill, frazę albo zasadę), oraz powracającego tarcia; przeprowadza przez wnioski po jednym i zapisuje werdykty w rejestrze. Wnioski ogólne przekazuje do centrali, a w centrali zbiera wnioski z projektów. Użyj, gdy użytkownik wpisze /post-mortem albo powie „post-mortem”, „przegląd sesji”, „przeanalizuj moje sesje”, „co powtarzam w promptach”, „co warto zamienić w skill”, „retro z ostatnich sesji”, „zbierz wnioski z projektów”. O bieżącą rozmowę wystarczy zapytać wprost.
---

# Post-mortem

Patrzysz na ostatnie sesje użytkownika i mówisz, co zmienić w jego pracy z agentami: prośby, które wciąż wpisuje ręcznie, i problemy, które wracają. Każdy wniosek kończy się konkretną zmianą do przyjęcia albo odrzucenia. To nie raport z użycia.

## Ograniczenia

- Pracujesz na skrócie. Zapisów sesji nie otwierasz: jedna linia potrafi mieć megabajty. Gdy wniosek wymaga kontekstu spoza skrótu, mówisz, czego brakuje.
- Prompty i cytaty zostają w `.post-mortem/` projektu (jest w `.gitignore`) i w Twoich wiadomościach. Nie trafiają do commitów, `/tmp` ani plików pamięci.
- Analizujesz tylko rozmowy tego projektu. Wyjątek: centrala (punkt 10) czyta wyniki post-mortemów projektów, ale nie ich rozmowy.
- Skill proponuje i zapisuje. Nie tworzy skilli, nie zmienia zasad, ustawień ani hooków; każda przyjęta zmiana to osobna praca za osobną zgodą. Wyjątki: propozycja do centrali (punkt 7), którą użytkownik i tak przejmuje sam w edytorze, oraz budowa kandydatów po „tak” na karcie z punktu 9.

## 1. Zbuduj skrót

```bash
python3 -I ~/.claude/skills/post-mortem/scripts/session_digest.py --since <RRRR-MM-DD>
```

Uruchamiasz z katalogu głównego projektu. Okno kończy się dzisiaj. Początek: ten, który użytkownik poda po `/post-mortem` („od października”); inaczej data najnowszego pliku w `reports/`; bez raportów pomijasz `--since` (30 dni).

Skrypt wypisuje ścieżkę do `summary.md`; obok leży `prompts.md` (oba w `.post-mortem/digest/`). Raporty, rejestr i opisy kandydatów leżą w `.post-mortem/`.

Błąd skryptu: pokaż komunikat i przerwij. Typowe błędy wyjaśnia `~/.claude/skills/post-mortem/references/bledy.md`.

Przeczytaj cały `summary.md`. Zatrzymaj się i powiedz użytkownikowi, gdy:

- linia `Not read` pokazuje rekordy podobne do promptów bez znacznika pochodzenia albo więcej niż kilka nieczytelnych linii (format zapisów pewnie się zmienił);
- w oknie jest mniej niż około pięciu sesji z promptami: zaproponuj szersze okno.

Claude Code domyślnie usuwa zapisy starsze niż 30 dni, więc dalej wstecz zwykle nie sięgniesz.

## 2. Przeczytaj to, co już wiadomo

- `ledger.md`: wcześniejsze wnioski i werdykty użytkownika. Przy pierwszym uruchomieniu rejestru i `reports/` nie ma: utworzysz je przy zapisie raportu.
- Istniejące skille: lista w Twoim kontekście oraz `name` i `description` z `.claude/skills/` projektu i `~/.claude/skills/`. Skill z podsumowania, którego tam nie ma, został usunięty.
- `CLAUDE.md` projektu. Zasada zapisana, a nieprzestrzegana, to tarcie, a nie brakująca zasada. Zasad, które nic nie zmieniają, nie szukasz – to robi `/przeglad-zasad`; gdy termin przeglądu w mapie konfiguracji (`.claude/MOJA-KONFIGURACJA.md` albo `~/.claude/MOJA-KONFIGURACJA.md`) minął albo go nie ma, poleć go w raporcie jednym zdaniem.

Zasadę albo skill dodane w trakcie okna oceniasz tylko po tym, co działo się od tej daty (data z historii gita).

## 3. Powtarzane prośby

Przeczytaj cały `prompts.md`, w częściach, jeśli jest długi. Nie próbkuj: wzór widać dopiero w wielu liniach.

Grupuj po intencji, nie po brzmieniu: ta sama prośba wraca innymi słowami. Szukaj:

- tego samego rodzaju prośby („przygotuj opis dla innej sesji”, „wytłumacz prościej”);
- tej samej instrukcji na początku zadań („nie commituj”, „użyj podagentów”);
- tej samej poprawki wyniku („za dużo naraz”, „tego nie sprawdzono”);
- procedury dyktowanej za każdym razem krok po kroku.

Próg: co najmniej trzy wystąpienia w co najmniej dwóch sesjach. Notuj datę, sesję i brzmienie każdego. Jeden prompt może wspierać dwa wnioski; powiedz to, gdy dzielą ich wiele.

Znaczniki: `[pasted N chars: "…"]` to wklejka pokazana przez pierwsze słowa; `… [+N chars]` kończy prompt ucięty na 600 znakach. Odpowiedź, która tylko powtarza opcję agenta („Tak, wdrażaj”), to kliknięty przycisk, nie prośba.

Czego wymaga powtórzenie:

- **Nowy skill**: procedura albo format wyniku, o który użytkownik prosi w konkretnym momencie, rozpoznawalnymi frazami.
- **Niezaładowany skill**: skill to obsługuje, ale się nie włączył. Zwykle użytkownik prosi słowami spoza jego opisu: zaproponuj frazy w jego brzmieniu. Gdy słowa w opisie są, a skill i tak się nie włączył, opis potrzebuje wyraźniejszego sygnału.
- **Zasada**: ma obowiązywać zawsze, bez proszenia; jedno zdanie do `CLAUDE.md` projektu. Dotyczy wszystkich projektów: linia `Ogólny: tak`, a po przyjęciu przekazanie do centrali (punkt 7).
- **Automat**: coś deterministycznego (reguła uprawnień, hook, opcja powłoki, skrypt).
- **Nic**: sprawa jednorazowa albo już załatwiona; pomijasz.

Gdy pasują dwie, proponuj lżejszą: frazy przed nowym skillem, zasadę przed skillem. Wyjątek: błąd mechaniczny (stały wzorzec, zakazana komenda, np. `sed -i` zamiast Edit) to automat, a nie zasada; zasada zostaje dla spraw wymagających oceny.

## 4. Powracające tarcie

Źródła to tabele w `summary.md` i znaczniki w `prompts.md`:

- Krótkie „kontynuuj”, „dalej”, „continue”: tury zatrzymane przed końcem pracy. Większość wierszy to odpowiedzi na opcje („a”, „ok”) i nic nie znaczy; czytaj prompty wokół wznowień, żeby zobaczyć, jaka praca się zacina.
- `[after interrupt]`: co poprawiam po zatrzymaniu agenta. `[mid-turn]`: wszystko wpisane w trakcie jego pracy, z czego tylko część przekierowuje. Przekierowania grupuj według przyczyny: zły zakres, działanie bez pytania, za dużo wyniku, złe narzędzie.
- Powtarzające się błędy narzędzi. Oddziel te do uniknięcia (cytowanie w powłoce, edycja przed odczytem, zablokowane oczekiwanie, brak narzędzia) od zwykłej pracy. Nieprzechodzący test to nie tarcie.
- Odmowy narzędzi. Kolumna `Kind`: `automode-blocked`, `automode-unavailable` i `permission-rule` to konfiguracja; `user-rejected`, `interrupted` i `cancelled` to użytkownik. Kolumna `Denial starts with` podaje przyczynę bez samej komendy. Powtarzane odmowy konfiguracji wskazują na reguły uprawnień; przy zwykłym dopisywaniu do listy dozwolonych zaproponuj `/fewer-permission-prompts`.
- Wywołania czekające na użytkownika: zgody i okna z pytaniami razem (`AskUserQuestion` liczy pytania, nie zgody).
- Sesje z wieloma kompakcjami: praca do podziału na kilka sesji.
- Skille, które się nie włączyły, choć ich prośba padła. `Skill tool` to włączenie przez agenta, `typed` to `/nazwa` wpisane przez użytkownika; `First` i `Last` podają dni.

Tabele podają początek błędu, liczby i daty, nie komendę. Gdy przyczyna nie wynika z brzmienia, powiedz, że jest domniemana.

Próg jak w punkcie 3, liczby z podsumowania, a zmiana usuwa przyczynę. „Bardziej uważaj” to nie zmiana. Przyczyna po stronie użytkownika (np. za długie sesje): zmianą jest jego nawyk, powiedz, co robić inaczej.

## 5. Zestaw wnioski z rejestrem

Identyfikator nazywa problem, nie rozwiązanie; powracający problem zachowuje swój identyfikator.

- `proposed`: bez werdyktu użytkownika; podnieś jak zwykle.
- `rejected`: nie podnoś ponownie, z żadnym rozwiązaniem.
- `deferred`: podnieś tylko przy nowych dowodach z tego okna i powiedz, co nowego.
- `accepted`: sprawdź, czy zbudowano (skill istnieje, zdanie jest w zasadach). Tak: ustaw `done` z dzisiejszą datą, a skuteczność oceni następne uruchomienie. Nie: sprawa otwarta, nie omawiasz jej ponownie.
- `done`: sprawdź, czy zadziałało (skill się włącza? prośba albo błąd wróciły po tej dacie?). Jeśli wraca, podnieś z rozwiązaniem dopasowanym do tego, co tym razem zawiodło.

Ponowne podniesienie dopisuje tylko linię do `History`. Status zmienia się po werdykcie użytkownika.

## 6. Napisz raport

Zapisz `reports/<RRRR-MM-DD>.md` (dzień z raportem: dopisek `-2`), zanim zaczniesz rozmowę z użytkownikiem. Najwyżej osiem wniosków, od najmocniejszego: jak często, w ilu sesjach, ile kosztuje użytkownika każde wystąpienie. Nadmiarowe wnioski i wzory, którym brakuje jednego wystąpienia do progu, dostają po linii w „Słabszych sygnałach”. Sprawy jednorazowe pomijasz.

Przed zapisem przeczytaj wzór raportu i zasady cytowania: `~/.claude/skills/post-mortem/references/raport.md`.

Po zapisie dopisz do rejestru sekcję `proposed` dla każdego nowego wniosku. Raport, rejestr i opisy kandydatów piszesz w języku rozmowy; cytaty zostają w oryginale.

## 7. Przeprowadź użytkownika przez wnioski

Jeden wniosek na wiadomość, na poziomie tego, co się dla użytkownika zmienia; jeśli jest skill `po-kolei`, użyj go. Każdy kończysz decyzją A przyjmuję, B odrzucam, C odkładam, z rekomendacją. Werdykt zapisujesz w rejestrze od razu, z powodem słowami użytkownika, jeśli go poda.

Werdykt dotyczy problemu w obecnym stanie: B znaczy „przestań to podnosić”, niezależnie od tego, co wcześniej zbudowano. Gdy użytkownikowi nie podoba się tylko rozwiązanie, powie to: zaproponuj inne i zostaw wniosek otwarty.

Przyjęty wniosek ogólny w projekcie z centrali (ma `.claude/centrala-wersja` albo dawny `.claude/starter-wersja`) od razu przekazujesz do centrali:

- **Zasada**: propozycja `.claude/do-centrali/<id>.md`: nagłówek między liniami `---` (`rodzaj: zasada`, `cel: wzór` dla pracy w projekcie albo `cel: ogólne` dla wszystkich folderów, `dlaczego:` jednym zdaniem; opcjonalnie `sekcja:` – nagłówek z `CLAUDE.md`), pod nim zasada jako punkty listy. Uwagi dla człowieka (jak sprawdzić, zastrzeżenia) osobnym akapitem po pustym wierszu, od „Uwaga dla edytora:” albo „Sprawdzenie:” – edytor pokaże je, ale do zasad nie przeniesie. Punkt rozszerzający istniejącą zasadę piszesz w całości, na jej wzór: edytor zamieni starą linię w miejscu.
- **Skill albo automat**: propozycja powstaje dopiero po zbudowaniu. Ostatni krok opisu kandydata (punkt 9) każe ją zapisać (`rodzaj: skill` z `skill: <nazwa>` albo `rodzaj: ustawienie` z fragmentem JSON). Skill, którego projekt nie ma, edytor pokazuje tylko jako opis do zbudowania w centrali.

Propozycja trafia do gita projektu, więc bez cytatów i promptów: sama zmiana i powód własnymi słowami. Do rejestru dopisujesz `Centrala: <data> przekazane w .claude/do-centrali/<id>.md` (albo `po zbudowaniu`).

## 8. Rejestr

Format `ledger.md` i zasady jego zmian: `~/.claude/skills/post-mortem/references/rejestr.md`. Przeczytaj go, zanim pierwszy raz coś w rejestrze zapiszesz.

## 9. Przyjęte wnioski

Dla każdego przyjętego wniosku, który wymaga pracy, napisz `candidates/<id>.md` dla sesji, która go zbuduje:

- o co użytkownik prosi albo na co trafia, z cytatami;
- proponowana forma, a dla skilla nazwa i frazy wywołujące w brzmieniu użytkownika;
- sąsiednie skille albo zasady i czym ten się różni;
- jak wygląda „gotowe” i jakich zgód wymaga;
- ostatni krok: wpis w rejestrze na `done` z datą i miejscem zmiany; przy wniosku ogólnym najpierw propozycja do centrali (punkt 7) i linia `Centrala`.

Na koniec po jednej linii na omówiony wniosek z werdyktem oraz ścieżki raportu i rejestru. Gdy są kandydaci, jedna karta (`AskUserQuestion`): „Zbudować przyjęte teraz?” – A tak (rekomendowane), B później. Bez kandydatów karty nie ma.

- **Tak**: kandydata, który jest dopisaniem gotowej linii (np. zasady do `CLAUDE.md`), robisz sam. Każdy większy dostaje jednego podagenta, z czystym kontekstem (nie `fork`) i jawnym modelem: `model: sonnet`, `effort: medium`, a gdy wykonawca sam musi coś rozstrzygnąć w kodzie – `model: opus`, `effort: low`. W prompcie ścieżka opisu kandydata, zakres plików, zakaz commitów i pominięcie ostatniego kroku opisu (rejestr i propozycja do centrali należą do Ciebie); bez historii rozmowy i treści skrótu. Równolegle tylko kandydaci o rozłącznych plikach, reszta po kolei. Potem sam przeglądasz różnice, uruchamiasz sprawdzenie projektu, wykonujesz ostatni krok opisu i robisz osobny commit na wniosek (z jego propozycją do centrali), a po nim ustawiasz `done` w rejestrze. Wniosek, którego budowa albo sprawdzenie się nie udały, zostaje `accepted`: bez commita, z podanym powodem.
- **Później**: dla każdego kandydata gotowy prompt `Przeczytaj <pełna ścieżka do opisu kandydata> i zbuduj to.`
- Kandydata, którego nie da się zbudować z tego projektu (źródło w centrali, ustawienia), nie zlecasz i nie liczysz do karty: mówisz, gdzie go zbudować, i podajesz ten sam prompt.

## 10. Tryb zbiorczy w centrali

W samej centrali (w głównym folderze są `zaloz-projekt` i `wzor/`) oprócz kroków 1–9 dla jej rozmów zbierasz wnioski z projektów. Przed krokiem 1 przeczytaj `~/.claude/skills/post-mortem/references/centrala.md`. W projekcie tego pliku nie czytasz.
