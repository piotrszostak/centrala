// Panel rodzaju „skille”: pliki skilla w komórce, edycja, wyłączanie, usuwanie i kopiowanie między miejscami.
'use strict';
Edytor.rodzaje.skille = {
  panel(kontener, { wiersz, miejsce, szczegoly, miejsca }) {
    const { el } = Edytor;
    const nazwa = wiersz.id;
    const inne = miejsca.filter(m => m.id !== miejsce.id);
    const zeSkillem = inne.filter(m => (wiersz.komorki[m.id] || 'brak') !== 'brak');

    const przyciskiKopii = (etykieta, lista, akcja) => lista.length ? el('div', { class: 'rzad', role: 'group', 'aria-label': etykieta },
      el('span', { class: 'male' }, etykieta), lista.map(m => el('button', {
        class: 'maly', 'aria-label': akcja(m)[0], onclick: () => Edytor.zapisz(...akcja(m)[1]),
      }, m.nazwa))) : null;

    const kopiujZ = przyciskiKopii('Kopiuj z:', zeSkillem, m => [
      `Kopiuj skill ${nazwa} z ${m.nazwa} do ${miejsce.nazwa}`, [miejsce.id, 'kopiuj', { id: nazwa, z: m.id }]]);

    if (!szczegoly.istnieje) {
      kontener.append(
        el('p', { class: 'male' }, `Tego skilla nie ma w miejscu: ${miejsce.nazwa}.`),
        kopiujZ || el('p', { class: 'male' }, 'Nie ma go też w żadnym innym miejscu.'));
      return;
    }

    const pierwotne = szczegoly.pliki;
    const robocze = { ...pierwotne };
    const sciezki = Object.keys(pierwotne).sort((a, b) => (a === 'SKILL.md' ? -1 : b === 'SKILL.md' ? 1 : a.localeCompare(b)));
    let wybrany = sciezki[0];

    const etykieta = el('label', { for: 'skill-tresc', class: 'male' });
    const pole = el('textarea', { id: 'skill-tresc', spellcheck: 'false' });
    pole.addEventListener('input', () => { robocze[wybrany] = pole.value; rysujListe(); });
    const lista = el('div', { class: 'rzad', role: 'group', 'aria-label': 'Pliki skilla' });

    const przyciskiPlikow = Object.fromEntries(sciezki.map(s => [s, el('button', { class: 'maly', onclick: () => wybierz(s) })]));
    lista.append(...Object.values(przyciskiPlikow));

    function rysujListe() {
      for (const [s, b] of Object.entries(przyciskiPlikow)) {
        const zmieniony = robocze[s] !== pierwotne[s];
        b.setAttribute('aria-pressed', s === wybrany ? 'true' : 'false');
        b.setAttribute('aria-label', `Pokaż plik ${s}` + (zmieniony ? ' (zmieniony, niezapisany)' : ''));
        b.textContent = (s === wybrany ? '▸ ' : '') + s + (zmieniony ? ' •' : '');
      }
    }

    function wybierz(s) {
      wybrany = s;
      etykieta.textContent = `Treść pliku ${s}`;
      pole.value = robocze[s];
      rysujListe();
    }

    const zapisz = el('button', {
      class: 'glowny', 'aria-label': `Zapisz zmiany w plikach skilla ${nazwa}`,
      onclick: () => {
        const pliki = Object.fromEntries(sciezki.filter(s => robocze[s] !== pierwotne[s]).map(s => [s, robocze[s]]));
        if (!Object.keys(pliki).length) return Edytor.komunikat('Nic nie zmieniono w plikach tego skilla.', true);
        Edytor.zapisz(miejsce.id, 'edytuj', { id: nazwa, pliki });
      },
    }, 'Zapisz…');
    const przelacz = szczegoly.wlaczony
      ? el('button', { onclick: () => Edytor.zapisz(miejsce.id, 'wylacz', { id: nazwa }) }, 'Wyłącz…')
      : el('button', { onclick: () => Edytor.zapisz(miejsce.id, 'wlacz', { id: nazwa }) }, 'Włącz…');
    const usun = el('button', {
      onclick: () => {
        if (confirm(`Usunąć skill ${nazwa} z miejsca ${miejsce.nazwa}? Zobaczysz jeszcze podgląd zmian.`)) {
          Edytor.zapisz(miejsce.id, 'usun', { id: nazwa });
        }
      },
    }, 'Usuń…');

    const kopiujDo = przyciskiKopii('Kopiuj do:', inne, m => [
      `Kopiuj skill ${nazwa} z ${miejsce.nazwa} do ${m.nazwa}`, [m.id, 'kopiuj', { id: nazwa, z: miejsce.id }]]);

    kontener.replaceChildren(...[
      el('p', { class: 'male' }, szczegoly.wlaczony ? 'Włączony.' : 'Wyłączony: leży w .claude/skille-wylaczone/ i Claude go nie widzi.'),
      lista,
      szczegoly.pominiete && szczegoly.pominiete.length
        ? el('p', { class: 'male' }, 'Pliki pominięte (binarne albo dowiązania): ' + szczegoly.pominiete.join(', ')) : null,
      el('div', { class: 'rzad' }, etykieta), pole,
      el('div', { class: 'rzad' }, zapisz, przelacz, usun),
      kopiujZ, kopiujDo].filter(Boolean));
    wybierz(wybrany);
  },
};
