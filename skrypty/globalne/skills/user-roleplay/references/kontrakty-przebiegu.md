# Kontrakty przebiegu

Przeczytaj przed ustaleniem przebiegu i przed syntezą. To kształt danych (zwykły JSON i YAML), nie program do uruchomienia.

## Wejście

Flagi: `--personas=<lista>|all`, `--count`, `--explore` albo `--scenario=<plik.yaml>`, `--pitch="…"`, `--output=ux-report|quick-pulse|gate`, `--steps`, `--lang`. Pierwszeństwo: prośba użytkownika > konfiguracja > domyślne. Nieznaną flagę albo pole, które zmienia przebieg, wyjaśniasz pytaniem, nie pomijasz.

Domyślnie: persony pierwszy-raz, niecierpliwy-zaawansowany, ostrozny-senior (`all` – wszystkie sześć), 1 kopia, eksploracja (gdy nie ma scenariuszy), 40 kroków na eksplorację i 30 na scenariusz, wynik ux-report, język rozmowy. Motywacja eksploracji: ktoś polecił tę aplikację; sprawdź, co robi i czy pasuje do tej persony.

Jednostki = persony × kopie × scenariusze (przy eksploracji: persony × kopie). Najwyżej 50; powyżej 10 pytasz o zgodę na koszt, chyba że użytkownik zamówił tyle wprost. Nazwy person i identyfikatory scenariuszy są unikalne.

```yaml
target: {type: url, url: http://localhost:4321, pitch: Dokumentacja komponentów UI.}
personas:
  use: [pierwszy-raz, ostrozny-senior]
  custom:            # własna persona: te same sekcje co gotowe
    - name: zabiegany-rodzic
      spec: "Tożsamość… ## Przeglądanie ## Znajomość konwencji ## Decyzje ## Frustracja ## Cel emocjonalny"
explore: {motivation: "…"}   # albo scenarios: (nie oba)
scenarios:
  - id: find-button-docs
    goal: Znajdź dokumentację przycisku.
    motivation: Oceniasz ten system dla zespołu.
    completion: Strona widocznie opisuje warianty przycisku.   # warunek widoczny na ekranie, nie z kodu
allowed: "co wolno klikać i zmieniać w tym przebiegu"
limits: {steps: 40}
output: ux-report
lang: pl
```

Cel to adres HTTP(S) otwarty w przeglądarce, nie folder ze źródłami. Brakujący opis bierzesz z widocznego tytułu strony albo pytasz.

## Wyniki

| Zestaw | Sekcje |
| --- | --- |
| ux-report (domyślny) | tabela przebiegu, ustalenia od najczęstszych, różnice między personami, cytaty, plan sprawdzenia, wykluczony szum narzędzia, ograniczenia, dzienniki |
| quick-pulse | tabela przebiegu, najwyżej 5 najważniejszych ustaleń, ograniczenia |
| gate | tabela przebiegu, blokady, ograniczenia; wymaga scenariuszy |

- Tabela przebiegu: każda zaplanowana jednostka, kroki i wynik (ukończone, nieukończone, rezygnacja, awaria techniczna, blokada zakresu); ukończenie zgłoszone osobno od sprawdzonego przez Ciebie na zrzucie.
- Ustalenia: tylko potwierdzone, bez powtórzeń, kolejno blokada, tarcie, dezorientacja, z liczbą person; zachwyt i zaufanie osobno.
- Różnice między personami: trasy, rozumienie, rezygnacje – bez wniosków o prawdziwych grupach ludzi.
- Cytaty: dosłownie z dzienników, oznaczone jako symulowane.
- Plan sprawdzenia: dla każdego ważnego ustalenia obserwowalne sprawdzenie i oczekiwany sygnał; nie jest zgodą na poprawkę.
- Ograniczenia: zawsze, w każdym zestawie – że to symulacja, jaka była izolacja, nieukończone jednostki, brakujące dowody.

```text
<katalog-przebiegu>/
  config.yaml   # dane wejściowe z tekstami person i scenariuszy
  run.json      # możliwości, izolacja, jednostki, status
  report.md
  result.json
  u01-<etykieta>/journal.md, summary.json, screenshots/step-NN.png
```

Etykiety generujesz sam (bez `/` i `..` z nazw użytkownika). W plikach nie ma haseł, ciasteczek ani tokenów; zrzut tylko z danymi testowymi – gdy nie da się zrobić bezpiecznego, zatrzymaj jednostkę i zapisz to. Brakującego zrzutu nie zastępujesz linkiem.

## summary.json jednostki

```json
{"completed": false, "steps_taken": 4, "gave_up_reason": "Nie znalazłem wejścia do dokumentacji.",
 "evidence_screenshot": null,
 "findings": [{"kind": "confusion", "moment": "…", "impact": "…", "step": 4}],
 "quotes": ["Spodziewałem się linku Docs u góry."]}
```

`completed`: tak/nie dla scenariusza, null dla eksploracji. `kind`: blocker, friction, confusion, delight, trust. Cytaty zgadzają się z dziennikiem. Awaria techniczna i blokada zakresu idą do `run.json`, nie do ustaleń.

## result.json

```json
{"finished": 3, "expected": 3, "perScenario": {"find-button-docs": {"total": 3, "verified": 2}},
 "completionRate": 0.67, "gate": null, "report": "report.md",
 "verified": [{"label": "u01-pierwszy-raz", "scenario": "find-button-docs", "claimed": true, "verified": true, "note": "zrzut 12 obejrzany"}],
 "blockers": [], "topFindings": ["…"],
 "verificationPlan": [{"finding": "…", "check": "…", "expected_signal": "…"}],
 "limitations": ["…"]}
```

Jeden wiersz `verified` na każdą zaplanowaną jednostkę; `verified: true` tylko po obejrzeniu warunku ukończenia przez Ciebie. Przy eksploracji `claimed`, `verified` i `completionRate` to null, a `perScenario` jest puste. `finished` liczy jednostki zakończone normalnie, także rezygnacją, bez awarii i blokad zakresu. `completionRate` = sprawdzone ukończenia / wszystkie zaplanowane jednostki scenariuszy (nieukończone zostają w mianowniku).

## Bramka

Tylko ze scenariuszami (z eksploracją – odrzuć). Domyślnie `min_completion: 1.0`, `fail_on_blockers: true`. PASS, gdy jednocześnie: raport gotowy, każda jednostka sprawdzona przez Ciebie, brak awarii technicznych, blokad zakresu i luk w izolacji, `completionRate >= min_completion`, a przy `fail_on_blockers` zero blokad produktu. Inaczej FAIL – raport mówi dlaczego. `gate` w result.json: `{pass, completionRate, min, blockers}`. Jedna linia, tylko przy zamówionej bramce:

```text
ROLEPLAY_RESULT: PASS|FAIL completion=<sprawdzone>/<wszystkie> blockers=<n> report=<ścieżka>
```
