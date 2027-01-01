# Strona na telefonie (PWA)

- **Użyte w:** globtroter (planer podróży z mapą) i wycisk (prowadzi przez trening w domu). Mindme też działa w ten sposób, ale nie jest tu jeszcze przejrzany.
- **Jak długo:** krótko, oba projekty powstały w grudniu 2026. Próby były na Androidzie, w przeglądarce Brave; iPhone'a nikt nie sprawdzał.
- **Przejrzane do:** globtroter 8baa0f1, wycisk 366f166 (2027-01-01).

## W skrócie

PWA to strona, którą dodaje się do ekranu telefonu i która działa potem jak aplikacja, także bez internetu. Nie zależy od technologii ekranów: da się ją zrobić w Svelte i w czystym JavaScripcie. Sięgnij po nią, gdy aplikacja ma działać na telefonie bez sklepu, konta i serwera.

## Do czego się nadaje / do czego nie

- **Tak:** aplikacja dla jednej osoby, z danymi w telefonie.
- **Ostrożnie:** dźwięk przy zgaszonym ekranie; da się, ale wymaga obejścia i prób na telefonie (wycisk).
- **Nie:** przypomnienie albo budzik, gdy aplikacja jest zamknięta. Oba projekty wybrały wpis do kalendarza telefonu (plik `.ics`; gotowy tylko w wycisku).

## Z moich projektów

### Pułapki

- **Pracę bez internetu sprawdzaj na zbudowanej wersji**, nie w podglądzie roboczym; tam jest wyłączona (oba).
- **Adres w podfolderze (GitHub Pages):** ustaw `base: './'`, żeby ta sama paczka działała pod każdym adresem (oba).
- **Wspólny adres kilku aplikacji:** na `github.io` jednego konta i na `localhost` z tym samym portem dzielą pamięć. Daj nazwom pamięci przedrostek aplikacji, a na telefonie każdej osobny port (wycisk).
- **Dane użytkownika są tylko w przeglądarce:** od pierwszej wersji daj kopię do pliku i poproś o trwałe miejsce (`navigator.storage.persist()`). Wyczyszczenie przeglądarki kasuje wszystko (oba).
- **Wysyłanie pliku z Brave na Androidzie:** użyj `.txt`. Plik `.json` daje „Permission denied” (brak zgody), choć przeglądarka twierdzi, że umie (wycisk).
- **Dźwięk przy zgaszonym ekranie:** Brave usypia stronę po 60 s, a Android 17 ją wycisza. Pomaga cichy odtwarzacz grający w tle; próbuj na prawdziwym telefonie przerwą dłuższą niż minuta (wycisk).

## Z czym to łączyć

- **Praca bez internetu – projekty wybrały różnie.** Globtroter: vite-plugin-pwa, bo sam tworzy listę plików i obsługuje pasek „Jest nowa wersja · Odśwież”; odrzucono własny plik z obawy, że stara wersja nie zejdzie z telefonu. Wycisk: własny `sw.js` (42 linie i 30 w ustawieniach Vite), bez nowej biblioteki; nowa wersja włącza się po zamknięciu aplikacji. Oba sposoby działają.
- **Zapis danych.** Globtroter: IndexedDB (baza w przeglądarce) przez własny mały moduł, bo daje dużo miejsca; odrzucono localStorage i bibliotekę idb. Mapa 24 MB leży osobno w OPFS (prywatny folder strony na duże pliki). Wycisk: localStorage (prosty schowek na tekst), cały zapis pod jednym kluczem. W obu zapis ma numer wersji, a testy wczytują stare przykłady.

## Z dokumentacji (sprawdzone: 2027-01-01)

- **vite-plugin-pwa sam zapisuje na później tylko pliki js, css i html**; czcionki i obrazki trzeba dopisać w `globPatterns` ([opis](https://vite-pwa-org.netlify.app/guide/service-worker-precache)).
- **Powiadomienia o ustalonej godzinie bez serwera:** Chrome zakończył prace nad nimi ([komunikat](https://developer.chrome.com/docs/web-platform/notification-triggers)).

## Ocena użytkownika

Jeszcze bez oceny.
