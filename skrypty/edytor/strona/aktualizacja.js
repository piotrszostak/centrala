// Aktualizacja projektu z centrali: plakietka w nagłówku kolumny projektu, panel ze zmianami wzoru
// i jeden przycisk „Aktualizuj” bez podglądu: proste zmiany z commitem w projekcie, a konflikty edytor od razu
// przygotowuje dla agenta (./aktualizuj-projekt po stronie serwera), więc zostaje /aktualizuj-projekt.
'use strict';
(() => {
  const { el, api, komunikat, zajety, kolorujRoznice } = Edytor;
  let stany = {};
  const DLUGA_LISTA = 4; // tyle zmian (prostych i konfliktów) to już długa lista
  const RODZAJE = { dodany: 'nowy plik', zmieniony: 'zmieniony', usuniety: 'usunięty we wzorze' };

  const zmian = n => (n === 1 ? 'zmianę'
    : [2, 3, 4].includes(n % 10) && ![12, 13, 14].includes(n % 100) ? 'zmiany' : 'zmian');

  Edytor.przyOdswiezaniu.push(async () => {
    try {
      stany = (await api('aktualizacja')).miejsca || {};
    } catch (e) {
      stany = {};
    }
  });

  Edytor.naglowki.push(m => {
    const s = stany[m.id];
    if (!s || s.stan === 'aktualny') return null;
    if (s.stan === 'zmiany') {
      return el('button', { class: 'maly plakietka-aktualizacji', onclick: () => panel(m),
        title: 'Wzór centrali zmienił się od wersji zapisanej w projekcie. Kliknij, żeby zobaczyć zmiany.' },
      ikona('wgore'), `centrala nowsza o ${s.liczba} ${zmian(s.liczba)}`);
    }
    return el('button', { class: 'maly plakietka-aktualizacji bez-wersji', title: s.komunikat, onclick: () => panel(m) },
      ikona('pytanie'), 'wersja centrali nieznana');
  });

  function roznica(tekst) {
    return tekst ? el('details', {}, el('summary', { class: 'male' }, 'Różnica we wzorze'),
      el('pre', {}, ...kolorujRoznice(tekst))) : null;
  }

  function krokiAgenta(k) {
    return el('ol', { class: 'kroki' },
      el('li', {}, 'Otwórz projekt w Claude Code (', el('code', {}, k.folder), ').'),
      el('li', {}, 'Wpisz ', el('code', {}, k.projekt), ': Claude pokaże każdą zmianę i naniesie ją po Twojej zgodzie.'));
  }

  function zdanieKonfliktow(s) {
    return s.przygotowane
      ? el('div', { class: 'zdanie-panelu' }, el('div', { class: 'nazwa' }, 'Przygotowane dla Claude\'a:'),
        krokiAgenta(s.komenda))
      : el('div', { class: 'zdanie-panelu' }, '„Aktualizuj” naniesie proste zmiany, a te wymagające decyzji '
        + 'przygotuje dla Claude\'a i powie, co dalej.');
  }

  // „Aktualizuj” bez podglądu: proste zmiany z commitem, konflikty od razu przygotowane dla Claude'a.
  // Zwraca wynik serwera albo rzuca błąd (bez komunikatu: wywołujący decyduje, gdzie go pokazać).
  const nanies = m => api('aktualizacja/aktualizuj', { miejsce: m.id });

  function oknoKonfliktow(w, m) {
    const d = $podglad();
    d.replaceChildren(el('div', { class: 'nazwa' }, w.commit ? `${m.nazwa}: proste zmiany zapisane (commit ${w.commit})` : m.nazwa),
      el('p', {}, 'Zostały zmiany do Twojej decyzji:'), krokiAgenta(w.komenda),
      el('div', { class: 'rzad' }, el('button', { onclick: () => d.close() }, 'Zamknij')));
    if (!d.open) d.showModal();
  }

  // Komunikat z poprzedniej próby znika na starcie: przy oknie z krokami dla agenta nic innego go nie zastąpi.
  // Przycisk i komunikat od razu pokazują, że praca trwa: naniesienie z commitem zajmuje kilka sekund.
  async function aktualizuj(m, przycisk) {
    const przywroc = zajety(przycisk, 'Aktualizuję…');
    komunikat(`Aktualizuję: ${m.nazwa}…`);
    try {
      const w = await nanies(m);
      if (w.przygotowane) oknoKonfliktow(w, m);
      else {
        $podglad().close();
        komunikat(`Commit ${w.commit} w: ${m.nazwa}. Projekt ma nową wersję centrali.`);
      }
    } catch (e) {
      przywroc();
      komunikat(e.message, true);
    }
    Edytor.odswiez();
  }

  // Wszystkie projekty w tyle po kolei; na koniec jedno okno z wynikiem każdego.
  async function aktualizujWszystkie(projekty, przycisk) {
    const wyniki = [];
    zajety(przycisk, 'Aktualizuję…');
    for (const [i, m] of projekty.entries()) {
      komunikat(`Aktualizuję ${i + 1} z ${projekty.length}: ${m.nazwa}…`);
      try {
        const w = await nanies(m);
        wyniki.push(el('li', {}, el('b', {}, m.nazwa), w.przygotowane
          ? [': zostały zmiany do decyzji. ', krokiAgenta(w.komenda)] : ` – gotowe (commit ${w.commit}).`));
      } catch (e) {
        wyniki.push(el('li', {}, el('b', {}, m.nazwa), ` – nie zaktualizowano: ${e.message}`));
      }
    }
    komunikat('');
    const d = $podglad();
    d.replaceChildren(el('div', { class: 'nazwa' }, 'Aktualizacja projektów'), el('ul', { class: 'lista-aktualizacji' }, wyniki),
      el('div', { class: 'rzad' }, el('button', { onclick: () => d.close() }, 'Zamknij')));
    if (!d.open) d.showModal();
    Edytor.odswiez();
  }

  // Projekt bez znanej wersji centrali: raz przez ./zaloz-projekt, który zapisze wersję i dołoży brakujące pliki wzoru.
  function krokiZapisuWersji(k) {
    return el('div', { class: 'zdanie-panelu' },
      el('p', {}, 'Zabezpieczenie projektu (poziom w edytorze albo ./zabezpiecz-projekt) nie dołącza go do centrali: '
        + 'daje tylko blokady, bez zasad, skilli i zapisanej wersji, od której liczą się aktualizacje. '
        + 'Dołącza ./zaloz-projekt – działa też na istniejącym folderze: niczego nie kasuje, dokłada brakujące pliki, '
        + 'a zasady scala agent po Twoim „ok”.'),
      el('div', { class: 'nazwa' }, 'Jak to naprawić (raz):'),
      el('ol', { class: 'kroki' },
        el('li', {}, 'W zwykłym terminalu, w folderze centrali (', el('code', {}, k.folder), '):', el('pre', {}, k.terminal)),
        el('li', {}, 'Skrypt poda ścieżkę formularza startu: wypełnij go i kliknij „Kopiuj prompt”.'),
        el('li', {}, 'Wklej prompt w Claude Code w tym projekcie. Agent pokaże plan i po Twoim „ok” go wykona.')),
      el('div', { class: 'male' }, 'Potem edytor sam policzy zmiany wzoru, a proste naniesie bez agenta.'));
  }

  async function panel(m) {
    const d = $podglad();
    try {
      const s = await api(`aktualizacja/szczegoly?miejsce=${encodeURIComponent(m.id)}`);
      const zamknij = el('button', { onclick: () => d.close() }, 'Zamknij');
      if (s.stan !== 'zmiany') {
        d.replaceChildren(...[el('div', { class: 'nazwa' }, `Aktualizacja z centrali: ${m.nazwa}`),
          el('p', {}, s.komunikat || 'Projekt ma obecny wzór centrali.'),
          s.zapis_wersji ? krokiZapisuWersji(s.zapis_wersji) : null, el('div', { class: 'rzad' }, zamknij)].filter(Boolean));
        if (!d.open) d.showModal();
        return;
      }
      const gotowe = s.przygotowane && !s.proste.length;
      // Drugi przycisk u góry tylko przy długiej liście: wtedy dolny jest daleko pod nią.
      const dluga = s.proste.length + s.konflikty.length >= DLUGA_LISTA;
      const nanies = () => (gotowe ? null : el('button', { class: 'glowny', onclick: e => aktualizuj(m, e.currentTarget) }, 'Aktualizuj'));
      d.replaceChildren(...[ // replaceChildren wstawia null jako tekst „null”, więc puste elementy odpadają
        el('div', { class: 'nazwa' }, `Aktualizacja z centrali: ${m.nazwa}`),
        el('p', { class: 'male' }, `Wersja centrali w projekcie ${s.stara}, w centrali ${s.nowa}. Poziom projektu: ${s.poziom}.`),
        gotowe || !dluga ? null : el('div', { class: 'rzad' }, nanies()),
        el('div', { class: 'nazwa' }, `Proste (${s.proste.length})`),
        el('p', { class: 'male' }, 'Projekt nie zmieniał tych plików: edytor podmieni je na obecny wzór.'),
        s.proste.length ? el('ul', { class: 'lista-aktualizacji' }, s.proste.map(p => el('li', {},
          el('code', {}, p.sciezka), el('span', { class: 'male' }, ` · ${RODZAJE[p.rodzaj] || p.rodzaj}`),
          roznica(p.roznica)))) : el('p', { class: 'male' }, 'Brak.'),
        el('div', { class: 'nazwa' }, `Konflikty (${s.konflikty.length})`),
        s.konflikty.length ? el('ul', { class: 'lista-aktualizacji' }, s.konflikty.map(p => el('li', {},
          el('code', {}, p.sciezka), el('div', { class: 'male' }, p.powod), roznica(p.roznica))))
          : el('p', { class: 'male' }, 'Brak: po naniesieniu projekt dostanie nową wersję centrali.'),
        s.komenda ? zdanieKonfliktow(s) : null,
        el('div', { class: 'rzad' }, nanies(), zamknij)].filter(Boolean));
      if (!d.open) d.showModal();
      d.scrollTop = 0;
    } catch (e) {
      komunikat(e.message, true);
    }
  }

  const $podglad = () => document.querySelector('#podglad');
  Edytor.aktualizacja = { stany: () => stany, panel, aktualizuj, aktualizujWszystkie };
})();
