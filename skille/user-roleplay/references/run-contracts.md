# Kontrakty przebiegu

Przeczytaj przed ustaleniem przebiegu albo syntezą wyników. To kontrakty danych, a nie wykonywalne API. Jeśli środowisko ma udokumentowane wyniki strukturalne, użyj ich; w przeciwnym razie zwracaj i sprawdzaj zwykły JSON z tymi samymi polami. Nie zakładasz żadnego środowiska uruchomieniowego dla przepływów.

## Wejście i zgodność

Prośby w zwykłych słowach i istniejące pliki konfiguracji są obsługiwane. Flagi interpretuje koordynator; ten skill nie instaluje żadnego programu wiersza poleceń:

```text
/user-roleplay <url | config.yaml> [flags]
--personas=first-timer,impatient-power-user,cautious-senior | all
--count=1
--explore | --scenario=<scenario.yaml>
--pitch="Public-facing description"
--output=ux-report | quick-pulse | gate
--steps=30
--lang=pl | en
```

Pierwszeństwo: jawne flagi i bieżące wybory użytkownika > konfiguracja > wartości domyślne. Nieznane flagi albo pola, które zmieniają wykonanie, wymagają dopytania; nie pomijasz ich po cichu. `--explore` i `--scenario` wykluczają się. Plik scenariuszy zawiera listę scenariuszy albo klucz `scenarios` z taką listą; każdy wpis ma pola opisane niżej. Jawny tryb eksploracji nie może współistnieć z efektywnymi scenariuszami. Bez scenariuszy i bez jawnego trybu wybierasz eksplorację.

Domyślne persony: first-timer, impatient-power-user, cautious-senior. `all` wybiera sześć dołączonych person. Domyślnie liczba kopii to 1, kroków jest 30 na jednostkę scenariusza albo 40 na jednostkę eksploracji, wynik to ux-report, a język jest taki jak w rozmowie, o ile nie podano innego. Istniejące jawne `lang: pl` zostaje zachowane. Każda nazwa persony musi wskazywać gotową personę albo unikalną własną nazwę; odrzucasz duplikaty, które uczyniłyby etykiety niejednoznacznymi. Liczba kopii i liczba kroków muszą być dodatnimi liczbami całkowitymi; identyfikatory scenariuszy muszą być unikalne i niepuste. Scenariusz potrzebuje celu, motywacji i widocznego warunku ukończenia. Nie wyprowadzasz ukończenia z wiedzy o implementacji.

Jednostki = persony × kopie × scenariusze albo, przy eksploracji, persony × kopie. Obowiązuje limit 50 jednostek. Powyżej 10 jednostek zapytaj użytkownika o zgodę na koszt, chyba że o taką skalę poproszono wprost. Kopie tej samej persony to powtórzone symulacje, a nie dodatkowe odrębne persony.

```yaml
target:
  type: url
  url: http://localhost:4321
  pitch: Documentation for a design system's UI components.
personas:
  use: [first-timer, cautious-senior]
  custom:
    - name: rushed-parent
      spec: |
        # rushed-parent
        Identity: A parent comparing tools during a short break.
        ## Scanning
        Scans headings before reading details.
        ## Convention knowledge
        Expects search to accept plain words.
        ## Decisions
        Tries the clearest direct route first.
        ## Frustration
        Gives up after two unsuccessful navigation attempts.
        ## Emotional goal
        Wants confidence that the tool will save time.
count: 1
scenarios:
  - id: find-button-docs
    goal: Find documentation for the Button component.
    motivation: You are evaluating this design system for your team.
    completion: A page visibly documents Button variants and usage.
# Bez scenariuszy użyj:
# explore:
#   motivation: You heard this might help you organize research notes.
limits:
  steps: 30
output: ux-report
# Albo:
# output:
#   sections: [completion-table, findings-by-frequency, journal-links]
#   depth: full
#   gate:
#     min_completion: 0.75
#     fail_on_blockers: true
lang: en
```

Obsługiwane jest tylko `target.type: url`. Wymagasz adresu HTTP(S) dostępnego z przeglądarki, a nie katalogu ze źródłami. Brakujący opis wyprowadzasz tylko z widocznego tytułu albo o niego pytasz. Domyślna motywacja eksploracji: ktoś polecił tę aplikację; sprawdź, co robi i czy pasuje tej personie. Bramka wymaga scenariuszy; połączenie bramki z eksploracją odrzucasz. Sprawdzasz, czy `min_completion` to liczba z przedziału [0,1], `fail_on_blockers` to wartość logiczna, a `depth` to full albo shallow. Domyślne wartości pól bramki to 1.0 i true.

