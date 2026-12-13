// Prompt startu projektu z odpowiedzi formularza: czysta funkcja, bez DOM (używa jej strona i test w node).
'use strict';
(function (eksport) {
  const BRAK = '(brak odpowiedzi)';
  const SCIEZKI = { quick: 'szybka', full: 'pełna' };
  const POMIN = 'skip';
  // Części stanu zapisywane w przeglądarce; nowa część dochodzi pusta do starych zapisów.
  const CZESCI = ['settings', 'answers', 'practiceModes', 'groupNotes', 'answerNotes'];
  const SCIEZKA = 'path'; // dopisek do ścieżki formularza leży w answerNotes obok dopisków pytań

  // Nazwy poziomów dla danych projektu bez levelName; dane sprzed poziomów mają tylko isolation.
  const POZIOMY = { izolacja: 'Izolacja', pytania: 'Projekt i pytania', swobodnie: 'Swobodnie', kontener: 'Kontener' };

  function poziomProjektu(projekt) {
    if (!projekt) return null;
    const id = projekt.level || (projekt.isolation ? 'izolacja' : 'pytania');
    return { id, nazwa: projekt.levelName || POZIOMY[id] || id };
  }

  function wszystkiePraktyki(katalog) {
    return katalog.practiceGroups.flatMap(g => g.practices);
  }

  function domyslnaOdpowiedz(pytanie) {
    if (pytanie.type === 'multi') return [];
    if (pytanie.type === 'text') return '';
    const polecana = pytanie.options.find(o => o.recommended);
    return polecana ? polecana.value : '';
  }

  function domyslnyStan(katalog) {
    return {
      catalogVersion: katalog.version,
      settings: { path: 'quick' },
      answers: Object.fromEntries(katalog.profileQuestions.map(p => [p.id, domyslnaOdpowiedz(p)])),
      practiceModes: Object.fromEntries(wszystkiePraktyki(katalog).map(p => [p.id, p.recommended])),
      groupNotes: Object.fromEntries(katalog.practiceGroups.map(g => [g.id, ''])),
      answerNotes: Object.fromEntries([SCIEZKA, ...pytaniaWyboru(katalog).map(p => p.id)].map(id => [id, ''])),
    };
  }

  function pytaniaWyboru(katalog) {
    return katalog.profileQuestions.filter(p => p.type !== 'text');
  }

  // Zapis z przeglądarki na stan; null, gdy zły albo z innej wersji katalogu (wtedy start od polecanych).
  function scalZapis(katalog, zapisany) {
    if (!zapisany || zapisany.catalogVersion !== katalog.version || !zapisany.settings) return null;
    const stan = domyslnyStan(katalog);
    for (const czesc of CZESCI) Object.assign(stan[czesc], zapisany[czesc]);
    return stan;
  }

  // Zapis formularza w pamięci przeglądarki; drugi klucz to zapis sprzed zmiany nazwy na „centrala”.
  const KLUCZE_ZAPISU = ['centrala-formularz', 'starter-formularz'];

  function czytajZapis(katalog, pamiec) {
    const klucz = KLUCZE_ZAPISU.find(k => pamiec.getItem(k) !== null);
    return klucz ? scalZapis(katalog, JSON.parse(pamiec.getItem(klucz))) : null;
  }

  function dopisek(stan, id) {
    return ((stan.answerNotes || {})[id] || '').trim();
  }

  // Linia „Dopowiedziane” pod odpowiedzią; kolejne linie dopisku wcięte głębiej.
  function liniaDopisku(stan, id) {
    const tekst = dopisek(stan, id);
    return tekst ? `\n  Dopowiedziane: ${tekst.split(/\r?\n/).map(l => l.trimEnd()).join('\n    ')}` : '';
  }

  function trybPraktyki(stan, praktyka) {
    return (stan.practiceModes || {})[praktyka.id] || praktyka.recommended;
  }

  function odpowiedz(stan, id) {
    return (stan.answers || {})[id];
  }

  // Wartości odpowiedzi jako lista (single i multi), bez pustych.
  function wartosci(stan, id) {
    const o = odpowiedz(stan, id);
    return (Array.isArray(o) ? o : [o]).filter(Boolean);
  }

  // Pominięte pytanie dodatkowe agent traktuje inaczej niż zwykły brak (START.md: domyślne, bez dopytywania).
  function brakOdpowiedzi(pytanie, stan) {
    if (pytanie.level !== 'advanced') return BRAK;
    return (stan.settings || {}).path === 'full' ? '(pominięte; pytanie dodatkowe)' : '(pominięte; pytanie dodatkowe, na ścieżce szybkiej zwinięte)';
  }

  function opisOdpowiedzi(pytanie, stan) {
    if (pytanie.type === 'text') {
      const tekst = (odpowiedz(stan, pytanie.id) || '').trim();
      return tekst ? wciecie(tekst) : brakOdpowiedzi(pytanie, stan);
    }
    const wybrane = wartosci(stan, pytanie.id);
    const etykiety = pytanie.options.filter(o => wybrane.includes(o.value)).map(o => `${o.label} (${o.value})`);
    return etykiety.join(', ') || brakOdpowiedzi(pytanie, stan);
  }

  // Tekst użytkownika słowo w słowo; kolejne linie wcięte, żeby nie rozbiły listy.
  function wciecie(tekst) {
    return tekst.split(/\r?\n/).map(l => l.trimEnd()).join('\n  ');
  }

  function liniaProjektu(projekt) {
    if (!projekt) {
      return ['- Brak danych projektu (formularz otwarty w centrali, nie w projekcie): ustal je w rozpoznaniu.'];
    }
    const takNie = w => (w ? 'tak' : 'nie');
    const poziom = poziomProjektu(projekt);
    return [
      `- Nazwa: ${projekt.name}`,
      `- Folder: ${projekt.path}`,
      `- Poziom wpływu na komputer: ${poziom.nazwa} (level: ${poziom.id})`,
      `- Izolacja: ${projekt.isolation ? 'włączona' : 'wyłączona'} (isolation: ${Boolean(projekt.isolation)})`,
      `- Kod w folderze przed startem: ${takNie(projekt.hadCode)} (hadCode)`,
      `- Własne CLAUDE.md przed startem: ${takNie(projekt.hadClaudeMd)} (hadClaudeMd)`,
      `- Projekt był już z centrali: ${takNie(projekt.hadCentrala)} (hadCentrala)`,
      `- Wersja centrali: ${projekt.centralaVersion || '(nieznana)'}`,
    ];
  }

  // Kilka linii o rozmowie od pierwszej wiadomości: zasady w CLAUDE.md powstaną dopiero po planie.
  function liniaRozmowy(katalog, stan) {
    const [doswiadczenie] = wartosci(stan, 'experience');
    const [rozumienie] = wartosci(stan, 'understanding');
    const [styl] = wartosci(stan, 'explanationStyle');
    const [pytaj] = wartosci(stan, 'checkIns');
    const [commity] = wartosci(stan, 'commits');
    const karty = katalog.practiceGroups.flatMap(g => g.practices).find(p => p.id === 'decision-cards');
    const zKartami = !karty || trybPraktyki(stan, karty) !== POMIN;

    const tlumaczenie = {
      short: 'Krótko i konkretnie: najpierw wynik, potem szczegóły.',
      example: 'Nowe pojęcie wyjaśniasz przy pierwszym użyciu, na przykładzie z tego projektu.',
      background: 'Tłumaczysz szerzej, z tłem i odnośnikami do źródeł.',
    }[styl] || 'Nowe pojęcie wyjaśniasz przy pierwszym użyciu, prostymi słowami.';

    let kod = 'Opisujesz decyzje i kształt rozwiązania; kod pokazujesz tylko na prośbę.';
    if (rozumienie === 'learn') kod = 'Przy okazji tłumaczysz, jak działa to, co powstaje; kod pokazujesz z krótkim objaśnieniem.';
    else if (rozumienie === 'result' || doswiadczenie === 'none') kod = 'Bez żargonu; kod pokazujesz tylko na prośbę.';

    const forma = zKartami ? 'kartą decyzji (AskUserQuestion: 2–3 opcje ze skutkiem i kosztem, rekomendacja pierwsza)' : 'ponumerowanym pytaniem w tekście (2–3 opcje, rekomendacja pierwsza)';
    const kiedy = {
      irreversible: `Pytasz ${forma} tylko o rzeczy nieodwracalne, płatne i nowe biblioteki; resztę rozstrzygasz sam i wymieniasz jako założenia.`,
      product: `Pytasz ${forma} przy każdej decyzji o wyglądzie i działaniu aplikacji, przy nowej bibliotece i rzeczach nieodwracalnych; drobiazgi techniczne rozstrzygasz sam i wymieniasz jako założenia.`,
      often: `Zatrzymujesz się przy każdym większym kroku: pokazujesz, co dalej, i pytasz ${forma}.`,
    }[pytaj] || `Pytasz ${forma} przy decyzjach o wyglądzie i działaniu aplikacji.`;

    // Zasada o drobiazgach raz: z linii o pytaniu, a gdy jej tam nie ma, przy kodzie dla nastawionych na wynik.
    if (kod.startsWith('Bez żargonu') && !kiedy.includes('rozstrzygasz sam')) {
      kod = kod.replace(/\.$/, ', drobiazgi techniczne rozstrzygasz sam i wymieniasz jako założenia.');
    }

    const commit = {
      agent: 'Commity: po każdym sprawdzonym kroku robisz commit sam, przez bramkę.',
      ask: 'Commity: przed każdym commitem pytasz mnie o zgodę.',
      none: 'Commity: nie robisz ich; mówisz, kiedy warto, i które pliki dodać.',
    }[commity] || 'Commity: zapytaj mnie, kto je robi.';

    const linie = ['- Po polsku, jedna decyzja na wiadomość.', `- ${tlumaczenie}`, `- ${kod}`, `- ${kiedy}`, `- ${commit}`];
    if (Object.keys(stan.answerNotes || {}).some(id => dopisek(stan, id))) {
      linie.push('- Moje dopiski do odpowiedzi (w „O mnie”) obowiązują od razu i wygrywają z wybraną opcją.');
    }
    if ((odpowiedz(stan, 'expectations') || '').trim()) linie.push('- Moje oczekiwania (niżej) obowiązują od razu i wygrywają z katalogiem.');
    return linie;
  }

  function liniaPraktyki(katalog, stan, praktyka) {
    if (trybPraktyki(stan, praktyka) === praktyka.recommended) return `- ${praktyka.title} [${praktyka.id}]`;
    const polecany = katalog.modes.find(m => m.id === praktyka.recommended);
    return `- ${praktyka.title} [${praktyka.id}] (zmienione, polecane: ${polecany ? polecany.label : praktyka.recommended})`;
  }

  function liniaPraktyk(katalog, stan) {
    const praktyki = wszystkiePraktyki(katalog);
    return katalog.modes.flatMap(tryb => {
      const wTrybie = praktyki.filter(p => trybPraktyki(stan, p) === tryb.id);
      return [`### ${tryb.label} (${tryb.id})`, ...(wTrybie.length ? wTrybie.map(p => liniaPraktyki(katalog, stan, p)) : ['- (nic)'])];
    });
  }

  function liniaUwag(katalog, stan) {
    const uwagi = katalog.practiceGroups
      .filter(g => ((stan.groupNotes || {})[g.id] || '').trim())
      .map(g => `- ${g.title} [${g.id}]: ${wciecie(stan.groupNotes[g.id].trim())}`);
    return uwagi.length ? uwagi : ['- (brak)'];
  }

  function zbudujPrompt(katalog, stan, projekt) {
    const profil = katalog.profileQuestions.filter(p => p.id !== 'expectations');
    const oczekiwania = katalog.profileQuestions.find(p => p.id === 'expectations');
    return [
      'Przeczytaj `.centrala/START.md` i poprowadź mnie według tych wyborów.',
      '',
      `=== WYBORY STARTU PROJEKTU (katalog ${katalog.version}) ===`,
      `Ścieżka formularza: ${SCIEZKI[(stan.settings || {}).path] || SCIEZKI.quick}${liniaDopisku(stan, SCIEZKA)}`,
      '',
      '## Jak ze mną rozmawiać od pierwszej wiadomości',
      ...liniaRozmowy(katalog, stan),
      '',
      '## Projekt',
      ...liniaProjektu(projekt),
      '',
      '## O mnie',
      ...profil.map(p => `- ${p.label} [${p.id}]: ${opisOdpowiedzi(p, stan)}${p.type === 'text' ? '' : liniaDopisku(stan, p.id)}`),
      '',
      '## Praktyki',
      ...liniaPraktyk(katalog, stan),
      '',
      '## Uwagi do sekcji (moimi słowami)',
      ...liniaUwag(katalog, stan),
      '',
      '## Oczekiwania (moimi słowami) [expectations]',
      oczekiwania ? opisOdpowiedzi(oczekiwania, stan) : BRAK,
      '',
      '=== KONIEC WYBORÓW ===',
    ].join('\n');
  }

  // „Bez formularza”: same dane projektu; wybory agent zbiera na czacie według START.md.
  function zbudujPromptCzatu(katalog, projekt) {
    return [
      'Przeczytaj `.centrala/START.md` i poprowadź mnie. Nie wypełniałem formularza: zapytaj mnie o wybory na czacie (START.md, „Bez formularza”).',
      '',
      `=== WYBORY STARTU PROJEKTU (katalog ${katalog.version}) ===`,
      'Ścieżka formularza: bez formularza (pytania na czacie)',
      '',
      '## Projekt',
      ...liniaProjektu(projekt),
      '',
      '=== KONIEC WYBORÓW ===',
    ].join('\n');
  }

  eksport.CentralaPrompt = {
    zbudujPrompt, zbudujPromptCzatu, domyslnyStan, trybPraktyki, scalZapis, czytajZapis, KLUCZE_ZAPISU, poziomProjektu,
  };
  if (typeof module !== 'undefined' && module.exports) module.exports = eksport.CentralaPrompt;
})(typeof window !== 'undefined' ? window : globalThis);
