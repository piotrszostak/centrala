// Katalog formularza startu projektu: pytania, praktyki i ich skille oraz zasady we wzorze (wzor/).
// Reszta pliku po znaku równości to czysty JSON (czytają go testy). Po zmianie pytań albo praktyk zmień „version”.
window.CENTRALA_CATALOG = {
  "version": "2026-12-30.1",
  "modes": [
    {
      "id": "always",
      "label": "Zawsze",
      "description": "Działa bez pytania. Agent mówi po fakcie, co zrobił."
    },
    {
      "id": "propose",
      "label": "Proponuj",
      "description": "Agent podpowiada w odpowiednim momencie, a Ty decydujesz."
    },
    {
      "id": "skip",
      "label": "Pomiń",
      "description": "Nie teraz. Zawsze możesz do tego wrócić."
    }
  ],
  "layers": [
    {
      "id": "automation",
      "label": "Automat",
      "description": "Uruchamia się samo, nawet gdy agent o tym zapomni."
    },
    {
      "id": "rule",
      "label": "Zasada",
      "description": "Krótkie polecenie w pliku zasad (CLAUDE.md), który agent czyta na starcie każdej rozmowy."
    },
    {
      "id": "skill",
      "label": "Skill",
      "description": "Skill to zapisana procedura, po którą agent sięga w konkretnej sytuacji albo na Twoje hasło, np. /naprawa przy błędzie."
    }
  ],
  "chapters": [
    {
      "id": "pomysl",
      "title": "Pomysł",
      "intro": "Co powstaje i dla kogo.",
      "questions": [
        {
          "id": "idea",
          "type": "text",
          "label": "Co ma robić ta aplikacja?",
          "hint": "Jedno albo dwa zdania, jak do znajomego.",
          "placeholder": "Np. prowadzi przez trening w domu: mówi, co ćwiczyć, odlicza przerwy i zapisuje wynik."
        },
        {
          "id": "firstVersion",
          "type": "text",
          "label": "Co musi działać w pierwszej wersji, a co może poczekać?",
          "hint": "Claude zacznie od tej pierwszej rzeczy, a resztę zapisze na później.",
          "placeholder": "Np. najpierw jeden trening z odliczaniem. Planer i historia później."
        },
        {
          "id": "audience",
          "type": "single",
          "label": "Kto będzie z niej korzystać?",
          "options": [
            {
              "value": "me",
              "label": "Tylko ja",
              "effect": "Bez kont i logowania."
            },
            {
              "value": "known",
              "label": "Ja i kilka znanych mi osób",
              "effect": "Claude dopyta, czy każdy ma widzieć to samo."
            },
            {
              "value": "public",
              "label": "Każdy, kto ją znajdzie",
              "effect": "Dochodzą napisy zrozumiałe dla obcych i prywatność odwiedzających."
            }
          ]
        },
        {
          "id": "materials",
          "type": "multi",
          "label": "Co już masz?",
          "hint": "Można zaznaczyć kilka.",
          "notePlaceholder": "Wklej linki albo ścieżki do plików",
          "options": [
            {
              "value": "none",
              "label": "Tylko pomysł",
              "exclusive": true
            },
            {
              "value": "mockups",
              "label": "Makiety albo zrzuty, jak ma wyglądać"
            },
            {
              "value": "data",
              "label": "Dane do wczytania, np. wyciąg z banku"
            },
            {
              "value": "base",
              "label": "Cudzy projekt, od którego zaczynamy",
              "effect": "Claude najpierw sprawdzi jego licencję."
            }
          ]
        }
      ]
    },
    {
      "id": "miejsce",
      "title": "Gdzie działa",
      "intro": "Od tego zależy, jak aplikacja jest zbudowana. Zmiana później oznacza dużą przeróbkę.",
      "questions": [
        {
          "id": "platform",
          "type": "multi",
          "label": "Na czym ma działać?",
          "hint": "Można zaznaczyć kilka.",
          "options": [
            {
              "value": "web",
              "label": "Strona w przeglądarce, na telefonie i komputerze",
              "recommended": true,
              "effect": "Da się ją dodać do ekranu telefonu jak aplikację.",
              "recommendedReason": "Powstaje najszybciej i od razu widać ją w podglądzie."
            },
            {
              "value": "android",
              "label": "Aplikacja na Androida",
              "effect": "Gdy ma działać w tle albo czytać pliki telefonu. Budowa trwa dłużej."
            },
            {
              "value": "linux",
              "label": "Program na Linuksa z oknem"
            },
            {
              "value": "terminal",
              "label": "Skrypt w terminalu",
              "effect": "Bez ekranu do klikania."
            }
          ]
        },
        {
          "id": "offline",
          "type": "single",
          "label": "Czy ma działać bez internetu?",
          "options": [
            {
              "value": "yes",
              "label": "Tak",
              "recommended": true,
              "effect": "Po pierwszym otwarciu działa też bez zasięgu.",
              "recommendedReason": "Łatwo to założyć na początku, a trudno dorobić."
            },
            {
              "value": "no",
              "label": "Nie, internet zawsze będzie",
              "effect": "Prostsza budowa."
            }
          ]
        },
        {
          "id": "phone",
          "type": "single",
          "label": "Na jakim telefonie ją sprawdzimy?",
          "notePlaceholder": "Np. przeglądarka Brave",
          "options": [
            {
              "value": "android-usb",
              "label": "Android podłączany kablem",
              "effect": "Claude sam uruchomi na nim aplikację i obejrzy efekt."
            },
            {
              "value": "android",
              "label": "Android bez kabla",
              "effect": "Próby na telefonie robisz z krótkiej listy."
            },
            {
              "value": "iphone",
              "label": "iPhone",
              "effect": "Próby na telefonie robisz z krótkiej listy."
            },
            {
              "value": "none",
              "label": "Bez telefonu",
              "effect": "Claude sprawdza tylko w podglądzie o rozmiarze telefonu."
            }
          ]
        }
      ]
    },
    {
      "id": "dane",
      "title": "Dane",
      "intro": "Co aplikacja zapisuje i kto może to zobaczyć.",
      "questions": [
        {
          "id": "storage",
          "type": "single",
          "label": "Gdzie ma trzymać to, co zapiszesz?",
          "options": [
            {
              "value": "device",
              "label": "W urządzeniu, z kopią do pliku",
              "recommended": true,
              "effect": "Kopię robi się przyciskiem.",
              "recommendedReason": "Działa od razu, bez konta i opłat."
            },
            {
              "value": "file",
              "label": "W zwykłym pliku w wybranym folderze",
              "effect": "Ten sam plik otworzysz też w innym programie."
            },
            {
              "value": "server",
              "label": "Na serwerze",
              "effect": "Dochodzą konto i ochrona danych. Claude pokaże możliwości z kosztem."
            },
            {
              "value": "none",
              "label": "Niczego nie zapisuje",
              "effect": "Np. strona wizytówka."
            }
          ]
        },
        {
          "id": "sync",
          "type": "single",
          "label": "Czy te same dane mają być na kilku urządzeniach?",
          "options": [
            {
              "value": "no",
              "label": "Nie, jedno wystarczy",
              "recommended": true,
              "recommendedReason": "Łączenie zmian z dwóch urządzeń to osobna, duża część pracy."
            },
            {
              "value": "folder",
              "label": "Tak, przez wspólny folder, np. Syncthing",
              "effect": "Bez serwera. Zmiany łączą się same."
            },
            {
              "value": "unsure",
              "label": "Tak, ale nie wiem jak",
              "effect": "Claude pokaże 2–3 sposoby z kosztem."
            }
          ]
        },
        {
          "id": "sensitive",
          "type": "single",
          "label": "Czy będą tam rzeczy, których nikt obcy nie może zobaczyć?",
          "options": [
            {
              "value": "yes",
              "label": "Tak, np. wydatki albo zdrowie",
              "effect": "Do prób Claude użyje zmyślonych danych. Prawdziwe nie trafią do historii projektu."
            },
            {
              "value": "no",
              "label": "Nie"
            }
          ]
        }
      ]
    },
    {
      "id": "wyglad",
      "title": "Wygląd",
      "intro": "Jak dojdziemy do ekranów, które Ci się podobają.",
      "questions": [
        {
          "id": "look",
          "type": "single",
          "label": "Od czego zaczniemy wygląd?",
          "notePlaceholder": "Np. spokojnie, duże przyciski, mało na raz",
          "options": [
            {
              "value": "sketch",
              "label": "Od szkiców do wyboru",
              "recommended": true,
              "effect": "Claude rysuje 2–3 układy, a wybrany zamienia w ekran do przeklikania.",
              "recommendedReason": "Szkic poprawia się w minutę, a gotowy ekran znacznie dłużej."
            },
            {
              "value": "mockups",
              "label": "Od makiet wszystkich ekranów",
              "effect": "Więcej pracy na początku, za to od razu widać całość."
            },
            {
              "value": "given",
              "label": "Od wzoru, który już mam",
              "effect": "Claude trzyma się go. Link albo opis dodaj niżej."
            },
            {
              "value": "simple",
              "label": "Zwyczajnie, bez wybierania",
              "effect": "Claude robi prosty ekran i pokazuje gotowy."
            }
          ]
        },
        {
          "id": "theme",
          "type": "single",
          "label": "Jasny czy ciemny?",
          "options": [
            {
              "value": "both",
              "label": "Oba, jak w ustawieniach urządzenia",
              "recommended": true,
              "recommendedReason": "Dorobienie drugiego później to poprawianie każdego ekranu."
            },
            {
              "value": "dark",
              "label": "Tylko ciemny"
            },
            {
              "value": "light",
              "label": "Tylko jasny"
            }
          ]
        },
        {
          "id": "uiLanguage",
          "type": "single",
          "label": "W jakim języku mają być napisy?",
          "options": [
            {
              "value": "pl",
              "label": "Po polsku",
              "recommended": true,
              "recommendedReason": "Jeden język to mniej tekstów do pilnowania."
            },
            {
              "value": "both",
              "label": "Po polsku i angielsku",
              "effect": "Od pierwszego ekranu, bo później trzeba ruszyć każdy napis."
            },
            {
              "value": "en",
              "label": "Po angielsku"
            }
          ]
        }
      ]
    },
    {
      "id": "technika",
      "title": "Technika i publikacja",
      "intro": "Z czego powstaje i gdzie trafi. Tu najłatwiej przyjąć polecane.",
      "questions": [
        {
          "id": "tech",
          "type": "single",
          "label": "Kto wybiera technologię?",
          "hint": "Technologia to język i gotowe części, z których powstaje aplikacja.",
          "notePlaceholder": "Np. Rust albo sam Bash",
          "options": [
            {
              "value": "cards",
              "label": "Claude proponuje, ja wybieram",
              "recommended": true,
              "effect": "Dostajesz 2–3 możliwości z kosztem i powodem.",
              "recommendedReason": "Wybór zostaje na lata, a porównanie zajmuje minutę."
            },
            {
              "value": "claude",
              "label": "Claude wybiera sam",
              "effect": "Powód przeczytasz w planie."
            },
            {
              "value": "own",
              "label": "Mam już wybór",
              "effect": "Dopisz go niżej."
            }
          ]
        },
        {
          "id": "tools",
          "type": "single",
          "label": "Gdzie mają działać narzędzia do budowania?",
          "hint": "To programy, które składają i sprawdzają aplikację.",
          "options": [
            {
              "value": "system",
              "label": "W systemie, jeśli już tam są",
              "recommended": true,
              "effect": "Czego brakuje, Claude powie przed instalacją.",
              "recommendedReason": "Najprościej, bez pobierania osobnego środowiska."
            },
            {
              "value": "container",
              "label": "W kontenerze",
              "effect": "To odgrodzone miejsce, które usuwa się jedną komendą. Pierwsze budowanie trwa dłużej."
            }
          ]
        },
        {
          "id": "publish",
          "type": "single",
          "label": "Gdzie ma trafić kod?",
          "hint": "GitHub to serwis, który przechowuje kod z całą historią zmian. Wysyłasz zawsze Ty.",
          "options": [
            {
              "value": "public",
              "label": "Publicznie na GitHub",
              "recommended": true,
              "effect": "Stronę można tam też uruchomić za darmo.",
              "recommendedReason": "Gdy wiadomo to od początku, nic prywatnego nie wejdzie do historii i nie trzeba jej potem czyścić."
            },
            {
              "value": "private",
              "label": "Prywatnie na GitHub",
              "effect": "Kopia widoczna tylko dla Ciebie."
            },
            {
              "value": "local",
              "label": "Zostaje na tym komputerze",
              "effect": "Awaria dysku kasuje projekt. Można to zmienić później."
            }
          ]
        }
      ]
    },
    {
      "id": "wspolpraca",
      "title": "Współpraca",
      "intro": "Jak Claude ma z Tobą pracować w tym projekcie.",
      "questions": [
        {
          "id": "talk",
          "type": "single",
          "label": "Jak ma rozmawiać o kodzie?",
          "options": [
            {
              "value": "result",
              "label": "Bez kodu, prostym językiem",
              "recommended": true,
              "effect": "Czytasz, co się zmieni i dlaczego.",
              "recommendedReason": "Do podejmowania decyzji kod nie jest potrzebny, a zawsze można o niego poprosić."
            },
            {
              "value": "learn",
              "label": "Tłumacz przy okazji, chcę się uczyć",
              "effect": "Dochodzą krótkie objaśnienia tego, co powstaje."
            },
            {
              "value": "code",
              "label": "Pokazuj kod, programuję",
              "effect": "Bez tłumaczenia podstaw."
            }
          ]
        },
        {
          "id": "checkIns",
          "type": "single",
          "label": "Kiedy ma się zatrzymać i zapytać?",
          "options": [
            {
              "value": "product",
              "label": "Przy każdej decyzji o wyglądzie i działaniu",
              "recommended": true,
              "effect": "Drobiazgi techniczne rozstrzyga sam i wymienia w raporcie.",
              "recommendedReason": "Decydujesz o tym, co widać, a reszta nie zajmuje Ci czasu."
            },
            {
              "value": "irreversible",
              "label": "Tylko gdy czegoś nie da się cofnąć albo kosztuje",
              "effect": "Plan i pytania przed budową dostajesz na prośbę."
            },
            {
              "value": "often",
              "label": "Przy każdym większym kroku"
            }
          ]
        },
        {
          "id": "commits",
          "type": "single",
          "label": "Kto zapisuje zmiany w historii projektu?",
          "hint": "Taki zapis to commit: punkt, do którego można wrócić.",
          "options": [
            {
              "value": "agent",
              "label": "Claude, po każdym sprawdzonym kroku",
              "recommended": true,
              "recommendedReason": "Zawsze jest do czego wrócić i nie trzeba o tym pamiętać."
            },
            {
              "value": "ask",
              "label": "Claude, ale za każdym razem pyta"
            },
            {
              "value": "none",
              "label": "Ja"
            }
          ]
        },
        {
          "id": "expectations",
          "type": "text",
          "optional": true,
          "label": "Co jeszcze Claude ma wiedzieć?",
          "hint": "Nieobowiązkowe. Te słowa mają pierwszeństwo przed resztą odpowiedzi.",
          "placeholder": "Np. chcę tego używać od lutego. Nie dodawaj nic, o co nie proszę."
        }
      ]
    }
  ],
  "rulesScreen": {
    "id": "zasady",
    "title": "Zasady",
    "intro": "Zwyczaje, których Claude pilnuje w tym projekcie. Wszystko jest już ustawione, więc można tylko przejrzeć i iść dalej.",
    "noteLabel": "Coś ma być inaczej? Napisz własnymi słowami"
  },
  "summaryScreen": {
    "id": "sprawdz",
    "title": "Sprawdź i skopiuj"
  },
  "always": {
    "summary": "Te rzeczy są w każdym projekcie z centrali, bez wyboru.",
    "items": [
      {
        "title": "Plik zasad projektu",
        "summary": "CLAUDE.md: plik z zasadami, który agent czyta na starcie każdej rozmowy. Ma część o aplikacji, którą agent uzupełnia na starcie projektu."
      },
      {
        "title": "Blokada groźnych komend gita",
        "summary": "Automat zatrzymuje komendy gita (programu do historii zmian), których nie da się łatwo cofnąć: push (wysłanie kodu na serwer), kasowanie zmian i historii oraz omijanie bramki przed commitem. Na serwer wysyłasz Ty."
      },
      {
        "title": "Bramka przed commitem",
        "summary": "Sprawdzenie, które uruchamia się samo, zanim zmiana trafi do historii projektu (commit = zapis zmiany w historii gita). Commit z sekretem, np. hasłem albo kluczem do usługi, nie przejdzie."
      },
      {
        "title": "Commity bez podpisu Claude'a",
        "summary": "Opisy zapisów w historii projektu nie dostają dopisków „Co-Authored-By” i „Generated with Claude Code”, które Claude dodaje domyślnie."
      },
      {
        "title": "Mapa konfiguracji",
        "summary": ".claude/MOJA-KONFIGURACJA.md: spis ustawień agenta – co gdzie leży i jak to wyłączyć."
      },
      {
        "title": "Skille do obsługi centrali",
        "summary": "Skill to zapisana procedura agenta, wywoływana komendą z ukośnikiem. /nowy-projekt spisuje opis aplikacji na starcie, a /aktualizuj-projekt wciąga aktualizacje z centrali."
      }
    ],
    "skills": [
      "nowy-projekt",
      "aktualizuj-projekt"
    ],
    "rules": [
      "praca z kodem/dopóki ten projekt wyżej nie jest uzupełniony",
      "praca z kodem/blokada gita zatrzymuje push kasowanie zmian i historii",
      "praca z kodem/własne skrypty projektu grafiki dane import trzymasz w",
      "granice pracy/zbuduj narzedzia i githooks np sprawdzane i sprawdzenie",
      "granice pracy/na poziomie kontenera claude poziom to kontener sesja"
    ]
  },
  "isolation": {
    "title": "Izolacja",
    "summary": "Izolacja to odgrodzenie agenta od reszty komputera. To polecany z czterech poziomów wpływu Claude'a na komputer, które wybierasz w terminalu przy zakładaniu projektu: agent nic nie zapisuje poza folderem projektu, a z katalogu domowego czyta tylko skille i zapisy rozmów z ~/.claude, komendy działają w sandboksie (odgrodzonym środowisku, z którego nie sięgną do Twoich plików), a sieć bez pytania działa tylko do npm, PyPI, crates.io i GitHuba (serwisów z bibliotekami i kodem). Zasady o granicach pracy i skill /sprawdz-izolacje (procedura sprawdzająca te blokady, z raportem w pliku poza gitem) działają tylko na tym poziomie.",
    "skills": [
      "sprawdz-izolacje"
    ],
    "rules": [
      "granice pracy/pracujesz wyłącznie w folderze tego projektu nie czytasz",
      "granice pracy/gdy zadanie wymaga pliku spoza projektu zatrzymaj się",
      "granice pracy/blokady w claude settings json odczyt i zapis",
      "granice pracy/gdy kontener jest dobrany zbuduj nie jest już",
      "granice pracy/odmowa z sandboxa albo blokady to informacja a",
      "granice pracy/narzędzia z katalogu domowego sdk pamięć menedżera pakietów"
    ]
  },
  "practiceGroups": [
    {
      "id": "przed-kodem",
      "title": "Zanim powstanie kod",
      "summary": "Pytania, plan i szkice przed budową.",
      "practices": [
        {
          "id": "grilling",
          "title": "Wypytanie przed budowaniem",
          "layer": "skill",
          "recommended": "always",
          "recommendedReason": "Kilka pytań kosztuje mniej niż przeróbka gotowej funkcji.",
          "summary": "Przed większą funkcją, przeprojektowaniem albo makietami agent zadaje Ci pytania i do każdego dodaje odpowiedź, którą sam by wybrał. Kończy, gdy nie zostało nic do zgadywania.",
          "benefit": "Mniej przeróbek w stylu „nie o to mi chodziło”.",
          "cost": "Kilka minut odpowiadania przed każdą większą rzeczą.",
          "centrala": {
            "skills": [
              "wypytaj"
            ],
            "rules": [
              "jak ze mną pracować/duże zadanie większa funkcja przeprojektowanie makiety praca kilku"
            ]
          }
        },
        {
          "id": "plain-plan",
          "title": "Plan prostym językiem do akceptacji",
          "layer": "rule",
          "recommended": "always",
          "recommendedReason": "Plan czyta się minutę, a zmiana kierunku po napisaniu kodu to często godziny.",
          "summary": "Zanim agent ruszy zmianę dotykającą kilku miejsc, zapisuje krótki plan: co powstanie, co zobaczysz na ekranie, czego nie rusza. Przy zmianie wyglądu mówi też, gdzie ją zobaczysz: na telefonie, komputerze i w innych miejscach z tym samym elementem. Zaczyna po Twoim „ok”.",
          "benefit": "Widzisz kierunek, zanim powstanie kod, i możesz go tanio zmienić.",
          "cost": "Jedna dodatkowa wiadomość do przeczytania.",
          "centrala": {
            "skills": [],
            "rules": [
              "jak ze mną pracować/przed zmianą wyglądu lub działania która dotyka kilku",
              "jak ze mną pracować/plan zmiany wyglądu albo ruchu ma wiersz gdzie"
            ]
          }
        },
        {
          "id": "sketch",
          "title": "Szkic ze znaków",
          "layer": "skill",
          "recommended": "propose",
          "recommendedReason": "Najtańszy sposób, żeby zobaczyć pomysł na układ: sam tekst w rozmowie, bez kodu i podglądu.",
          "summary": "Gdy nie wiesz, jak coś ma wyglądać, agent rysuje w rozmowie dwa lub trzy warianty z kresek i liter, z krótkim opisem. Wybierasz kartą, a rysunek wybranego trafia do decyzji.",
          "benefit": "Widzisz kilka pomysłów na układ prawie bez kosztu, zanim powstanie prototyp albo kod.",
          "cost": "Bez kolorów, ruchu i dotyku – to sprawdza dopiero prototyp.",
          "centrala": {
            "skills": [
              "szkic"
            ],
            "rules": []
          }
        },
        {
          "id": "prototype",
          "title": "Prototyp na próbę",
          "layer": "skill",
          "recommended": "propose",
          "recommendedReason": "Przydaje się tylko przy prawdziwej niepewności, a zużywa czas i tokeny, więc lepiej, żeby agent najpierw zapytał.",
          "summary": "Gdy nie wiesz, jak coś ma wyglądać albo się zachowywać, agent buduje dwa lub trzy warianty do przeklikania. Wybierasz jeden, reszta idzie do kosza. Gdy trzeci raz prosisz o zmianę tego samego elementu, proponuje ustawienie go w całości, np. suwakami na stronie próbnej.",
          "benefit": "Decydujesz na podstawie tego, co widzisz, a nie opisu.",
          "cost": "Czas i tokeny (z nich liczy się zużycie limitu Claude'a) na kod, który z założenia zostanie wyrzucony.",
          "centrala": {
            "skills": [
              "prototyp"
            ],
            "rules": [
              "jak ze mną pracować/przy trzeciej prośbie o zmianę tego samego elementu"
            ]
          }
        },
        {
          "id": "small-steps",
          "title": "Małe kroki, zawsze działająca aplikacja",
          "layer": "rule",
          "recommended": "always",
          "recommendedReason": "Nic Cię nie kosztuje, a po każdym kroku wiadomo, co działa.",
          "summary": "Agent dzieli pracę na kroki, po których aplikacja nadal się uruchamia i da się ją obejrzeć. Nie zaczyna trzech rzeczy naraz.",
          "benefit": "Gdy coś się zepsuje, wiadomo, który krok to zrobił, i łatwo go cofnąć.",
          "cost": "Duże funkcje powstają w kilku podejściach zamiast jednym.",
          "centrala": {
            "skills": [],
            "rules": [
              "praca z kodem/małe kroki"
            ]
          }
        },
        {
          "id": "glossary",
          "title": "Słownik projektu",
          "layer": "rule",
          "recommended": "propose",
          "recommendedReason": "Na początku pojęć jest mało. Agent zaproponuje słownik, gdy zaczną się mylić.",
          "summary": "Jeden plik z Twoimi pojęciami: czym u Ciebie jest węzeł, gałąź, mapa, szkic. Agent używa tych słów w rozmowie i w nazwach w kodzie.",
          "benefit": "Krótsze rozmowy i spójne nazwy. Agent nie wymyśla trzech określeń na to samo.",
          "cost": "Trzeba czasem zatwierdzić nowe pojęcie.",
          "centrala": null,
          "agentNotes": "Plik słownika w projekcie i wskazanie go w CLAUDE.md. Nowe pojęcie dopisujesz dopiero po potwierdzeniu przez użytkownika. Zacznij od pojęć, które padły w opisie aplikacji. Gdy projekt już to ma, zostaje tak, jak działa; sprzeczność z wybranym trybem rozstrzygasz kartą.",
          "references": [
            {
              "label": "Matt Pocock: README, część o wspólnym języku",
              "url": "https://github.com/mattpocock/skills/blob/abeeaf95660ba9e8b7c753eb38f441ca707a8823/README.md"
            }
          ]
        },
        {
          "id": "decision-log",
          "title": "Dziennik decyzji",
          "layer": "rule",
          "recommended": "always",
          "recommendedReason": "Agent nie pamięta poprzednich sesji, więc bez zapisu te same pytania wracają.",
          "summary": "Po każdej ważniejszej decyzji agent dopisuje trzy zdania: co wybraliśmy, dlaczego, co odrzuciliśmy.",
          "benefit": "Za miesiąc wiesz, skąd się coś wzięło, a agent nie otwiera na nowo zamkniętych tematów.",
          "cost": "Jeden plik, który powoli rośnie.",
          "centrala": {
            "skills": [],
            "rules": [
              "praca z kodem/decyzje o aplikacji dopisujesz do docs decyzje md"
            ]
          }
        },
        {
          "id": "drawing-board",
          "title": "Brief dla agenta od makiet",
          "layer": "skill",
          "recommended": "propose",
          "recommendedReason": "Uruchamiasz go sam (/makiety), a agent go proponuje, gdy nie podoba Ci się wygląd ekranu albo chcesz czegoś świeżego; makiety powstają osobno, na przykład w Claude Design.",
          "summary": "Makieta to rysunek ekranu przed zbudowaniem, a brief to krótki opis zamówienia. Agent pisze brief do wklejenia agentowi, który rysuje makiety. Przy przeprojektowaniu spisuje wszystkie funkcje, żeby żadna nie zginęła.",
          "benefit": "Makiety powstają z pełnej wiedzy o aplikacji, a nie z pamięci.",
          "cost": "Osobne narzędzie do makiet.",
          "centrala": {
            "skills": [
              "makiety"
            ],
            "rules": []
          }
        }
      ]
    },
    {
      "id": "ochrona",
      "title": "Ochrona pracy i danych",
      "summary": "Hasła, dane i cudze biblioteki pod kontrolą.",
      "practices": [
        {
          "id": "secrets",
          "title": "Sekrety poza repozytorium",
          "layer": "rule",
          "recommended": "always",
          "recommendedReason": "Klucza, który raz trafił do repozytorium, nie da się stamtąd łatwo usunąć.",
          "summary": "Sekret to hasło, klucz albo token dostępu do usługi (np. klucz do płatności). Nigdy nie trafia do kodu ani do repozytorium (projektu z historią zmian w gicie). Agent trzyma sekrety w osobnym pliku, który git pomija.",
          "benefit": "Nie opublikujesz przypadkiem klucza razem z kodem.",
          "cost": "Nic, dopóki aplikacja nie korzysta z zewnętrznych usług.",
          "centrala": {
            "skills": [],
            "rules": [
              "praca z kodem/sekrety hasła klucze tokeny nigdy w kodzie w"
            ]
          }
        },
        {
          "id": "remote-backup",
          "title": "Kopia w prywatnym repozytorium",
          "layer": "rule",
          "recommended": "propose",
          "recommendedReason": "Wymaga konta i Twojej decyzji, komu powierzasz kod, więc agent nie robi tego sam.",
          "summary": "Projekt ma kopię na serwerze w prywatnym repozytorium (miejscu na kod z całą historią zmian, widocznym tylko dla Ciebie), na przykład na GitHubie, GitLabie albo Codebergu.",
          "benefit": "Awaria dysku nie kasuje projektu. Możesz pracować z drugiego komputera.",
          "cost": "Konto w serwisie i decyzja, komu powierzasz kod. Wysyłka zawsze za Twoją zgodą.",
          "centrala": null,
          "agentNotes": "Karta decyzji z porównaniem serwisów. Konto i logowanie użytkownik zakłada sam. Wysyłka tylko na wyraźną prośbę, zgodnie z ustawieniem blokady komend gita.",
          "references": [
            {
              "label": "Pro Git po polsku",
              "url": "https://git-scm.com/book/pl/v2"
            }
          ]
        },
        {
          "id": "dependency-cards",
          "title": "Nowa biblioteka tylko po karcie decyzji",
          "layer": "rule",
          "recommended": "always",
          "recommendedReason": "Biblioteka zostaje w aplikacji na lata, więc warto wiedzieć, co się do niej dodaje.",
          "summary": "Biblioteka to gotowy kod innych autorów dołączany do aplikacji (np. do rysowania wykresów), a karta decyzji to pytanie z opcjami do kliknięcia. Zanim agent doda do projektu cudzą bibliotekę, pokazuje, po co ona jest, jakie są alternatywy (w tym napisanie tego samemu) i czy ktoś ją jeszcze utrzymuje.",
          "benefit": "Wiesz, z czego składa się Twoja aplikacja. Mniej porzuconych i zbędnych bibliotek.",
          "cost": "Krótka decyzja przy każdej nowej bibliotece.",
          "centrala": {
            "skills": [],
            "rules": [
              "jak ze mną pracować/nowa biblioteka"
            ]
          }
        },
        {
          "id": "open-sources",
          "title": "Otwarte i darmowe źródła",
          "layer": "rule",
          "recommended": "always",
          "recommendedReason": "Aplikacja z płatnych albo zamkniętych części potrafi przestać działać, gdy zmieni się cennik albo licencja.",
          "summary": "Open source to oprogramowanie z otwartym kodem, które wolno używać i zmieniać za darmo. Agent wybiera tylko takie biblioteki i narzędzia, przy podobnych opcjach europejskie, bez płatnych usług i okresów próbnych. Grafiki, także testowe, bierze z domeny publicznej (materiały bez praw autorskich do przestrzegania) i zapisuje ich źródło. Każdą propozycję uzasadnia prostym „dlaczego”.",
          "benefit": "Nic w projekcie nie kosztuje i nic nie zniknie przez zmianę licencji.",
          "cost": "Czasem mniej wygodna opcja niż płatna usługa.",
          "centrala": {
            "skills": [],
            "rules": [
              "źródła i licencje/tylko otwarte oprogramowanie licencja open source np mit",
              "źródła i licencje/bez płatnych usług okresów próbnych i rzeczy na",
              "źródła i licencje/grafiki zdjęcia ikony i dźwięki także testowe",
              "źródła i licencje/proponujesz projekty dojrzałe i dobrze udokumentowane albo nowsze",
              "źródła i licencje/każdą propozycję i decyzję uzasadniasz prostym dlaczego terminal"
            ]
          }
        },
        {
          "id": "user-data",
          "title": "Ochrona zapisanych danych",
          "layer": "rule",
          "recommended": "always",
          "recommendedReason": "Zepsuty format zapisu potrafi po cichu skasować pracę użytkowników.",
          "summary": "Format danych to sposób, w jaki aplikacja zapisuje pracę użytkowników (pliki, pamięć przeglądarki, baza). Agent zmienia go tylko po karcie decyzji (pytaniu z opcjami do kliknięcia), a stare dane dalej się wczytują.",
          "benefit": "Aktualizacja aplikacji nie gubi niczyich danych.",
          "cost": "Test ze stałym przykładem danych przy każdej zmianie formatu.",
          "centrala": {
            "skills": [],
            "rules": [
              "praca z kodem/format danych zapisanych przez użytkowników pliki pamięć przeglądarki"
            ]
          }
        }
      ]
    },
    {
      "id": "kod",
      "title": "Kod i jego sprawdzanie",
      "summary": "Pomyłki wychodzą, zanim je zobaczysz.",
      "practices": [
        {
          "id": "formatting",
          "title": "Automatyczne formatowanie",
          "layer": "automation",
          "recommended": "always",
          "recommendedReason": "Działa samo i po pierwszym ustawieniu nie wymaga żadnych decyzji.",
          "summary": "Formatter (narzędzie do układania kodu) sam porządkuje wcięcia, odstępy i łamanie linii w jednolity sposób po każdej zmianie.",
          "benefit": "Czytelne różnice między wersjami i zero dyskusji o wcięciach.",
          "cost": "Nic po jednorazowym ustawieniu.",
          "centrala": {
            "skills": [],
            "rules": [
              "praca z kodem/przed commitem uruchamiasz formatowanie projektu komenda w ten"
            ]
          },
          "references": [
            {
              "label": "Oxfmt",
              "url": "https://oxc.rs/docs/guide/usage/formatter.html"
            }
          ]
        },
        {
          "id": "types-lint",
          "title": "Typy i linter (automatyczne wyłapywanie błędów)",
          "layer": "automation",
          "recommended": "always",
          "recommendedReason": "Wyłapuje błędy w kilka sekund, zanim w ogóle je zobaczysz.",
          "summary": "Sprawdzanie typów pilnuje, żeby dane pasowały do miejsca użycia (np. tekst nie trafia tam, gdzie ma być liczba). Linter to program, który czyta kod i wskazuje typowe pomyłki, np. nieużywaną zmienną. Oba wyłapują całą klasę błędów, zanim aplikacja w ogóle się uruchomi.",
          "benefit": "Agent natychmiast dowiaduje się o pomyłce i sam ją poprawia.",
          "cost": "Dla Ciebie nic. Agent czasem poświęci chwilę na poprawienie typów.",
          "centrala": null,
          "agentNotes": "W nowym projekcie TypeScript z trybem strict. W istniejącym kodzie wprowadzasz sprawdzanie stopniowo: najpierw nowe i zmieniane pliki, a obecne błędy zapisujesz jako stan wyjściowy, którego nie wolno pogarszać. Przejście z JavaScriptu na TypeScript to osobna karta decyzji, tak samo linter i zestaw reguł (w JS/TS rekomendowany Oxlint, w TypeScripcie z `--type-aware`; inne opcje: ESLint, Biome). Dodaj skrypty sprawdzające do package.json i wpisz je do CLAUDE.md jako obowiązkowe przed uznaniem pracy za skończoną. Poza zapisanym stanem wyjściowym nie wyłączasz reguł i nie dodajesz wyjątków po to, żeby sprawdzenie przeszło. Gdy projekt już to ma, zostaje tak, jak działa; sprzeczność z wybranym trybem rozstrzygasz kartą.",
          "references": [
            {
              "label": "TypeScript Handbook",
              "url": "https://www.typescriptlang.org/docs/handbook/intro.html"
            },
            {
              "label": "Oxlint",
              "url": "https://oxc.rs/docs/guide/usage/linter.html"
            }
          ]
        },
        {
          "id": "logic-tests",
          "title": "Testy logiki pisane przed kodem",
          "layer": "skill",
          "recommended": "always",
          "recommendedReason": "Nie czytasz kodu, więc testy są jedynym dowodem, że logika działa i nie psuje się po zmianach.",
          "summary": "Test to mały program, który sprawdza, czy kod robi to, co powinien. Dla logiki aplikacji (dodanie węzła, przeniesienie gałęzi, cofnij, zapis i odczyt mapy) agent najpierw pisze test opisujący oczekiwane zachowanie, a dopiero potem kod.",
          "benefit": "Rzeczy raz zrobione nie psują się po cichu przy następnych zmianach.",
          "cost": "Agent pracuje trochę wolniej i zużywa więcej tokenów (z nich liczy się zużycie limitu Claude'a).",
          "centrala": {
            "skills": [
              "testy-najpierw"
            ],
            "rules": [
              "praca z kodem/logika"
            ]
          }
        },
        {
          "id": "pre-commit",
          "title": "Bramka przed commitem",
          "layer": "automation",
          "recommended": "always",
          "recommendedReason": "Bez bramki sprawdzenia łatwo pominąć. Z bramką zepsuta wersja nie trafia do historii.",
          "summary": "Sprawdzenie kodu (np. testy), zanim zmiana trafi do historii projektu (commit = zapis zmiany w historii gita). Formatowanie, typy i testy uruchamiają się same przed każdym commitem, a commit z błędami nie przechodzi.",
          "benefit": "W historii projektu są tylko wersje, które przeszły sprawdzenie.",
          "cost": "Każdy commit trwa od kilku do kilkunastu sekund dłużej.",
          "centrala": null,
          "agentNotes": "Bramka `.githooks/pre-commit` ze wzoru pilnuje sekretów i stylów (`narzedzia/style-zmienne.js`: kolory, odstępy i zaokrąglenia ze zmiennych w `:root`; stare miejsca w `narzedzia/style-wyjatki.txt`, blokowane tylko nowe). Gdy projekt ma własny hook, który się od niej różni: różnice słowami i wersja wzoru z komendami projektu w `SPRAWDZANE` i `SPRAWDZENIE`, po zgodzie. Przy „zawsze” ustaw je tak jak w `/nowy-projekt` (krok 5), gdy projekt ma formatowanie, typy albo testy. Przy „pomiń” zostaje sama ochrona sekretów.",
          "references": [
            {
              "label": "Matt Pocock: setup-pre-commit",
              "url": "https://github.com/mattpocock/skills/blob/abeeaf95660ba9e8b7c753eb38f441ca707a8823/skills/misc/setup-pre-commit/SKILL.md"
            },
            {
              "label": "Husky: dokumentacja",
              "url": "https://typicode.github.io/husky/"
            }
          ]
        },
        {
          "id": "see-it-work",
          "title": "Agent sam ogląda efekt",
          "layer": "rule",
          "recommended": "always",
          "recommendedReason": "Testy nie widzą ekranu. Agent, który sam obejrzał efekt, rzadziej oddaje coś, co nie działa.",
          "summary": "Zanim agent powie „gotowe”, uruchamia aplikację i sprawdza zmianę w przeglądarce tak, jak zrobiłby to użytkownik.",
          "benefit": "Rzadziej słyszysz „gotowe”, po czym nic nie działa.",
          "cost": "Więcej czasu i tokenów (z nich liczy się zużycie limitu Claude'a) na zadanie.",
          "centrala": {
            "skills": [],
            "rules": [
              "praca z kodem/zmiana widoczna na ekranie nie jest skończona dopóki",
              "praca z kodem/panel podglądu"
            ]
          }
        },
        {
          "id": "end-to-end-tests",
          "title": "Testy głównych ścieżek w przeglądarce",
          "layer": "automation",
          "recommended": "propose",
          "recommendedReason": "Mają sens dopiero, gdy aplikacja ma działającą ścieżkę, i wymagają pielęgnacji.",
          "summary": "Ścieżka to typowy przebieg pracy od początku do końca. Automat klika po aplikacji jak użytkownik: tworzy mapę, dodaje węzły, zapisuje, otwiera ponownie.",
          "benefit": "Pewność, że podstawowe ścieżki działają po każdej większej zmianie.",
          "cost": "Wolniejsze niż testy logiki i wymagają poprawek, gdy zmienia się wygląd.",
          "centrala": null,
          "agentNotes": "Zaproponuj, gdy aplikacja ma pierwszą ścieżkę działającą od początku do końca. Zacznij od 3-5 scenariuszy. Uruchamiaj je przed wydaniem i po większych zmianach, nie przy każdym commicie. Gdy projekt już to ma, zostaje tak, jak działa; sprzeczność z wybranym trybem rozstrzygasz kartą.",
          "references": [
            {
              "label": "Playwright: wprowadzenie",
              "url": "https://playwright.dev/docs/intro"
            }
          ]
        },
        {
          "id": "independent-review",
          "title": "Niezależny przegląd większych zmian",
          "layer": "skill",
          "recommended": "always",
          "recommendedReason": "Nie przeglądasz kodu, więc druga para oczu zastępuje Twój przegląd.",
          "summary": "Po większej zmianie drugi agent, który nie widział rozmowy, czyta samą zmianę i szuka błędów oraz zbędnych komplikacji.",
          "benefit": "Druga para oczu łapie to, co autor przeoczył. Kod wolniej zarasta.",
          "cost": "Dodatkowe tokeny (z nich liczy się zużycie limitu Claude'a) przy większych zmianach.",
          "centrala": {
            "skills": [],
            "rules": [
              "praca z kodem/po zmianie w więcej niż jednym pliku logiki"
            ]
          }
        },
        {
          "id": "engineering",
          "title": "Porządny kod",
          "layer": "rule",
          "recommended": "always",
          "recommendedReason": "Czytelny kod to mniej błędów przy każdej kolejnej zmianie.",
          "summary": "Komentarze tylko tam, gdzie kod sam nie powie, bez funkcji na zapas, a błędy widoczne zamiast ukrytych za pustym wynikiem. Gdy projekt ma już własne zwyczaje (konwencje), wygrywają one.",
          "benefit": "Kod łatwiej zmienić za miesiąc.",
          "cost": "Jedna linia zasad.",
          "centrala": {
            "skills": [],
            "rules": [
              "praca z kodem/pisanie kodu"
            ]
          }
        },
        {
          "id": "css-ui",
          "title": "Porządny interfejs",
          "layer": "skill",
          "recommended": "always",
          "recommendedReason": "Dostępność i stany interfejsu łatwo pominąć, a trudno dorobić później.",
          "summary": "Interfejs to to, co widać i klika się na ekranie. Agent dba o układ w CSS (języku opisującym wygląd), kolory i odstępy zapisane raz pod nazwą (np. „kolor-główny”), wygląd przycisków i pól w każdym stanie (np. wyłączony, z błędem) i dostępność: czytelne nazwy, widoczne zaznaczenie przy obsłudze klawiaturą, jasne błędy formularzy. Ten sam interfejs działa na telefonie i komputerze, a animacje szanują systemowe „ogranicz ruch”.",
          "benefit": "Interfejs działa też z klawiatury i z czytnikiem ekranu (programem, który czyta ekran na głos).",
          "cost": "Brak w projekcie bez ekranu.",
          "centrala": {
            "skills": [
              "css-ui"
            ],
            "rules": []
          }
        }
      ]
    },
    {
      "id": "proby",
      "title": "Próby i błędy",
      "summary": "Telefon, spojrzenie obcej osoby i naprawianie.",
      "practices": [
        {
          "id": "user-roleplay",
          "title": "Symulowani użytkownicy",
          "layer": "skill",
          "recommended": "propose",
          "recommendedReason": "Przydaje się, gdy aplikacja ma działającą ścieżkę od początku do końca.",
          "summary": "Persona to wymyślony typ użytkownika, np. ktoś, kto pierwszy raz widzi aplikację. Agent wciela się w kilka różnych person, a każda osobno przechodzi aplikację po zrzutach ekranu. Na koniec raport: gdzie się gubią. Uruchamiasz sam (/symulacja-uzytkownikow); rażące błędy agent zgłasza i bez tego.",
          "benefit": "Widzisz aplikację oczami kogoś, kto jej nie zna.",
          "cost": "Dużo tokenów (z nich liczy się zużycie limitu Claude'a) na jeden przebieg.",
          "centrala": {
            "skills": [
              "symulacja-uzytkownikow"
            ],
            "rules": []
          }
        },
        {
          "id": "on-phone",
          "title": "Sprawdzenie na telefonie",
          "layer": "skill",
          "recommended": "propose",
          "recommendedReason": "Potrzebne tylko w aplikacji, której używa się na telefonie.",
          "summary": "Agent najpierw sprawdza sam w podglądzie w rozmiarze telefonu. Na Twój telefon przechodzi tylko z tym, czego podgląd nie pokaże (prawdziwy dotyk, płynność, zachowanie Androida), i wtedy steruje nim sam przez kabel USB.",
          "benefit": "Wychodzą błędy, których nie pokaże przeglądarka na komputerze, a Ty tylko podłączasz telefon.",
          "cost": "Telefon z włączonym debugowaniem USB i kabel; bez kabla – serwer podglądu przez domowe Wi-Fi.",
          "centrala": {
            "skills": [
              "na-telefonie"
            ],
            "rules": [
              "praca z kodem/przed prośbą o sprawdzenie na prawdziwym telefonie sprawdzasz"
            ]
          }
        },
        {
          "id": "debugging",
          "title": "Naprawa metodą, nie zgadywaniem",
          "layer": "skill",
          "recommended": "always",
          "recommendedReason": "Zgadywanie przy błędach często psuje kolejne rzeczy. Metoda trwa dłużej, ale usuwa przyczynę.",
          "summary": "Agent najpierw doprowadza do tego, że błąd da się wywołać jedną komendą. Potem wypisuje kilka możliwych przyczyn (hipotez), sprawdza je po kolei i na koniec dodaje test, który pilnuje, żeby błąd nie wrócił.",
          "benefit": "Błędy są naprawiane u źródła zamiast zaklejane.",
          "cost": "Naprawa trudnego błędu trwa dłużej, za to rzadziej wraca.",
          "centrala": {
            "skills": [
              "naprawa"
            ],
            "rules": []
          }
        }
      ]
    },
    {
      "id": "rozmowa",
      "title": "Rozmowa",
      "summary": "Jak Claude pyta, tłumaczy i zdaje raport.",
      "practices": [
        {
          "id": "decision-cards",
          "title": "Karty decyzji",
          "layer": "rule",
          "recommended": "always",
          "recommendedReason": "To Twoja aplikacja. Bez kart agent po cichu podejmuje decyzje, które potem trudno odkręcić.",
          "summary": "Przy decyzji o wyglądzie, działaniu albo technologii agent pokazuje dwie lub trzy opcje, skutek każdej, jej koszt i swoją rekomendację. Jedna decyzja na wiadomość.",
          "benefit": "Wybierasz świadomie, a agent nie decyduje za Ciebie o produkcie.",
          "cost": "Więcej krótkich pytań w trakcie pracy.",
          "centrala": {
            "skills": [],
            "rules": [
              "jak ze mną pracować/kartą decyzji do klikania askuserquestion 2 3 opcje"
            ]
          }
        },
        {
          "id": "plain-language",
          "title": "Prosty język",
          "layer": "rule",
          "recommended": "always",
          "recommendedReason": "Decyzję można podjąć tylko wtedy, gdy rozumie się, czego dotyczy.",
          "summary": "Agent wyjaśnia nowe pojęcie przy pierwszym użyciu, najlepiej na przykładzie z Twojej aplikacji, i nie zasypuje Cię żargonem. Gdy masz coś zrobić sam, dostajesz numerowane kroki z gotowymi komendami. Przy gotowym narzędziu raport zawiera krótką instrukcję użycia, a wyniki Twoich komend agent czyta sam z pliku.",
          "benefit": "Rozumiesz, co się dzieje, bez szukania każdego słowa.",
          "cost": "Odpowiedzi bywają odrobinę dłuższe.",
          "centrala": {
            "skills": [],
            "rules": [
              "jak ze mną pracować/po polsku prosto i krótko",
              "jak ze mną pracować/gdy coś mam zrobić sam",
              "jak ze mną pracować/komenda którą muszę uruchomić sam a której wynik",
              "jak ze mną pracować/opisuj decyzje i kształt rozwiązania kod pokazuj tylko",
              "jak ze mną pracować/polecenie dwuznaczne jedno zdanie jak je rozumiesz kilka"
            ]
          }
        },
        {
          "id": "honest-report",
          "title": "Uczciwy raport po zadaniu",
          "layer": "rule",
          "recommended": "always",
          "recommendedReason": "Nic nie kosztuje, a od razu widać, czemu można ufać.",
          "summary": "Każde zadanie kończy się trzema punktami: co zrobiłem, jak to sprawdziłem, czego nie sprawdziłem. Drobne poprawki i sprawdzenia, które agent może zrobić sam, robi przed raportem, zamiast oddawać je Tobie jako „następny krok”.",
          "benefit": "Wiesz, na ile możesz ufać słowu „gotowe”.",
          "cost": "Nic.",
          "centrala": {
            "skills": [],
            "rules": [
              "jak ze mną pracować/koniec zadania",
              "jak ze mną pracować/pod koniec kroku usuwasz własne pliki robocze szkice"
            ]
          }
        },
        {
          "id": "proactive-hints",
          "title": "Podpowiedzi przy okazji",
          "layer": "rule",
          "recommended": "always",
          "recommendedReason": "Dobre praktyki poznajesz w chwili, gdy są potrzebne, a nic nie dzieje się bez Twojej zgody.",
          "summary": "Na końcu zadania agent może dodać jedną lub dwie podpowiedzi: dobrą praktykę, której Ci brakuje, albo rzecz wartą zrobienia w następnej kolejności.",
          "benefit": "Poznajesz dobre praktyki dokładnie wtedy, gdy są Ci potrzebne.",
          "cost": "Czasem podpowiedź będzie nietrafiona.",
          "centrala": {
            "skills": [],
            "rules": [
              "jak ze mną pracować/na koniec najwyżej dwie podpowiedzi każda z jednym",
              "jak ze mną pracować/zaproponuj w porę"
            ]
          }
        },
        {
          "id": "re-explain",
          "title": "Hasło „czekaj, nie rozumiem”",
          "layer": "skill",
          "recommended": "always",
          "recommendedReason": "Nic nie kosztuje, dopóki go nie użyjesz.",
          "summary": "Skill (zapisana procedura agenta) uruchamiany krótką komendą, po której agent tłumaczy ostatnią wiadomość jeszcze raz: prościej, z kontekstem i na przykładzie.",
          "benefit": "Jedno słowo zamiast opisywania, czego nie rozumiesz.",
          "cost": "Nic.",
          "centrala": {
            "skills": [
              "nie-rozumiem"
            ],
            "rules": []
          }
        },
        {
          "id": "learning-mode",
          "title": "Tryb nauki",
          "layer": "skill",
          "recommended": "propose",
          "recommendedReason": "Zabiera czas i tokeny, więc ma sens tylko wtedy, gdy chcesz się uczyć.",
          "summary": "Na Twoją prośbę agent przygotowuje krótkie lekcje o tym, co właśnie powstaje w Twoim projekcie, i pamięta, czego już się nauczyłeś.",
          "benefit": "Uczysz się na własnej aplikacji, a nie na abstrakcyjnych przykładach.",
          "cost": "Czas na lekcje i sporo tokenów (z nich liczy się zużycie limitu Claude'a). Osobny folder z materiałami.",
          "centrala": null,
          "agentNotes": "Skill wywoływany przez użytkownika. Źródło jest rozbudowane (lekcje HTML, zapis postępów, lista zasobów). Zacznij od małej wersji: cel nauki, jedna krótka lekcja powiązana z bieżącą pracą, zapis tego, co opanowane. Rozbudowuj dopiero, gdy użytkownik z tego korzysta.",
          "references": [
            {
              "label": "Matt Pocock: teach",
              "url": "https://github.com/mattpocock/skills/blob/abeeaf95660ba9e8b7c753eb38f441ca707a8823/skills/productivity/teach/SKILL.md"
            }
          ]
        },
        {
          "id": "one-by-one",
          "title": "Po jednym na raz",
          "layer": "skill",
          "recommended": "always",
          "recommendedReason": "Długa lista naraz łatwo przytłacza, a skill (zapisana procedura agenta) włącza się tylko przy dłuższych wynikach.",
          "summary": "Dłuższy wynik albo problem agent podaje po jednym elemencie na wiadomość i czeka na Twoją odpowiedź.",
          "benefit": "Każdą rzecz rozumiesz, zanim przyjdzie następna.",
          "cost": "Więcej wiadomości.",
          "centrala": {
            "skills": [
              "po-kolei"
            ],
            "rules": []
          }
        },
        {
          "id": "terminal-walkthrough",
          "title": "Komendy w terminalu krok po kroku",
          "layer": "skill",
          "recommended": "always",
          "recommendedReason": "Zmiany w systemie robisz Ty, więc każda komenda powinna być sprawdzona, zanim pójdzie następna.",
          "summary": "Terminal to okno do wpisywania komend. Gdy coś trzeba zmienić w systemie poza projektem (np. zainstalować program), agent podaje jedną sprawdzoną komendę, Ty ją uruchamiasz i wklejasz wynik.",
          "benefit": "Wiesz, co robi każda komenda, a błąd wychodzi od razu.",
          "cost": "Wolniej niż jeden długi skrypt.",
          "centrala": {
            "skills": [
              "komendy-po-jednej"
            ],
            "rules": []
          }
        }
      ]
    },
    {
      "id": "pamiec",
      "title": "Pamięć i porządek",
      "summary": "Co przechodzi do następnej rozmowy.",
      "practices": [
        {
          "id": "fresh-docs",
          "title": "Aktualna dokumentacja zamiast pamięci modelu",
          "layer": "rule",
          "recommended": "always",
          "recommendedReason": "Wiedza modelu o bibliotekach bywa nieaktualna, a narzędzia zmieniają się z wersji na wersję.",
          "summary": "Model (sztuczna inteligencja, na której działa agent) zna narzędzia z chwili, gdy go uczono, a one się zmieniają. Zanim agent użyje biblioteki (gotowego kodu innych autorów, np. Capacitora do aplikacji na telefon), sprawdza oficjalną dokumentację dla wersji, którą masz w projekcie, i mówi, co sprawdził.",
          "benefit": "Mniej kodu pisanego pod nieaktualną wersję narzędzia.",
          "cost": "Chwila na czytanie przy pierwszym użyciu każdego narzędzia.",
          "centrala": {
            "skills": [],
            "rules": [
              "praca z kodem/przed użyciem biblioteki sprawdź oficjalną dokumentację dla wersji"
            ]
          }
        },
        {
          "id": "learn-from-corrections",
          "title": "Zasady uczą się z poprawek",
          "layer": "rule",
          "recommended": "always",
          "recommendedReason": "Nie musisz z góry wiedzieć, czego potrzebujesz. Zasady powstają z prawdziwych sytuacji, a nie z listy.",
          "summary": "Gdy drugi raz poprawiasz agenta w tej samej sprawie, powtarzasz tę samą prośbę albo jakaś zasada Ci przeszkadza, agent proponuje jedną linię zmiany: dopisać, złagodzić albo usunąć zasadę. Zmiana wchodzi po Twojej zgodzie. Co jakiś czas `/post-mortem` szuka powtórek w Twoich rozmowach. Wnioski przydatne wszędzie przekazuje do centrali, a w centrali zbiera je ze wszystkich projektów.",
          "benefit": "Konfiguracja dopasowuje się do tego, jak naprawdę pracujesz, a formularz jest tylko punktem startu.",
          "cost": "Od czasu do czasu jedno krótkie pytanie w trakcie pracy.",
          "centrala": {
            "skills": [
              "post-mortem"
            ],
            "rules": [
              "jak ze mną pracować/gdy poprawiam cię drugi raz w tej samej"
            ]
          }
        },
        {
          "id": "handoff",
          "title": "Notatka przekazania",
          "layer": "skill",
          "recommended": "always",
          "recommendedReason": "Prawie każda sesja kończy się prośbą o notatkę, więc agent pisze ją sam po skończonym zadaniu.",
          "summary": "Gdy zadanie jest skończone i zapisane w historii (commit) albo sesja kończy się decyzjami, planem lub wynikami testów, agent sam zapisuje, co ustalono i co zostało do zrobienia, żeby nowa sesja zaczęła tam, gdzie skończyła ta. W trakcie długiej rozmowy zaproponuje notatkę wcześniej. Po notatce zaleci nową sesję, bo każdy krok długiej rozmowy kosztuje kilka razy więcej.",
          "benefit": "Długa praca nie gubi wątku, a nowa sesja nie zaczyna od zera. Nie musisz pamiętać o `/przekazanie`.",
          "cost": "Minuta na przeczytanie notatki i trochę tokenów na koniec zadania.",
          "centrala": {
            "skills": [
              "przekazanie"
            ],
            "rules": [
              "jak ze mną pracować/zadanie skończone i zacommitowane albo sesja zakończona decyzjami"
            ]
          }
        },
        {
          "id": "quick-start",
          "title": "Szybki start sesji",
          "layer": "skill",
          "recommended": "propose",
          "recommendedReason": "Przydaje się po przerwie albo gdy wypytanie było wcześniej, a teraz chcesz tylko puścić pracę.",
          "summary": "Na `/szybki-start` agent wypisuje ramowy plan projektu i bieżącego etapu (trzyma go w pliku planu), sam poprawia oczywiste niespójności między planem, notatką przekazania i historią, a potem robi po kolei kroki, które nie wymagają Ciebie. Sprawy dla Ciebie zbiera i zadaje wszystkie naraz na końcu, ponumerowane z rekomendacjami. Samo „dalej” zostaje bez przeglądu: bierze następny krok z notatki przekazania.",
          "benefit": "Jeden wpis daje aktualny plan i zrobioną pracę, a Ty odpowiadasz raz, numerami.",
          "cost": "Więcej tokenów na starcie sesji niż samo „dalej” (czytanie planu, decyzji i historii).",
          "centrala": {
            "skills": [
              "szybki-start"
            ],
            "rules": []
          }
        },
        {
          "id": "knowledge-base",
          "title": "Baza wiedzy z projektów",
          "layer": "skill",
          "recommended": "propose",
          "recommendedReason": "Przydaje się, gdy robisz kolejną aplikację podobną do poprzedniej; karty w bazie pochodzą z projektów autora centrali.",
          "summary": "Przy wyborze technologii agent zagląda do kart z doświadczeniami z wcześniejszych projektów: co się sprawdziło, wady, ograniczenia, pułapki i ocena autora. Mówi, z którego projektu to wiadomo, a gdy coś spoza bazy pasuje lepiej, też to pokazuje.",
          "benefit": "Następna aplikacja nie zaczyna od zera i nie powtarza tych samych błędów.",
          "cost": "Trochę tokenów przy wyborze technologii. Kartami trzeba się co jakiś czas zająć, bo fakty o wersjach się starzeją.",
          "centrala": {
            "skills": [
              "wiedza"
            ],
            "rules": []
          }
        },
        {
          "id": "retro",
          "title": "Przegląd zasad co jakiś czas",
          "layer": "skill",
          "recommended": "propose",
          "recommendedReason": "Ma sens po tygodniu lub dwóch pracy, gdy widać, które zasady pomagają.",
          "summary": "Raz na tydzień lub dwa agent sprawdza, które zasady, skille (zapisane procedury) i automaty przeszkadzają, są zbędne albo nieaktualne, i proponuje zmiany. Każdą zatwierdzasz Ty.",
          "benefit": "Konfiguracja dopasowuje się do Ciebie, zamiast się zestarzeć.",
          "cost": "Kwadrans co jakiś czas.",
          "centrala": {
            "skills": [
              "przeglad-zasad"
            ],
            "rules": []
          }
        },
        {
          "id": "project-review",
          "title": "Krytyczna ocena całego projektu",
          "layer": "skill",
          "recommended": "propose",
          "recommendedReason": "Ma sens, gdy projekt ma już trochę kodu, danych i planu, a Ty chcesz spojrzeć na całość.",
          "summary": "Na „oceń projekt” agent czyta cały projekt bez zmieniania czegokolwiek i ocenia go zawsze w tych samych czterech częściach: sens i podejście (czy problem jest prawdziwy i czy nie ma już gotowego rozwiązania), treść (czy dane i teksty są prawdziwe i mają źródło), technika (kod, testy, przestrzeganie zasad) i plan. Każda uwaga ma dowód, a na koniec dostajesz najważniejsze sprawy i poprawki do przyjęcia. Uruchamiasz sam (/ocena-projektu); rażące błędy agent zgłasza i bez tego.",
          "benefit": "Ocena za każdym razem w tym samym zakresie i formie, niezależnie od tego, jak o nią poprosisz.",
          "cost": "Sporo tokenów (z nich liczy się zużycie limitu Claude'a) na jedno czytanie całego projektu.",
          "centrala": {
            "skills": [
              "ocena-projektu"
            ],
            "rules": []
          }
        },
        {
          "id": "skill-authoring",
          "title": "Twoje skille pisane po Twojemu",
          "layer": "rule",
          "recommended": "always",
          "recommendedReason": "Konfiguracja, której nie da się przeczytać w kilka minut, przestaje być Twoja.",
          "summary": "Skill to zapisana procedura agenta na konkretną sytuację, np. /naprawa przy błędzie. Agent pisze skille i zasady krótko, Twoim językiem, bez wstępów i objaśnień. To, po co coś jest i jak to wyłączyć, zapisuje w jednym miejscu: w mapie konfiguracji.",
          "benefit": "Znasz swoją konfigurację i panujesz nad nią, zamiast mieć czarną skrzynkę.",
          "cost": "Nic.",
          "centrala": {
            "skills": [],
            "rules": [
              "jak ze mną pracować/moje zasady i skille"
            ]
          }
        },
        {
          "id": "subagents",
          "title": "Podagenci dla niezależnych części",
          "layer": "rule",
          "recommended": "always",
          "recommendedReason": "Niezależne części idą równolegle, a główna rozmowa zostaje krótka.",
          "summary": "Podagent to osobny pomocnik, którego agent uruchamia do jednej dużej części zadania, np. jeden poprawia ekran, a drugi zapis danych. Drobiazgi agent robi sam po kolei, a podagenci pracują taniej: na słabszym modelu (Sonnet) albo, gdy sami muszą coś rozstrzygnąć w kodzie, na mocniejszym (Opus) z niskim wysiłkiem; zapis Twoich danych i zabezpieczenia robi mocniejszy model z wysokim wysiłkiem. Plan ma punkt „które kroki równolegle”. Twoje „ok” na plan oznacza zgodę, żeby te kroki zrobili osobni podagenci.",
          "benefit": "Większe zadania kończą się szybciej.",
          "cost": "Więcej zużytych tokenów (z nich liczy się zużycie limitu Claude'a) naraz: każdy podagent zaczyna od zera.",
          "centrala": {
            "skills": [],
            "rules": [
              "jak ze mną pracować/moje ok na plan to wyraźna prośba o",
              "jak ze mną pracować/zadanie z kilkoma niezależnymi problemami"
            ]
          }
        },
        {
          "id": "tokens",
          "title": "Oszczędne czytanie",
          "layer": "rule",
          "recommended": "always",
          "recommendedReason": "Mniej czytania to dłuższe sesje bez utraty wątku.",
          "summary": "Agent nie czyta całych plików, tylko szuka w nich i czyta potrzebne fragmenty. W trakcie pracy testuje jeden obszar, a całość przed commitem (zapisem zmiany w historii). Zrzuty ekranu robi tylko przy zmianach wyglądu.",
          "benefit": "Dłuższe rozmowy i mniejsze zużycie tokenów (z nich liczy się limit Claude'a).",
          "cost": "Brak.",
          "centrala": {
            "skills": [],
            "rules": [
              "jak ze mną pracować/tokeny"
            ]
          }
        }
      ]
    }
  ],
  "toolbox": [
    {
      "id": "fallow",
      "name": "fallow",
      "kind": "narzędzie",
      "url": "https://fallow.tools/docs/",
      "repository": "https://github.com/fallow-rs/fallow",
      "license": "MIT",
      "whatItDoes": "Analizuje projekt w TypeScripcie lub JavaScripcie: nieużywany kod, duplikaty, miejsca o dużej złożoności, zależności cykliczne i granice architektury. Ma wiersz poleceń i serwer MCP, a repozytorium fallow-rs/fallow-skills zawiera skille dla agentów.",
      "relevantWhen": "Projekt jest w TypeScripcie lub JavaScripcie i ma już trochę kodu. Szczególnie przydatne, gdy użytkownik nie czyta kodu, bo wyłapuje zarastanie, którego nikt inny nie zauważy.",
      "cost": "Nowa zależność deweloperska i kolejne sprawdzenie do pilnowania."
    },
    {
      "id": "impeccable",
      "name": "Impeccable",
      "kind": "zestaw skilli",
      "url": "https://impeccable.style",
      "repository": "https://github.com/pbakaus/impeccable",
      "license": "Apache-2.0",
      "whatItDoes": "Zestaw skilli i komend, który daje agentowi słownictwo projektowe: dopracowanie wyglądu, krytyka i audyt interfejsu, wykrywanie typowych wad interfejsów generowanych przez AI.",
      "relevantWhen": "Projekt ma interfejs użytkownika, a użytkownikowi zależy na wyglądzie.",
      "cost": "Cudzy zestaw skilli: użytkownik go nie pisał i nie zna go tak jak własnych. Przedstaw to wprost jako koszt."
    }
  ]
};
