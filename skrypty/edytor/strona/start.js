// Ekran główny: dwa kroki aktualizacji. „1. Starter” – zmiany do przejęcia (krok 2 planu),
// „2. Projekty” – projekty w tyle za starterem z „Aktualizuj” i „Aktualizuj wszystkie”.
'use strict';
(() => {
  const { el } = Edytor;
  const zmian = n => (n === 1 ? 'zmianę'
    : [2, 3, 4].includes(n % 10) && ![12, 13, 14].includes(n % 100) ? 'zmiany' : 'zmian');

  function stanProjektu(s) {
    if (!s) return 'sprawdzam…';
    if (s.stan === 'aktualny') return 'aktualny';
    if (s.stan === 'zmiany') return `starter nowszy o ${s.liczba} ${zmian(s.liczba)}`;
    return 'wersja startera nieznana';
  }

  // Konflikty już przygotowane dla Claude'a i nic prostego: „Aktualizuj” nic by nie zmienił.
  const doNaniesienia = s => Boolean(s && s.stan === 'zmiany' && !(s.przygotowane && !s.proste));

  function wierszProjektu(m, s) {
    const A = Edytor.aktualizacja;
    const wTyle = s && s.stan === 'zmiany';
    return el('li', { class: 'projekt-start' + (wTyle ? ' w-tyle' : '') },
      el('div', {}, el('div', { class: 'nazwa' }, m.nazwa), el('div', { class: 'male' }, stanProjektu(s)),
        s && s.przygotowane ? el('div', { class: 'zdanie-panelu' }, 'Czeka na Ciebie: otwórz projekt w Claude Code i wpisz ',
          el('code', {}, '/aktualizuj-projekt'), '.') : null),
      el('div', { class: 'rzad' },
        doNaniesienia(s) ? el('button', { class: 'glowny', onclick: () => A.aktualizuj(m) }, 'Aktualizuj') : null,
        s && s.stan !== 'aktualny' ? el('button', { class: 'maly', onclick: () => A.panel(m) }, 'Pokaż zmiany') : null));
  }

  function rysuj(kontener, { miejsca }) {
    const stany = Edytor.aktualizacja.stany();
    const projekty = miejsca.filter(m => !m.wzor);
    const wTyle = projekty.filter(m => (stany[m.id] || {}).stan === 'zmiany');
    // Najpierw projekty w tyle, potem reszta (kolejność z listy w obu grupach).
    const doZrobienia = wTyle.filter(m => doNaniesienia(stany[m.id]));
    const kolejne = [...wTyle, ...projekty.filter(m => !wTyle.includes(m))];
    kontener.replaceChildren(
      el('section', { class: 'krok', 'aria-labelledby': 'krok-projekty' },
        el('div', { class: 'rzad naglowek-kroku' }, el('h2', { id: 'krok-projekty' }, '2. Projekty'),
          doZrobienia.length > 1 ? el('button', { class: 'glowny', onclick: () => Edytor.aktualizacja.aktualizujWszystkie(doZrobienia) },
            `Aktualizuj wszystkie (${doZrobienia.length})`) : null),
        projekty.length
          ? el('ul', { class: 'lista-projektow' }, kolejne.map(m => wierszProjektu(m, stany[m.id])))
          : el('p', { class: 'male' }, 'Brak projektów.')));
  }

  Edytor.widoki.start = { rysuj };
})();