## Zestawy i artefakty

| Zestaw | Sekcje | Głębokość | Bramka |
| --- | --- | --- | --- |
| ux-report | completion-table, findings-by-frequency, persona-differences, quotes, verification-plan, journal-links, tool-artifacts | full | brak |
| quick-pulse | completion-table, top-findings | shallow | brak |
| gate | completion-table, blockers | shallow | min_completion 1.0; fail_on_blockers true |

- `completion-table`: każda zaplanowana jednostka, scenariusz i persona, kroki i wynik: ukończone, nieukończone, rezygnacja, awaria techniczna albo blokada zakresu. Zgłoszone i zweryfikowane ukończenie trzymasz osobno.
- `findings-by-frequency`: potwierdzone problemy w kolejności blokada, tarcie, dezorientacja; bez powtórzeń, z liczbą odrębnych person. Zachwyt i zaufanie zapisujesz osobno.
- `persona-differences`: istotne różnice w trasach, interpretacji i rezygnacji, bez przypisywania ich demografii ludzi.
- `quotes`: dosłowne fragmenty symulowanych dzienników, oznaczone jako takie.
- `verification-plan`: celowane, obserwowalne sprawdzenie i oczekiwany sygnał dla każdego istotnego ustalenia; podaj niedostępne dowody i ograniczenia małego ruchu. Tańszą proponowaną poprawkę można nazwać, ale raport jej nie autoryzuje.
- `journal-links`: względne linki do faktycznych dzienników i zrzutów.
- `top-findings`: najwyżej pięć najbardziej użytecznych, potwierdzonych ustaleń.
- `blockers`: momenty w produkcie, które uniemożliwiły ukończenie albo spowodowały rezygnację, bez powtórzeń. Blokady techniczne i autoryzacyjne należą do ograniczeń przebiegu, a nie do liczników produktu.
- `tool-artifacts`: szum automatyzacji wykluczony z ustaleń UX.

Zawsze ujawniasz, że to symulacja, faktyczną izolację, nieukończone jednostki i ograniczenia dowodów, nawet gdy własne sekcje nie mają na to miejsca. Dopisz tę krótką notę do wybranego raportu, zamiast ukrywać ograniczenia, żeby zmieścić się w zestawie.

```text
<run-directory>/
  config.yaml          # efektywne dane wejściowe; wklejone własne i wybrane persony oraz scenariusze
  run.json             # możliwości, izolacja, spis jednostek, status i zasoby należące do przebiegu
  report.md
  result.json          # wynik zbiorczy opisany niżej
  u01-<label>/
    journal.md
    summary.json
    screenshots/step-NN.png
```

Używasz bezpiecznych, wygenerowanych etykiet, tak żeby nazwy podane przez użytkownika nie pozwalały wyjść poza katalog. Nie zapisujesz danych logowania, ciasteczek ani tokenów dostępu w konfiguracji i dowodach; adres URL z uwierzytelnieniem zapisujesz bez tajnych wartości w zapytaniu. Przed zrzutem używasz dostarczonych danych i ekranów testowych, bez niezwiązanych prywatnych informacji. Jeśli bezpieczny zrzut jest niemożliwy, zatrzymaj tę jednostkę i zgłoś ograniczenie. Brakującego zrzutu nie zastępuje sfabrykowany link. Niepowodzenia sprzątania zapisujesz, nie ruszając niezwiązanych zasobów.

## Podsumowanie jednostki

Zachowaj te pola:

```json
{
  "completed": false,
  "steps_taken": 4,
  "gave_up_reason": "Could not find the documentation entry point.",
  "evidence_screenshot": null,
  "findings": [
    {"kind": "confusion", "moment": "I could not tell which link opened the docs.", "impact": "I stopped looking.", "step": 4}
  ],
  "quotes": ["I expected a Docs link near the top."]
}
```

