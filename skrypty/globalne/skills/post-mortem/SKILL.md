---
name: post-mortem
description: Analizuje wcześniejsze sesje użytkownika z agentem i szuka próśb, które wpisuje w kółko (kandydaci na skill, frazę wywołującą albo stałą zasadę), oraz tarcia, które wraca, potem przeprowadza przez wnioski po jednym i zapisuje werdykty w rejestrze, żeby następne uruchomienie na nich budowało. Wnioski przydatne wszędzie przekazuje do centrali, a w centrali zbiera wnioski ze wszystkich projektów. Użyj, gdy użytkownik wpisze /post-mortem albo powie „post-mortem”, „przeanalizuj moje sesje”, „co powtarzam w promptach”, „co warto zamienić w skill”, „retro z ostatnich sesji”, „zbierz wnioski z projektów”, „post-mortem w centrali”. Patrzy na wiele sesji naraz, a o bieżącą rozmowę wystarczy zapytać wprost.
---

# Post-mortem

Spójrz na moje ostatnie sesje i powiedz, co powinno się zmienić w tym, jak pracuję z agentami: prośby, które wciąż wpisuję ręcznie, i problemy, które wracają. Każdy wniosek kończy się konkretną zmianą, którą mogę przyjąć albo odrzucić. Nie chcę raportu z użycia.

## Ograniczenia

- Pracujesz na skrócie. Nie otwierasz zapisów sesji: jedna linia potrafi mieć megabajty, a ich treść nie powinna trafić do Twojego kontekstu. Jeśli wniosek wymaga kontekstu, którego w skrócie nie ma, mówisz, czego brakuje.
- Prompty i cytaty zostają w katalogu `.post-mortem/` projektu (jest w `.gitignore`) i w Twoich wiadomościach do mnie. Nie trafiają do commitów, do `/tmp` ani do plików pamięci.
- Analizujesz tylko rozmowy z tego projektu. Rozmów z innych projektów nie czytasz. Wyjątek ma tylko centrala (tryb zbiorczy, punkt 10): czyta wyniki post-mortemów projektów, ale nie ich rozmowy.
- Ten skill proponuje i zapisuje. Nie tworzy skilli, nie edytuje zasad, nie zmienia ustawień i nie dodaje hooków. Każda przyjęta zmiana to osobna praca, na którą zgadzam się osobno. Jedyny wyjątek to propozycja do centrali (punkt 7): to też tylko propozycja, przejmuję ją sam w edytorze.

## 1. Zbuduj skrót

```bash
python3 -I ~/.claude/skills/post-mortem/scripts/session_digest.py --since <RRRR-MM-DD>
```

Okno zawsze kończy się dzisiaj. Początek, który podam po `/post-mortem` („od października”, „ostatnie dwa tygodnie”), ma pierwszeństwo. W przeciwnym razie zacznij od daty w nazwie najnowszego pliku w `reports/`, a gdy raportu jeszcze nie było, pomiń `--since` (30 dni).

Uruchamiasz go z katalogu głównego projektu. Skrypt czyta wyłącznie rozmowy tego projektu. Skrypt wypisuje ścieżkę do `summary.md`. Obok leży `prompts.md`, oba w `.post-mortem/digest/` projektu. Raporty, rejestr i opisy kandydatów leżą w tym samym katalogu `.post-mortem/`.

Jeśli skrypt kończy się błędem, pokaż mi jego komunikat i przerwij. Błąd o braku katalogu z zapisami zwykle znaczy, że Claude Code działa w kontenerze, którego katalog domowy nie jest trwały. Wtedy nie ma czego analizować, dopóki `~/.claude/` nie będzie zachowywany między uruchomieniami. Błąd `no transcripts directory for this project` mimo rozmów w tym projekcie znaczy zwykle, że sandbox nie wpuszcza do rozmów: `~/.claude/settings.json` potrzebuje `~/.claude/projects` w `sandbox.filesystem.allowRead` (dopisuje go `./zainstaluj-globalne` centrali; wpis w ustawieniach projektu aplikacja pomija).

Przeczytaj najpierw cały `summary.md`. Zatrzymaj się i powiedz mi, gdy:

- linia `Not read` pokazuje rekordy podobne do promptów bez znacznika pochodzenia albo więcej niż kilka linii nie do odczytania: format zapisów pewnie się zmienił i promptów brakuje;
- w oknie jest mniej niż około pięciu sesji z wpisanymi promptami: zaproponuj szersze okno zamiast naciągać skąpe dowody.

