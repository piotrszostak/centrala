// Aktualizacja projektu ze startera: plakietka w nagłówku kolumny projektu, panel ze zmianami wzoru
// i naniesienie prostych zmian (podgląd różnic, zapis i commit w projekcie).
'use strict';
(() => {
  const { el, api, komunikat, kolorujRoznice } = Edytor;
  let stany = {};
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

  function komendaKonfliktow(k) {
    return el('div', { class: 'zdanie-panelu' },
      'Konflikty nanosi agent. W terminalu, w folderze startera (', el('code', {}, k.folder), '):',
      el('pre', {}, k.terminal), 'potem w projekcie w Claude Code: ', el('code', {}, k.projekt), '.');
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
      const nanies = el('button', { class: 'glowny', disabled: !s.proste.length, onclick: () => podglad(m) },
        `Nanieś proste (${s.proste.length})`);
      d.replaceChildren(...[ // replaceChildren wstawia null jako tekst „null”, więc puste elementy odpadają
        el('div', { class: 'nazwa' }, `Aktualizacja ze startera: ${m.nazwa}`),
        el('p', { class: 'male' }, `Wersja startera w projekcie ${s.stara}, w starterze ${s.nowa}. Poziom projektu: ${s.poziom}.`),
        el('div', { class: 'nazwa' }, `Proste (${s.proste.length})`),
        el('p', { class: 'male' }, 'Projekt nie zmieniał tych plików: edytor podmieni je na obecny wzór.'),
        s.proste.length ? el('ul', { class: 'lista-aktualizacji' }, s.proste.map(p => el('li', {},
          el('code', {}, p.sciezka), el('span', { class: 'male' }, ` · ${RODZAJE[p.rodzaj] || p.rodzaj}`),
          roznica(p.roznica)))) : el('p', { class: 'male' }, 'Brak.'),
        el('div', { class: 'nazwa' }, `Konflikty (${s.konflikty.length})`),
        s.konflikty.length ? el('ul', { class: 'lista-aktualizacji' }, s.konflikty.map(p => el('li', {},
          el('code', {}, p.sciezka), el('div', { class: 'male' }, p.powod), roznica(p.roznica))))
          : el('p', { class: 'male' }, 'Brak: po naniesieniu projekt dostanie nową wersję startera.'),
        s.komenda ? komendaKonfliktow(s.komenda) : null,
        s.komenda && s.proste.length ? el('p', { class: 'male' }, 'Proste możesz nanieść już teraz: wersja startera '
          + 'w projekcie zostanie stara, a agent zobaczy je jako już naniesione.') : null,
        el('div', { class: 'rzad' }, nanies, zamknij)].filter(Boolean));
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
      const zapisz = el('button', { class: 'glowny' }, 'Zapisz i zacommituj');
      zapisz.addEventListener('click', async () => {
        zapisz.disabled = true;
        try {
          const w = await api('aktualizacja/nanies', { miejsce: m.id, znacznik: p.znacznik });
          d.close();
          komunikat(`Commit ${w.commit} w: ${m.nazwa}. ` + (w.wersja_zapisana
            ? 'Projekt ma nową wersję startera.'
            : `Zostały konflikty (${w.konflikty}): w terminalu, w folderze startera, ${w.komenda.terminal}, `
              + `potem w projekcie ${w.komenda.projekt}.`));
          Edytor.odswiez();
        } catch (e) {
          zapisz.disabled = false;
          blad.textContent = e.message;
          blad.hidden = false;
        }
      });
      d.replaceChildren(
        el('div', { class: 'nazwa' }, 'Podgląd: ' + p.opis),
        el('div', { class: p.wersja ? 'male' : 'zdanie-panelu' }, p.wersja
          ? 'Bez konfliktów: projekt dostaje też nową wersję startera.'
          : `Wersja startera zostaje stara, bo zostały konflikty dla agenta: ${p.konflikty}.`),
        ...p.zmiany.map(z => el('div', {},
          el('div', { class: 'male' }, (z.usuniecie ? `usunięcie: ${z.sciezka}` : z.sciezka)
            + (z.wykonywalny ? ' (wykonywalny)' : '')),
          el('pre', {}, ...kolorujRoznice(z.roznica || '(bez zmian w treści)')))),
        blad,
        el('div', { class: 'rzad' }, zapisz, el('button', { onclick: () => panel(m) }, 'Wróć')));
      if (!d.open) d.showModal();
      d.scrollTop = 0;
    } catch (e) {
      komunikat(e.message, true);
    }
  }

  const $podglad = () => document.querySelector('#podglad');
})();
