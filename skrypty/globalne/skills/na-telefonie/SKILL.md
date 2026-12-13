---
name: na-telefonie
description: Sprawdzenie na prawdziwym telefonie. Użyj po zmianach dotyku, przeciągania, animacji albo wydajności, przy błędzie widocznym tylko na telefonie i gdy użytkownik chce coś sprawdzić na telefonie.
---

Testy i przeglądarka na komputerze nie pokażą prawdziwego dotyku, płynności ani zachowania Androida. Ten skill prowadzi krótkie sprawdzenie na telefonie użytkownika. Adres wdrożonej wersji, komendę serwera podglądu i port bierzesz z `CLAUDE.md` projektu.

0. Wersja już wdrożona (adres z `CLAUDE.md` projektu, jeśli jest): tam działają schowek, tryb offline i instalacja, bez serwera i zapory. Kroki 0b–3 tylko dla zmian jeszcze niewdrożonych. Każdy adres ma osobną pamięć przeglądarki: dane zapisane pod adresem lokalnym nie przechodzą same.
0b. Telefon przez USB z debugowaniem (`adb devices` pokazuje `device`): `adb reverse tcp:<port> tcp:<port>`, na telefonie `http://localhost:<port>`. To bezpieczny adres, więc działają service worker, instalacja, offline i schowek, bez zapory i flag przeglądarki; kroki 1–3 wtedy pomijasz.
   - „Bez sieci”: `adb reverse --remove tcp:<port>` i ponowne otwarcie strony.
   - Sterujesz sam: `adb shell "input tap X Y; sleep 1; screencap -p /sdcard/Download/zrzut.png"`, potem `adb pull` do schowka roboczego; na końcu usuwasz zrzuty z telefonu.
   - Sandbox: `adb` musi być w `sandbox.excludedCommands`, a komenda zawierać tylko adb (sama, `adb shell "…; …"` albo `adb … && adb …`). Łańcuch z innymi komendami (`sleep`, przekierowanie `>`) idzie do sandboxa, który nie widzi USB („no devices/emulators found” – nie znaleziono urządzeń).
   - `adb shell input text` przyjmuje tylko ASCII (spacja jako `%s`); polskie litery wpisuje użytkownik.
   - Konsoli strony przez `adb forward tcp:9222 localabstract:chrome_devtools_remote` nie otworzysz z panelu podglądu (przeglądarka odrzuca połączenie WebSocket z innej strony); widać tylko listę kart pod `http://localhost:9222/json`.
1. Uruchom serwer podglądu projektu tak, żeby słuchał w całej sieci lokalnej. Adres dla telefonu: `http://<adres komputera w sieci lokalnej>:<port>` (Linux: `ip -4 -br addr`, macOS: `ipconfig getifaddr en0`).
2. Zapora: niech użytkownik sprawdzi, czy jest włączona (np. `sudo ufw status`). Gdy blokuje port, podaj użytkownikowi komendę do samodzielnego uruchomienia, np. `sudo ufw allow from <sieć lokalna> to any port <port> proto tcp`, i komendę, która to cofa (`sudo ufw delete allow …`). Zapory nie zmieniasz sam.
3. Napisz: telefon w tej samej sieci, adres w przeglądarce. Chrome na Androidzie poprosi o zgodę „Urządzenia w pobliżu” – bez niej strona się nie otworzy, a w dzienniku serwera nie widać żądań z telefonu. Uprzedź, że przez taki adres nie działa tryb offline ani instalacja aplikacji, co nie przeszkadza w sprawdzaniu dotyku.
   - Przez `http://` nie działa service worker, ale otwarta karta trzyma kod z chwili otwarcia → przed krokami poproś o odświeżenie strony (zwłaszcza po nowych commitach), inaczej sprawdzasz starą wersję.
   - Odczyt schowka systemowego działa tylko na bezpiecznym adresie: w Chrome na telefonie `chrome://flags/#unsafely-treat-insecure-origin-as-secure` → adres serwera → Enabled → Relaunch.
   - Wydajność: strona pomiarowa (poza gitem, np. w `_prototyp/perf/`) może wysyłać wyniki jako żądania `wynik?…` do serwera podglądu – czytasz je w dzienniku serwera, użytkownik nic nie przepisuje.
4. Daj 3–5 kroków. W każdym: co zrobić palcem, czego się spodziewać i o co pytasz (tak/nie i co widać). Kroki dotyczą ostatniej zmiany albo listy rzeczy do sprawdzenia na urządzeniu (miejsce podaje `CLAUDE.md` projektu, np. `docs/znane-problemy.md`).
5. Zapisz wynik: potwierdzone sprawy usuń z tej listy, nowe dopisz. Błąd przekaż do `/naprawa`.