Skrót obejmuje tylko sesje Claude Code z tego projektu. Claude Code domyślnie usuwa zapisy starsze niż 30 dni, więc dalej wstecz zwykle nie sięgniesz.

## 2. Przeczytaj to, co już wiadomo

- `ledger.md`: każdy wcześniejszy wniosek i mój werdykt. Przy pierwszym uruchomieniu nie ma rejestru ani `reports/`: uznaj rejestr za pusty i utwórz oba przy zapisie raportu.
- Istniejące skille: lista skilli w Twoim kontekście oraz `name` i `description` każdego `SKILL.md` w `.claude/skills/` projektu i w `~/.claude/skills/`. Skill wymieniony w podsumowaniu, którego tam nie ma, został usunięty.
- Obowiązujące zasady: `CLAUDE.md` projektu. Zasada, która jest zapisana, a mimo to nie jest przestrzegana, to tarcie, a nie brakująca zasada.

Gdy zasada albo skill doszły w trakcie okna, liczy się przeciw nim tylko to, co działo się po tej dacie. Datę daje historia gita.

## 3. Powtarzane prośby

Przeczytaj cały `prompts.md`, w częściach, jeśli jest długi. Nie próbkuj: jedna linia to jedna wpisana przeze mnie rzecz, a wzór widać dopiero w wielu.

Grupuj prompty po tym, o co proszę, a nie po brzmieniu. Rzadko wpisuję to samo zdanie dwa razy. Ta sama intencja wraca innymi słowami i w innych projektach. Szukaj:

- tego samego rodzaju prośby („przygotuj opis dla innej sesji”, „wytłumacz to prościej”);
- tej samej instrukcji powtarzanej na początku zadań („nie commituj”, „użyj do tego podagentów”);
- tej samej poprawki do wyniku agenta („za dużo naraz”, „tego nie sprawdzono”);
- procedury, którą za każdym razem dyktuję krok po kroku.

Kandydat wymaga co najmniej trzech wystąpień w co najmniej dwóch sesjach. W trakcie pracy notuj datę, identyfikator sesji i brzmienie każdego. Jeden prompt może wspierać dwa wnioski; powiedz to, gdy dzielą ich wiele.

Dwa znaczniki zastępują tekst: `[pasted N chars: "…"]` to coś wklejonego, pokazane przez pierwsze słowa, a `… [+N chars]` kończy prompt ucięty na 600 znakach.

Odpowiedź, która tylko powtarza opcję zaproponowaną przez agenta („Tak, wdrażaj”), to zwykle kliknięty przycisk. To odpowiedź, a nie prośba.

Potem zdecyduj, czego wymaga powtórzenie:

- **Nowy skill**: procedura albo format wyniku, o który proszę w konkretnym momencie, zapowiadany rozpoznawalnymi frazami.
- **Niezaładowany skill**: skill już to obsługuje, ale się nie załadował. Zwykle proszę słowami, których nie ma w jego opisie: zaproponuj frazy do dopisania, w moim brzmieniu. Jeśli słowa tam są, a skill i tak się nie załadował, powiedz to: opis potrzebuje wyraźniejszego sygnału.
- **Zasada**: reguła, która ma obowiązywać zawsze, bez proszenia. Jedno zdanie do `CLAUDE.md` projektu. Gdy dotyczy wszystkich projektów, oznacz wniosek jako ogólny (linia `Ogólny: tak`): po przyjęciu trafi do centrali (punkt 7).
- **Automat**: coś deterministycznego, na przykład reguła uprawnień, hook, opcja powłoki albo skrypt.
- **Nic**: jednorazowa sprawa albo rzecz już załatwiona. Pomiń.

Gdy pasują dwie z nich, proponuj lżejszą: frazy przed nowym skillem, zasadę przed skillem.

## 4. Powracające tarcie

Korzystaj z tabel w `summary.md` i ze znaczników w `prompts.md`:

