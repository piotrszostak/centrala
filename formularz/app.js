// Formularz startu projektu: start na jednym ekranie (od razu „Kopiuj prompt”), „Dostosuj” z krokami, tryby praktyk, zapis w przeglądarce, kopiowanie promptu.
'use strict';
(function formularz() {
  const KLUCZ_ZAPISU = 'starter-formularz';
  const POMIN = 'skip';
  const PRAKTYKI = 'practices';
  const WIDOKI = [
    { id: 'start', tytul: 'Start' },
    { id: 'about-you', tytul: 'O Tobie' },
    { id: PRAKTYKI, tytul: 'Praktyki' },
    { id: 'summary', tytul: 'Podsumowanie' },
  ];
  const STANY_SEKCJI = { recommended: 'Polecane', custom: 'Własny wybór', skipped: 'Pominięte' };
  const AKCJE_SEKCJI = {
    'restore-recommended': {
      etykieta: 'Przywróć polecane',
      tryb: p => p.recommended,
      komunikat: g => `Sekcja „${g.title}” ma znów polecane ustawienia.`,
    },
    'skip-group': {
      etykieta: 'Pomiń sekcję',
      tryb: () => POMIN,
      komunikat: g => `Sekcja „${g.title}” jest pominięta w całości.`,
    },
  };
  const CZESCI_STANU = {
    setting: 'settings', answer: 'answers', practice: 'practiceModes', note: 'groupNotes', answerNote: 'answerNotes',
  };
  const EDYTOR = 'Poziom zmienisz później skryptem ./zabezpiecz-projekt, a pojedyncze uprawnienia w edytorze (./edytor, zakładka „Uprawnienia”); oba uruchamiasz w folderze, z którego założono projekt.';
  // Objaśnienia pojęć przy pierwszym użyciu; tylko na ekranie, prompt ich nie zawiera.
  const OBJASNIENIA_PYTAN = {
    commits: 'Bramka przed commitem to sprawdzenie, które uruchamia się samo przy każdym commicie. Gdy coś jest nie tak, commit się nie zapisze: od początku pilnuje sekretów (np. klucza albo tokenu w plikach), a gdy projekt ma testy, może uruchamiać też je.',
  };

  const katalog = window.STARTER_CATALOG;
  const P = window.StarterPrompt;
  if (!katalog || !P) {
    document.getElementById('load-error').hidden = false;
    return;
  }
  // Dane projektu dopisuje ./zaloz-projekt w projekt.js; bez nich to podgląd w starterze.
  const projekt = window.STARTER_PROJECT || null;
  const ZDANIA_POZIOMOW = {
    izolacja: 'Claude pracuje tylko w folderze projektu i nie widzi reszty komputera: nie czyta ani nie zapisuje niczego poza tym folderem.',
    pytania: 'Claude może czytać i zapisywać pliki także poza folderem projektu, ale o komendy i zapisy pyta o zgodę, jak zwykły Claude Code.',
    swobodnie: 'Claude działa bez pytania o zgodę, także poza folderem projektu; Claude Code sam ocenia ryzyko komend.',
    kontener: 'Claude działa w kontenerze i widzi tylko folder projektu, a w środku pracuje bez pytań o zgodę.',
  };
  // Bez projektu (podgląd w starterze) formularz pokazuje polecany poziom jako przykład.
  const poziom = P.poziomProjektu(projekt) || { id: 'izolacja', nazwa: 'Izolacja' };
  const GRANICA = { izolacja: true, kontener: true };
  const praktyki = katalog.practiceGroups.flatMap(g => g.practices);

  const form = document.getElementById('starter-form');
  const linkiKrokow = document.getElementById('step-links');
  const postep = document.getElementById('step-progress');
  const wstecz = document.getElementById('previous-step');
  const dalej = document.getElementById('next-step');
  const pole = document.getElementById('export-text');
  const status = document.getElementById('action-status');
  const odswiezacze = [];

  let stan = wczytajStan() || P.domyslnyStan(katalog);
  let biezacy = WIDOKI[0].id;

  rysujStrone();
  ustawKontrolki();
  odswiez();
  otworzDlaSciezki();
  pokaz(widokZAdresu(), { fokus: false });

  window.addEventListener('hashchange', () => pokaz(widokZAdresu(), { fokus: true }));
  form.addEventListener('input', zmianaKontrolki);
  form.addEventListener('click', akcjaSekcji);
  form.addEventListener('submit', e => e.preventDefault());
  document.getElementById('copy-button').addEventListener('click', () => kopiuj());
  document.getElementById('copy-button-start').addEventListener('click', () => kopiuj());
  document.getElementById('copy-chat-button').addEventListener('click', () => kopiuj(P.zbudujPromptCzatu(katalog, projekt)));
  document.getElementById('reset-button').addEventListener('click', odNowa);

  function zmianaKontrolki(e) {
    const cel = rozbierzNazwe(e.target.name);
    if (!cel) return;
    stan[cel.czesc][cel.id] = e.target.type === 'checkbox' ? zaznaczone(e.target.name) : e.target.value;
    dopasujWysokosc(e.target);
    zapisz();
    odswiez();
    if (cel.czesc === 'settings') {
      otworzDlaSciezki();
      nawigacja();
    }
  }

  function akcjaSekcji(e) {
    const przycisk = e.target.closest('[data-group-action]');
    if (!przycisk) return;
    const akcja = AKCJE_SEKCJI[przycisk.dataset.groupAction];
    const grupa = katalog.practiceGroups.find(g => g.id === przycisk.dataset.groupId);
    for (const p of grupa.practices) stan.practiceModes[p.id] = akcja.tryb(p);
    zapisz();
    ustawKontrolki();
    odswiez();
    ogloszenie(akcja.komunikat(grupa));
  }

  async function kopiuj(tekst = pole.value) {
    try {
      await navigator.clipboard.writeText(tekst);
      ogloszenie('Skopiowane. Wklej to teraz w Claude Code w folderze projektu.');
    } catch {
      pole.focus();
      pole.select();
      ogloszenie('Przeglądarka nie pozwoliła skopiować automatycznie. Tekst jest zaznaczony: naciśnij Ctrl+C.');
    }
  }

  function odNowa() {
    if (!window.confirm('Wyczyścić wszystkie odpowiedzi i wrócić do polecanych ustawień?')) return;
    stan = P.domyslnyStan(katalog);
    zapisz();
    ustawKontrolki();
    odswiez();
    otworzDlaSciezki();
    nawigacja();
    ogloszenie('Formularz wrócił do polecanych ustawień.');
  }

  function wczytajStan() {
    // Pamięć przeglądarki bywa zablokowana (okno prywatne); wtedy start od polecanych.
    try {
      return P.scalZapis(katalog, JSON.parse(window.localStorage.getItem(KLUCZ_ZAPISU)));
    } catch {
      return null;
    }
  }

  function zapisz() {
    try {
      window.localStorage.setItem(KLUCZ_ZAPISU, JSON.stringify(stan));
    } catch {
      // Jak w wczytajStan: odpowiedzi zostają w pamięci do zamknięcia strony.
    }
  }

  function rozbierzNazwe(nazwa) {
    const [przedrostek, id] = (nazwa || '').split(':');
    const czesc = CZESCI_STANU[przedrostek];
    return czesc ? { czesc, id } : null;
  }

  function zaznaczone(nazwa) {
    return [...form.querySelectorAll(`input[name="${CSS.escape(nazwa)}"]:checked`)].map(c => c.value);
  }

  function ustawKontrolki() {
    for (const k of form.elements) {
      const cel = rozbierzNazwe(k.name);
      if (!cel) continue;
      const w = stan[cel.czesc][cel.id];
      if (k.type === 'radio') k.checked = k.value === w;
      else if (k.type === 'checkbox') k.checked = (w || []).includes(k.value);
      else {
        k.value = w || '';
        dopasujWysokosc(k);
      }
    }
  }

  function odswiez() {
    pole.value = P.zbudujPrompt(katalog, stan, projekt);
    for (const f of odswiezacze) f();
    liczbyPodsumowania();
    brakujaceOdpowiedzi();
  }

  function otworzDlaSciezki() {
    for (const d of form.querySelectorAll('[data-opens-on-full-path]')) d.open = false;
  }

  function widokSekcji(g) {
    return `group-${g.id}`;
  }

  function kolejnosc() {
    return WIDOKI.map(({ id }) => id); // karty sekcji to wycieczki z przeglądu praktyk
  }

  function tytul(id) {
    const w = WIDOKI.find(x => x.id === id);
    return w ? w.tytul : katalog.practiceGroups.find(g => widokSekcji(g) === id).title;
  }

  function znajdzWidok(id) {
    return form.querySelector(`[data-view="${CSS.escape(id)}"]`);
  }

  function widokZAdresu() {
    const id = window.location.hash.slice(1);
    return id && znajdzWidok(id) ? id : WIDOKI[0].id;
  }

  function pokaz(id, { fokus }) {
    // Powrót z kart sekcji do przeglądu przewija do wiersza tej sekcji, a nie na górę.
    const sekcja = id === PRAKTYKI && katalog.practiceGroups.find(g => widokSekcji(g) === biezacy);
    const wiersz = sekcja && form.querySelector(`[data-group-row="${CSS.escape(sekcja.id)}"]`);
    biezacy = id;
    for (const w of form.querySelectorAll('[data-view]')) w.hidden = w.dataset.view !== id;
    document.body.dataset.view = id; // start to jeden ekran: bez listy kroków (styles.css)
    nawigacja();
    ogloszenie('');
    if (!fokus) return;
    if (wiersz) {
      wiersz.scrollIntoView({ block: 'start' });
      wiersz.querySelector('a.button').focus({ preventScroll: true });
      return;
    }
    window.scrollTo(0, 0);
    znajdzWidok(id).querySelector('h1').focus({ preventScroll: true });
  }

  function nawigacja() {
    const k = kolejnosc();
    const pozycja = k.indexOf(biezacy);
    // Na ścieżce szybkiej karty sekcji to wycieczka z przeglądu praktyk, a nie krok.
    const wycieczka = pozycja === -1;
    postep.textContent = wycieczka ? `${tytul(PRAKTYKI)}: szczegóły sekcji` : `Krok ${pozycja + 1} z ${k.length}`;
    const poprzedni = wycieczka ? undefined : k[pozycja - 1];
    // Na starcie „Dalej” zastępują przyciski „Kopiuj prompt” i „Dostosuj”.
    const nastepny = wycieczka ? PRAKTYKI : biezacy === WIDOKI[0].id ? undefined : k[pozycja + 1];
    wskaz(wstecz, poprzedni, 'Wstecz');
    wskaz(dalej, nastepny, wycieczka ? 'Wróć do przeglądu praktyk' : nastepny && `Dalej: ${tytul(nastepny)}`);
    for (const a of linkiKrokow.querySelectorAll('a')) {
      if (a.hash === `#${biezacy}`) a.setAttribute('aria-current', 'step');
      else a.removeAttribute('aria-current');
    }
  }

  function wskaz(link, id, etykieta) {
    link.hidden = id === undefined;
    if (id === undefined) return;
    link.href = `#${id}`;
    link.textContent = etykieta;
  }

  function rysujStrone() {
    rysujProjekt();
    listaDefinicji(document.getElementById('mode-list'), katalog.modes);
    listaDefinicji(document.getElementById('layer-list'), katalog.layers);
    document.getElementById('profile-questions').replaceChildren(...pytania(katalog.profileQuestions));
    document.getElementById('practice-group-rows').replaceChildren(...katalog.practiceGroups.map(wierszSekcji));
    document.getElementById('practice-group-views').replaceChildren(...katalog.practiceGroups.map(widokGrupy));
    rysujStale();
    linkiKrokow.replaceChildren(...WIDOKI.map(linkKroku));
    if (projekt) {
      for (const id of ['summary-open', 'start-open']) document.getElementById(id).replaceChildren(...(poziom.id === 'kontener'
        ? ['W terminalu, w folderze ', el('code', { text: projekt.path }), ', uruchom ', el('code', { text: './claude-w-kontenerze' }), '.']
        : ['Otwórz Claude Code w folderze ', el('code', { text: projekt.path }), '.']));
    }
    document.getElementById('summary-level').replaceChildren(
      'Wpływ Claude\'a na komputer: ', el('strong', { text: poziom.nazwa }), `. ${ZDANIA_POZIOMOW[poziom.id] || ''}`,
    );
  }


  function rysujProjekt() {
    const etykieta = `${poziom.nazwa}${projekt ? '' : ' (przykład)'}`;
    document.getElementById('project').replaceChildren(
      el('div', { class: 'card__header' }, [
        el('h2', { class: 'project__name', text: projekt ? `Projekt: ${projekt.name}` : 'Projekt przykładowy' }),
        el('span', { class: 'badge', 'data-boundary': String(Boolean(GRANICA[poziom.id])), text: etykieta }),
      ]),
      projekt
        ? el('p', { class: 'project__path' }, [el('code', { text: projekt.path })])
        : el('p', { class: 'project__path', text: 'To tylko podgląd formularza. Po założeniu projektu zobaczysz tu jego nazwę i folder.' }),
      el('p', { class: 'project__text', text: `${ZDANIA_POZIOMOW[poziom.id] || ''} ${EDYTOR}` }),
    );
  }

  function rysujStale() {
    const zawsze = katalog.always;
    document.getElementById('always-box').replaceChildren(
      el('div', { class: 'card__header' }, [el('h2', { text: 'Zawsze w projekcie' }), el('span', { class: 'badge', text: 'tylko do wglądu' })]),
      el('p', { text: zawsze.summary }),
      el('ul', { class: 'fixed-list' }, zawsze.items.map(i => el('li', {}, [el('strong', { text: i.title }), ` – ${i.summary}`]))),
    );
    const iz = katalog.isolation;
    const skutek = poziom.id === 'izolacja'
      ? `W tym projekcie${projekt ? '' : ' (przykład)'}: włączona.`
      : `W tym projekcie: poziom „${poziom.nazwa}”, więc Claude przeniesie zasady o granicach pracy i skill /sprawdz-izolacje do wyłączonych.`;
    document.getElementById('isolation-box').replaceChildren(
      el('div', { class: 'card__header' }, [el('h2', { text: iz.title }), el('span', { class: 'badge', text: 'tylko do wglądu' })]),
      el('p', { text: iz.summary }),
      el('p', { text: `${skutek} ${EDYTOR}` }),
    );
  }

  function linkKroku(w) {
    return el('li', {}, [
      el('a', { href: `#${w.id}`, text: w.tytul }),
      w.id === PRAKTYKI && el('ol', { class: 'step-nav__sublist' }, katalog.practiceGroups.map(linkSekcji)),
    ]);
  }

  function linkSekcji(g) {
    const uwaga = el('span', { class: 'step-nav__note' });
    odswiezacze.push(() => {
      const s = stanSekcji(g);
      uwaga.textContent = s === 'recommended' ? '' : ` (${STANY_SEKCJI[s].toLowerCase()})`;
    });
    return el('li', {}, [el('a', { href: `#${widokSekcji(g)}` }, [g.title, uwaga])]);
  }

  function listaDefinicji(kontener, wpisy) {
    kontener.replaceChildren(...wpisy.map(w => el('div', { class: 'definition-list__entry' }, [
      el('dt', { text: w.label }), el('dd', { text: w.description }),
    ])));
  }

  function zaawansowane(q) {
    return q.level === 'advanced';
  }

  function pytania(lista) {
    const dodatkowe = lista.filter(zaawansowane);
    return [
      el('div', { class: 'question-list' }, lista.filter(q => !zaawansowane(q)).map(pytanie)),
      el('details', { class: 'disclosure', 'data-opens-on-full-path': 'true' }, [
        el('summary', { text: `Więcej pytań (${dodatkowe.length}), nieobowiązkowe` }),
        el('div', { class: 'question-list' }, dodatkowe.map(pytanie)),
      ]),
    ];
  }

  function pytanie(q) {
    return q.type === 'text' ? pytanieTekstowe(q) : pytanieWyboru(q);
  }

  function pytanieTekstowe(q) {
    const id = `answer-${q.id}`;
    const podpowiedz = `${id}-hint`;
    return el('div', { class: 'question' }, [
      el('label', { class: 'field-label', for: id, text: q.label }),
      q.hint && el('p', { class: 'hint', id: podpowiedz, text: q.hint }),
      el('textarea', { id, name: `answer:${q.id}`, rows: '3', 'aria-describedby': q.hint && podpowiedz }),
    ]);
  }

  function pytanieWyboru(q) {
    const podpowiedz = `question-${q.id}-hint`;
    const powod = `reason-answer-${q.id}`;
    const typ = q.type === 'multi' ? 'checkbox' : 'radio';
    return el('fieldset', { class: 'question', 'aria-describedby': q.hint && podpowiedz }, [
      el('legend', { class: 'field-label', text: q.label }),
      q.hint && el('p', { class: 'hint', id: podpowiedz, text: q.hint }),
      OBJASNIENIA_PYTAN[q.id] && el('p', { class: 'hint', text: OBJASNIENIA_PYTAN[q.id] }),
      el('div', { class: 'option-list' }, q.options.map(o => el('label', { class: 'option' }, [
        el('input', { type: typ, name: `answer:${q.id}`, value: o.value, 'aria-describedby': o.recommended && powod }),
        el('span', { text: o.label }),
        o.recommended && el('span', { class: 'tag', text: 'polecane' }),
      ]))),
      ...q.options.filter(o => o.recommended).map(o => powodPolecenia(powod, o.recommendedReason)),
      poleDopisku(q.id),
    ]);
  }

  // Własne słowa obok wybranej opcji; trafiają do promptu pod odpowiedzią.
  function poleDopisku(id) {
    const poleId = `answer-note-${id}`;
    return el('div', { class: 'answer-note' }, [
      el('label', { class: 'answer-note__label', for: poleId, text: 'Dopowiedz (nieobowiązkowe)' }),
      el('div', { class: 'answer-note__field' }, [
        el('textarea', { id: poleId, name: `answerNote:${id}`, rows: '2' }),
      ]),
    ]);
  }

  // Pole dopisku rośnie z tekstem: niewidoczna kopia tekstu w otoczce wyznacza wysokość (bez mierzenia, więc działa też w ukrytym widoku).
  function dopasujWysokosc(pole) {
    const otoczka = pole.parentElement;
    if (otoczka && otoczka.classList.contains('answer-note__field')) otoczka.dataset.tekst = pole.value;
  }

  // Powód polecenia widoczny zawsze pod wyborem (dymek po najechaniu nie działał na telefonie).
  function powodPolecenia(id, powod) {
    return el('p', { class: 'hint recommended-reason', id, text: `Dlaczego polecane: ${powod}` });
  }

  function wierszSekcji(g) {
    const powodId = `reason-group-${g.id}`;
    const etykieta = el('span');
    const powod = powodPolecenia(powodId, g.recommendedReason);
    const odznaka = el('span', { class: 'badge' }, [etykieta]);
    const liczby = el('p', { class: 'group-row__counts' });
    odswiezacze.push(() => {
      const s = stanSekcji(g);
      const polecane = s === 'recommended';
      etykieta.textContent = STANY_SEKCJI[s];
      odznaka.dataset.groupStatus = s;
      powod.hidden = !polecane;
      liczby.textContent = liczbyTrybow(g.practices);
    });
    return el('article', { class: 'card group-row', 'data-group-row': g.id }, [
      el('div', { class: 'card__header' }, [el('h2', { text: g.title }), odznaka]),
      el('p', { text: g.intro }),
      liczby,
      powod,
      el('details', {}, [
        el('summary', { text: `Co jest w tej sekcji (${g.practices.length})` }),
        el('ul', { class: 'group-row__practices' }, g.practices.map(liniaPraktyki)),
      ]),
      el('div', { class: 'actions' }, [
        el('a', { class: 'button', href: `#${widokSekcji(g)}`, text: 'Dostosuj' }),
        ...przyciskiSekcji(g),
      ]),
    ]);
  }

  function liniaPraktyki(p) {
    const tryb = el('span', { class: 'group-row__mode' });
    odswiezacze.push(() => {
      tryb.textContent = katalog.modes.find(m => m.id === P.trybPraktyki(stan, p)).label;
    });
    return el('li', {}, [el('span', { text: p.title }), tryb]);
  }

  function przyciskiSekcji(g) {
    return Object.entries(AKCJE_SEKCJI).map(([id, a]) => el('button', {
      type: 'button', class: 'button button--quiet', 'data-group-action': id, 'data-group-id': g.id, text: a.etykieta,
    }));
  }

  function widokGrupy(g) {
    const uwagaId = `note-${g.id}`;
    return el('section', { class: 'view', 'data-view': widokSekcji(g), hidden: 'hidden' }, [
      el('h1', { tabindex: '-1', text: g.title }),
      el('p', { class: 'view__intro', text: g.intro }),
      objasnienieEtykiet(g),
      el('div', { class: 'actions' }, przyciskiSekcji(g)),
      el('div', { class: 'card-list' }, g.practices.map(kartaPraktyki)),
      el('div', { class: 'question' }, [
        el('label', { class: 'field-label', for: uwagaId, text: 'Uwagi do tej sekcji (nieobowiązkowe)' }),
        el('textarea', { id: uwagaId, name: `note:${g.id}`, rows: '2' }),
      ]),
    ]);
  }

  // Etykiety warstw (Automat, Zasada, Skill) objaśnione nad kartami, w kolejności z katalogu.
  function objasnienieEtykiet(g) {
    const uzyte = katalog.layers.filter(l => g.practices.some(p => p.layer === l.id));
    const lista = el('dl', { class: 'definition-list layer-legend__list' });
    listaDefinicji(lista, uzyte);
    return el('div', { class: 'layer-legend' }, [
      el('p', { class: 'hint', text: 'Etykieta w rogu karty mówi, jak agent trzyma się praktyki:' }),
      lista,
    ]);
  }

  function coZrobiClaude(p) {
    if (!p.starter) return [el('p', { text: `Tego nie ma w starterze. Claude napisze to w projekcie: ${p.agentNotes}` })];
    const czesci = [];
    if (p.starter.skills.length) {
      czesci.push(`${p.starter.skills.length > 1 ? 'skille' : 'skill'} ${p.starter.skills.map(s => `/${s}`).join(', ')}`);
    }
    if (p.starter.rules.length) {
      const n = p.starter.rules.length;
      czesci.push(n === 1 ? 'zasada w pliku zasad' : `${n} ${n < 5 ? 'zasady' : 'zasad'} w pliku zasad`);
    }
    return [el('p', { text: `Gotowe w starterze: ${czesci.join(' i ')}. Claude dopasuje je do Twoich odpowiedzi, a przy „Pomiń” przeniesie do wyłączonych (włączysz je w edytorze).` })];
  }

  function kartaPraktyki(p) {
    const warstwa = katalog.layers.find(l => l.id === p.layer);
    const zrodla = p.references || [];
    return el('article', { class: 'card practice' }, [
      el('div', { class: 'card__header' }, [
        el('h2', { text: p.title }),
        el('span', { class: 'badge', title: warstwa.description, text: warstwa.label }),
      ]),
      el('p', { text: p.summary }),
      el('dl', { class: 'tradeoff' }, [
        el('div', {}, [el('dt', { text: 'Daje' }), el('dd', { text: p.benefit })]),
        el('div', {}, [el('dt', { text: 'Kosztuje' }), el('dd', { text: p.cost })]),
      ]),
      wyborTrybu(p),
      powodPolecenia(`reason-practice-${p.id}`, p.recommendedReason),
      el('details', {}, [
        el('summary', { text: 'Co zrobi Claude i skąd to jest' }),
        ...coZrobiClaude(p),
        zrodla.length > 0 && el('ul', { class: 'reference-list' }, zrodla.map(r => el('li', {}, [
          el('a', { href: r.url, target: '_blank', rel: 'noopener noreferrer', text: r.label }),
        ]))),
      ]),
    ]);
  }

  function wyborTrybu(p) {
    const powod = `reason-practice-${p.id}`;
    return el('fieldset', { class: 'choice' }, [
      el('legend', { class: 'visually-hidden', text: `Wybór dla praktyki: ${p.title}` }),
      ...katalog.modes.map(m => {
        const polecany = m.id === p.recommended;
        return el('label', { class: 'choice__option' }, [
          el('input', { type: 'radio', name: `practice:${p.id}`, value: m.id, 'aria-describedby': polecany && powod }),
          el('span', { text: m.label }),
          polecany && el('span', { class: 'tag', text: 'polecane' }),
        ]);
      }),
    ]);
  }

  function stanSekcji(g) {
    if (g.practices.every(p => P.trybPraktyki(stan, p) === p.recommended)) return 'recommended';
    if (g.practices.every(p => P.trybPraktyki(stan, p) === POMIN)) return 'skipped';
    return 'custom';
  }

  function liczbyTrybow(lista) {
    return katalog.modes.map(m => `${m.label}: ${lista.filter(p => P.trybPraktyki(stan, p) === m.id).length}`).join(' · ');
  }

  function liczbyPodsumowania() {
    const zmienione = praktyki.filter(p => P.trybPraktyki(stan, p) !== p.recommended).length;
    const liczby = liczbyTrybow(praktyki);
    document.getElementById('nav-counts').textContent = liczby;
    document.getElementById('summary-counts').textContent = `Praktyki: ${liczby}. Zmienione względem polecanych: ${zmienione}.`;
  }

  function brakujaceOdpowiedzi() {
    const kontener = document.getElementById('summary-missing');
    const braki = katalog.profileQuestions.filter(q => !zaawansowane(q) && !q.optional && !(stan.answers[q.id] || '').length);
    if (!braki.length) return kontener.replaceChildren();
    kontener.replaceChildren(
      el('p', { text: 'Te pytania są bez odpowiedzi. Możesz je tak zostawić, wtedy Claude dopyta w rozmowie:' }),
      el('ul', {}, [el('li', {}, [
        el('a', { href: '#about-you', text: tytul('about-you') }),
        `: ${braki.map(q => q.label).join('; ')}`,
      ])]),
    );
  }

  function ogloszenie(tekst) {
    status.textContent = tekst;
  }

  function el(tag, atrybuty = {}, dzieci = []) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(atrybuty)) {
      if (v === undefined || v === false || v === '' || v === null) continue;
      if (k === 'text') e.textContent = v;
      else e.setAttribute(k, v);
    }
    e.append(...dzieci.filter(Boolean));
    return e;
  }
})();
