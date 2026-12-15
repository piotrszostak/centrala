# Sprzątanie `~/.claude` po dawnej paczce `/instaluj`

> **Archiwum.** Dotyczy tylko osób, które przed centralą wgrały do `~/.claude` dawną paczkę `/instaluj`. Nowa instalacja według README tego nie potrzebuje.

**Dlaczego:** dawna paczka kopiowała skille, hooki i zasady do `~/.claude`, czyli do wszystkich projektów naraz. Od 2026-11-30 ogólne skille centrali też są w `~/.claude/skills` (kopiuje je `./wgraj-ogolne`), ale hooki i zasady pracy są w projektach. Gdy zostawisz stare hooki, każdy (automat uruchamiany przy narzędziu, np. blokada gita) działa dwa razy, a stare zasady z `~/.claude/CLAUDE.md` mieszają się z zasadami projektu.

Te kroki wykonujesz sam, w terminalu i w edytorze. Agent nie robi tego za Ciebie, bo zmienia to konfigurację wszystkich Twoich projektów.

## 1. Kopia zapasowa

Jedna komenda pakuje wszystko, czego dotyczą dalsze kroki, do pliku z dzisiejszą datą w katalogu domowym:

```bash
tar --ignore-failed-read -czf ~/claude-kopia-$(date +%F).tar.gz -C ~ .claude/skills .claude/hooks .claude/settings.json .claude/CLAUDE.md .claude/MOJA-KONFIGURACJA.md
```

Ostrzeżenie `Cannot stat: No such file or directory` („nie można odczytać: nie ma takiego pliku”) znaczy tylko, że danej rzeczy nie masz.

## 2. Co zrobić z poszczególnymi rzeczami

| Co | Co zrobić | Dlaczego |
|---|---|---|
| Skille z paczki w `~/.claude/skills/` | Zastąpić aktualnymi: `./wgraj-ogolne` (stare wersje odłoży do `~/.claude/skille-poprzednie/`); `nowy-projekt` usunąć | Ogólne skille centrali żyją w `~/.claude/skills`; `nowy-projekt` jest tylko w projektach |
| Hooki `~/.claude/hooks/blokada-gita.js` i `formatuj.js` | Usunąć | Centrala ma blokadę gita w `.claude/hooks/` projektu, a formatowania po edycji już nie używa |
| Wpisy `hooks` w `~/.claude/settings.json` | Usunąć ręcznie (krok 4) | Bez plików hooków dawałyby błędy, z plikami działałyby podwójnie |
| Zasady w `~/.claude/CLAUDE.md` | Zastąpić wersją z centrali: `./wgraj-ogolne`, wybór 1 (krótka) albo 2 (pełna, autora centrali) – krok 5 | Zasady paczki są w `CLAUDE.md` każdego projektu. Obie wersje centrali mówią, co przy sprzeczności z projektem: krótka – wygrywa projekt, pełna – agent pyta kartą; stare zasady paczki tego nie mówią i mieszałyby się z wyborami z formularza startu |
| Własne zasady w `~/.claude/CLAUDE.md` (spoza paczki) | Przenieść do `wzor/CLAUDE.md` centrali albo do `CLAUDE.md` konkretnego projektu | Wtedy trafią tylko tam, gdzie mają działać |
| Własne skille w `~/.claude/skills/` | Zostają albo trafiają do `skrypty/globalne/skills/` centrali | Wtedy `./wgraj-ogolne` przeniesie je na inny komputer |
| `~/.claude/MOJA-KONFIGURACJA.md` | Zastąpić wersją `skrypty/globalne/MOJA-KONFIGURACJA.md` (krok 5) | Opisuje globalną instalację, której już nie ma |
| `attribution` w `settings.json` | Może zostać | Tylko wyłącza podpis Claude w commitach, niczego nie dubluje |
| Dane logowania, `projects/` (rozmowy i pamięć), `plugins/`, sesje i historia, `~/.claude.json`, pozostałe klucze `settings.json` | Nie ruszać | To Twoje konto, rozmowy i ustawienia aplikacji, a nie paczka |

## 3. Usuwanie skilli i hooków

Najpierw zobacz, co masz. Jeśli przy instalacji skille dostały inne nazwy (np. po tłumaczeniu), popraw nazwy w następnej komendzie:

```bash
ls ~/.claude/skills ~/.claude/hooks
```

Skille: aktualne wersje z centrali (w folderze centrali; na pytanie o zasady ogólne naciśnij Enter, zasady są w kroku 5), potem stary `nowy-projekt` (zapyta o potwierdzenie):

```bash
./wgraj-ogolne
```

```bash
rm -rI ~/.claude/skills/nowy-projekt
```

Hooki z paczki:

```bash
rm -i ~/.claude/hooks/blokada-gita.js ~/.claude/hooks/formatuj.js
```

## 4. `settings.json` – ręcznie, w edytorze

Otwórz `~/.claude/settings.json` i usuń w `hooks` wpis z `blokada-gita.js` (w `PreToolUse`) oraz wpis z `formatuj.js` (w `PostToolUse`). Jeśli po tym `PreToolUse`, `PostToolUse` albo całe `hooks` zostaną puste, usuń też te klucze. Pozostałych kluczy nie ruszaj. Pamiętaj o przecinkach między kluczami. Potem sprawdź, czy plik jest poprawnym JSON-em:

```bash
python3 -m json.tool ~/.claude/settings.json > /dev/null && echo "settings.json OK"
```

## 5. `CLAUDE.md` i mapa – ręcznie, w edytorze

W `~/.claude/CLAUDE.md` przenieś własne zasady w wybrane miejsce. Potem wgraj zasady z centrali (w folderze centrali; wybierz 1 – krótka albo 2 – pełna, autora centrali; obecny plik skrypt odłoży do `~/.claude/skille-poprzednie/`):

```bash
./wgraj-ogolne
```

Mapę konfiguracji zastąp wersją z centrali (stary plik zostaje obok z datą):

```bash
bash -c 'cp -n ~/.claude/MOJA-KONFIGURACJA.md ~/.claude/MOJA-KONFIGURACJA.md.kopia-$(date +%F); cp skrypty/globalne/MOJA-KONFIGURACJA.md ~/.claude/MOJA-KONFIGURACJA.md'
```

## 6. Sprawdzenie w nowej sesji

Uruchom Claude Code w pustym folderze, który nie pochodzi z centrali, i wpisz `/`. Na liście są ogólne skille (np. `/wypytaj`, `/naprawa`), każdy raz, bez `/nowy-projekt`. W projekcie założonym przez `./zaloz-projekt` dochodzą `/nowy-projekt`, `/aktualizuj-projekt` i `/sprawdz-izolacje`.

Coś poszło nie tak? Rozpakuj kopię: `tar -xzf ~/claude-kopia-RRRR-MM-DD.tar.gz -C ~`.