- Krótkie odpowiedzi takie jak „kontynuuj”, „dalej”, „continue”: tury, które zatrzymały się przed końcem pracy. Większość wierszy tej tabeli to odpowiedzi na opcje („a”, „ok”) i nic nie znaczy. Wznowienia są w `prompts.md` na swoim miejscu, więc przeczytaj prompty wokół nich, żeby zobaczyć, jaki rodzaj pracy się zacina.
- Prompty `[after interrupt]`: to, co poprawiam po zatrzymaniu agenta. Prompty `[mid-turn]` to wszystko, co wpisuję w trakcie jego pracy: część go przekierowuje, wiele tylko odpowiada albo informuje. Te, które przekierowują, pogrupuj według przyczyny: zły zakres, działanie bez pytania, za dużo wyniku, złe narzędzie.
- Błędy narzędzi widziane wielokrotnie. Oddziel te do uniknięcia (cytowanie w powłoce, edycja przed odczytem, zablokowane oczekiwanie, brakujące narzędzie) od zwykłej pracy. Nieprzechodzący test to nie tarcie.
- Odmowy narzędzi. Kolumna `Kind` mówi, kto zatrzymał wywołanie: `automode-blocked`, `automode-unavailable` i `permission-rule` to konfiguracja, a `user-rejected`, `interrupted` i `cancelled` to ja. Powtarzające się odmowy konfiguracji wskazują na reguły uprawnień; przy zwykłym dopisywaniu do listy dozwolonych zaproponuj wbudowane `/fewer-permission-prompts`.
- Wywołania, które czekały na mnie: prośby o zgodę i okna z pytaniami razem. Narzędzie takie jak `AskUserQuestion` w tej tabeli liczy pytania, nie zgody.
- Sesje z wieloma kompakcjami: praca, którą należało podzielić na kilka sesji.
- Skille, które nigdy się nie załadowały, choć prośba, której służą, padła. Tabela obejmuje całe okno: `Skill tool` to załadowanie przez agenta, `typed` to moje wywołanie przez `/nazwa`, a `First` i `Last` podają dni.

Tabele podają początek tekstu błędu, liczby oraz pierwszy i ostatni dzień, a nie komendę, która zawiodła. Gdy przyczyna nie wynika z brzmienia, powiedz, że jest domniemana.

Obowiązuje ten sam próg: co najmniej trzy wystąpienia w co najmniej dwóch sesjach, liczby wzięte z podsumowania i zmiana, która usuwa przyczynę. „Bardziej uważaj” to nie zmiana. Gdy przyczyna leży po mojej stronie, na przykład zbyt długo ciągnięte sesje, zmianą jest mój nawyk: powiedz, co mam robić inaczej.

## 5. Zestaw wnioski z rejestrem

Identyfikator nazywa problem, nie rozwiązanie. Gdy problem z rejestru pojawia się znowu, zachowuje swój identyfikator.

- `proposed`: nie było mojego werdyktu. Podnieś jak zwykle.
- `rejected`: nie podnoś ponownie, z tym ani z innym rozwiązaniem.
- `deferred`: podnieś tylko przy nowych dowodach z tego okna i powiedz, co jest nowe.
- `accepted`: sprawdź, czy od tamtej pory to zbudowano (skill istnieje, zdanie jest w zasadach). Jeśli tak, ustaw `done` z dzisiejszą datą, a pytanie, czy zadziałało, zostaw na następne uruchomienie. Jeśli nie, sprawa jest nadal otwarta: nie przechodź przez nią ponownie.
- `done`: sprawdź, czy zadziałało. Czy skill się ładuje? Czy prośba albo błąd wróciły po tej dacie? Jeśli to nadal się dzieje, podnieś ponownie z rozwiązaniem pasującym do tego, co poszło nie tak tym razem.

Ponowne podniesienie wcześniejszego wniosku dopisuje tylko linię do jego `History`. Status zmienia się po moim werdykcie, nie wcześniej.

## 6. Napisz raport

Zapisz `reports/<RRRR-MM-DD>.md`, zanim zaczniesz ze mną rozmawiać (dodaj `-2`, gdy ten dzień ma już raport). Najwyżej osiem wniosków, od najmocniejszego: jak często, w ilu sesjach, ile kosztuje mnie każde wystąpienie. Wnioski ponad osiem i wzory, którym brakuje jednego wystąpienia do progu, dostają po jednej linii w „Słabszych sygnałach”. Jednorazowe sprawy pomijasz.

