---
name: na-telefonie
description: Sprawdzenie zachowania na telefonie – najpierw samemu w podglądzie, potem na telefonie użytkownika przez USB. Użyj po zmianach dotyku, przeciągania, animacji albo wydajności, przy błędzie widocznym tylko na telefonie i gdy użytkownik chce coś sprawdzić na telefonie.
---

Najpierw sprawdzasz sam, u siebie. Telefon użytkownika to drugi etap, tylko na to, czego u siebie nie zobaczysz. Adres wdrożonej wersji, komendę serwera podglądu i port bierzesz z `CLAUDE.md` projektu.

## Etap 1: u siebie (zawsze)

1. Panel podglądu w rozmiarze telefonu (`resize_window` z `preset: "mobile"` udaje dotykowy telefon z Androidem), przeładowanie strony, potem kliknięcia, przeciągnięcia i zrzut ekranu. Aplikacja na Androida: emulator, jeśli projekt go ma.
2. Napraw, co znajdziesz (`/naprawa`), i sprawdź jeszcze raz. Na koniec przywróć rozmiar (`preset: "desktop"`).
3. Zostaw na telefon tylko to, czego podgląd nie pokaże: prawdziwy dotyk i gesty, płynność i wydajność, zachowanie Androida (przycisk wstecz, udostępnianie, pliki, instalacja, klawiatura ekranowa). Gdy nic takiego nie zostało, kończysz tu i mówisz, że telefon niepotrzebny.

## Etap 2: na telefonie użytkownika (gdy trzeba)

4. Poproś jednym zdaniem o podłączenie telefonu kablem USB z włączonym debugowaniem USB i napisz, co zostało do sprawdzenia. Dalej sterujesz sam, użytkownik nic nie klika, chyba że technicznie się nie da (np. polskie litery, gest wieloma palcami, ocena płynności na oko).
5. `adb devices` pokazuje `device` → `adb reverse tcp:<port> tcp:<port>`, na telefonie `http://localhost:<port>` (otwierasz sam: `adb shell am start -a android.intent.action.VIEW -d http://localhost:<port>`). To bezpieczny adres: działają service worker, instalacja, offline i schowek, bez zapory. Wersja już wdrożona: jej adres z `CLAUDE.md`; każdy adres ma osobną pamięć przeglądarki.
   - Zajęty telefon: przed pierwszym dotknięciem (także otwarciem strony) i przed każdą serią sprawdź aplikację na wierzchu: `adb shell "dumpsys activity activities | grep topResumedActivity"`. Obca, której sam nie otworzyłeś, znaczy, że telefon może mieć inna sesja: przerywasz, nie zamykasz jej i mówisz użytkownikowi. Ekran główny nie jest zajęciem. Tej samej aplikacji testowanej przez dwie sesje tak nie wykryjesz.
   - Sterowanie: `adb shell "input tap X Y; sleep 1; screencap -p /sdcard/Download/zrzut.png"`, potem `adb pull` do schowka roboczego; przeciąganie `adb shell input swipe X1 Y1 X2 Y2 <ms>`. Na końcu usuwasz zrzuty z telefonu.
   - Obrót ekranu: odczytaj i zapamiętaj `adb shell settings get system accelerometer_rotation` i `adb shell settings get system user_rotation`, potem `adb shell settings put system accelerometer_rotation 0` i `adb shell settings put system user_rotation 1` (poziomo) albo `0` (pionowo); na końcu przywróć odczytane wartości. Ekran główny i Ustawienia bywają na stałe pionowe, więc sprawdzaj na otwartej aplikacji; wynik daje `adb shell "dumpsys window displays | grep mCurrentRotation"`.
   - „Bez sieci”: `adb reverse --remove tcp:<port>` i ponowne otwarcie strony.
   - Sandbox: `adb` musi być w `sandbox.excludedCommands`, a komenda zawierać tylko adb (sama, `adb shell "…; …"` albo `adb … && adb …`). Łańcuch z innymi komendami (`sleep`, przekierowanie `>`) idzie do sandboxa, który nie widzi USB („no devices/emulators found” – nie znaleziono urządzeń). Tak samo skrypt projektu, który woła adb (`sh scripts/kopia.sh`): potrzebuje własnego wyjątku w `excludedCommands` (dokładnie w postaci, w jakiej go uruchamiasz, np. `"sh scripts/kopia.sh *"`), więc zaproponuj go jako ustawienie projektu.
   - `adb shell input text` przyjmuje tylko ASCII (spacja jako `%s`); polskie litery wpisuje użytkownik.
   - Konsoli strony przez `adb forward tcp:9222 localabstract:chrome_devtools_remote` nie otworzysz z panelu podglądu (przeglądarka odrzuca połączenie WebSocket z innej strony); widać tylko listę kart pod `http://localhost:9222/json`.
   - Wydajność: strona pomiarowa (poza gitem, np. w `_prototyp/perf/`) może wysyłać wyniki jako żądania `wynik?…` do serwera podglądu – czytasz je w dzienniku serwera.
6. O ocenę pytasz użytkownika tylko tam, gdzie zrzut nie wystarczy (płynność, wygoda gestu): 1–3 pytania tak/nie z tym, co ma zrobić palcem i czego się spodziewać. Zanim podasz kroki, zrób zrzut z telefonu w tym samym stanie i sprawdź, że każdy wymieniony element jest widoczny i tak się nazywa. Przy każdym kroku napisz, czemu nie możesz zrobić go sam.
7. Bez kabla (użytkownik nie może podłączyć): serwer słuchający w sieci lokalnej, adres `http://<adres komputera>:<port>`; zapora (`sudo ufw status`) to komenda dla użytkownika, sam jej nie zmieniasz; Chrome na Androidzie wymaga zgody „Urządzenia w pobliżu”; przez `http://` nie działa offline, instalacja ani schowek, a kartę trzeba odświeżyć po każdym commicie.
8. Zapisz wynik: potwierdzone sprawy usuń z listy rzeczy do sprawdzenia na urządzeniu (miejsce podaje `CLAUDE.md` projektu, np. `docs/znane-problemy.md`), nowe dopisz. Błąd przekaż do `/naprawa`.
