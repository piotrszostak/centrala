// Edytor: macierz miejsc, panel komórki, podgląd i zapis zmian, zbiorczy commit. Rodzaje dopisują panele w Edytor.rodzaje.
'use strict';
const Edytor = (() => {
  const ETYKIETY = {
    jest: ['✓', 'jest tutaj'],
    'jak-wzor': ['✓', 'tak jak we wzorze'],
    'jak-ogolny': ['✓ kopia', 'własna kopia, taka sama jak skill ogólny w ~/.claude/skills'],
    inny: ['inna treść', 'treść różni się od wzoru (a gdy nie ma go we wzorze: od skilla ogólnego)'],
    'dziala-ogolny': ['działa (ogólny)', 'działa jako skill ogólny z ~/.claude/skills'],
    'tylko-recznie': ['tylko ręcznie', 'skill ogólny tylko na /nazwa: Claude nie użyje go sam (skillOverrides: user-invocable-only)'],
    'wylaczony-ogolny': ['wyłączony', 'skill ogólny wyłączony w ustawieniach projektu (skillOverrides: off)'],
    brak: ['—', 'brak'],
    'tylko-tutaj': ['tylko tutaj', 'jest tylko w tym miejscu, nie ma go we wzorze'],
    wylaczony: ['wyłączony', 'wyłączony (do włączenia z powrotem)'],
    luz: ['poluzowanie', 'luźniej niż we wzorze'],
    pokryty: ['pokryty', 'brak tego zakazu, ale objęty szerszą blokadą odczytu ~/ (sandbox i blokada odczytu poza projektem)'],
  };
  const ZRODLA_DATY = { commit: '', zmiany: ' · niezacommit.', plik: ' · data pliku' };
  const OPIS_ZRODLA = { commit: 'data ostatniego commita', zmiany: 'niezacommitowane zmiany: data pliku', plik: 'bez gita: data pliku' };
  const stan = { rodzaj: 'skille', miejsca: [], ogolne: null, lista: { plik: '', wpisy: [] }, macierz: { wiersze: [] }, wybrana: null, niezapisane: null };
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
      stan.ogolne = m.ogolne || null;
      stan.lista = m.lista || { plik: '', wpisy: [] };
      stan.macierz = x;
      if (stan.wybrana && !kolumny().some(m => m.id === stan.wybrana.miejsce.id)) stan.wybrana = null;
      $('#panel').hidden = !stan.wybrana;
      rysujMacierz();
      rysujListe();
      rysujCommity();
      if (stan.wybrana) {
        const { wiersz, miejsce } = stan.wybrana;
        const w = stan.macierz.wiersze.find(w => w.id === wiersz.id);
        w ? otworzPanel(w, miejsce, true) : zamknijPanel();
      }
    } catch (e) {
      komunikat(e.message, true);
    }
  }

  // Kolumny macierzy: po wzorze dochodzi kolumna ogólnych (~/.claude); skille ogólne są w niej tylko do odczytu.
  function kolumny() {
    const og = stan.ogolne;
    if (!og || !(og.rodzaje || []).includes(stan.rodzaj)) return stan.miejsca;
    const kolumna = { ...og, sciezka: (og.sciezki || {})[stan.rodzaj] || '' };
    return [...stan.miejsca.filter(m => m.wzor), kolumna, ...stan.miejsca.filter(m => !m.wzor)];
  }

  // Mała data ostatniej zmiany pod znacznikiem i „najnowsza”, gdy treści w wierszu się różnią.
  function dataKomorki(w, id) {
    const d = (w.daty || {})[id];
    if (!d) return [null, ''];
    const najnowsza = (w.najnowsza || []).includes(id);
    const opis = `${OPIS_ZRODLA[d.zrodlo] || ''} ${d.data}` + (najnowsza ? ', najnowsza z różnych treści' : '');
    return [el('div', { class: 'data', title: opis }, d.data + (ZRODLA_DATY[d.zrodlo] || ''),
      najnowsza ? el('div', {}, el('span', { class: 'znacznik s-najnowsza' }, 'najnowsza')) : null), opis];
  }

  function rysujMacierz() {
    const t = $('#macierz');
    const kol = kolumny();
    t.replaceChildren(el('tr', {}, el('th', {}, stan.rodzaj[0].toUpperCase() + stan.rodzaj.slice(1)),
      kol.map(m => el('th', { scope: 'col', title: m.wzor ? null : m.sciezka }, m.nazwa))));
    if (!stan.macierz.wiersze.length) {
      t.append(el('tr', {}, el('td', { colspan: kol.length + 1, class: 'male' }, 'Nic tu jeszcze nie ma.')));
    }
    for (const w of stan.macierz.wiersze) {
      t.append(el('tr', {},
        el('td', {}, el('div', { class: 'nazwa' }, w.nazwa), w.opis ? el('div', { class: 'male' }, w.opis) : null),
        kol.map(m => {
          const s = w.komorki[m.id] || 'brak';
          const wybrana = stan.wybrana && stan.wybrana.wiersz.id === w.id && stan.wybrana.miejsce.id === m.id;
          const [data, opisDaty] = dataKomorki(w, m.id);
          return el('td', {
            class: 'kom' + (wybrana ? ' wybrana' : ''), tabindex: 0,
            'aria-label': `${w.nazwa}, ${m.nazwa}: ${(ETYKIETY[s] || [s, s])[1]}` + (opisDaty ? `, ${opisDaty}` : ''),
            onclick: () => otworzPanel(w, m),
            onkeydown: e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); otworzPanel(w, m); } },
          }, znak(s), data);
        })));
    }
    $('#legenda').textContent = 'Kliknij komórkę, żeby zobaczyć treść, edytować, wyłączyć albo skopiować do innego miejsca.';
    document.querySelectorAll('#zakladki button').forEach(b =>
      b.setAttribute('aria-current', b.dataset.rodzaj === stan.rodzaj ? 'true' : 'false'));
  }

  // Panel z niezapisanym tekstem pyta przed porzuceniem; panele zgłaszają zmiany przez ustawNiezapisane.
  const maNiezapisane = () => Boolean(stan.niezapisane && stan.niezapisane());
  const moznaPorzucic = () => !maNiezapisane() || confirm('Porzucić niezapisane zmiany w otwartym panelu?');
  const ustawNiezapisane = f => { stan.niezapisane = f; };

  function zamknijPanelPytajac() {
    if (stan.wybrana && moznaPorzucic()) zamknijPanel();
  }

  async function otworzPanel(wiersz, miejsce, bezPytania = false) {
    if (!bezPytania && !moznaPorzucic()) return;
    stan.niezapisane = null;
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
          el('button', { class: 'maly', onclick: zamknijPanelPytajac, 'aria-label': 'Zamknij panel' }, '✕')),
        el('div', { class: 'male' }, `${miejsce.nazwa} · `, znak(wiersz.komorki[miejsce.id] || 'brak')));
      const tresc = el('div');
      panel.replaceChildren(naglowek, tresc);
      if (matchMedia('(max-width: 760px)').matches) panel.scrollIntoView({ behavior: 'smooth', block: 'start' });
      if (rodzaj && rodzaj.panel) rodzaj.panel(tresc, { wiersz, miejsce, szczegoly, miejsca: kolumny() });
      else tresc.append(el('pre', {}, JSON.stringify(szczegoly, null, 2)));
    } catch (e) {
      panel.replaceChildren(el('p', { class: 'ostrzezenie' }, e.message));
    }
  }

  function zamknijPanel() {
    stan.wybrana = null;
    stan.niezapisane = null;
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
          const w = await api(`${stan.rodzaj}/zapisz`, { miejsce: miejsceId, akcja, dane, znacznik: p.znacznik });
          d.close();
          komunikat(w.kopie
            ? `Zapisane w ~/.claude (bez gita, bez commita): ${p.opis}.`
              + (w.kopie.length ? ` Kopie poprzednich wersji: ${w.kopie.join(', ')}.` : '') + (w.uwaga ? ` ${w.uwaga}` : '')
            : `Zapisane: ${p.opis}. Commit zrobisz przyciskiem na dole strony.`);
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

  // Lista projektów spoza folderu bazowego: wpisy bez projektu na górze, pozostałe pod macierzą; każdy z „Usuń z listy”.
  const STANY_LISTY = {
    'brak-folderu': 'Na liście, ale brak folderu:',
    'bez-gita': 'Na liście, ale folder bez gita:',
    'nie-bezwzgledna': 'Na liście, ale to nie jest ścieżka bezwzględna:',
    'w-bazie': 'jest też w folderze bazowym, pokazany raz',
    powtorka: 'powtórka wcześniejszego wpisu',
    starter: 'to sam starter, pomijany',
  };
  const PROBLEMY = ['brak-folderu', 'bez-gita', 'nie-bezwzgledna'];

  function przyciskUsun(sciezka) {
    const przycisk = el('button', { class: 'maly' }, 'Usuń z listy');
    przycisk.addEventListener('click', async () => {
      if (!confirm(`Usunąć z listy projektów linię:\n${sciezka}\n\nUsuwam tylko linię z ${stan.lista.plik}. Pliki projektu zostają.`)) return;
      przycisk.disabled = true;
      try {
        await api('lista/usun', { sciezka });
        komunikat(`Usunięte z listy: ${sciezka}. Pliki projektu zostały na miejscu.`);
        odswiez();
      } catch (e) {
        przycisk.disabled = false;
        komunikat(e.message, true);
      }
    });
    return przycisk;
  }

  function rysujListe() {
    const wpisy = stan.lista.wpisy;
    const problemy = wpisy.filter(w => PROBLEMY.includes(w.stan));
    const reszta = wpisy.filter(w => !PROBLEMY.includes(w.stan));
    const p = $('#lista-problemy');
    p.replaceChildren(...problemy.map(w => el('div', { class: 'ostrzezenie wpis-listy' },
      el('span', {}, STANY_LISTY[w.stan] + ' ', el('code', {}, w.sciezka)), przyciskUsun(w.sciezka))));
    p.hidden = !problemy.length;
    const s = $('#lista-sekcja');
    const nazwa = id => (stan.miejsca.find(m => m.id === id) || {}).nazwa;
    s.replaceChildren(
      el('div', { class: 'nazwa' }, 'Projekty z listy'),
      el('p', { class: 'male' }, 'Projekty spoza folderu bazowego, z pliku ', el('code', {}, stan.lista.plik),
        '. „Usuń z listy” usuwa tylko linię z tego pliku, nie pliki projektu.'),
      el('ul', {}, reszta.map(w => el('li', { class: 'wpis-listy' },
        el('span', {}, w.stan === 'projekt' ? el('b', {}, nazwa(w.miejsce) + ' ') : null, el('code', {}, w.sciezka),
          STANY_LISTY[w.stan] ? el('span', { class: 'male' }, ' · ' + STANY_LISTY[w.stan]) : null),
        przyciskUsun(w.sciezka)))));
    s.hidden = !reszta.length;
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
      if (!moznaPorzucic()) return;
      stan.rodzaj = b.dataset.rodzaj;
      komunikat('');
      zamknijPanel();
      odswiez();
    }));
    $('#odswiez').addEventListener('click', () => { if (moznaPorzucic()) { stan.niezapisane = null; odswiez(); } });
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && !$('#podglad').open) zamknijPanelPytajac(); });
    window.addEventListener('beforeunload', e => { if (maNiezapisane()) e.preventDefault(); });
    odswiez();
  }

  return { rodzaje: {}, api, el, znak, zapisz, komunikat, odswiez, start, ustawNiezapisane, ETYKIETY };
})();
window.addEventListener('DOMContentLoaded', Edytor.start);