```markdown
# Post-mortem: <od> do <do>

- Zakres: <n> przeanalizowanych sesji (<n> z wpisanymi promptami), <n> wpisanych promptów
- Wnioski: <n> nowych, <n> powracających

## 1. <prosty tytuł>

- Id: `<id>`
- Rodzaj: powtarzana prośba | tarcie
- Zmiana: nowy skill | frazy dla `<skill>` | zasada w `<plik>` | automat | mój nawyk
- Dowody: <liczba> razy w <n> sesjach
  - <data> · <sesja> · „<cytat, ucięty do sedna>”
- Ogólny: tak | nie (tak, gdy zmiana przyda się też innym projektom)
- Co się dla mnie zmienia: <jedno lub dwa zdania>
- Nakład: <co trzeba zbudować>

## Słabsze sygnały

- <po jednej linii>

## Wcześniejsze wnioski

- `<id>`: <jedna z etykiet poniżej>
```

Cytuj najwyżej pięć wystąpień na wniosek, najwyraźniejsze, z różnych sesji. Liczba obejmuje wszystkie. Wniosek, który wymaga dwóch zmian, wymienia obie w linii `Zmiana`.

„Wcześniejsze wnioski” wymieniają wpisy rejestru, o których to okno coś mówi, każdy z jedną etykietą: `zadziałało`, `nadal występuje` (jest też wnioskiem wyżej), `nadal otwarte` (przyjęte, niezbudowane), `zbudowane` (przyjęte, teraz ustawione na done), `odłożone, nic nowego`, `odrzucone, nadal występuje`. Wpisy, o których nie ma nic do powiedzenia, pomijasz.

Po zapisaniu raportu dopisz do rejestru sekcję ze statusem `proposed` dla każdego nowego wniosku.

Raport, rejestr i opisy kandydatów piszesz w języku rozmowy, a cytaty zostawiasz w języku, w którym padły.

## 7. Przeprowadź mnie przez wnioski

Jeden wniosek na wiadomość, na poziomie tego, co się dla mnie zmienia. Jeśli jest zainstalowany skill `one-by-one`, użyj go. Każdy wniosek kończysz decyzją: A przyjmuję, B odrzucam, C odkładam, oraz swoją rekomendacją. Mój werdykt zapisujesz w rejestrze od razu, z moim powodem moimi słowami, jeśli go podam.

Przyjęty wniosek ogólny w projekcie z centrali (ma `.claude/centrala-wersja` albo dawny `.claude/starter-wersja`) od razu przekazujesz do centrali:

- **Zasada**: zapisz propozycję `.claude/do-centrali/<id>.md`: nagłówek między liniami `---` (`rodzaj: zasada`, `cel: wzór` albo `cel: ogólne`, `dlaczego:` jednym zdaniem; opcjonalnie `sekcja:` – nazwa nagłówka z `CLAUDE.md`, z `#` albo bez), pod nim treść zasady jako punkty listy. Informację dla człowieka (jak sprawdzić, zastrzeżenia) dajesz osobnym akapitem po pustym wierszu, zaczętym od „Uwaga dla edytora:” albo „Sprawdzenie:” – edytor pokaże ją przy propozycji, a do zasad jej nie przeniesie. Punkt rozszerzający istniejącą zasadę piszesz w całości, na jej wzór: edytor zamieni starą linię w miejscu. Cel `wzór` dla zasad o pracy w projekcie, `ogólne` dla zasad dla wszystkich folderów.
- **Skill albo automat**: propozycji jeszcze nie ma czego wskazać. W opisie kandydata (punkt 9) ostatni krok każe ją zapisać po zbudowaniu (`rodzaj: skill` z polem `skill: <nazwa>` albo `rodzaj: ustawienie` z fragmentem JSON). Propozycję skilla, którego projekt nie ma, edytor pokazuje tylko jako opis do zbudowania w centrali (do podejrzenia i „Pomiń”).

W propozycji nie ma cytatów ani promptów, bo plik trafia do gita projektu: sama zmiana i powód własnymi słowami. Do rejestru dopisujesz linię `Centrala: <data> przekazane w .claude/do-centrali/<id>.md` (albo `po zbudowaniu`). Edytor centrali pokazuje propozycję z „Przejmij” i „Pomiń”.

Werdykt dotyczy problemu w obecnym stanie. B znaczy: przestań to podnosić, niezależnie od tego, co wcześniej zbudowano. Jeśli nie podoba mi się tylko rozwiązanie i chcę innego, powiem to: zaproponuj inne i zostaw wniosek otwarty.

## 8. Rejestr

