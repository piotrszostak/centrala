// Logika startu projektu: stan i jego zapis, pominięte pytania, zasady z odpowiedzi i prompt. Czyste funkcje, bez DOM
// (używa ich strona i test w node).
'use strict';
(function (eksport) {
  const BRAK = '(brak odpowiedzi)';
  // Nazwy poziomów dla danych projektu bez levelName; dane sprzed poziomów mają tylko isolation.
  const POZIOMY = { izolacja: 'Izolacja', pytania: 'Projekt i pytania', swobodnie: 'Swobodnie', kontener: 'Kontener' };

  const lista = w => (Array.isArray(w) ? w : [w]).filter(Boolean);
  const wartosci = (stan, id) => lista(stan.answers[id]);
  const ma = (stan, id, w) => wartosci(stan, id).includes(w);
  const obiekt = w => (w && typeof w === 'object' && !Array.isArray(w) ? w : {});
  const tekstZ = w => (typeof w === 'string' ? w : '');

  // Kolejne linie tekstu użytkownika wcięte, żeby nie rozbiły listy.
  function wciecie(tekst, odstep = '  ') {
    return tekst.trim().split(/\r?\n/).map(l => l.trimEnd()).join(`\n${odstep}`);
  }

  // Powód jako ciąg dalszy zdania „…, bo …”; skrótowce i nazwy własne zostają wielką literą.
  function malaLitera(t) {
    return /^(\p{Lu}\p{Lu}|Claude|Git)/u.test(t) ? t : t[0].toLowerCase() + t.slice(1);
  }

  // Bez projektu (podgląd w centrali) strona pokazuje polecany poziom jako przykład.
  function poziom(projekt) {
    if (!projekt) return { id: 'izolacja', nazwa: POZIOMY.izolacja };
    const id = projekt.level || (projekt.isolation ? 'izolacja' : 'pytania');
    return { id, nazwa: projekt.levelName || POZIOMY[id] || id };
  }

  // W Chromium wszystkie pliki z dysku mają wspólną pamięć, więc każdy projekt ma swój klucz.
  const kluczZapisu = projekt => `centrala-wywiad:${projekt ? projekt.path : 'podglad'}`;

  function domyslnaOdpowiedz(q) {
    if (q.type === 'text') return '';
    const polecane = q.options.filter(o => o.recommended).map(o => o.value);
    return q.type === 'multi' ? polecane : polecane[0] || '';
  }

  // Odpowiedź z zapisu, o ile nadal pasuje do pytania; undefined, gdy nie.
  function zapisanaOdpowiedz(q, zapisana) {
    if (q.type === 'text') return typeof zapisana === 'string' ? zapisana : undefined;
    const znane = q.options.map(o => o.value);
    if (q.type === 'single') return znane.includes(zapisana) ? zapisana : undefined;
    if (!Array.isArray(zapisana)) return undefined;
    const nadal = znane.filter(w => zapisana.includes(w));
    return nadal.length || !zapisana.length ? nadal : undefined;
  }

  function etykiety(q, stan) {
    return q.options.filter(o => ma(stan, q.id, o.value));
  }

  function maOdpowiedz(q, stan) {
    return q.type === 'text' ? Boolean(stan.answers[q.id].trim()) : wartosci(stan, q.id).length > 0;
  }

  // Odpowiedź do podsumowania: krótki tekst, null gdy jej brak.
  function skrot(q, stan) {
    if (!maOdpowiedz(q, stan)) return null;
    return q.type === 'text' ? stan.answers[q.id].trim() : etykiety(q, stan).map(o => o.label).join(', ');
  }

  function samTerminal(stan) {
    const p = wartosci(stan, 'platform');
    return p.length === 1 && p[0] === 'terminal';
  }

  function bezTelefonu(stan) {
    const p = wartosci(stan, 'platform');
    return p.length > 0 && !p.includes('web') && !p.includes('android');
  }

  // Powód, dla którego pytanie nie ma tu sensu, albo null. Ekran pokazuje pytanie dalej, z tym zdaniem zamiast opcji.
  function powodPominiecia(id, stan, projekt) {
    if (id === 'phone' && bezTelefonu(stan)) return 'Ta aplikacja nie działa na telefonie.';
    if ((id === 'look' || id === 'theme') && samTerminal(stan)) return 'Skrypt w terminalu nie ma ekranu do zaprojektowania.';
    if (id === 'sync' && ma(stan, 'storage', 'none')) return 'Aplikacja niczego nie zapisuje, więc nie ma czego przenosić.';
    if (id === 'tools' && poziom(projekt).id === 'kontener') return 'Na poziomie „Kontener” cały Claude już działa w kontenerze.';
    return null;
  }

  // Praktyki ustawione przez odpowiedzi: jedna odpowiedź zamiast drugiego pytania o to samo.
  function zOdpowiedzi(stan) {
    const w = {};
    const ustaw = (ids, tryb, id) => { for (const p of ids) w[p] = { tryb, pytanie: id }; };
    if (ma(stan, 'look', 'sketch')) ustaw(['sketch'], 'always', 'look');
    if (ma(stan, 'look', 'mockups')) ustaw(['drawing-board'], 'always', 'look');
    if (ma(stan, 'look', 'given')) ustaw(['drawing-board'], 'skip', 'look');
    if (ma(stan, 'look', 'simple')) ustaw(['sketch', 'prototype', 'drawing-board'], 'skip', 'look');
    if (ma(stan, 'phone', 'android-usb')) ustaw(['on-phone'], 'always', 'phone');
    if (ma(stan, 'phone', 'none')) ustaw(['on-phone'], 'skip', 'phone');
    if (ma(stan, 'storage', 'none')) ustaw(['user-data'], 'skip', 'storage');
    if (ma(stan, 'publish', 'public')) ustaw(['remote-backup'], 'skip', 'publish');
    if (ma(stan, 'publish', 'private')) ustaw(['remote-backup'], 'always', 'publish');
    if (ma(stan, 'talk', 'learn')) ustaw(['learning-mode'], 'always', 'talk');
    if (ma(stan, 'talk', 'code')) ustaw(['learning-mode'], 'skip', 'talk');
    if (ma(stan, 'checkIns', 'irreversible')) ustaw(['grilling', 'plain-plan'], 'propose', 'checkIns');
    // Na końcu: wygrywa z odpowiedziami na pytania, które przez wybór miejsca są pominięte.
    if (bezTelefonu(stan)) ustaw(['on-phone'], 'skip', 'platform');
    if (samTerminal(stan)) {
      ustaw(['sketch', 'prototype', 'drawing-board', 'css-ui', 'end-to-end-tests', 'user-roleplay'], 'skip', 'platform');
    }
    return w;
  }

  // To, o co wywiad nie pyta, a co Claude przyjmie. Pokazane na ostatnim ekranie, żeby nic nie było ukryte.
  function zalozenia(stan) {
    const w = ['Rozmowa, zasady i dokumentacja są po polsku.'];
    if (ma(stan, 'publish', 'public')) w.push('Kod dostaje licencję MIT i krótkie README po angielsku.');
    if (ma(stan, 'platform', 'web') && ma(stan, 'offline', 'yes')) w.push('Stronę da się dodać do ekranu telefonu.');
    if (ma(stan, 'storage', 'device') || ma(stan, 'storage', 'file')) w.push('Nowa wersja aplikacji zawsze wczyta stare dane.');
    w.push('Każda płatna albo zamknięta rzecz wymaga Twojej zgody.');
    return w;
  }

  // Zdanie pod opcjami; null, gdy polecanej nie ma albo nie ma powodu.
  function powodPolecenia(q) {
    const polecana = q.options.find(o => o.recommended);
    return polecana && polecana.recommendedReason ? `Polecane, bo ${malaLitera(polecana.recommendedReason)}` : null;
  }

  function liniaPytania(q, stan, projekt) {
    const pominiete = powodPominiecia(q.id, stan, projekt);
    if (pominiete) return `- ${q.label} [${q.id}]: (nie dotyczy: ${pominiete})`;
    let odp = q.optional ? '(nic)' : BRAK;
    if (maOdpowiedz(q, stan)) {
      odp = q.type === 'text' ? wciecie(stan.answers[q.id]) : etykiety(q, stan).map(o => `${o.label} (${o.value})`).join(', ');
    }
    const dopisek = (stan.notes[q.id] || '').trim();
    return `- ${q.label} [${q.id}]: ${odp}${dopisek && `\n  Dopowiedziane: ${wciecie(dopisek, '    ')}`}`;
  }

  function liniaProjektu(projekt) {
    if (!projekt) return ['- Brak danych projektu (wywiad otwarty w centrali, nie w projekcie): ustal je w rozpoznaniu.'];
    const takNie = w => (w ? 'tak' : 'nie');
    const p = poziom(projekt);
    return [
      `- Nazwa: ${projekt.name}`,
      `- Folder: ${projekt.path}`,
      `- Poziom wpływu na komputer: ${p.nazwa} (level: ${p.id})`,
      `- Izolacja: ${projekt.isolation ? 'włączona' : 'wyłączona'} (isolation: ${Boolean(projekt.isolation)})`,
      `- Kod w folderze przed startem: ${takNie(projekt.hadCode)} (hadCode)`,
      `- Własne CLAUDE.md przed startem: ${takNie(projekt.hadClaudeMd)} (hadClaudeMd)`,
      `- Projekt był już z centrali: ${takNie(projekt.hadCentrala)} (hadCentrala)`,
      `- Wersja centrali: ${projekt.centralaVersion || '(nieznana)'}`,
    ];
  }

  function wywiad(katalog) {
    const pytania = katalog.chapters.flatMap(r => r.questions);
    const praktyki = katalog.practiceGroups.flatMap(g => g.practices);
    const idEkranow = [...katalog.chapters, katalog.rulesScreen, katalog.summaryScreen].map(e => e.id);
    const idTrybow = katalog.modes.map(m => m.id);
    const pytanie = id => pytania.find(q => q.id === id);

    // --- stan i zapis ---

    function domyslnyStan() {
      return {
        version: katalog.version,
        answers: Object.fromEntries(pytania.map(q => [q.id, domyslnaOdpowiedz(q)])),
        notes: {}, // dopisek pod pytaniem wyboru: { idPytania: tekst }
        practiceModes: {}, // tylko tryby zmienione ręcznie
        rulesNote: '',
        odwiedzone: [], // ekrany, z których już się wyszło
        miejsce: '', // adres ostatniego ekranu, np. „#dane/sync”
      };
    }

    // Zapis bywa z innej wersji katalogu albo zepsuty: zostaje z niego to, co nadal istnieje, reszta jest domyślna.
    function zeZapisu(zapisany) {
      const z = obiekt(zapisany);
      const stan = domyslnyStan();
      const [odpowiedzi, dopiski, tryby] = [z.answers, z.notes, z.practiceModes].map(obiekt);
      for (const q of pytania) {
        const odp = zapisanaOdpowiedz(q, odpowiedzi[q.id]);
        if (odp !== undefined) stan.answers[q.id] = odp;
        if (q.type !== 'text' && tekstZ(dopiski[q.id])) stan.notes[q.id] = dopiski[q.id];
      }
      for (const p of praktyki) if (idTrybow.includes(tryby[p.id])) stan.practiceModes[p.id] = tryby[p.id];
      stan.rulesNote = tekstZ(z.rulesNote);
      if (Array.isArray(z.odwiedzone)) stan.odwiedzone = idEkranow.filter(id => z.odwiedzone.includes(id));
      const miejsce = tekstZ(z.miejsce);
      if (idEkranow.includes(miejsce.slice(1).split('/')[0])) stan.miejsce = miejsce;
      return stan;
    }

    function wczytajStan(pamiec, projekt) {
      const zapis = pamiec.getItem(kluczZapisu(projekt));
      let odczytany = null;
      try {
        odczytany = JSON.parse(zapis);
      } catch {
        // Zepsuty zapis: start od polecanych.
      }
      return zeZapisu(odczytany);
    }

    function zapiszStan(pamiec, projekt, stan) {
      pamiec.setItem(kluczZapisu(projekt), JSON.stringify(stan));
    }

    // --- odpowiedzi i praktyki ---

    const obowiazkowe = (stan, projekt) => pytania.filter(q => !q.optional && !powodPominiecia(q.id, stan, projekt));

    // Pytania obowiązkowe bez odpowiedzi (nieobowiązkowe i pominięte się nie liczą).
    const braki = (stan, projekt) => obowiazkowe(stan, projekt).filter(q => !maOdpowiedz(q, stan));

    function postep(stan, projekt) {
      const razem = obowiazkowe(stan, projekt).length;
      return { razem, gotowe: razem - braki(stan, projekt).length };
    }

    // Tryb praktyki i skąd się wziął: „reczne” wygrywa z „odpowiedz”, a ta z „polecane”.
    function tryb(praktyka, stan) {
      const reczny = stan.practiceModes[praktyka.id];
      if (reczny) return { tryb: reczny, zrodlo: 'reczne' };
      const z = zOdpowiedzi(stan)[praktyka.id];
      if (z) return { tryb: z.tryb, zrodlo: 'odpowiedz', pytanie: pytanie(z.pytanie) };
      return { tryb: praktyka.recommended, zrodlo: 'polecane' };
    }

    function polecanyTryb(praktyka) {
      const { label } = katalog.modes.find(m => m.id === praktyka.recommended);
      return `„${label}”, bo ${malaLitera(praktyka.recommendedReason)}`;
    }

    // --- prompt ---

    // Zasady rozmowy od pierwszej wiadomości: te w CLAUDE.md powstaną dopiero po planie.
    function liniaRozmowy(stan) {
      const [mowa] = wartosci(stan, 'talk');
      const [pytaj] = wartosci(stan, 'checkIns');
      const [commity] = wartosci(stan, 'commits');
      const karty = tryb(praktyki.find(p => p.id === 'decision-cards'), stan).tryb !== 'skip';
      const forma = karty ? 'kartą decyzji (AskUserQuestion: 2–3 opcje ze skutkiem i kosztem, rekomendacja pierwsza)' : 'ponumerowanym pytaniem w tekście (2–3 opcje, rekomendacja pierwsza)';
      const linie = ['- Po polsku, jedna decyzja na wiadomość. Najpierw wynik, potem szczegóły.'];
      linie.push({
        learn: '- Przy okazji tłumaczysz, jak działa to, co powstaje; kod pokazujesz z krótkim objaśnieniem.',
        code: '- Pokazujesz kod i nie tłumaczysz podstaw programowania.',
      }[mowa] || '- Bez żargonu; nowe pojęcie wyjaśniasz przy pierwszym użyciu, na przykładzie z tego projektu. Kod pokazujesz tylko na prośbę.');
      linie.push({
        irreversible: `- Pytasz ${forma} tylko o rzeczy nieodwracalne, płatne i nowe biblioteki; resztę rozstrzygasz sam i wymieniasz jako założenia.`,
        often: `- Zatrzymujesz się przy każdym większym kroku: pokazujesz, co dalej, i pytasz ${forma}.`,
      }[pytaj] || `- Pytasz ${forma} przy każdej decyzji o wyglądzie i działaniu aplikacji, przy nowej bibliotece i rzeczach nieodwracalnych; drobiazgi techniczne rozstrzygasz sam i wymieniasz jako założenia.`);
      linie.push({
        agent: '- Commity: po każdym sprawdzonym kroku robisz commit sam, przez bramkę.',
        ask: '- Commity: przed każdym commitem pytasz mnie o zgodę.',
        none: '- Commity: nie robisz ich; mówisz, kiedy warto, i które pliki dodać.',
      }[commity] || '- Commity: zapytaj mnie, kto je robi.');
      linie.push('- Moje słowa („Dopowiedziane”, „Co jeszcze Claude ma wiedzieć”, uwagi do zasad) obowiązują od razu i wygrywają z wybraną opcją i z katalogiem.');
      return linie;
    }

    function liniaPraktyki(praktyka, t) {
      const skad = { reczne: ' (zmienione przeze mnie)', odpowiedz: ` (z odpowiedzi: ${t.pytanie && t.pytanie.id})`, polecane: '' }[t.zrodlo];
      return `- ${praktyka.title} [${praktyka.id}]${skad}`;
    }

    function liniePraktyk(stan) {
      const ustawione = praktyki.map(p => ({ p, t: tryb(p, stan) }));
      return katalog.modes.flatMap(m => {
        const wTrybie = ustawione.filter(({ t }) => t.tryb === m.id).map(({ p, t }) => liniaPraktyki(p, t));
        return [`### ${m.label} (${m.id})`, ...(wTrybie.length ? wTrybie : ['- (nic)'])];
      });
    }

    const naglowekBloku = `=== WYBORY STARTU PROJEKTU (katalog ${katalog.version}) ===`;

    function zbudujPrompt(stan, projekt) {
      const WSPOLPRACA = 'wspolpraca';
      const linie = r => r.questions.map(q => liniaPytania(q, stan, projekt));
      return [
        'Przeczytaj `.centrala/START.md` i poprowadź mnie według tych wyborów.',
        '',
        naglowekBloku,
        '',
        '## Jak ze mną rozmawiać od pierwszej wiadomości',
        ...liniaRozmowy(stan),
        '',
        '## Projekt',
        ...liniaProjektu(projekt),
        '',
        '## Aplikacja (moje decyzje; nie pytaj o nie drugi raz)',
        ...katalog.chapters.filter(r => r.id !== WSPOLPRACA).flatMap(r => [`### ${r.title}`, ...linie(r)]),
        '',
        '## Współpraca',
        ...linie(katalog.chapters.find(r => r.id === WSPOLPRACA)),
        '',
        '## Przyjęte bez pytania',
        ...zalozenia(stan).map(z => `- ${z}`),
        '',
        '## Praktyki',
        ...liniePraktyk(stan),
        '',
        '## Uwagi do zasad (moimi słowami)',
        stan.rulesNote.trim() ? wciecie(stan.rulesNote) : '- (brak)',
        '',
        '=== KONIEC WYBORÓW ===',
      ].join('\n');
    }

    // Same dane projektu; wybory agent zbiera na czacie według START.md („Bez formularza”).
    function zbudujPromptCzatu(projekt) {
      return [
        'Przeczytaj `.centrala/START.md` i poprowadź mnie. Wywiad jest pusty: zadaj mi jego pytania na czacie (START.md, „Bez formularza”).',
        '',
        naglowekBloku,
        'Ścieżka formularza: bez formularza (pytania na czacie)',
        '',
        '## Projekt',
        ...liniaProjektu(projekt),
        '',
        '=== KONIEC WYBORÓW ===',
      ].join('\n');
    }

    return {
      pytania, praktyki, pytanie, domyslnyStan, wczytajStan, zapiszStan, poziom, powodPominiecia, braki, postep,
      zOdpowiedzi, tryb, polecanyTryb, powodPolecenia, skrot, zalozenia, zbudujPrompt, zbudujPromptCzatu,
    };
  }

  eksport.CentralaPrompt = { wywiad };
  if (typeof module !== 'undefined' && module.exports) module.exports = eksport.CentralaPrompt;
})(typeof window !== 'undefined' ? window : globalThis);
