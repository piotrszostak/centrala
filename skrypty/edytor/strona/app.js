// Edytor: macierz miejsc, panel komórki, podgląd i zapis zmian, zbiorczy commit. Rodzaje dopisują panele w Edytor.rodzaje.
'use strict';
const Edytor = (() => {
  const ETYKIETY = {
    jest: ['✓', 'jest we wzorze'],
    'jak-wzor': ['✓', 'tak jak we wzorze'],
    inny: ['inna treść', 'treść różni się od wzoru'],
    brak: ['—', 'brak'],
    'tylko-tutaj': ['tylko tutaj', 'jest tylko w tym miejscu, nie ma go we wzorze'],
    wylaczony: ['wyłączony', 'wyłączony (do włączenia z powrotem)'],
    luz: ['poluzowanie', 'luźniej niż we wzorze'],
  };
  const stan = { rodzaj: 'skille', miejsca: [], macierz: { wiersze: [] }, wybrana: null };
  const $ = s => document.querySelector(s);
  const el = (tag, wlasciwosci = {}, ...dzieci) => {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(wlasciwosci)) {
      if (k === 'class') e.className = v;
      else if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
      else if (v !== undefined && v !== null && v !== false) e.setAttribute(k, v === true ? '' : v);
    }
    for (const d of dzieci.flat()) if (d !== null && d !== undefined && d !== false) e.append(d.nodeType ? d : String(d));
    return e;
  };

  const haslo = (() => {
    const z = location.hash.slice(1);
    if (z) {
      sessionStorage.setItem('edytor-haslo', z);
      history.replaceState(null, '', location.pathname);
    }
    return sessionStorage.getItem('edytor-haslo') || '';
  })();

  async function api(sciezka, dane) {
    const opcje = { headers: { 'X-Edytor': haslo } };
    if (dane !== undefined) {
      opcje.method = 'POST';
      opcje.headers['Content-Type'] = 'application/json';
      opcje.body = JSON.stringify(dane);
    }
    const odp = await fetch('/api/' + sciezka, opcje);
    const wynik = await odp.json().catch(() => ({ blad: 'Serwer nie odpowiedział poprawnie.' }));
    if (!odp.ok) throw new Error(wynik.blad || `Błąd ${odp.status}`);
    return wynik;
  }

  function komunikat(tekst, blad = false) {
    const k = $('#komunikat');
    k.textContent = tekst;
    k.className = blad ? 'blad' : '';
    k.hidden = !tekst;
  }

  const znak = s => {
    const [krotko, dlugo] = ETYKIETY[s] || [s, s];
    return el('span', { class: `znacznik s-${s}`, title: dlugo }, krotko);
  };

  async function odswiez() {
    try {
      const [m, x] = await Promise.all([api('miejsca'), api(`${stan.rodzaj}/macierz`)]);
      stan.miejsca = m.miejsca;
      stan.macierz = x;
      rysujMacierz();
      rysujCommity();
      if (stan.wybrana) {
        const { wiersz, miejsce } = stan.wybrana;
        const w = stan.macierz.wiersze.find(w => w.id === wiersz.id);
        w ? otworzPanel(w, miejsce) : zamknijPanel();
      }
    } catch (e) {
      komunikat(e.message, true);
    }
  }

  function rysujMacierz() {
    const t = $('#macierz');
    t.replaceChildren(el('tr', {}, el('th', {}, stan.rodzaj[0].toUpperCase() + stan.rodzaj.slice(1)),
      stan.miejsca.map(m => el('th', { scope: 'col' }, m.nazwa))));
    if (!stan.macierz.wiersze.length) {
      t.append(el('tr', {}, el('td', { colspan: stan.miejsca.length + 1, class: 'male' }, 'Nic tu jeszcze nie ma.')));
    }
    for (const w of stan.macierz.wiersze) {
      t.append(el('tr', {},
        el('td', {}, el('div', { class: 'nazwa' }, w.nazwa), w.opis ? el('div', { class: 'male' }, w.opis) : null),
        stan.miejsca.map(m => {
          const s = w.komorki[m.id] || 'brak';
          const wybrana = stan.wybrana && stan.wybrana.wiersz.id === w.id && stan.wybrana.miejsce.id === m.id;
          return el('td', {
            class: 'kom' + (wybrana ? ' wybrana' : ''), tabindex: 0,
            'aria-label': `${w.nazwa}, ${m.nazwa}: ${(ETYKIETY[s] || [s, s])[1]}`,
            onclick: () => otworzPanel(w, m),
            onkeydown: e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); otworzPanel(w, m); } },
          }, znak(s));
        })));
    }
    $('#legenda').textContent = 'Kliknij komórkę, żeby zobaczyć treść, edytować, wyłączyć albo skopiować do innego miejsca.';
    document.querySelectorAll('#zakladki button').forEach(b =>
      b.setAttribute('aria-current', b.dataset.rodzaj === stan.rodzaj ? 'true' : 'false'));
  }

  async function otworzPanel(wiersz, miejsce) {
    stan.wybrana = { wiersz, miejsce };
    rysujMacierz();
    const panel = $('#panel');
    panel.hidden = false;
    panel.replaceChildren(el('p', { class: 'male' }, 'Wczytuję…'));
    try {
      const szczegoly = await api(`${stan.rodzaj}/szczegoly?miejsce=${encodeURIComponent(miejsce.id)}&id=${encodeURIComponent(wiersz.id)}`);
      const rodzaj = Edytor.rodzaje[stan.rodzaj];
      const naglowek = el('div', {},
        el('div', { class: 'rzad naglowek-panelu' },
          el('div', { class: 'nazwa' }, wiersz.nazwa),
          el('button', { class: 'maly', onclick: zamknijPanel, 'aria-label': 'Zamknij panel' }, '✕')),
        el('div', { class: 'male' }, `${miejsce.nazwa} · `, znak(wiersz.komorki[miejsce.id] || 'brak')));
      const tresc = el('div');
      panel.replaceChildren(naglowek, tresc);
      if (matchMedia('(max-width: 760px)').matches) panel.scrollIntoView({ behavior: 'smooth', block: 'start' });
      if (rodzaj && rodzaj.panel) rodzaj.panel(tresc, { wiersz, miejsce, szczegoly, miejsca: stan.miejsca });
      else tresc.append(el('pre', {}, JSON.stringify(szczegoly, null, 2)));
    } catch (e) {
      panel.replaceChildren(el('p', { class: 'ostrzezenie' }, e.message));
    }
  }

  function zamknijPanel() {
    stan.wybrana = null;
    $('#panel').hidden = true;
    rysujMacierz();
  }

  function kolorujRoznice(tekst) {
    return tekst.split('\n').map(l => el('span', {
      class: l.startsWith('+++') || l.startsWith('---') || l.startsWith('@@') ? 'naglowek-roznicy'
        : l.startsWith('+') ? 'dodane' : l.startsWith('-') ? 'usuniete' : '',
    }, l + '\n'));
  }

  // Podgląd planu zmian, potem zapis do plików (bez commita).
  async function zapisz(miejsceId, akcja, dane = {}) {
    const d = $('#podglad');
    try {
      const p = await api(`${stan.rodzaj}/podglad`, { miejsce: miejsceId, akcja, dane });
      const przycisk = el('button', { class: 'glowny' }, 'Zapisz');
      przycisk.addEventListener('click', async () => {
        przycisk.disabled = true;
        try {
          await api(`${stan.rodzaj}/zapisz`, { miejsce: miejsceId, akcja, dane, znacznik: p.znacznik });
          d.close();
          komunikat(`Zapisane: ${p.opis}. Commit zrobisz przyciskiem na dole strony.`);
          odswiez();
        } catch (e) {
          przycisk.disabled = false;
          d.querySelector('.blad-zapisu').textContent = e.message;
        }
      });
      d.replaceChildren(
        el('div', { class: 'nazwa' }, 'Podgląd: ' + p.opis),
        ...p.poluzowania.map(t => el('div', { class: 'ostrzezenie' }, 'Poluzowanie: ' + t)),
        ...p.zmiany.map(z => el('div', {}, el('div', { class: 'male' }, z.usuniecie ? `usunięcie: ${z.sciezka}` : z.sciezka),
          el('pre', {}, ...kolorujRoznice(z.roznica || '(bez zmian w treści)')))),
        el('div', { class: 'blad-zapisu ostrzezenie', hidden: true }),
        el('div', { class: 'rzad' }, przycisk, el('button', { onclick: () => d.close() }, 'Anuluj')));
      const blad = d.querySelector('.blad-zapisu');
      new MutationObserver(() => (blad.hidden = !blad.textContent)).observe(blad, { childList: true });
      d.showModal();
    } catch (e) {
      komunikat(e.message, true);
    }
  }

  function rysujCommity() {
    $('#commity').replaceChildren(...stan.miejsca.filter(m => m.niezacommitowane.length).map(m => {
      const przycisk = el('button', { class: 'glowny' }, 'Zacommituj zmiany');
      przycisk.addEventListener('click', async () => {
        przycisk.disabled = true;
        try {
          const w = await api('commit', { miejsce: m.id });
          komunikat(`Commit ${w.commit} w: ${m.nazwa}.`);
          odswiez();
        } catch (e) {
          przycisk.disabled = false;
          komunikat(e.message, true);
        }
      });
      return el('div', { class: 'commit' },
        el('div', { class: 'nazwa' }, `${m.nazwa}: niezacommitowane zmiany z edytora`),
        el('ul', {}, m.niezacommitowane.map(o => el('li', {}, o))), przycisk);
    }));
  }

  function start() {
    if (!haslo) komunikat('Brak hasła w adresie: otwórz adres wypisany w terminalu przez ./edytor.', true);
    document.querySelectorAll('#zakladki button').forEach(b => b.addEventListener('click', () => {
      stan.rodzaj = b.dataset.rodzaj;
      komunikat('');
      zamknijPanel();
      odswiez();
    }));
    $('#odswiez').addEventListener('click', odswiez);
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && !$('#podglad').open) zamknijPanel(); });
    odswiez();
  }

  return { rodzaje: {}, api, el, znak, zapisz, komunikat, odswiez, start, ETYKIETY };
})();
window.addEventListener('DOMContentLoaded', Edytor.start);