`completed` to wartość logiczna dla scenariuszy i null dla eksploracji. `steps_taken` to nieujemna liczba całkowita w granicach budżetu. `gave_up_reason` i `evidence_screenshot` to tekst albo null; ścieżki zrzutów muszą prowadzić do miejsca wewnątrz katalogu dowodów jednostki. `kind` to blocker, friction, confusion, delight albo trust; każde ustalenie ma moment, wpływ i krok dowodu, jeśli jest dostępny. Cytaty muszą zgadzać się z tekstem dziennika. Ukończony scenariusz wymaga dowodu, który da się obejrzeć; samo zgłoszenie wykonawcy nie ustawia wyniku zweryfikowanego. Awarię techniczną albo blokadę zakresu zapisujesz osobno w `run.json`.

## Synteza i wynik zbiorczy

Prowadzisz jeden wiersz weryfikacji na zaplanowaną jednostkę, z polami `label`, `scenario` (identyfikator albo null), `claimed` (wartość logiczna albo null), `verified` (wartość logiczna albo null) i objaśniającym `note`. Etykiety nieznane, brakujące, zdublowane albo niezgodne to błędy wyniku, a nie udane dodatkowe jednostki. `verified: true` wymaga, żeby koordynator obejrzał widoczny warunek ukończenia. Eksploracja używa null. Dla nieukończonych jednostek scenariusza używasz false i zachowujesz powód; nigdy nie usuwasz ich z mianownika.

Zachowaj pola syntezy `verified` (tablica wierszy), `blockers` (teksty blokad produktu bez powtórzeń), `top_findings` (teksty) i `verification_plan` (obiekty z `finding`, `check`, `expected_signal`). Zapisz je razem z polami zbiorczymi w `result.json`:

- `finished`: jednostki, w których zbieranie użytecznego podsumowania i dowodów zakończyło się normalnie, łącznie z prawdziwą rezygnacją; bez jednostek z awarią techniczną albo blokadą zakresu.
- `expected`: każda zaplanowana jednostka.
- `perScenario`: obiekt z kluczami będącymi identyfikatorami scenariuszy, każdy z liczbami całkowitymi `total` i `verified`.
- `completionRate`: wszystkie zweryfikowane ukończenia scenariuszy / wszystkie zaplanowane jednostki scenariuszy; null dla eksploracji.
- `gate`: null, gdy bramki nie zamówiono; w przeciwnym razie `{pass, completionRate, min, blockers}`.
- `report`: faktyczna ścieżka raportu.
- `topFindings` i `verificationPlan`: odpowiednie tablice syntezy, z zachowaniem tych nazw pól zbiorczych.
- `limitations`: jawne luki w możliwościach, izolacji, zakresie i dowodach.

Bramkę liczysz ze zweryfikowanych wierszy, a nie ze zgłoszeń wykonawców. PASS wymaga czytelnego, ukończonego raportu, pełnej weryfikacji koordynatora, braku nierozwiązanych błędów możliwości, izolacji i wyniku, braku jednostek z awarią techniczną albo blokadą zakresu, completionRate >= min_completion oraz albo fail_on_blockers=false, albo zera blokad produktu. Prawdziwa rezygnacja persony to oceniony wynik i może przejść przy celowo niższym progu; brakujący dowód takim wynikiem nie jest. Izolacja przeglądarki musi spełniać wymagania zamówionego przebiegu. Ujawnioną symulację uprzedzoną można oceniać tylko wtedy, gdy czysty kontekst pierwszego wrażenia nie był wymagany.

Gdy blokada następuje przed uruchomieniem, zachowaj ustalone zaplanowane jednostki i krótki raport wyjaśniający blokadę; jeśli samo wejście jest niepoprawne, zwróć błąd walidacji zamiast wymyślać przebieg albo metrykę. Dla poprawnie zamówionej bramki wypisz dokładnie jedną linię maszynową, obok zwykłych ustaleń czytelnych dla człowieka:

```text
ROLEPLAY_RESULT: PASS|FAIL completion=<verified>/<total> blockers=<n> report=<path>
```

Podstaw dokładnie PASS albo FAIL, liczby całkowite i faktyczną ścieżkę raportu. `blockers` liczy tylko blokady produktu: FAIL z blockers=0 może oznaczać brak możliwości albo dowodów, co raport musi wyjaśnić. Bez scenariuszy albo bez raportu nigdy nie emitujesz PASS. Dla zwykłego przebiegu badawczego nie emitujesz linii bramki.
