// Panel rodzaju „uprawnienia”: wyjaśnienie, obecna wartość, zmiana przełącznika albo wpisu listy, kopiowanie z innego miejsca.
'use strict';
(() => {
  const { el, znak, zapisz } = Edytor;

  // styl.css nie ma reguły dla <select>: ciemne pole jak input (CSP pozwala na element.style z JS).
  const wybor = (wlasciwosci, opcje) => {
    const s = el('select', wlasciwosci, opcje);
    Object.assign(s.style, { font: 'inherit', color: 'var(--tekst)', background: '#121418',
      border: '1px solid var(--linia)', borderRadius: '6px', padding: '5px 8px', maxWidth: '100%' });
    return s;
  };

  const pokaz = w => (w === null || w === undefined ? 'brak' : typeof w === 'string' ? w : JSON.stringify(w, null, 2));

  function przelacznik(s, miejsce) {
    const pole = wybor({ 'aria-label': 'Nowa wartość' },
      s.mozliwe.map((w, i) => el('option', { value: i, selected: JSON.stringify(w) === JSON.stringify(s.wartosc) },
        w === null ? `nie ustawione (domyślnie: ${s.domyslnie})` : JSON.stringify(w))));
    return el('div', { class: 'rzad' }, pole,
      el('button', { onclick: () => zapisz(miejsce.id, 'ustaw', { klucz: s.klucz, wartosc: s.mozliwe[pole.value] }) },
        'Zapisz…'));
  }

  function lista(s, miejsce) {
    const czesci = [];
    if (s.obecny) {
      czesci.push(el('div', { class: 'rzad' }, el('button', {
        onclick: () => zapisz(miejsce.id, 'usun', { lista: s.lista, wpis: s.wpis }),
      }, 'Usuń z listy…')));
    }
    if (s.dodawanie) {
      const pole = el('input', {
        type: 'text', 'aria-label': `Nowy wpis w ${s.lista}`,
        placeholder: s.zmienne ? 'nazwa zmiennej, np. MOJ_TOKEN' : 'nowy wpis',
      });
      if (!s.obecny) pole.value = s.wpis;
      const dodaj = () => pole.value.trim() && zapisz(miejsce.id, 'dodaj', { lista: s.lista, wpis: pole.value.trim() });
      pole.addEventListener('keydown', e => { if (e.key === 'Enter') dodaj(); });
      czesci.push(el('div', { class: 'male' }, `Dodaj wpis do listy ${s.lista}:`),
        el('div', { class: 'rzad' }, pole, el('button', { onclick: dodaj }, 'Dodaj…')));
    }
    return czesci;
  }

  function kopiowanie(s, wiersz, miejsce, miejsca) {
    const porownanie = s.porownanie || {};
    const tutaj = porownanie[miejsce.id];
    const inne = miejsca.filter(m => m.id !== miejsce.id && !m.wzor && m.id in porownanie && porownanie[m.id] !== tutaj);
    const czesci = [];
    const wzor = miejsca.find(m => m.wzor);
    if (s.poziom) { // projekt na poziomie 2–4: odniesieniem są ustawienia poziomu, nie wzór
      if (!s.poziom.rowny) czesci.push(el('button', { onclick: () => zapisz(miejsce.id, 'jak-poziom', { id: wiersz.id }) },
        `Ustaw jak w poziomie „${s.poziom.nazwa}”…`));
    } else if (!miejsce.wzor && wzor && wzor.id in porownanie && porownanie[wzor.id] !== tutaj) {
      czesci.push(el('button', { onclick: () => zapisz(miejsce.id, 'kopiuj', { z: wzor.id, id: wiersz.id }) },
        'Ustaw jak we wzorze…'));
    }
    if (inne.length) {
      const zrodlo = wybor({ 'aria-label': 'Kopiuj z miejsca' },
        inne.map(m => el('option', { value: m.id }, `${m.nazwa} (${pokaz(JSON.parse(porownanie[m.id])).split('\n')[0]})`)));
      czesci.push(el('span', { class: 'male' }, 'Kopiuj z:'), zrodlo,
        el('button', { onclick: () => zapisz(miejsce.id, 'kopiuj', { z: zrodlo.value, id: wiersz.id }) }, 'Kopiuj…'));
    }
    return czesci.length ? el('div', { class: 'rzad' }, czesci) : null;
  }

  // Zbiorczo: wszystkie poluzowania w tym projekcie jak we wzorze, jednym podglądem i jednym zapisem.
  function wszystkiePoluzowania(miejsce, poziom) {
    if (miejsce.wzor || miejsce.ogolne) return null;
    const ile = Edytor.wiersze().filter(w => w.komorki[miejsce.id] === 'luz' && !w.id.startsWith('inne|')
      && w.id !== 'blad|json').length;
    if (ile < 2) return null;
    return el('div', { class: 'rzad' }, el('button', {
      onclick: () => zapisz(miejsce.id, 'poluzowania-jak-wzor'),
    }, `Ustaw jak ${poziom ? `w poziomie „${poziom.nazwa}”` : 'we wzorze'} wszystkie poluzowania tutaj (${ile})…`));
  }

  function panel(kontener, { wiersz, miejsce, szczegoly: s, miejsca }) {
    if (s.blad) {
      kontener.append(el('p', { class: 'ostrzezenie' }, s.blad));
      return;
    }
    const stan = wiersz.komorki[miejsce.id];
    kontener.append(...[
      wiersz.opis ? el('p', { class: 'male' }, wiersz.opis) : null,
      stan === 'luz' ? el('div', { class: 'ostrzezenie' }, znak('luz'),
        s.poziom ? ` Tutaj luźniej niż w ustawieniach poziomu „${s.poziom.nazwa}”.` : ' Tutaj luźniej niż we wzorze.') : null,
      stan === 'luz' ? wszystkiePoluzowania(miejsce, s.poziom) : null,
      s.poziom && stan !== 'luz' ? el('p', { class: 'male' },
        `Ten projekt jest na poziomie „${s.poziom.nazwa}”: porównanie z ustawieniami tego poziomu, nie ze wzorem.`) : null,
      stan === 'pokryty' ? el('div', { class: 'zdanie-panelu' }, znak('pokryty'),
        ' Tego zakazu tu nie ma, ale nie jest potrzebny: blokada czytania poza folderem projektu',
        ' (permissions.blockReadsOutsideWorkingDirectories) i zakaz odczytu ~/ w sandboxie już nie wpuszczają tu Claude\'a.',
        ' Dodanie zakazu niczego nie zmieni; ostrzeżenie pojawi się, gdy któraś z tych blokad zniknie.') : null,
      el('div', { class: 'male' }, `Obecnie w ${s.plik}, klucz ${s.sciezka}:`),
      el('pre', {}, s.obecny ? pokaz(s.wartosc) : `brak${s.domyslnie ? ` (domyślnie: ${s.domyslnie})` : ''}`),
    ].filter(Boolean));
    if (s.typ === 'przelacznik') kontener.append(przelacznik(s, miejsce));
    else if (s.typ === 'lista') kontener.append(...lista(s, miejsce));
    else kontener.append(el('p', { class: 'male' }, `Tego ustawienia edytor nie zmienia: popraw je w pliku ${s.plik}.`));
    if (s.typ !== 'inne') kontener.append(kopiowanie(s, wiersz, miejsce, miejsca) || '');
  }

  Edytor.rodzaje.uprawnienia = { panel };
  Edytor.rodzaje.zestawy = { panel }; // zestawy poziomów: te same ustawienia, kolumny to poziomy
})();
