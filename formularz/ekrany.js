// Ekrany startu projektu: start, rozdziały z pytaniami, zasady, sprawdzenie i kopiowanie. Logika bez DOM: prompt.js.
'use strict';
(function ekrany() {
  const katalog = window.CENTRALA_CATALOG;
  if (!katalog || !window.CentralaPrompt) return; // komunikat pokazuje app.js

  const W = window.CentralaPrompt.wywiad(katalog);
  // Dane projektu dopisuje ./zaloz-projekt w projekt.js; bez nich to podgląd w centrali.
  const projekt = window.CENTRALA_PROJECT || null;
  const poziom = W.poziom(projekt);
  const ZDANIA_POZIOMOW = {
    izolacja: 'Claude pracuje tylko w folderze projektu i nie widzi reszty komputera: poza tym folderem nic nie zapisuje, a z katalogu domowego czyta tylko skille i zapisy rozmów z ~/.claude.',
    pytania: 'Claude może czytać i zapisywać pliki także poza folderem projektu, ale o komendy i zapisy pyta o zgodę, jak zwykły Claude Code.',
    swobodnie: 'Claude działa bez pytania o zgodę, także poza folderem projektu; Claude Code sam ocenia ryzyko komend.',
    kontener: 'Claude działa w kontenerze i widzi tylko folder projektu, a w środku pracuje bez pytań o zgodę.',
  };
  const EDYTOR = 'Poziom zmienisz później skryptem ./zabezpiecz-projekt, a pojedyncze uprawnienia w edytorze (./edytor, zakładka „Uprawnienia”); oba uruchamiasz w folderze, z którego założono projekt.';

  const EKRANY = [
    ...katalog.chapters.map(r => ({ id: r.id, tytul: r.title, rozdzial: r })),
    { id: katalog.rulesScreen.id, tytul: katalog.rulesScreen.title },
    { id: katalog.summaryScreen.id, tytul: katalog.summaryScreen.title },
  ];
  const odswiezacze = [];
  let stan = wczytaj();

  // --- drobne narzędzia ---

  function el(tag, atrybuty = {}, dzieci = []) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(atrybuty)) {
      if (v === undefined || v === false || v === '' || v === null) continue;
      if (k === 'text') e.textContent = v;
      else if (typeof v === 'function') e.addEventListener(k, v);
      else e.setAttribute(k, v === true ? '' : v);
    }
    e.append(...[dzieci].flat().filter(Boolean));
    return e;
  }

  function odmiana(n, jedna, kilka, wiele) {
    if (n === 1) return jedna;
    const d = n % 10;
    const s = n % 100;
    return d >= 2 && d <= 4 && (s < 12 || s > 14) ? kilka : wiele;
  }

  const przycisk = (tekst, click, klasa = '', reszta = {}) => el('button', { type: 'button', class: `przycisk ${klasa}`.trim(), click, text: tekst, ...reszta });
  const link = (tekst, href, reszta = {}) => el('a', { href, text: tekst, ...reszta });

  // --- stan ---

  function wczytaj() {
    try {
      return W.wczytajStan(window.localStorage, projekt);
    } catch {
      return W.domyslnyStan(); // pamięć zablokowana (okno prywatne)
    }
  }

  function zapisz() {
    try {
      W.zapiszStan(window.localStorage, projekt, stan);
    } catch {
      // Odpowiedzi zostają w pamięci do zamknięcia strony.
    }
  }

  function zmien(fn) {
    fn(stan);
    zapisz();
    for (const f of odswiezacze) f();
  }

  // Dopisana funkcja działa od razu i po każdej zmianie odpowiedzi, dopóki ekran jest na stronie.
  function odswiezaj(fn) {
    odswiezacze.push(fn);
    fn();
  }

  function zaczety() {
    return Boolean(stan.miejsce) || JSON.stringify(stan.answers) !== JSON.stringify(W.domyslnyStan().answers);
  }

  // --- pytanie ---

  const adresPytania = q => `#${katalog.chapters.find(r => r.questions.includes(q)).id}/${q.id}`;

  // Pole rośnie z tekstem: niewidoczna kopia w otoczce wyznacza wysokość (bez mierzenia).
  function polePisania({ wartosc, zmiana, klasa, ...atrybuty }) {
    const pole = el('textarea', { rows: '1', ...atrybuty });
    pole.value = wartosc || '';
    const otoczka = el('div', { class: `rosnace ${klasa || ''}`.trim() }, pole);
    const dopasuj = () => { otoczka.dataset.tekst = pole.value || pole.placeholder; };
    pole.addEventListener('input', () => { dopasuj(); zmiana(pole.value); });
    dopasuj();
    return otoczka;
  }

  function trescPytania(q) {
    const id = `odp-${q.id}`;
    const wskazowka = q.hint && el('p', { class: 'cichy pytanie__wskazowka', id: `${id}-hint`, text: q.hint });
    if (q.type === 'text') {
      return [
        el('h2', { class: 'pytanie__tytul', tabindex: '-1' }, el('label', { for: id, text: q.label })),
        wskazowka,
        polePisania({
          id, klasa: 'rosnace--duze', placeholder: q.placeholder, 'aria-describedby': q.hint && `${id}-hint`,
          wartosc: stan.answers[q.id], zmiana: v => zmien(s => { s.answers[q.id] = v; }),
        }),
      ];
    }
    const powod = W.powodPolecenia(q);
    const wybrane = [stan.answers[q.id]].flat();
    const wiersze = q.options.map(o => {
      const oid = `${id}-${o.value}`;
      const opis = [o.effect && `${oid}-skutek`, o.recommended && powod && `${id}-powod`].filter(Boolean).join(' ');
      const pole = el('input', {
        type: q.type === 'multi' ? 'checkbox' : 'radio', name: id, value: o.value, id: oid,
        'aria-labelledby': `${oid}-nazwa`, 'aria-describedby': opis,
      });
      pole.checked = wybrane.includes(o.value);
      return el('label', { class: `opcja${o.effect ? '' : ' opcja--bez-skutku'}`, for: oid }, [
        pole,
        el('span', { class: 'opcja__nazwa', id: `${oid}-nazwa` }, [o.label, o.recommended && el('span', { class: 'opcja__polecane', text: ' polecane' })]),
        o.effect && el('span', { class: 'opcja__skutek', id: `${oid}-skutek`, text: o.effect }),
      ]);
    });
    const lista = el('div', { class: 'opcje', change: e => wybor(q, lista, e.target) }, wiersze);
    return [
      el('fieldset', { 'aria-describedby': q.hint && `${id}-hint` }, [
        el('legend', {}, el('h2', { class: 'pytanie__tytul', tabindex: '-1', text: q.label })),
        wskazowka,
        lista,
        powod && el('p', { class: 'cichy pytanie__powod', id: `${id}-powod`, text: powod }),
      ]),
      polePisania({
        klasa: 'rosnace--dopisek', placeholder: q.notePlaceholder || 'Dopowiedz, jeśli chcesz', 'aria-label': `Dopowiedz: ${q.label}`,
        wartosc: stan.notes[q.id], zmiana: v => zmien(s => { s.notes[q.id] = v; }),
      }),
    ];
  }

  function wybor(q, lista, pole) {
    const pola = [...lista.querySelectorAll('input')];
    if (q.type === 'multi' && pole.checked) {
      const wylaczna = w => q.options.find(o => o.value === w).exclusive;
      for (const p of pola) if (p !== pole && (wylaczna(pole.value) || wylaczna(p.value))) p.checked = false;
    }
    const w = pola.filter(p => p.checked).map(p => p.value);
    zmien(s => { s.answers[q.id] = q.type === 'multi' ? w : w[0]; });
  }

  function pytanie(q) {
    const miejsce = el('div', { class: 'pytanie', id: `pytanie-${q.id}` });
    let powod; // rysowane od nowa tylko przy zmianie powodu, więc nikt nie traci pola, w którym pisze
    odswiezaj(() => {
      const nowy = W.powodPominiecia(q.id, stan, projekt);
      if (nowy === powod) return;
      powod = nowy;
      miejsce.classList.toggle('pytanie--pominiete', Boolean(nowy));
      miejsce.replaceChildren(...(nowy
        ? [el('h2', { class: 'pytanie__tytul', tabindex: '-1', text: q.label }), el('p', { text: nowy })]
        : trescPytania(q)).filter(Boolean));
    });
    return miejsce;
  }

  // --- zasady ---

  let otwartaGrupa = null;
  const przelaczniki = new Map(); // id grupy → funkcja, która pokazuje jej bieżący stan

  const trybBezZmian = p => W.tryb(p, { ...stan, practiceModes: {} }).tryb;

  function ustawTryb(s, p, tryb) {
    if (tryb === trybBezZmian(p)) delete s.practiceModes[p.id];
    else s.practiceModes[p.id] = tryb;
  }

  function otworzGrupe(id) {
    // Zamknięcie grupy wyżej nie może zabrać spod kursora tej, którą ktoś właśnie otwiera.
    const element = document.getElementById(`grupa-${id || otwartaGrupa}`);
    const przed = element && element.getBoundingClientRect().top;
    otwartaGrupa = id;
    for (const f of przelaczniki.values()) f();
    if (element) window.scrollBy(0, element.getBoundingClientRect().top - przed);
  }

  function grupa(g) {
    const nazwy = el('div', { class: 'grupa__nazwy' });
    const lista = el('div', { class: 'grupa__lista', id: `grupa-${g.id}-lista` });
    const zmienPrzycisk = przycisk('Zmień', () => otworzGrupe(otwartaGrupa === g.id ? null : g.id), 'przycisk--cichy', { 'aria-controls': lista.id });
    odswiezaj(() => {
      nazwy.replaceChildren(...[['always', 'Zawsze'], ['propose', 'Zaproponuje'], ['skip', 'Pominięte']].map(([tryb, slowo]) => {
        const p = g.practices.filter(x => W.tryb(x, stan).tryb === tryb);
        return p.length && el('p', {}, [el('strong', { text: `${slowo}: ` }), `${p.map(x => x.title).join(', ')}.`]);
      }).filter(Boolean));
    });
    const pokaz = () => {
      const otwarta = otwartaGrupa === g.id;
      if (otwarta && !lista.childElementCount) lista.append(...trescGrupy(g));
      lista.hidden = !otwarta;
      nazwy.hidden = otwarta;
      zmienPrzycisk.textContent = otwarta ? 'Gotowe' : 'Zmień';
      zmienPrzycisk.setAttribute('aria-expanded', String(otwarta));
      zmienPrzycisk.setAttribute('aria-label', `${zmienPrzycisk.textContent}: ${g.title}`);
    };
    przelaczniki.set(g.id, pokaz);
    pokaz();
    return el('section', { class: 'grupa', id: `grupa-${g.id}` }, [
      el('div', { class: 'grupa__glowa' }, [el('h2', { tabindex: '-1', text: g.title }), zmienPrzycisk]),
      el('p', { class: 'cichy grupa__opis', text: g.summary }),
      nazwy, lista,
    ]);
  }

  function trescGrupy(g) {
    const hurtem = fn => () => zmien(s => { for (const p of g.practices) fn(s, p); });
    return [
      el('div', { class: 'przyciski grupa__hurtem' }, [
        przycisk('Przywróć polecane', hurtem((s, p) => { delete s.practiceModes[p.id]; }), 'przycisk--cichy'),
        przycisk('Pomiń całą grupę', hurtem((s, p) => ustawTryb(s, p, 'skip')), 'przycisk--cichy'),
      ]),
      ...g.practices.map(praktyka),
    ];
  }

  function praktyka(p) {
    const skad = el('p', { class: 'cichy praktyka__skad' });
    const pola = katalog.modes.map(m => el('input', {
      type: 'radio', name: `tryb-${p.id}`, value: m.id, change: () => zmien(s => ustawTryb(s, p, m.id)),
    }));
    odswiezaj(() => {
      const t = W.tryb(p, stan);
      for (const pole of pola) pole.checked = pole.value === t.tryb;
      skad.textContent = t.zrodlo === 'reczne' ? 'zmienione' : t.zrodlo === 'odpowiedz' && t.tryb !== p.recommended ? `z odpowiedzi: ${t.pytanie.label}` : '';
      skad.hidden = !skad.textContent;
    });
    return el('div', { class: 'praktyka' }, [
      el('div', { class: 'praktyka__nazwa' }, [el('p', { class: 'praktyka__tytul', id: `praktyka-${p.id}`, text: p.title }), skad]),
      el('fieldset', { class: 'segment' }, [
        el('legend', { class: 'visually-hidden', text: `Tryb: ${p.title}` }),
        ...katalog.modes.map((m, i) => el('label', {}, [pola[i], el('span', { text: m.label })])),
      ]),
      wiecej(p),
    ]);
  }

  function coZrobiClaude(p) {
    if (!p.centrala) return `Tego nie ma w centrali. Claude napisze to w projekcie: ${p.agentNotes}`;
    const { skills, rules } = p.centrala;
    const czesci = [];
    if (skills.length) czesci.push(`${skills.length > 1 ? 'skille' : 'skill'} ${skills.map(s => `/${s}`).join(', ')}`);
    if (rules.length) czesci.push(rules.length === 1 ? 'zasada w pliku zasad' : `${rules.length} ${odmiana(rules.length, 'zasada', 'zasady', 'zasad')} w pliku zasad`);
    return `Gotowe w centrali: ${czesci.join(' i ')}. Claude dopasuje je do Twoich odpowiedzi, a przy „Pomiń” przeniesie do wyłączonych (włączysz je w edytorze).`;
  }

  function wiecej(p) {
    const warstwa = katalog.layers.find(l => l.id === p.layer);
    const wpis = (nazwa, tekst) => el('div', {}, [el('dt', { text: nazwa }), el('dd', {}, tekst)]);
    const zrodla = p.references || [];
    return el('details', { class: 'praktyka__wiecej' }, [
      el('summary', { 'aria-label': `Więcej: ${p.title}`, text: 'Więcej' }),
      el('p', { text: p.summary }),
      el('dl', {}, [
        wpis('Daje', p.benefit),
        wpis('Kosztuje', p.cost),
        wpis('Polecane', W.polecanyTryb(p)),
        wpis(warstwa.label, warstwa.description),
        wpis('Claude', coZrobiClaude(p)),
        zrodla.length > 0 && wpis('Źródła', zrodla.flatMap((r, i) => [i > 0 && ', ', link(r.label, r.url, { target: '_blank', rel: 'noopener noreferrer' })])),
      ]),
    ]);
  }

  function uwagiDoZasad() {
    return el('div', { class: 'pytanie' }, [
      el('h2', { class: 'pytanie__tytul' }, el('label', { for: 'uwagi-zasad', text: katalog.rulesScreen.noteLabel })),
      polePisania({ id: 'uwagi-zasad', klasa: 'rosnace--duze', wartosc: stan.rulesNote, zmiana: v => zmien(s => { s.rulesNote = v; }) }),
    ]);
  }

  function zawszeWProjekcie() {
    const { items, summary } = katalog.always;
    const skutek = poziom.id === 'izolacja'
      ? `W tym projekcie${projekt ? '' : ' (przykład)'}: włączona.`
      : `W tym projekcie: poziom „${poziom.nazwa}”, więc Claude przeniesie zasady o granicach pracy i skill /sprawdz-izolacje do wyłączonych.`;
    const wpis = (tytul, opis) => el('details', {}, [el('summary', { text: tytul }), el('p', { text: opis })]);
    return el('section', { class: 'sekcja' }, [
      el('h2', { text: 'Zawsze w projekcie' }),
      el('p', { class: 'cichy', text: summary }),
      el('div', { class: 'stale' }, items.map(i => wpis(i.title, i.summary))),
      el('div', { class: 'stale' }, [wpis(katalog.isolation.title, katalog.isolation.summary), el('p', { class: 'cichy', text: skutek })]),
    ]);
  }

  // --- podsumowanie i kopiowanie ---

  function brakiOdpowiedzi() {
    const braki = W.braki(stan, projekt);
    return braki.length > 0 && el('div', { class: 'braki' }, [
      el('p', {}, [el('strong', { text: `Brakuje ${braki.length} odpowiedzi. ` }), link('Uzupełnij pierwszą', adresPytania(braki[0]))]),
      el('p', { text: 'Możesz skopiować prompt i tak. Claude dopyta w rozmowie.' }),
    ]);
  }

  function odpowiedzi() {
    return katalog.chapters.map(r => el('section', { class: 'przeglad' }, [
      el('div', { class: 'przeglad__glowa' }, [el('h2', { text: r.title }), link('Zmień', `#${r.id}`, { 'aria-label': `Zmień: ${r.title}` })]),
      el('dl', {}, r.questions.map(q => {
        const powod = W.powodPominiecia(q.id, stan, projekt);
        const dopisek = (stan.notes[q.id] || '').trim();
        return el('div', { class: powod ? 'przeglad__pominiete' : '' }, [
          el('dt', { text: q.label }),
          powod ? el('dd', { text: powod }) : el('dd', {}, [odpowiedz(q), dopisek && el('span', { class: 'dopisek', text: dopisek })]),
        ]);
      })),
    ]));
  }

  function odpowiedz(q) {
    const tekst = W.skrot(q, stan);
    if (tekst) return el('span', { class: 'odpowiedz', text: tekst });
    if (q.optional) return el('span', { class: 'cichy', text: 'Nieobowiązkowe' });
    return link('Do uzupełnienia', adresPytania(q), { class: 'do-uzupelnienia', 'aria-label': `Do uzupełnienia: ${q.label}` });
  }

  function liczbaZasad() {
    const n = tryb => W.praktyki.filter(p => W.tryb(p, stan).tryb === tryb).length;
    const pominiete = n('skip');
    return [`${n('always')} zawsze`, `${n('propose')} zaproponuje`, pominiete && `${pominiete} ${odmiana(pominiete, 'pominięta', 'pominięte', 'pominiętych')}`].filter(Boolean).join(', ');
  }

  function przyjeteBezPytania() {
    const oczekiwania = W.pytanie('expectations');
    return el('section', { class: 'sekcja' }, [
      el('h2', { text: 'Przyjęte bez pytania' }),
      el('ul', {}, W.zalozenia(stan).map(z => el('li', { text: z }))),
      el('p', { class: 'cichy' }, ['Coś ma być inaczej? Dopisz to w „', link(oczekiwania.label, adresPytania(oczekiwania)), '”.']),
    ]);
  }

  function coDalej() {
    const folder = projekt && el('code', { text: projekt.path });
    const krok = !projekt
      ? ['Otwórz Claude Code w folderze projektu.']
      : poziom.id === 'kontener'
        ? ['W terminalu, w folderze ', folder, ', uruchom ', el('code', { class: 'komenda', text: './claude-w-kontenerze' }), '.']
        : ['Otwórz Claude Code w folderze ', folder, '.'];
    return el('section', { class: 'sekcja' }, [
      el('h2', { text: 'Co dalej' }),
      el('ol', { class: 'kroki' }, [
        el('li', { text: 'Kliknij „Kopiuj prompt”.' }),
        el('li', {}, krok),
        el('li', { text: 'Wklej prompt jako pierwszą wiadomość. Claude pokaże plan i zmieni pliki dopiero po Twojej zgodzie.' }),
      ]),
    ]);
  }

  // Kopiowanie z miejscem na wynik; pokazTekst(tekst) daje pole do zaznaczenia, gdy przeglądarka odmówi schowka.
  function kopiowanie(pokazTekst) {
    const status = el('p', { class: 'status', role: 'status' });
    odswiezacze.push(() => { status.textContent = ''; }); // po zmianie odpowiedzi skopiowany tekst jest już nieaktualny
    return {
      status,
      async kopiuj(tekst) {
        try {
          await navigator.clipboard.writeText(tekst);
          status.textContent = 'Skopiowane. Wklej to teraz w Claude Code w folderze projektu.';
        } catch {
          const pole = pokazTekst(tekst);
          pole.focus();
          pole.select();
          status.textContent = 'Przeglądarka nie pozwoliła skopiować. Tekst jest zaznaczony: naciśnij Ctrl+C.';
        }
      },
    };
  }

  const prompt = () => W.zbudujPrompt(stan, projekt);
  const poleTekstu = () => el('textarea', { class: 'prompt', readonly: true, rows: '14', 'aria-label': 'Tekst do skopiowania' });

  function ekranSprawdz() {
    const pole = poleTekstu();
    pole.value = prompt();
    const calyPrompt = el('details', { class: 'caly-prompt' }, [el('summary', { text: 'Pokaż cały prompt' }), pole]);
    const k = kopiowanie(() => { calyPrompt.open = true; return pole; });
    return [
      el('h1', { tabindex: '-1', text: katalog.summaryScreen.title }),
      el('p', { class: 'wstep', text: 'Prompt jest gotowy. Niżej są wszystkie odpowiedzi, każdą można zmienić.' }),
      brakiOdpowiedzi(),
      coDalej(),
      el('div', { class: 'przyciski' }, przycisk('Kopiuj prompt', () => k.kopiuj(prompt()), 'przycisk--glowny')),
      k.status,
      calyPrompt,
      ...odpowiedzi(),
      el('section', { class: 'przeglad' }, [
        el('div', { class: 'przeglad__glowa' }, [
          el('h2', {}, `Zasady: ${liczbaZasad()}`), link('Zmień', `#${katalog.rulesScreen.id}`, { 'aria-label': 'Zmień: Zasady' }),
        ]),
        stan.rulesNote.trim() && el('p', { class: 'dopisek', text: stan.rulesNote.trim() }),
      ]),
      przyjeteBezPytania(),
      el('div', { class: 'przyciski od-nowa' }, przycisk('Zacznij od nowa', () => document.getElementById('okno-od-nowa').showModal(), 'przycisk--cichy')),
    ];
  }

  // --- start i nagłówek ---

  function zdanieStartu() {
    const n = W.pytania.length;
    const t = katalog.chapters.length;
    const b = W.braki(stan, projekt).length;
    const poczatek = `${n} ${odmiana(n, 'krótkie pytanie', 'krótkie pytania', 'krótkich pytań')} w ${t} ${odmiana(t, 'temacie', 'tematach', 'tematach')}.`;
    return b ? `${poczatek} Polecane odpowiedzi są już zaznaczone, a ${b} ${odmiana(b, 'czeka', 'czekają', 'czeka')} na Twoją decyzję.` : `${poczatek} Wszystkie mają już odpowiedź.`;
  }

  const nazwaProjektu = () => (projekt ? projekt.name : 'Projekt przykładowy');

  function ekranStart() {
    const pole = poleTekstu(); // widoczne tylko, gdy przeglądarka odmówi schowka
    pole.hidden = true;
    const k = kopiowanie(tekst => { pole.value = tekst; pole.hidden = false; return pole; });
    const brak = W.braki(stan, projekt)[0];
    const powrot = stan.miejsce || (brak ? adresPytania(brak) : `#${EKRANY[0].id}`);
    return [
      el('h1', { tabindex: '-1', text: `Zaczynamy: ${nazwaProjektu()}` }),
      el('p', { class: 'wstep', text: zdanieStartu() }),
      el('div', { class: 'przyciski start__glowny' }, zaczety()
        ? link('Wróć do pytań', powrot, { class: 'przycisk przycisk--glowny' })
        : link('Zacznij', `#${EKRANY[0].id}`, { class: 'przycisk przycisk--glowny' })),
      el('div', { class: 'drogi' }, [
        el('div', { class: 'droga' }, [
          przycisk('Kopiuj polecane bez pytań', () => k.kopiuj(W.zbudujPrompt(W.domyslnyStan(), projekt)), 'przycisk--tekst'),
          el('p', { class: 'cichy', text: 'Claude dopyta na czacie tylko o to, czego brakuje.' }),
        ]),
        el('div', { class: 'droga' }, [
          przycisk('Wolę odpowiadać na czacie', () => k.kopiuj(W.zbudujPromptCzatu(projekt)), 'przycisk--tekst'),
          el('p', { class: 'cichy', text: 'Kopiuje krótki prompt, a Claude zada te pytania w rozmowie.' }),
        ]),
      ]),
      k.status, pole,
      el('p', { class: 'cichy zapis', text: 'Odpowiedzi zapisują się tylko w tej przeglądarce. Nic nie wychodzi do sieci.' }),
    ];
  }

  const etykietaPoziomu = () => `${poziom.nazwa}${projekt ? '' : ' (przykład)'}`;

  function oProjekcie() {
    return el('button', {
      type: 'button', class: 'o-projekcie', 'aria-label': 'O projekcie', title: 'O projekcie',
      click: () => document.getElementById('okno-projektu').showModal(),
    }, el('span', { 'aria-hidden': 'true', text: 'i' }));
  }

  function naglowekStrony() {
    return el('header', { class: 'naglowek' }, [
      el('p', {}, [el('strong', { text: nazwaProjektu() }), ` · ${etykietaPoziomu()}`]), oProjekcie(),
    ]);
  }

  function wypelnijOkno() {
    document.getElementById('okno-projektu-tresc').replaceChildren(
      projekt
        ? el('p', {}, ['Folder: ', el('code', { text: projekt.path })])
        : el('p', { text: 'To tylko podgląd formularza. Po założeniu projektu zobaczysz tu jego nazwę i folder.' }),
      el('p', {}, ['Wpływ Claude\'a na komputer: ', el('strong', { text: etykietaPoziomu() }), `. ${ZDANIA_POZIOMOW[poziom.id] || ''}`]),
      el('p', { class: 'cichy', text: EDYTOR }),
    );
  }

  // --- spis rozdziałów i cały ekran ---

  function spis(ekran) {
    const lista = el('ol', { class: 'spis__lista', id: 'spis-lista' }, EKRANY.map(e => {
      const znak = el('span', { class: 'spis__znak', 'aria-hidden': 'true' });
      const uwaga = el('span', { class: 'spis__uwaga' });
      odswiezaj(() => {
        const brakuje = e.rozdzial ? W.braki(stan, projekt).filter(q => e.rozdzial.questions.includes(q)).length : 0;
        const gotowe = !brakuje && e.id !== katalog.summaryScreen.id && stan.odwiedzone.includes(e.id);
        znak.textContent = gotowe ? '✓' : '';
        uwaga.textContent = brakuje ? `brakuje ${brakuje}` : gotowe ? 'gotowe' : '';
        uwaga.classList.toggle('visually-hidden', !brakuje);
      });
      return el('li', {}, el('a', { href: `#${e.id}`, 'aria-current': e.id === ekran.id && 'step' }, [znak, el('span', { text: e.tytul }), ' ', uwaga]));
    }));
    const numer = EKRANY.indexOf(ekran) + 1;
    const nawigacja = el('nav', { class: 'spis', 'aria-label': 'Spis rozdziałów' });
    const przelacz = przycisk('Spis', () => {
      const otwarty = nawigacja.classList.toggle('spis--otwarty');
      przelacz.setAttribute('aria-expanded', String(otwarty));
    }, 'przycisk--cichy', { 'aria-expanded': 'false', 'aria-controls': 'spis-lista' });
    nawigacja.append(
      el('div', { class: 'spis__skrot' }, [el('p', {}, [el('strong', { text: ekran.tytul }), ` · ${numer} z ${EKRANY.length}`]), przelacz]),
      el('div', { class: 'postep', 'aria-hidden': 'true' }, el('div', { style: `inline-size: ${(numer / EKRANY.length) * 100}%` })),
      lista,
    );
    return nawigacja;
  }

  function tresc(ekran) {
    if (ekran.rozdzial) {
      return [
        el('h1', { tabindex: '-1', text: ekran.tytul }),
        el('p', { class: 'wstep', text: ekran.rozdzial.intro }),
        el('div', { class: 'pytania' }, ekran.rozdzial.questions.map(pytanie)),
      ];
    }
    if (ekran.id === katalog.rulesScreen.id) {
      return [
        el('h1', { tabindex: '-1', text: ekran.tytul }),
        el('p', { class: 'wstep', text: katalog.rulesScreen.intro }),
        el('div', { class: 'grupy' }, katalog.practiceGroups.map(grupa)),
        uwagiDoZasad(),
        zawszeWProjekcie(),
      ];
    }
    return ekranSprawdz();
  }

  // Rysuje ekran (null to start). Zwraca, co ma dostać fokus, i element do przewinięcia, gdy adres wskazuje szczegół.
  function rysuj(strona, { ekran, szczegol }) {
    odswiezacze.length = 0;
    przelaczniki.clear();
    otwartaGrupa = ekran && ekran.id === katalog.rulesScreen.id ? szczegol : null;
    if (!ekran) {
      strona.replaceChildren(naglowekStrony(), el('main', { id: 'tresc', tabindex: '-1' }, ekranStart()));
      return { cel: strona.querySelector('h1') };
    }
    const i = EKRANY.indexOf(ekran);
    const nastepny = EKRANY[i + 1];
    const dol = el('div', { class: 'przyciski nawigacja' }, [
      link('Wstecz', i ? `#${EKRANY[i - 1].id}` : '#start', { class: 'przycisk' }),
      nastepny && link(`Dalej: ${nastepny.tytul}`, `#${nastepny.id}`, { class: 'przycisk przycisk--glowny' }),
    ]);
    strona.replaceChildren(naglowekStrony(), spis(ekran), el('main', { id: 'tresc', tabindex: '-1' }, [...tresc(ekran), dol]));
    const cel = szczegol && strona.querySelector(`#pytanie-${CSS.escape(szczegol)}, #grupa-${CSS.escape(szczegol)}`);
    return cel ? { cel: cel.querySelector('h2'), przewin: cel } : { cel: strona.querySelector('h1') };
  }

  window.CentralaEkrany = {
    EKRANY, rysuj, wypelnijOkno, zapisz, otworzGrupe,
    stan: () => stan,
    otwartaGrupa: () => otwartaGrupa,
    odNowa() { stan = W.domyslnyStan(); zapisz(); },
  };
})();