`ledger.md` ma jedną sekcję na wniosek. Nowe wnioski dopisujesz na końcu. W istniejącej sekcji do `History` dopisujesz swobodnie, a `Status`, `Change` i `Note` zmieniasz tylko po moim werdykcie albo gdy stwierdzisz, że przyjęta zmiana została zbudowana. Późniejszy werdykt dopisuje datowaną notę i zachowuje wcześniejsze.

```markdown
## <id>

- Title: <prosty tytuł>
- Kind: powtarzana prośba | tarcie
- Change: <jak w raporcie>
- Status: proposed | accepted | rejected | deferred | done
- History: <data> proposed in reports/<plik>; <data> accepted
- Centrala: <tylko przy wniosku ogólnym: data i plik propozycji>
- Note: <mój powód, jeśli go podam>
```

Identyfikator jest krótki i mówi, na czym polega problem, na przykład `commit-bez-pytania`.

## 9. Przyjęte wnioski

Dla każdego przyjętego wniosku, który wymaga pracy, napisz `candidates/<id>.md` dla sesji, która go zbuduje:

- o co proszę albo na co trafiam, z cytatami;
- proponowana forma, a dla skilla jego nazwa i frazy wywołujące w moim brzmieniu;
- sąsiednie skille albo zasady i czym ten się od nich różni;
- jak wygląda „gotowe” i jakich zgód wymaga;
- ostatni krok: ustaw wpis w rejestrze na `done` z datą i miejscem, w którym zmiana wylądowała; przy wniosku ogólnym najpierw zapisz propozycję do centrali (punkt 7) i dopisz ją w linii `Centrala`.

Na koniec podaj po jednej linii na każdy omówiony wniosek z werdyktem, ścieżki raportu i rejestru oraz dla każdego kandydata gotowy prompt:

```
Przeczytaj <pełna ścieżka do opisu kandydata> i zbuduj to.
```

Nie zaczynaj budowania w tej samej turze, chyba że o to poproszę.

## 10. Tryb zbiorczy w centrali

Gdy pracujesz w samej centrali (w głównym folderze są `zaloz-projekt` i `wzor/`), oprócz kroków 1–9 dla jej własnych rozmów zbierasz wnioski z projektów.

1. Projekty: ścieżki z `projekty.lista` centrali oraz foldery obok centrali z `.claude/centrala-wersja` albo dawnym `.claude/starter-wersja`. Z każdego czytasz tylko `.post-mortem/ledger.md`, raporty z `.post-mortem/reports/` z okna oraz propozycje w `.claude/do-centrali/` (i dawnym `.claude/do-startera/`). Projekt bez `.post-mortem/` wymieniasz w raporcie jako „bez post-mortemu” i proponujesz go tam uruchomić, gdy ma rozmowy z okna.
2. Ten sam problem w różnych projektach ma różne identyfikatory: łącz po tym, na czym polega, nie po nazwie. Wniosek centrali powstaje, gdy problem wraca w co najmniej dwóch projektach (licz wystąpienia z ich raportów) albo gdy projekt przekazał go jako ogólny. Próg z punktów 3 i 4 dotyczy wtedy sumy, a w dowodach podajesz projekt przy każdym wystąpieniu.
3. Werdykty projektów się liczą: `rejected` w jednym projekcie przy `accepted` w innym to sygnał, że zmiana pasuje tylko do części projektów. Wtedy proponujesz ją jako wybór w formularzu startu, a nie we wzorze dla wszystkich.
4. Propozycje z projektów, które czekają w edytorze, wymieniasz z rekomendacją „Przejmij” albo „Pomiń”. Te już przejęte (treść jest we wzorze albo w zasadach ogólnych) sprawdzasz jak `done`: czy problem wrócił w projektach po tej dacie.
5. Zmiana z wniosku centrali to zmiana we wzorze, w zasadach ogólnych (`skrypty/globalne/`), w skillach ogólnych albo w formularzu startu. Rejestr i raporty zostają w `.post-mortem/` centrali; identyfikator wniosku centrali może być taki jak w projekcie, a w `History` zapisujesz, z których projektów przyszły dowody.

W raporcie centrali dodaj po „Zakresie” linię `- Projekty: <nazwa> (<n> wniosków), …, bez post-mortemu: <nazwy>`, a przy każdym wniosku linię `- Projekty: <nazwy>`.
