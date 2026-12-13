# Poziomy wpływu Claude'a na komputer

Poziom wybierasz przy zakładaniu projektu. Skrypt zadaje cztery krótkie pytania (skąd kod, czy Claude potrzebuje rzeczy spoza folderu, czy są sekrety, aplikacja czy terminal), poleca poziom z powodem i pokazuje wszystkie cztery; `?numer` wypisuje zalety, wady i ograniczenia. Domyślnego nie ma, trzeba wpisać numer.

| Poziom | Co Claude może | Koszt |
| ------ | -------------- | ----- |
| 1. Izolacja | tylko folder projektu; komendy w sandboxie | wyjątki trzeba dopisywać; restart i `/sprawdz-izolacje` |
| 2. Projekt i pytania | cały komputer, ale o komendy i zapisy pyta | dużo okien zgody |
| 3. Swobodnie | cały komputer, bez pytań (tryb auto; plik projektu go nie włączy, robisz to w Claude Code) | może zmienić pliki poza projektem |
| 4. Kontener | tylko folder projektu, w kontenerze Podmana, bez pytań (`./claude-w-kontenerze`) | tylko terminal; narzędzia muszą być w obrazie; osobne logowanie |

Na każdym poziomie działa blokada gita i bramka przed commitem. W kontenerze zasady i skille ogólne są podpięte tylko do odczytu, z centrali (wersja krótka albo pełna) albo z `~/.claude` (o to też pyta skrypt), a skrypt kontenera, ustawienia, hooki i bramka są tam tylko do odczytu.

## Izolacja

Claude w projekcie czyta i zapisuje tylko jego pliki. Narzędzia plikowe odmawiają dostępu poza projekt, a polecenia powłoki działają w sandboxie (osobnym, ograniczonym środowisku), który nie widzi katalogu domowego. Narzędzia do budowania działają w kontenerze Podmana bez dostępu do sieci.

Claude dalej edytuje, testuje, commituje, łączy się z rejestrami pakietów (npm, PyPI, crates.io, GitHub) i używa przeglądarki w aplikacji. Nie może: czytać ani pisać poza projektem, uruchamiać komend poza sandboxem (poza kilkoma domyślnymi wyjątkami, zob. [ograniczenia](ograniczenia.md)), używać Twojego panelu terminala, Chrome'a ani pulpitu, przenosić sesji do innego folderu ani włączyć trybu bez pytań. Nowa sesja, zadanie cykliczne i wiadomość do innej sesji wymagają Twojej zgody. Po założeniu: restart Claude Code w projekcie i `/sprawdz-izolacje`.

## Zmiana poziomu i same uprawnienia: `./zabezpiecz-projekt`

`./zabezpiecz-projekt <ścieżka>` w terminalu, w folderze centrali, nakłada na projekt (także założony inaczej niż z centrali) samą warstwę uprawnień, bez zasad i skilli centrali, z tym samym przewodnikiem po poziomach. Wymaga gita bez niezacommitowanych zmian.

Zmienia poziom w obie strony: zejście z izolacji zdejmuje sandbox i jego wpisy, a dodatki projektu (`env`, hooki, własne wpisy) zostają; stary plik ustawień leży obok. Zejście z kontenera usuwa jego pliki (`./claude-w-kontenerze`, `.claude/kontener/`); poprzednia wersja jest w gicie, a pliki spoza gita zostają obok jako kopie `*.przed-zabezpieczeniem`. Powrót na kontener kładzie je od nowa. Istniejące ustawienia projektu zostają, a poluzowania skrypt usuwa i wymienia.

To samo robi plakietka poziomu w [edytorze](edytor.md).
