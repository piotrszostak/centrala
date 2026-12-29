# Plan ramowy centrali

Stan na 2026-12-29. Szczegóły i powody: `docs/decyzje.md`; bieżący krok: `HANDOVER.md`; spis plików: `KATALOG.md`.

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
| Ogólne (`skrypty/globalne/`) | skille ogólne (spis w `KATALOG.md`) i zasady dla `~/.claude`, w dwóch wersjach | działa |
| `./zabezpiecz-projekt` | zmiana poziomu w obie strony | działa |
| `./claude-w-kontenerze` | poziom 4 w Podmanie | działa; rozmowy z modelem nie sprawdzono (wymaga logowania) |
| `./aktualizuj-projekt` + `/aktualizuj-projekt` | nanoszenie zmian wzoru na projekt | działa |
| Edytor (`./edytor`) | „Do zrobienia” w trzech krokach, macierze skilli, zasad, uprawnień, poziomy, audyt poziomu | działa; najwięcej bieżącej pracy |
| `/post-mortem` | wnioski z sesji projektów zbierane w centrali | działa |
| `./przenies` | wysyła projekty i zasady na drugi komputer przez SSH | zbudowane; na prawdziwym laptopie niesprawdzone |

## Etapy

1. **Fundament (zrobione, 29.11–01.12):** wzór zamiast paczki w `~/.claude`, izolacja w ustawieniach projektu, blokada gita, bramka, `/sprawdz-izolacje` (26 z 26), formularz startu.
2. **Wiele projektów (zrobione, 05.12–10.12):** edytor z kolumnami projektów i ogólnych, poziomy wpływu zamiast „izolacja tak/nie”, kontener, aktualizacja projektów z edytora.
3. **Obieg zwrotny (zrobione, 12.12–13.12):** nazwa „centrala”, propozycje z projektów, „Scal do wzoru”, „Wgraj do projektu”, audyt poziomu z rozmów, edytor na telefonie.
4. **Domknięcie w prawdziwych projektach (teraz):** poprawki tego, co wychodzi przy prawdziwym użyciu, i projekty na obecnej wersji centrali. Kroki:
   - zrobiony: wszystkie projekty (przepisy, portfolio, launcher, mindme, dlad, migracja, budzet, globtroter, wycisk) mają wzór z `cac44d5`; izolacja globtrotera sprawdzona 2026-12-29 (30 z 31, nic do poprawki);
   - zrobiony: pomiar zużycia po zmianach zasad (`docs/decyzje.md`, 2026-12-27) i składu startu sesji (2026-12-28);
   - zrobiony: skrócenie startu sesji – z pięciu projektów usunięte zasady powtórzone w `~/.claude/CLAUDE.md` (`docs/decyzje.md`, 2026-12-28);
   - odłożony przez użytkownika: pierwsze użycie `./przenies` na laptopie, na razie niepotrzebne (konfiguracja SSH według `docs/drugi-komputer.md`);
   - zrobiony: propozycje ustawień tylko dla projektu w osobnym folderze `.claude/do-projektu/`;
   - zrobiony: jedenaście z trzynastu propozycji do centrali z przeglądów sesji 2026-12-29 (`docs/decyzje.md`, 2026-12-29);
   - czeka na użytkownika: rozesłanie tych zmian do `~/.claude`, potem usunięcie przejętych propozycji z projektów i wpis `done` w ich rejestrach;
   - czeka na użytkownika (podłączony telefon): hook, który zatrzymuje złożone komendy adb (propozycja `adb-w-sandboksie` z launchera), i próba obrotu ekranu z `/na-telefonie`;
   - czeka na użytkownika (decyzja o uprawnieniach): zmiana modelu bez pytania o zgodę (propozycja `zgoda-na-zmiane-modelu` z wycisku).
5. **Publikacja (zrobione, 13.12–27.12):** `README.md` z resztą w `docs/`, próba na świeżym klonie, `/symulacja-uzytkownikow`, push i sprawdzenie README na GitHubie.
6. **Utrzymanie (stale):** przegląd zasad i skilli według użycia, `/post-mortem` co jakiś czas, sprzątanie starych worktree i nazw „starter” (poza miejscami zgodności).

## Otwarte sprawy

- Wtyczka Claude Code dla skilli ogólnych: próba zrobiona 2026-12-16, zostaje kopiowanie przez `./wgraj-ogolne` (decyzja „Wtyczka Claude Code dla skilli ogólnych”); wrócić tylko przy publikacji wtyczki dla innych.
- Progi audytu poziomu to założenia (`skrypty/edytor/audyt.py`).
- Przepisy i budzet nie mają zapisanego poziomu (`.claude/poziom`).
- Audyt projektu z kontenerem sprawdzony 2026-12-16 na projekcie próbnym: werdykt i naprawa (`./zabezpiecz-projekt` na izolację) działają; świeży projekt (mniej niż 10 własnych commitów) dostaje teraz „za mało danych” zamiast „za ciasny”.
- Niesprawdzone: prawdziwy schowek („Kopiuj zlecenie”; panel podglądu nie daje schowka, zapasowe zaznaczenie z „Ctrl+C” działa), „ogranicz ruch” w szufladzie (reguła CSS jest, ustawienie systemu tylko na prawdziwym urządzeniu), rozmowa w kontenerze.

## Czego centrala nie robi

- Nie instaluje niczego w `~/.claude` poza ogólnymi skillami i zasadami (przez `./wgraj-ogolne` albo edytor).
- Nie zmienia ustawień projektów za plecami użytkownika: każda zmiana to przycisk w edytorze albo skrypt w terminalu, z commitem w projekcie.
- Nie wysyła niczego na serwer (push robi użytkownik).
- Nie jest pełną izolacją bezpieczeństwa: blokada gita chroni przed pomyłką, nie przed uporem; pełną granicę daje dopiero kontener albo maszyna wirtualna.
