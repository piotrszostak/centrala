# Ograniczenia

- Sandbox obejmuje polecenia powłoki. Hooki i serwery MCP działają poza nim, z pełnym dostępem. Narzędzia aplikacji desktopowej, które sięgają poza projekt (terminal, Chrome, pulpit, zmiana folderu), są zakazane w ustawieniach; serwery MCP dodane przez Ciebie działają dalej, więc dodawaj tylko te, którym ufasz.
- Blokada gita rozpoznaje komendy po treści: chroni przed pomyłką, ale nie przed agentem, który obejdzie ją innym interpreterem albo usunie `.git`. Kopią historii jest Twój push na serwer. Pełną izolację całego procesu daje dopiero kontener (poziom 4) albo maszyna wirtualna.
- Domyślnie poza sandboxem, z pełnym dostępem, działają `git merge`, `git worktree remove`, `git worktree prune`, `git config --remove-section` (gałęzie robocze) i `adb` (telefon); blokada gita dalej pilnuje komend gita. Wyjątek łapie tylko komendę w dokładnej postaci.
- Bramka przed commitem szuka tylko plików z sekretami (np. `.env`) i tokenów z wyraźnym przedrostkiem (np. `ghp_`, `glpat-`, `npm_`). Gdy w systemie jest `gitleaks`, sprawdza też nim (setki rodzajów sekretów); w kontenerze (poziom 4) go nie ma. Hasła ani klucze bez rozpoznawalnej postaci wpisane w kod mogą przejść; trzymaj je w plikach z `.gitignore`.
- `./zbuduj` z Podmanem działa poza sandboxem (Podman nie działa w sandboxie). Jego izolację zapewnia kontener: bez sieci, z podpiętym tylko folderem projektu.
- Claude Code uruchamiaj zawsze z folderu projektu, nigdy z `~`. Folder startowy i katalogi dodane przez `/add-dir` to obszar, do którego agent ma dostęp.
- Pliki, które Claude czyta w projekcie, trafiają do API.
- Zasady ogólne zakładają, że centrala leży w `~/sandbox/centrala` (podają stamtąd komendę `zaloz-projekt`).
