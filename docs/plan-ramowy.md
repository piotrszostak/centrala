# Plan ramowy centrali

Stan na 2026-12-13. Szczegóły i powody: `docs/decyzje.md`; bieżący krok: `HANDOVER.md`; spis plików: `KATALOG.md`.

## Po co jest centrala

Jedno miejsce, z którego każdy projekt pracy z Claude Code dostaje ten sam komplet: zasady pracy (`CLAUDE.md`), skille, blokadę gita, bramkę przed commitem i ustawienia wybranego poziomu wpływu Claude'a na komputer. Centrala jest źródłem prawdy; projekty są samowystarczalne (komplet leży w projekcie), a centrala je zakłada, porównuje i aktualizuje.

Dla kogo: przede wszystkim dla autora (wiele projektów na jednym komputerze), w drugiej kolejności dla innych osób po publikacji na GitHubie (licencja MIT, krótka wersja zasad).

## Zasady przewodnie

1. **Egzekwują ustawienia, nie słowa.** Bezpieczeństwo daje `settings.json`, sandbox, kontener i hooki; `CLAUDE.md` tylko opisuje styl pracy.
2. **Izolacja polecana, nie obowiązkowa.** Cztery poziomy (izolacja, pytania, swobodnie, kontener), bez domyślnego; przewodnik poleca jeden z powodem.
3. **Pliki są prawdą.** Edytor nie ma własnej bazy; czyta pliki projektów, wzoru i `~/.claude` przy każdym widoku.
4. **Ruch w obie strony.** Wzór → projekty („Aktualizuj”), projekty i `~/.claude` → centrala („Przejmij”, „Scal do wzoru”, propozycje z `.claude/do-centrali/`).
5. **Człowiek klika, agent przygotowuje.** Zmiany ustawień, push i logowania robi użytkownik; agent sprawdza wszystko, co się da, na projektach próbnych.
6. **Tylko otwarte oprogramowanie,** bez płatnych usług.

## Części

| Część | Rola | Stan |
| --- | --- | --- |
| `./zaloz-projekt` + przewodnik poziomów | zakłada nowy albo dopasowuje istniejący projekt | działa |
| Formularz startu | wybór praktyk i prompt dla agenta w projekcie | działa, uproszczony 2026-12-10 |
| Wzór (`wzor/`) | zasady, 3 skille obsługi, hooki, bramka, zaślepki | działa |
| Ogólne (`skrypty/globalne/`) | 16 skilli i zasady dla `~/.claude`, w dwóch wersjach | działa |
| `./zabezpiecz-projekt` | zmiana poziomu w obie strony | działa |
| `./claude-w-kontenerze` | poziom 4 w Podmanie | działa; rozmowy z modelem nie sprawdzono (wymaga logowania) |
| `./aktualizuj-projekt` + `/aktualizuj-projekt` | nanoszenie zmian wzoru na projekt | działa |
| Edytor (`./edytor`) | „Do zrobienia” w trzech krokach, macierze skilli, zasad, uprawnień, poziomy, audyt poziomu | działa; najwięcej bieżącej pracy |
| `/post-mortem` | wnioski z sesji projektów zbierane w centrali | działa |

## Etapy

1. **Fundament (zrobione, 29.11–01.12):** wzór zamiast paczki w `~/.claude`, izolacja w ustawieniach projektu, blokada gita, bramka, `/sprawdz-izolacje` (26 z 26), formularz startu.
2. **Wiele projektów (zrobione, 05.12–10.12):** edytor z kolumnami projektów i ogólnych, poziomy wpływu zamiast „izolacja tak/nie”, kontener, aktualizacja projektów z edytora.
3. **Obieg zwrotny (zrobione, 12.12–13.12):** nazwa „centrala”, propozycje z projektów, „Scal do wzoru”, „Wgraj do projektu”, audyt poziomu z rozmów, edytor na telefonie.
4. **Domknięcie w prawdziwych projektach (teraz):** użytkownik klika zaległe przyciski w edytorze, agent sprawdza wynik w projektach; poprawki tego, co wyjdzie przy prawdziwym użyciu (np. werdykt audytu dla dlad).
5. **Publikacja (następny):** decyzje o e-mailu w historii, `osobiste/CLAUDE.md` w repozytorium publicznym, `claude-export`, README dla obcej osoby; sprawdzenie zakładania projektu „oczami obcego”.
6. **Utrzymanie (stale):** przegląd zasad i skilli według użycia, `/post-mortem` co jakiś czas, sprzątanie starych worktree i nazw „starter” (poza miejscami zgodności).

## Otwarte sprawy

- Progi audytu poziomu to założenia (`skrypty/edytor/audyt.py`); dlad wychodzi „w porządku” mimo 27 zgód.
- `uprawnienia._format` przepisuje wcięcia innych linii `settings.json` przy dodaniu wyjątku.
- Niesprawdzone: prawdziwy schowek („Kopiuj zlecenie”), „ogranicz ruch” w szufladzie, audyt projektu z kontenerem, rozmowa w kontenerze.
- Dymek „Commit …” zasłania przyciski w oknie poziomu.
- `/aktualizuj-projekt` dla projektów ze starym plikiem `starter-wersja`.

## Czego centrala nie robi

- Nie instaluje niczego w `~/.claude` poza ogólnymi skillami i zasadami (przez `./wgraj-ogolne` albo edytor).
- Nie zmienia ustawień projektów za plecami użytkownika: każda zmiana to przycisk w edytorze albo skrypt w terminalu, z commitem w projekcie.
- Nie wysyła niczego na serwer (push robi użytkownik).
- Nie jest pełną izolacją bezpieczeństwa: blokada gita chroni przed pomyłką, nie przed uporem; pełną granicę daje dopiero kontener albo maszyna wirtualna.
