// Aktualizacja projektu ze startera: plakietka w nagłówku kolumny projektu, panel ze zmianami wzoru
// i jeden przycisk „Aktualizuj”: proste zmiany (podgląd różnic, zapis i commit w projekcie), a konflikty
// edytor przygotowuje dla agenta (./aktualizuj-projekt po stronie serwera), więc zostaje /aktualizuj-projekt.
'use strict';
(() => {
  const { el, api, komunikat, kolorujRoznice } = Edytor;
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
        title: 'Wzór startera zmienił się od wersji zapisanej w projekcie. Kliknij, żeby zobaczyć zmiany.' },
      ikona('wgore'), `wzór nowszy o ${s.liczba} ${zmian(s.liczba)}`);
    }
    return el('button', { class: 'maly plakietka-aktualizacji bez-wersji', title: s.komunikat, onclick: () => panel(m) },
      ikona('pytanie'), 'wersja startera nieznana');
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

  // Konflikty: serwer uruchamia ./aktualizuj-projekt; potem okno z dwoma krokami w Claude Code.
  async function przygotuj(m, naglowek) {
    const d = $podglad();
    try {
      const w = await api('aktualizacja/przygotuj', { miejsce: m.id });
      d.replaceChildren(el('div', { class: 'nazwa' }, naglowek || `Aktualizacja: ${m.nazwa}`),
        el('p', {}, 'Zostały zmiany, które wymagają Twojej decyzji. Są przygotowane dla Claude\'a:'),
        krokiAgenta(w), el('div', { class: 'rzad' }, el('button', { onclick: () => d.close() }, 'Zamknij')));
      if (!d.open) d.showModal();
      Edytor.odswiez();
    } catch (e) {
      if (naglowek) { // po commicie prostych: stary podgląd byłby nieaktualny
        d.close();
        Edytor.odswiez();
      }
      komunikat(e.message, true);
    }
  }

  function aktualizuj(m, s) {
    return s.proste.length ? podglad(m) : przygotuj(m);
  }

  // Projekt bez znanej wersji startera: raz przez ./zaloz-projekt, który zapisze wersję i dołoży brakujące pliki wzoru.
  function krokiZapisuWersji(k) {
    return el('div', { class: 'zdanie-panelu' },
      el('div', { class: 'nazwa' }, 'Jak to naprawić (raz):'),
      el('ol', { class: 'kroki' },
        el('li', {}, 'W zwykłym terminalu, w folderze startera (', el('code', {}, k.folder), '):', el('pre', {}, k.terminal)),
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
        d.replaceChildren(...[el('div', { class: 'nazwa' }, `Aktualizacja ze startera: ${m.nazwa}`),
          el('p', {}, s.komunikat || 'Projekt ma obecny wzór startera.'),
          s.zapis_wersji ? krokiZapisuWersji(s.zapis_wersji) : null, el('div', { class: 'rzad' }, zamknij)].filter(Boolean));
        if (!d.open) d.showModal();
        return;
      }
      const gotowe = s.przygotowane && !s.proste.length;
      // Drugi przycisk u góry tylko przy długiej liście: wtedy dolny jest daleko pod nią.
      const dluga = s.proste.length + s.konflikty.length >= DLUGA_LISTA;
      const nanies = () => (gotowe ? null : el('button', { class: 'glowny', onclick: () => aktualizuj(m, s) }, 'Aktualizuj'));
      d.replaceChildren(...[ // replaceChildren wstawia null jako tekst „null”, więc puste elementy odpadają
        el('div', { class: 'nazwa' }, `Aktualizacja ze startera: ${m.nazwa}`),
        el('p', { class: 'male' }, `Wersja startera w projekcie ${s.stara}, w starterze ${s.nowa}. Poziom projektu: ${s.poziom}.`),
        gotowe || !dluga ? null : el('div', { class: 'rzad' }, nanies()),
        el('div', { class: 'nazwa' }, `Proste (${s.proste.length})`),
        el('p', { class: 'male' }, 'Projekt nie zmieniał tych plików: edytor podmieni je na obecny wzór.'),
        s.proste.length ? el('ul', { class: 'lista-aktualizacji' }, s.proste.map(p => el('li', {},
          el('code', {}, p.sciezka), el('span', { class: 'male' }, ` · ${RODZAJE[p.rodzaj] || p.rodzaj}`),
          roznica(p.roznica)))) : el('p', { class: 'male' }, 'Brak.'),
        el('div', { class: 'nazwa' }, `Konflikty (${s.konflikty.length})`),
        s.konflikty.length ? el('ul', { class: 'lista-aktualizacji' }, s.konflikty.map(p => el('li', {},
          el('code', {}, p.sciezka), el('div', { class: 'male' }, p.powod), roznica(p.roznica))))
          : el('p', { class: 'male' }, 'Brak: po naniesieniu projekt dostanie nową wersję startera.'),
        s.komenda ? zdanieKonfliktow(s) : null,
        el('div', { class: 'rzad' }, nanies(), zamknij)].filter(Boolean));
      if (!d.open) d.showModal();
      d.scrollTop = 0;
    } catch (e) {
      komunikat(e.message, true);
    }
  }

  async function podglad(m) {
    const d = $podglad();
    try {
      const p = await api('aktualizacja/podglad', { miejsce: m.id });
      const blad = el('div', { class: 'ostrzezenie', hidden: true });
      // Drugi przycisk u góry tylko przy długiej liście różnic, jak „Aktualizuj” w panelu.
      const przyciski = [];
      const zapiszPrzycisk = () => {
        const b = el('button', { class: 'glowny', onclick: zapiszZmiany }, 'Zapisz i zacommituj');
        przyciski.push(b);
        return b;
      };
      const zablokuj = w => przyciski.forEach(b => { b.disabled = w; });
      async function zapiszZmiany() {
        zablokuj(true);
        try {
          const w = await api('aktualizacja/nanies', { miejsce: m.id, znacznik: p.znacznik });
          if (w.wersja_zapisana) {
            d.close();
            komunikat(`Commit ${w.commit} w: ${m.nazwa}. Projekt ma nową wersję startera.`);
            Edytor.odswiez();
          } else {
            await przygotuj(m, `Proste zmiany zapisane (commit ${w.commit})`);
          }
        } catch (e) {
          zablokuj(false);
          blad.textContent = e.message;
          blad.hidden = false;
          blad.scrollIntoView({ block: 'nearest' }); // komunikat jest pod listą, a klik mógł być u góry
        }
      }
      d.replaceChildren(...[
        el('div', { class: 'nazwa' }, 'Podgląd: ' + p.opis),
        el('div', { class: p.wersja ? 'male' : 'zdanie-panelu' }, p.wersja
          ? 'Bez konfliktów: projekt dostaje też nową wersję startera.'
          : `Zostają zmiany wymagające decyzji (${p.konflikty}): po zapisie edytor przygotuje je dla Claude'a.`),
        p.zmiany.length >= DLUGA_LISTA ? el('div', { class: 'rzad' }, zapiszPrzycisk()) : null,
        ...p.zmiany.map(z => el('div', {},
          el('div', { class: 'male' }, (z.usuniecie ? `usunięcie: ${z.sciezka}` : z.sciezka)
            + (z.wykonywalny ? ' (wykonywalny)' : '')),
          el('pre', {}, ...kolorujRoznice(z.roznica || '(bez zmian w treści)')))),
        blad,
        el('div', { class: 'rzad' }, zapiszPrzycisk(), el('button', { onclick: () => panel(m) }, 'Wróć'))].filter(Boolean));
      if (!d.open) d.showModal();
      d.scrollTop = 0;
    } catch (e) {
      komunikat(e.message, true);
    }
  }

  const $podglad = () => document.querySelector('#podglad');
})();
