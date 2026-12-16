# Tryb zbiorczy w centrali

W samej centrali, oprócz kroków 1–9 dla jej własnych rozmów, zbierasz wnioski z projektów.

1. Projekty: ścieżki z `projekty.lista` centrali oraz foldery obok centrali z `.claude/centrala-wersja` albo dawnym `.claude/starter-wersja`. Z każdego czytasz tylko `.post-mortem/ledger.md`, raporty z `.post-mortem/reports/` z okna oraz propozycje w `.claude/do-centrali/` (i dawnym `.claude/do-startera/`). Projekt bez `.post-mortem/` wymieniasz w raporcie jako „bez post-mortemu” i proponujesz go tam uruchomić, gdy ma rozmowy z okna.
2. Ten sam problem w różnych projektach ma różne identyfikatory: łącz po tym, na czym polega, nie po nazwie. Wniosek centrali powstaje, gdy problem wraca w co najmniej dwóch projektach (licz wystąpienia z ich raportów) albo gdy projekt przekazał go jako ogólny. Próg z kroków 3 i 4 dotyczy wtedy sumy, a w dowodach podajesz projekt przy każdym wystąpieniu.
3. Werdykty projektów się liczą: `rejected` w jednym projekcie przy `accepted` w innym to sygnał, że zmiana pasuje tylko do części projektów. Wtedy proponujesz ją jako wybór w formularzu startu, a nie we wzorze dla wszystkich.
4. Propozycje z projektów, które czekają w edytorze, wymieniasz z rekomendacją „Przejmij” albo „Pomiń”. Te już przejęte (treść jest we wzorze albo w zasadach ogólnych) sprawdzasz jak `done`: czy problem wrócił w projektach po tej dacie.
5. Zmiana z wniosku centrali to zmiana we wzorze, w zasadach ogólnych (`skrypty/globalne/`), w skillach ogólnych albo w formularzu startu. Rejestr i raporty zostają w `.post-mortem/` centrali; identyfikator wniosku centrali może być taki jak w projekcie, a w `History` zapisujesz, z których projektów przyszły dowody.

W raporcie centrali dodaj po „Zakresie” linię `- Projekty: <nazwa> (<n> wniosków), …, bez post-mortemu: <nazwy>`, a przy każdym wniosku linię `- Projekty: <nazwy>`.
