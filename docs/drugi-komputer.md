# Centrala na drugim komputerze

Ta sama praca na dwóch komputerach z Linuksem: centrala i projekty leżą na obu w tych samych miejscach (`~/sandbox/centrala`, `~/sandbox/<projekt>`), a łączy je git przez GitHuba. Wysyłasz (`push`) i pobierasz (`pull`) Ty; Claude tego nie robi.

Są dwie drogi:

- **Oba komputery w tej samej sieci domowej** – jedna komenda `./przenies` wysyła wszystko naraz: projekty z historią gita, notatki, zależności, zasady i skille. Opis: [Przenoszenie jedną komendą](#przenoszenie-jedną-komendą-przenies).
- **Komputery daleko od siebie albo tylko jeden projekt** – GitHub i paczka z notatkami: części „Raz” i „Za każdym razem”.

## Przenoszenie jedną komendą (`./przenies`)

Uruchamiasz ją na komputerze, **z którego** wysyłasz. Drugi musi być włączony, a SSH przygotowane (niżej, „SSH między komputerami”). `laptop` to nazwa z `~/.ssh/config`.

1. Na obu komputerach skończ sesje Claude Code i zamknij edytor.
2. Uruchom:
   ```bash
   ~/sandbox/centrala/przenies laptop
   ```
3. Zobaczysz „Próba: … → …. Na razie nic nie zostało zmienione.” i listy: co zostanie wysłane, co pominięte i dlaczego, czego nie ma w gicie, a zostanie podmienione.
4. Zgadza się? Wpisz `tak`. Każda inna odpowiedź kończy bez zmian.
5. Na końcu zobaczysz „Wysłane.” i – gdy na drugim komputerze brakuje programów – gotową komendę `sudo pacman -S …` do uruchomienia tam.

Co warto wiedzieć:

- **Pominięty projekt** ma na drugim komputerze commity albo niezacommitowane zmiany, których tutaj nie ma. Skrypt go nie rusza. Wyślij je tam (commit, `git push`), pobierz tutaj (`git pull`) i uruchom skrypt jeszcze raz.
- **Kopia:** zastąpione i usunięte pliki leżą na drugim komputerze w `~/sandbox-kopia/<data>/`, w tych samych podfolderach. Zostają trzy ostatnie kopie.
- **Projekt, który jest tylko na drugim komputerze**, zostaje nietknięty.
- **`~/.claude/settings.json`** skrypt tylko porównuje (nazwy ustawień, bez wartości). Logowania i historii rozmów nie przenosi.
- Submoduł gita bez widocznych zmian (`git status` go nie pokazuje) skrypt uznaje za taki sam, nawet gdy ma tam własną, nieużywaną gałąź.
- Przerwane kopiowanie (Ctrl+C, zerwana sieć) kończysz, uruchamiając skrypt jeszcze raz.

### SSH między komputerami

SSH to logowanie z terminala jednego komputera na drugi. Robisz to raz. Zostaje włączone na stałe, ale wpuszcza tylko Twój klucz i tylko z sieci domowej. Klucz to para plików: prywatny (`id_ed25519`) nie opuszcza komputera, publiczny (`id_ed25519.pub`) wgrywasz na drugi.

Kroki są dla kierunku: ten komputer → laptop. Żeby wysyłać też z powrotem, powtórz je z zamienionymi rolami.

**Na laptopie (tym, który odbiera):**

1. Zainstaluj SSH, `rsync` i zaporę:
   ```bash
   sudo pacman -S --needed openssh rsync ufw
   ```
2. Sprawdź adres laptopa i sieci domowej:
   ```bash
   ip -4 route
   ```
   Szukaj wiersza jak `192.168.1.0/24 dev wlan0 … src 192.168.1.23`: pierwsze to adres sieci, po `src` adres laptopa. Niżej wstaw swoje.
3. Wpuść SSH tylko z sieci domowej:
   ```bash
   sudo ufw allow from 192.168.1.0/24 to any port 22 proto tcp
   ```
4. Używasz KDE Connect albo Syncthing? Zapora by je odcięła, więc wpuść je z sieci domowej (tylko te, których używasz):
   ```bash
   sudo ufw allow from 192.168.1.0/24 to any port 1714:1764 proto tcp
   ```
   ```bash
   sudo ufw allow from 192.168.1.0/24 to any port 1714:1764 proto udp
   ```
   ```bash
   sudo ufw allow from 192.168.1.0/24 to any port 22000
   ```
   ```bash
   sudo ufw allow from 192.168.1.0/24 to any port 21027 proto udp
   ```
5. Włącz zaporę (teraz i przy każdym starcie):
   ```bash
   sudo ufw enable
   ```
   ```bash
   sudo systemctl enable --now ufw
   ```
6. Włącz SSH:
   ```bash
   sudo systemctl enable --now sshd
   ```

**Na tym komputerze (tym, który wysyła):**

7. Sprawdź, czy masz klucz:
   ```bash
   ls ~/.ssh/id_ed25519.pub
   ```
   Gdy zobaczysz „No such file or directory” (nie ma takiego pliku), utwórz go:
   ```bash
   ssh-keygen -t ed25519
   ```
8. Wgraj klucz na laptop (nazwa użytkownika i adres laptopa z kroku 2). Przy pierwszym połączeniu wpisz `yes`, potem hasło użytkownika laptopa – ostatni raz:
   ```bash
   ssh-copy-id -i ~/.ssh/id_ed25519.pub ps@192.168.1.23
   ```
9. Dopisz do pliku `~/.ssh/config` (utwórz go, gdy go nie ma):
   ```
   Host laptop
       HostName 192.168.1.23
       User ps
   ```
   Adres może się zmienić po restarcie routera; w routerze możesz go przypisać na stałe.
10. Sprawdź, czy wchodzisz bez hasła. Zobaczysz nazwę laptopa:
    ```bash
    ssh laptop hostname
    ```
    Nie przechodź dalej, dopóki to nie działa.

**Na laptopie – wyłączenie logowania hasłem:**

11. Zapisz ustawienie:
    ```bash
    printf 'PasswordAuthentication no\nKbdInteractiveAuthentication no\nPermitRootLogin no\n' | sudo tee /etc/ssh/sshd_config.d/10-tylko-klucz.conf
    ```
12. Sprawdź je (brak komunikatu znaczy, że jest poprawne) i wczytaj:
    ```bash
    sudo sshd -t
    ```
    ```bash
    sudo systemctl reload sshd
    ```

**Na tym komputerze – sprawdzenie:**

13. Próba bez klucza ma się nie udać. Zobaczysz „Permission denied (publickey)” (odmowa, przyjmowany jest tylko klucz):
    ```bash
    ssh -o PubkeyAuthentication=no laptop
    ```

## Co przenosi git, a co zostaje na komputerze

| Przenosi git | Zostaje na każdym komputerze osobno |
| ------------ | ----------------------------------- |
| centrala: skrypty, wzór, zasady i skille ogólne, decyzje | **notatki przekazania `HANDOVER.md`** (centrali i projektów) – celowo poza gitem, bo repozytoria są publiczne; przenosi je paczka `przenies-notatki` |
| | `~/.claude`: wgrane zasady i skille ogólne (wgrywa je `wgraj-ogolne` albo edytor), logowanie do Claude Code |
| projekt: kod, `CLAUDE.md`, skille i ustawienia projektu, bramka `.githooks/` | historia rozmów (`~/.claude/projects`): `/post-mortem` i audyt poziomu w edytorze widzą tylko rozmowy z tego komputera |
| | `.git/config` projektu: włączona bramka przed commitem i autor commitów – ustawia je `podepnij-projekt` |
| | w centrali: `projekty.lista`, `zasady-globalne.wybor`, pominięcia i audyt edytora (`.edytor-*.json`) |
| | w projekcie: zależności (`node_modules`, `.venv`), pliki z sekretami (`.env`), obraz i konto kontenera |

## Raz: przygotowanie drugiego komputera (droga przez GitHuba)

1. Zainstaluj programy z [README, „Wymagania”](../README.md#wymagania): Claude Code, `git`, Node.js 22+, `python3` 3.11+; dla izolacji `bubblewrap` i `socat`, dla kontenera Podman, nieobowiązkowo gitleaks. Zaloguj się do GitHuba tak, jak na pierwszym komputerze (np. klucz SSH).
2. Ustaw autora commitów (te same dane co na pierwszym komputerze):
   ```bash
   git config --global user.name "Imię Nazwisko"
   ```
   ```bash
   git config --global user.email "adres@example.com"
   ```
3. Pobierz centralę:
   ```bash
   git clone git@github.com:piotrszostak/centrala.git ~/sandbox/centrala
   ```
4. Włącz bramkę samej centrali (zatrzymuje commit z plikiem sekretów):
   ```bash
   git -C ~/sandbox/centrala config core.hooksPath .githooks
   ```
5. Wgraj zasady i skille ogólne do `~/.claude`; na pytanie o wersję zasad wybierz tę samą co na pierwszym komputerze:
   ```bash
   ~/sandbox/centrala/wgraj-ogolne
   ```
   Gdy skrypt napisze, że `~/.local/bin` nie jest w `PATH`, dopisz go jak w [README, „Na co dzień”](../README.md#na-co-dzień).
6. Dla każdego projektu, nad którym chcesz tu pracować – pobierz go i podepnij (przykład dla `przepisy`):
   ```bash
   git clone git@github.com:piotrszostak/przepisy.git ~/sandbox/przepisy
   ```
   ```bash
   ~/sandbox/centrala/podepnij-projekt ~/sandbox/przepisy
   ```
   Zobaczysz „Podpięto … bramka przed commitem włączona … autor commitów …”. To samo robi przycisk „Podepnij” w edytorze (`~/sandbox/centrala/edytor`, karta „Podepnij sklonowane projekty” na górze „Do zrobienia”).
7. Rozłóż notatki przekazania z pierwszego komputera (jak niżej, „Na drugim komputerze”, krok 2).
8. Otwórz projekt w Claude Code i napisz „dalej”. Zależności (np. `npm install`) Claude doinstaluje według „Ten projekt” w `CLAUDE.md`. Przy izolacji wpisz najpierw `/sprawdz-izolacje`; przy kontenerze pierwsze `./claude-w-kontenerze` zbuduje obraz i poprosi o zalogowanie.

## Za każdym razem: zmiana komputera (droga przez GitHuba)

### Zanim odejdziesz od komputera

1. Zadanie w każdej sesji skończone i zacommitowane – Claude zapisał wtedy notatkę `HANDOVER.md`. Przerywasz w połowie? Napisz Claude'owi „przekazanie i commit roboczy”.
2. W edytorze (`~/sandbox/centrala/edytor`), ekran „Do zrobienia”, krok **1 Przejmij do centrali**: kliknij „Przejmij” przy każdej zmianie z `~/.claude` (skille i zasady poprawione w sesjach). Bez tego drugi komputer ich nie dostanie, a krok 2 tam nadpisze je starą wersją.
3. Wyślij centralę i projekty, nad którymi pracowałeś:
   ```bash
   git -C ~/sandbox/centrala push
   ```
   ```bash
   git -C ~/sandbox/przepisy push
   ```
4. Spakuj notatki przekazania wszystkich projektów do jednego pliku:
   ```bash
   ~/sandbox/centrala/przenies-notatki spakuj
   ```
   Zobaczysz „Spakowano N notatek do ~/notatki-centrali-<data>.tar.gz” z listą. Pod nią „Uwaga” wymienia projekty z niezacommitowanymi albo niewysłanymi zmianami – wróć wtedy do kroku 1 albo 3 i spakuj jeszcze raz. Paczkę przenieś na drugi komputer (pendrive albo `scp`), nie przez gita ani GitHuba. W paczce jest instrukcja `PRZECZYTAJ.txt`.

### Na drugim komputerze

1. Pobierz zmiany centrali i projektu:
   ```bash
   git -C ~/sandbox/centrala pull
   ```
   ```bash
   git -C ~/sandbox/przepisy pull
   ```
2. Rozłóż notatki z paczki (podaj jej ścieżkę, np. z pendrive'a):
   ```bash
   ~/sandbox/centrala/przenies-notatki rozpakuj ~/notatki-centrali-2026-12-20-1800.tar.gz
   ```
   Zobaczysz „Notatki na miejscu” z listą. „Pominięte” to projekty, których tu jeszcze nie ma – pobierz je i podepnij (część „Raz”, krok 6), potem rozpakuj jeszcze raz. Notatka, która już tu była, trafia do `~/notatki-poprzednie/<data>/`. Paczkę potem usuń.
3. W edytorze, „Do zrobienia”: krok **1** (gdy coś pokazuje – zmiany zrobione na tym komputerze przed pobraniem; przejmij je), potem krok **2 Wgraj do ~/.claude**. Nowo sklonowany projekt pokaże się na górze w „Podepnij sklonowane projekty”.
4. Otwórz projekt w Claude Code i napisz „dalej” – sesja zaczyna od `HANDOVER.md` z pierwszego komputera.

`pull` zgłasza konflikt (ten sam plik zmieniony na obu komputerach)? Otwórz Claude Code w tym folderze i napisz „rozwiąż konflikt po pull”.
