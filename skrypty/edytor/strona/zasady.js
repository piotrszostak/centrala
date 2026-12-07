// Panel rodzaju „zasady”: treść punktu z CLAUDE.md, edycja, wyłączenie, usunięcie i kopiowanie między miejscami.
'use strict';
Edytor.rodzaje.zasady = {
  panel(kontener, { wiersz, miejsce, szczegoly, miejsca }) {
    const { el } = Edytor;
    const id = wiersz.id;
    const inne = miejsca.filter(m => m.id !== miejsce.id);
    const zrodla = inne.filter(m => (wiersz.komorki[m.id] || 'brak') !== 'brak');
    const przyciskiMiejsc = (etykieta, lista, akcja) => lista.length
      ? el('div', { class: 'rzad' }, el('span', { class: 'male' }, etykieta),
        lista.map(m => el('button', { class: 'maly', onclick: () => akcja(m) }, m.nazwa)))
      : null;
    const kopiujZ = przyciskiMiejsc('Kopiuj z:', zrodla, m => Edytor.zapisz(miejsce.id, 'kopiuj', { id, z: m.id }));
    const sekcja = el('div', { class: 'male' }, 'Sekcja: ' + (szczegoly.sekcja || wiersz.opis || '(przed pierwszym nagłówkiem)'));

    if (!szczegoly.istnieje) {
      kontener.append(el('div', {}, sekcja,
        el('p', { class: 'male' }, 'Tej zasady nie ma w tym miejscu.'),
        kopiujZ || el('p', { class: 'male' }, 'Nie ma jej też w żadnym innym miejscu.')));
      return;
    }

    const pole = el('textarea', { id: 'zasada-tresc', spellcheck: 'false' });
    pole.value = szczegoly.tekst;
    Edytor.ustawNiezapisane(() => pole.value !== szczegoly.tekst);
    const wlaczona = szczegoly.wlaczony;
    kontener.append(el('div', {},
      sekcja,
      miejsce.ogolne ? el('p', { class: 'male' }, `Zasada ogólna: dotyczy każdego projektu. Źródło w starterze (${szczegoly.plik}); zapis robi tam commit i od razu wgrywa zasady do ~/.claude/CLAUDE.md.`) : null,
      wlaczona ? null : el('p', { class: 'male' }, `Wyłączona: leży w ${szczegoly.plik}, Claude jej nie czyta.`),
      el('div', { class: 'rzad' }, el('label', { for: 'zasada-tresc', class: 'male' }, 'Treść zasady (punkt zaczyna się od „- ”, kolejne linie wcięte)')),
      pole,
      el('div', { class: 'rzad' },
        el('button', { class: 'glowny', onclick: () => Edytor.zapisz(miejsce.id, 'edytuj', { id, tekst: pole.value }) }, 'Zapisz…'),
        el('button', { onclick: () => Edytor.zapisz(miejsce.id, wlaczona ? 'wylacz' : 'wlacz', { id }) }, wlaczona ? 'Wyłącz…' : 'Włącz…'),
        el('button', {
          onclick: () => { if (confirm(`Usunąć tę zasadę w: ${miejsce.nazwa}? Przed zapisem zobaczysz podgląd.`)) Edytor.zapisz(miejsce.id, 'usun', { id }); },
        }, 'Usuń…')),
      kopiujZ,
      przyciskiMiejsc('Kopiuj do:', inne, m => Edytor.zapisz(m.id, 'kopiuj', { id, z: miejsce.id }))));
  },
};
