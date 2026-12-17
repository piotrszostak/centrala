// Edytor: macierz miejsc, panel komórki, podgląd i zapis zmian, zbiorczy commit. Rodzaje dopisują panele w Edytor.rodzaje.
'use strict';
const Edytor = (() => {
  const ETYKIETY = {
    jest: ['', 'jest tutaj'],
    'jak-wzor': ['', 'tak jak we wzorze'],
    'jak-ogolny': ['kopia', 'własna kopia, taka sama jak skill ogólny w ~/.claude/skills'],
    inny: ['inna niż wzór', 'treść różni się od wzoru centrali'],
    'inny-ogolny': ['inna niż ogólny', 'nie ma go we wzorze; treść różni się od skilla ogólnego z ~/.claude/skills'],
    'dziala-ogolny': ['', 'działa (ogólny): skill ogólny z ~/.claude/skills'],
    'tylko-recznie': ['tylko ręcznie', 'skill ogólny tylko na /nazwa: Claude nie użyje go sam (skillOverrides: user-invocable-only)'],
    'wylaczony-ogolny': ['wyłączony', 'skill ogólny wyłączony w ustawieniach projektu (skillOverrides: off)'],
    brak: ['', 'brak'],
    'tylko-tutaj': ['tylko tutaj', 'jest tylko w tym miejscu, nie ma go we wzorze'],
    wylaczony: ['wyłączony', 'wyłączony (do włączenia z powrotem)'],
    luz: ['poluzowanie', 'luźniej niż we wzorze'],
    pokryty: ['pokryty', 'brak tego zakazu, ale objęty szerszą blokadą odczytu ~/ (sandbox i blokada odczytu poza projektem)'],
    rozjazd: ['zmienione w ~/.claude', 'zmienione w ~/.claude, nie w centrali'],
    'nie-wgrany': ['niewgrany', 'jest w centrali, brak w ~/.claude/skills'],
    'tylko-w-claude': ['tylko w ~/.claude', 'jest tylko w ~/.claude/skills, nie z centrali'],
  };
  // Ikona przed krótkim napisem stanu (ikony.js); stan z pustym napisem pokazuje samą ikonę.
  const IKONY_STANOW = {
    jest: 'ptaszek', 'jak-wzor': 'ptaszek', 'jak-ogolny': 'ptaszek', 'dziala-ogolny': 'ogolne', brak: 'kreska',
    inny: 'roznica', 'inny-ogolny': 'roznica', 'tylko-recznie': 'reka', wylaczony: 'wylaczony', 'wylaczony-ogolny': 'wylaczony',
    luz: 'uwaga', rozjazd: 'uwaga', 'tylko-w-claude': 'uwaga', 'nie-wgrany': 'uwaga', pokryty: 'tarcza',
  };
  const ZRODLA_DATY = { commit: '', zmiany: ' · niezacommit.', plik: ' · data pliku' };
  const OPIS_ZRODLA = { commit: 'data ostatniego commita', zmiany: 'niezacommitowane zmiany: data pliku', plik: 'bez gita: data pliku' };
  const stan = { rodzaj: 'start', opcje: {}, miejsca: [], ogolne: null, lista: { plik: '', wpisy: [] }, macierz: { wiersze: [] }, wybrana: null, niezapisane: null,
    zwiniete: {} }; // zwiniete: `${rodzaj}|${grupa}` → czy grupa wierszy zwinięta (domyślnie z serwera)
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
    // fetch bez odpowiedzi serwera daje angielskie „Failed to fetch”.
    const odp = await fetch('/api/' + sciezka, opcje).catch(() => {
      throw new Error('Nie wykonano: edytor nie odpowiada (zatrzymany w terminalu?). '
        + 'Uruchom ./edytor jeszcze raz i otwórz nowy adres z hasłem.');
    });
    const wynik = await odp.json().catch(() => ({ blad: 'Serwer nie odpowiedział poprawnie.' }));
    if (!odp.ok) throw new Error(wynik.blad || `Błąd ${odp.status}`);
    return wynik;
  }

  // Komunikat przyklejony do dołu okna: widać go także przy przewiniętej tabeli.
  function komunikat(tekst, blad = false) {
    const k = $('#komunikat');
    k.replaceChildren(el('span', {}, tekst),
      el('button', { class: 'maly', 'aria-label': 'Zamknij komunikat', onclick: () => komunikat('') }, '×'));
    k.className = blad ? 'blad' : '';
    k.hidden = !tekst;
    // Komunikat wisi u dołu ekranu: panel i strona dostają pod spodem tyle miejsca, żeby dało się przewinąć do przycisków.
    document.body.style.setProperty('--miejsce-na-komunikat', tekst ? `${window.innerHeight - k.getBoundingClientRect().top}px` : '0px');
  }

  // Przycisk akcji, która trwa kilka sekund (np. „Aktualizuj”): od razu widać, że kliknięcie zadziałało.
  // Zwraca funkcję przywracającą przycisk (potrzebna, gdy po błędzie strona go nie przerysuje).
  function zajety(przycisk, napis) {
    if (!przycisk) return () => {};
    const dawny = [...przycisk.childNodes];
    przycisk.disabled = true;
    przycisk.classList.add('trwa');
    przycisk.setAttribute('aria-busy', 'true');
    przycisk.replaceChildren(napis);
    return () => {
      przycisk.disabled = false;
      przycisk.classList.remove('trwa');
      przycisk.removeAttribute('aria-busy');
      przycisk.replaceChildren(...dawny);
    };
  }

  // Pasek boczny: „Do zrobienia” z licznikiem spraw (start.js), projekty z plakietką stanu aktualizacji
  // (aktualizacja.js; kliknięcie otwiera widok projektu) i widoki wzoru oraz ~/.claude.
  function plakietkaProjektu(s) {
    if (!s) return null;
    if (s.stan === 'zmiany') return el('span', { class: 'znacznik s-inny', title: 'Centrala ma nowszy wzór: projekt czeka na aktualizację' }, 'aktualizacja');
    if (s.stan !== 'aktualny') return el('span', { class: 'znacznik s-bez-wersji', title: 'Wersja centrali nieznana: projekt nie ma zapisanej wersji wzoru' }, 'bez wersji');
    const opis = 'aktualny: projekt ma obecny wzór centrali';
    return el('span', { class: 'znacznik sama-ikona s-jest', title: opis, role: 'img', 'aria-label': opis }, ikona('ptaszek'));
  }

  function rysujBok() {
    const ile = Edytor.doZrobienia ? Edytor.doZrobienia(stan.miejsca) : 0;
    $('#licznik').textContent = ile;
    $('#licznik').hidden = !ile;
    $('#licznik').title = `Spraw do zrobienia: ${ile}`;
    const stany = Edytor.aktualizacja ? Edytor.aktualizacja.stany() : {};
    const projekty = stan.miejsca.filter(m => !m.wzor);
    $('#bok-projekty').replaceChildren(...(projekty.length ? projekty.map(m => el('button', {
      'data-projekt': m.id, title: m.sciezka, onclick: () => przejdz('projekt', { miejsce: m.id }),
    }, ikona('projekt'), el('span', { class: 'nazwa-boku' }, m.nazwa), plakietkaProjektu(stany[m.id])))
      : [el('span', { class: 'male' }, 'Brak projektów.')]));
    zaznaczBok(stan.rodzaj);
  }

  function zaznaczBok(karta) {
    document.querySelectorAll('#bok button').forEach(b => b.setAttribute('aria-current', String(b.dataset.projekt
      ? karta === 'projekt' && b.dataset.projekt === stan.opcje.miejsce : b.dataset.rodzaj === karta)));
  }

  // Rozwijane okienko z tekstem (opis, różnica): przy pierwszym rozwinięciu przycisk „Kopiuj” z całą treścią,
  // bo zaznaczanie myszą wychodzi poza okienko. „toggle” nie bubbluje – łapany w fazie przechwytywania.
  document.addEventListener('toggle', e => {
    const d = e.target;
    if (!(d instanceof HTMLDetailsElement) || !d.open) return;
    for (const pre of d.querySelectorAll(':scope > pre')) {
      if (pre.previousElementSibling?.classList.contains('kopiuj')) continue;
      const przycisk = el('button', { class: 'maly kopiuj', type: 'button', onclick: async () => {
        try {
          await navigator.clipboard.writeText(pre.textContent);
          przycisk.textContent = 'Skopiowano';
        } catch {
          getSelection().selectAllChildren(pre);
          przycisk.textContent = 'Zaznaczone – Ctrl+C';
        }
        setTimeout(() => { przycisk.textContent = 'Kopiuj'; }, 2000);
      } }, 'Kopiuj');
      pre.before(przycisk);
    }
  }, true);

  // dopisek: dodatkowa linia dymka (np. data ukryta pod znacznikiem).
  const znak = (s, dopisek) => {
    const [krotko, dlugo] = ETYKIETY[s] || [s, s];
    return el('span', { class: `znacznik s-${s}` + (krotko ? '' : ' sama-ikona'), title: dopisek ? `${dlugo}\n${dopisek}` : dlugo,
      'aria-label': krotko ? null : dlugo, role: krotko ? null : 'img' },
      IKONY_STANOW[s] ? ikona(IKONY_STANOW[s]) : null, krotko || null);
  };

  async function odswiez() {
    try {
      const w = widok();
      const [m, x] = await Promise.all([api('miejsca'), w ? { wiersze: [] } : api(`${stan.rodzaj}/macierz`),
        ...Edytor.przyOdswiezaniu.map(f => f())]);
      stan.miejsca = m.miejsca;
      stan.ogolne = m.ogolne || null;
      stan.lista = m.lista || { plik: '', wpisy: [] };
      stan.macierz = x;
      if (stan.wybrana && !kolumny().some(m => m.id === stan.wybrana.miejsce.id)) stan.wybrana = null;
      if (!w) $('#panel').hidden = !stan.wybrana;
      rysujBok();
      rysujMacierz();
      rysujListe();
      rysujRozjazd();
      rysujCommity();
      if (w) w.rysuj($('#widok'), { miejsca: stan.miejsca });
      else if (stan.wybrana) {
        const { wiersz, miejsce } = stan.wybrana;
        const w = stan.macierz.wiersze.find(w => w.id === wiersz.id);
        w ? otworzPanel(w, miejsce, true) : zamknijPanel();
      }
    } catch (e) {
      komunikat(e.message, true);
    }
  }

  const czyOgolne = m => Boolean(stan.ogolne && m.id === stan.ogolne.id);

  // Kolumny macierzy: po wzorze dochodzi kolumna ogólnych (~/.claude); skille ogólne są w niej tylko do odczytu.
  function kolumny() {
    if (stan.macierz.kolumny) return stan.macierz.kolumny; // zestawy poziomów: kolumny z odpowiedzi serwera
    const og = stan.ogolne;
    if (!og || !(og.rodzaje || []).includes(stan.rodzaj)) return stan.miejsca;
    const kolumna = { ...og, sciezka: (og.sciezki || {})[stan.rodzaj] || '' };
    return [...stan.miejsca.filter(m => m.wzor), kolumna, ...stan.miejsca.filter(m => !m.wzor)];
  }

  // Mała data ostatniej zmiany pod znacznikiem i „najnowsza”, gdy treści w wierszu się różnią.
  // Ukryta (zostaje w dymku): wzór i ogólne w wierszu bez rozjazdu, czyli gdy wszystko jest zgodne.
  const ROZJAZDY = ['inny', 'inny-ogolny', 'rozjazd', 'nie-wgrany', 'tylko-w-claude'];
  const zgodnyWiersz = w => !(w.najnowsza || []).length && !Object.values(w.komorki).some(s => ROZJAZDY.includes(s));
  function dataKomorki(w, m) {
    const d = (w.daty || {})[m.id];
    if (!d) return [null, ''];
    const najnowsza = (w.najnowsza || []).includes(m.id);
    const opis = `${OPIS_ZRODLA[d.zrodlo] || ''} ${d.data}` + (najnowsza ? ', najnowsza z różniących się wersji w tym wierszu' : '');
    if ((m.wzor || czyOgolne(m)) && zgodnyWiersz(w)) return [null, opis];
    return [el('div', { class: 'data', title: opis }, d.data + (ZRODLA_DATY[d.zrodlo] || ''),
      najnowsza ? el('div', {}, el('span', { class: 'znacznik s-najnowsza', title: 'Najnowsza z różniących się wersji w tym wierszu' },
        'najnowsza w wierszu')) : null), opis];
  }

  // „inny” bez wzoru w wierszu oznacza porównanie ze skillem ogólnym.
  function stanKomorki(w, kol, id) {
    const s = w.komorki[id] || 'brak';
    const wzor = kol.find(m => m.wzor);
    return s === 'inny' && stan.rodzaj === 'skille' && wzor && (w.komorki[wzor.id] || 'brak') === 'brak' ? 'inny-ogolny' : s;
  }

  // Karta z własnym widokiem (np. „Poziomy”, poziom.js) zamiast macierzy z serwera.
  const widok = () => Edytor.widoki[stan.rodzaj];
  // Karta „Poziomy” ma dwie części z przełącznikiem; opis pod nim mówi, co widać.
  const PODKARTY = {
    poziomy: 'Wpływ Claude\'a na komputer w każdym projekcie. Kliknij projekt, żeby zobaczyć poziomy z zaletami i wadami i zmienić poziom.',
    zestawy: 'Co każdy poziom ustawia w nowym projekcie (.claude/settings.json). Kliknij komórkę, żeby zmienić albo skopiować z innego poziomu. '
      + 'Zmiana trafia do centrali; istniejące projekty przejmą ją aktualizacją (krok „Aktualizuj projekty” w „Do zrobienia”).',
  };

  function rysujMacierz() {
    const t = $('#macierz');
    const w = widok();
    const poziomy = PODKARTY[stan.rodzaj];
    $('#macierz-tabela').hidden = $('#szukanie').hidden = Boolean(w);
    $('#wstep').hidden = Boolean(poziomy);
    $('#widok').hidden = !w;
    $('#podkarty').hidden = !poziomy;
    $('#opisy-sekcja').hidden = stan.rodzaj !== 'zestawy';
    if (poziomy) {
      document.querySelectorAll('#podkarty button').forEach(b =>
        b.setAttribute('aria-pressed', b.dataset.pod === stan.rodzaj ? 'true' : 'false'));
      $('#podkarty-opis').textContent = poziomy;
    }
    document.body.dataset.rodzaj = stan.rodzaj;
    zaznaczBok(poziomy ? 'poziomy' : stan.rodzaj); // „Zestawy” to część karty „Poziomy”
    if (w) {
      t.replaceChildren();
      return;
    }
    const kol = kolumny();
    t.replaceChildren(el('tr', {}, el('th', {}, stan.rodzaj[0].toUpperCase() + stan.rodzaj.slice(1)),
      kol.map(m => el('th', { scope: 'col', title: m.wzor ? null : m.sciezka, class: czyOgolne(m) ? 'kol-ogolne' : null },
        el('span', { class: 'naglowek-kolumny' },
          ikona(stan.rodzaj === 'zestawy' ? 'tarcza' : m.wzor ? 'wzor' : czyOgolne(m) ? 'ogolne' : 'projekt'), m.nazwa),
        Edytor.poziom ? Edytor.poziom.plakietka(m) : null, // plakietka poziomu: poziom.js
        Edytor.naglowki.map(f => f(m))))));
    if (!stan.macierz.wiersze.length) {
      t.append(el('tr', {}, el('td', { colspan: kol.length + 1, class: 'male' }, 'Nic tu jeszcze nie ma.')));
    }
    const grupy = new Map((stan.macierz.grupy || []).map(g => [g.id, g]));
    let grupa = null;
    for (const w of stan.macierz.wiersze) {
      if (w.grupa && w.grupa !== grupa && grupy.has(w.grupa)) {
        grupa = w.grupa;
        t.append(naglowekGrupy(grupy.get(grupa), kol.length + 1));
      }
      t.append(el('tr', { 'data-szukaj': `${w.nazwa}\n${w.opis || ''}`.toLowerCase(), 'data-grupa': w.grupa || null },
        el('td', {}, el('div', { class: 'nazwa' }, w.nazwa), w.opis ? el('div', { class: 'male' }, w.opis) : null),
        kol.map(m => {
          const s = stanKomorki(w, kol, m.id);
          const wybrana = stan.wybrana && stan.wybrana.wiersz.id === w.id && stan.wybrana.miejsce.id === m.id;
          const [data, opisDaty] = dataKomorki(w, m);
          const wartosc = (w.wartosci || {})[m.id];
          return el('td', {
            class: 'kom' + (wybrana ? ' wybrana' : '') + (czyOgolne(m) ? ' kol-ogolne' : ''), tabindex: 0,
            'aria-label': `${w.nazwa}, ${m.nazwa}: ${wartosc !== undefined ? `${wartosc}, ` : ''}${(ETYKIETY[s] || [s, s])[1]}`
              + (opisDaty ? `, ${opisDaty}` : ''),
            onclick: () => otworzPanel(w, m),
            onkeydown: e => {
              if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); otworzPanel(w, m); } else przesunFokus(e);
            },
          }, wartosc !== undefined ? znakWartosci(s, wartosc) : znak(s, data ? null : opisDaty), data);
        })));
    }
    filtruj();
  }

  // Ustawienie z wartością (np. tryb uprawnień): komórka pokazuje wartość; stan inny niż „jest” zostaje znacznikiem obok.
  function znakWartosci(s, wartosc) {
    const tekst = el('code', { class: `wartosc-komorki s-${s}`, title: (ETYKIETY[s] || [s, s])[1] }, wartosc);
    return ['jest', 'jak-wzor'].includes(s) ? tekst : el('span', { class: 'z-wartoscia' }, znak(s), tekst);
  }

  // Grupy wierszy (uprawnienia, zestawy): nagłówek z licznikiem zwija i rozwija wiersze grupy.
  const kluczGrupy = id => `${stan.rodzaj}|${id}`;
  const zwinieta = g => stan.zwiniete[kluczGrupy(g.id)] ?? g.zwinieta;

  function naglowekGrupy(g, kolumn) {
    const przycisk = el('button', {
      class: 'grupa-przycisk', 'aria-expanded': String(!zwinieta(g)), 'data-grupa': g.id,
      onclick: () => {
        stan.zwiniete[kluczGrupy(g.id)] = !zwinieta(g);
        filtruj();
      },
    }, ikona('rozwin'), el('span', {}, g.nazwa), el('span', { class: 'male' }, `(${g.ile})`),
    g.luz ? el('span', { class: 'znacznik s-luz', title: 'wiersze z poluzowaniem w tej grupie' }, ikona('uwaga'), `${g.luz}`) : null);
    return el('tr', { class: 'grupa-wierszy', 'data-naglowek-grupy': g.id },
      el('th', { colspan: kolumn, scope: 'colgroup' }, przycisk));
  }

  // Strzałki przesuwają fokus po komórkach tabeli (tylko widoczne wiersze); Enter otwiera komórkę.
  function przesunFokus(e) {
    const krok = { ArrowUp: [-1, 0], ArrowDown: [1, 0], ArrowLeft: [0, -1], ArrowRight: [0, 1] }[e.key];
    if (!krok || e.altKey || e.ctrlKey || e.metaKey) return;
    const td = e.currentTarget, tr = td.parentElement;
    const wiersze = [...$('#macierz').rows].filter(r => !r.hidden && r.querySelector('td.kom'));
    const r = wiersze.indexOf(tr) + krok[0], k = td.cellIndex + krok[1];
    const cel = wiersze[r] && wiersze[r].cells[k];
    if (cel && cel.classList.contains('kom')) {
      e.preventDefault();
      cel.focus();
    }
  }

  // Szukanie: wiersze, których nazwa albo opis zawiera wpisany tekst (bez wielkości liter). Wpisanie tekstu rozwija
  // grupy z trafieniami (zostają rozwinięte po wyczyszczeniu pola); nagłówek grupy bez trafień znika na czas szukania.
  function filtruj(rozwin = false) {
    const fraza = $('#szukaj').value.trim().toLowerCase();
    const grupy = new Map((stan.macierz.grupy || []).map(g => [g.id, g]));
    const wiersze = [...$('#macierz').rows].filter(tr => tr.dataset.szukaj);
    const trafienia = new Set();
    let pasuje = 0;
    for (const tr of wiersze) {
      tr.dataset.pasuje = !fraza || tr.dataset.szukaj.includes(fraza) ? '1' : '';
      if (tr.dataset.pasuje) { pasuje++; trafienia.add(tr.dataset.grupa); }
    }
    if (fraza && rozwin) for (const id of trafienia) if (grupy.has(id)) stan.zwiniete[kluczGrupy(id)] = false;
    for (const tr of wiersze) {
      const g = grupy.get(tr.dataset.grupa);
      tr.hidden = !tr.dataset.pasuje || Boolean(g && zwinieta(g));
    }
    for (const tr of $('#macierz').querySelectorAll('tr[data-naglowek-grupy]')) {
      const g = grupy.get(tr.dataset.naglowekGrupy);
      tr.hidden = Boolean(fraza) && !trafienia.has(g.id);
      tr.querySelector('button').setAttribute('aria-expanded', String(!zwinieta(g)));
    }
    $('#szukaj-wynik').textContent = fraza ? `Pasuje: ${pasuje} z ${stan.macierz.wiersze.length}` : '';
  }

  // Panel z niezapisanym tekstem pyta przed porzuceniem; panele zgłaszają zmiany przez ustawNiezapisane.
  const maNiezapisane = () => Boolean(stan.niezapisane && stan.niezapisane());
  const moznaPorzucic = () => !maNiezapisane() || confirm('Porzucić niezapisane zmiany w otwartym panelu?');
  const ustawNiezapisane = f => { stan.niezapisane = f; };

  function zamknijPanelPytajac() {
    if (!$('#panel').hidden && moznaPorzucic()) zamknijPanel();
  }

  // Panel boczny dla widoków: nagłówek z ✕ i treść; zamknięcie przez zamknijPanel (widok dostaje przyZamknieciu).
  function pokazPanel(tytul, ...tresc) {
    stan.niezapisane = null;
    const panel = $('#panel');
    panel.hidden = false;
    panel.replaceChildren(el('div', { class: 'rzad naglowek-panelu' },
      el('div', { class: 'nazwa' }, tytul),
      el('button', { class: 'maly', onclick: zamknijPanelPytajac, 'aria-label': 'Zamknij panel' }, '✕')),
    ...tresc.filter(Boolean));
    if (!przewinDoPanelu(panel)) panel.scrollTop = 0;
    return panel;
  }

  // Na telefonie panel jest pod tabelą: strona przewija się do niego, tak by początek panelu był tuż pod
  // przyklejonym nagłówkiem (inaczej długi panel chowa pod nim tytuł). Wywołać po wstawieniu treści – przy krótkim
  // panelu strona nie sięga dość nisko i panel zostaje przy dolnej krawędzi ekranu. Zwraca, czy przewinęła.
  function przewinDoPanelu(panel) {
    if (!matchMedia('(max-width: 760px)').matches) return false;
    const naglowek = $('header');
    const pod = naglowek && getComputedStyle(naglowek).position === 'sticky' ? naglowek.offsetHeight : 0;
    window.scrollTo({ top: window.scrollY + panel.getBoundingClientRect().top - pod - 8, behavior: 'smooth' });
    return true;
  }

  // Przejście do innej karty (np. z plakietki poziomu do „Poziomy”); opcje dostaje widok przy rysowaniu.
  function przejdz(rodzaj, opcje = {}) {
    if (!moznaPorzucic()) return;
    zamknijPanel();
    stan.rodzaj = rodzaj;
    stan.opcje = opcje;
    const w = widok();
    if (w && w.ustaw) w.ustaw(opcje);
    window.scrollTo(0, 0);
    komunikat('');
    odswiez();
  }

  // Na telefonie pasek boczny to szuflada z lewej (styl.css): otwiera ją przycisk ☰, zamyka wybór pozycji, tło albo Esc.
  // Pod otwartą szufladą treść jest bezczynna (inert), żeby Tab nie uciekał pod przyciemnienie.
  const waskiEkran = matchMedia('(max-width: 700px)');
  const bokOtwarty = () => document.body.classList.contains('bok-otwarty');
  function otworzBok() {
    document.body.classList.add('bok-otwarty');
    $('#menu').setAttribute('aria-expanded', 'true');
    $('.glowna').inert = true;
    ($('#bok button[aria-current="true"]') || $('#bok button')).focus();
  }
  function zamknijBok(oddajFokus = false) {
    if (!bokOtwarty()) return;
    document.body.classList.remove('bok-otwarty');
    $('#menu').setAttribute('aria-expanded', 'false');
    $('.glowna').inert = false;
    if (oddajFokus) $('#menu').focus();
  }

  function pokazWybrana() {
    const k = $('td.kom.wybrana');
    if (!k) return;
    const c = k.closest('.przewijanie'), r = k.getBoundingClientRect();
    if (c) {
      const cr = c.getBoundingClientRect();
      if (r.right > cr.right) c.scrollLeft += r.right - cr.right + 8;
      else if (r.left < cr.left) c.scrollLeft -= cr.left - r.left + 8;
    }
    if (!matchMedia('(max-width: 760px)').matches && (r.top < 60 || r.bottom > innerHeight)) k.scrollIntoView({ block: 'center', inline: 'nearest' });
  }

  async function otworzPanel(wiersz, miejsce, bezPytania = false) {
    if (!bezPytania && !moznaPorzucic()) return;
    stan.niezapisane = null;
    stan.wybrana = { wiersz, miejsce };
    rysujMacierz();
    const panel = $('#panel');
    panel.hidden = false;
    // Panel zwęża tabelę: kliknięta komórka zostaje w widoku – tabela przewija się w poziomie (panel zasłaniał
    // ostatnie kolumny), a na komputerze strona także w pionie (na telefonie strona przewija się do panelu).
    requestAnimationFrame(pokazWybrana);
    panel.replaceChildren(el('p', { class: 'male' }, 'Wczytuję…'));
    try {
      const szczegoly = await api(`${stan.rodzaj}/szczegoly?miejsce=${encodeURIComponent(miejsce.id)}&id=${encodeURIComponent(wiersz.id)}`);
      const rodzaj = Edytor.rodzaje[stan.rodzaj];
      const naglowek = el('div', {},
        el('div', { class: 'rzad naglowek-panelu' },
          el('div', { class: 'nazwa' }, wiersz.nazwa),
          el('button', { class: 'maly', onclick: zamknijPanelPytajac, 'aria-label': 'Zamknij panel' }, '✕')),
        el('div', { class: 'male' }, `${miejsce.nazwa} · `, znak(stanKomorki(wiersz, kolumny(), miejsce.id))));
      const tresc = el('div');
      panel.replaceChildren(naglowek, ...porownanie(wiersz, miejsce, szczegoly, tresc), tresc);
      if (rodzaj && rodzaj.panel) rodzaj.panel(tresc, { wiersz, miejsce, szczegoly, miejsca: kolumny() });
      else tresc.append(el('pre', {}, JSON.stringify(szczegoly, null, 2)));
      przewinDoPanelu(panel);
    } catch (e) {
      panel.replaceChildren(el('p', { class: 'ostrzezenie' }, e.message));
      przewinDoPanelu(panel);
    }
  }

  // Para linii „-” i „+”: słowa różne podświetlone (najdłuższy wspólny podciąg słów).
  function roznicaSlow(stara, nowa) {
    const a = stara.split(/(\s+)/), b = nowa.split(/(\s+)/);
    const t = Array.from({ length: a.length + 1 }, () => new Uint16Array(b.length + 1));
    for (let i = a.length - 1; i >= 0; i--) for (let j = b.length - 1; j >= 0; j--)
      t[i][j] = a[i] === b[j] ? t[i + 1][j + 1] + 1 : Math.max(t[i + 1][j], t[i][j + 1]);
    const lewa = [], prawa = [];
    let i = 0, j = 0;
    while (i < a.length || j < b.length) {
      if (i < a.length && j < b.length && a[i] === b[j]) { lewa.push(a[i++]); prawa.push(b[j++]); }
      else if (j >= b.length || (i < a.length && t[i + 1][j] >= t[i][j + 1])) lewa.push(el('mark', { class: 'usuniete' }, a[i++]));
      else prawa.push(el('mark', { class: 'dodane' }, b[j++]));
    }
    return [lewa, prawa];
  }

  function kolorujPorownanie(tekst) {
    const linie = tekst.split('\n');
    const wynik = [];
    for (let k = 0; k < linie.length; k++) {
      const l = linie[k], nast = linie[k + 1];
      if (l.startsWith('-') && !l.startsWith('---') && nast && nast.startsWith('+') && !nast.startsWith('+++')
          && (linie[k + 2] || '')[0] !== '+' && (linie[k - 1] || '')[0] !== '-' && l.length + nast.length < 4000) {
        const [lewa, prawa] = roznicaSlow(l.slice(1), nast.slice(1));
        wynik.push(el('span', { class: 'usuniete' }, '-', ...lewa, '\n'), el('span', { class: 'dodane' }, '+', ...prawa, '\n'));
        k++;
      } else wynik.push(...kolorujRoznice(l));
    }
    return wynik;
  }

  // Zdanie, z czym porównano komórkę, i przy różnej treści przełącznik „Różnice | Cały tekst” (domyślnie różnice).
  function porownanie(wiersz, miejsce, szczegoly, tresc) {
    const kol = kolumny();
    const s = stanKomorki(wiersz, kol, miejsce.id);
    const nazwa = id => (kol.find(m => m.id === id) || {}).nazwa || id;
    const daty = wiersz.daty || {};
    const tutaj = daty[miejsce.id];
    // Dzień; przy tym samym dniu co data tej komórki także godzina z sekundami, żeby dało się porównać.
    const kiedy = id => {
      const d = daty[id];
      return d && (tutaj && d.data === tutaj.data && d.czas ? `${d.data} ${d.czas}` : d.data);
    };
    const p = szczegoly.odniesienie;
    const najnowsze = wiersz.najnowsza || [];
    const czesci = [];
    if (s === 'inny' || s === 'inny-ogolny') {
      const z = p ? p.z : (kol.find(m => m.wzor) || {}).id;
      const tam = daty[z];
      const inna = najnowsze.find(id => id !== z && id !== miejsce.id);
      const dalej = najnowsze.includes(miejsce.id) && !najnowsze.includes(z) ? ', tutaj najnowsza wersja w wierszu'
        : inna && !najnowsze.includes(z) ? `; najnowsza w wierszu: ${najnowsze.map(nazwa).join(', ')} (${kiedy(inna)})` : '';
      czesci.push(!tam || !tutaj ? `Treść inna niż: ${nazwa(z)}${dalej}.`
        : tam.t === tutaj.t ? `Treść inna niż: ${nazwa(z)}, zmienione w tej samej sekundzie (${kiedy(z)}): różnica jest tylko w treści, zobacz różnice${dalej}.`
        : `Treść inna niż: ${nazwa(z)} (tam ${kiedy(z)}, tutaj ${kiedy(miejsce.id)})${dalej}.`);
    } else if (najnowsze.includes(miejsce.id)) czesci.push('To najnowsza z różniących się wersji w tym wierszu.');
    else if (najnowsze.length) czesci.push(`Najnowsza wersja w wierszu: ${najnowsze.map(nazwa).join(', ')} (${kiedy(najnowsze[0])}).`);
    const wynik = czesci.length ? [el('div', { class: 'zdanie-panelu' }, czesci.join(' '))] : [];
    if (!p) return wynik;
    const roznice = el('div', {},
      el('div', { class: 'male legenda-roznicy' }, el('span', { class: 'dodane' }, '+ tylko tutaj'), ' · ',
        el('span', { class: 'usuniete' }, `− tylko w: ${nazwa(p.z)}`)),
      el('pre', {}, ...kolorujPorownanie(p.roznica)));
    const przyciski = {};
    const pokaz = tryb => {
      roznice.hidden = tryb !== 'roznice';
      tresc.hidden = tryb === 'roznice';
      for (const [t, b] of Object.entries(przyciski)) b.setAttribute('aria-pressed', String(t === tryb));
    };
    przyciski.roznice = el('button', { class: 'maly', onclick: () => pokaz('roznice') }, `Różnice względem: ${nazwa(p.z)}`);
    przyciski.calosc = el('button', { class: 'maly', onclick: () => pokaz('calosc') }, 'Cały tekst i edycja');
    pokaz('roznice');
    return [...wynik, el('div', { class: 'rzad przelacznik-roznic', role: 'group', 'aria-label': 'Widok treści' },
      przyciski.roznice, przyciski.calosc), roznice];
  }

  function zamknijPanel() {
    stan.wybrana = null;
    stan.niezapisane = null;
    $('#panel').hidden = true;
    const w = widok();
    if (w && w.przyZamknieciu) w.przyZamknieciu();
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
          komunikat(w.commit
            ? `Zapisane w centrali, commit ${w.commit}: ${p.opis}. ${(w.wgrane || []).join(' ')}`
            : w.kopie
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
        ...(p.uwagi || []).map(t => el('div', { class: 'ostrzezenie' }, 'Uwaga: ' + t)),
        ...p.zmiany.map(z => el('div', {}, el('div', { class: 'male' }, z.usuniecie ? `usunięcie: ${z.sciezka}` : z.sciezka),
          el('pre', {}, ...kolorujRoznice(z.roznica || '(bez zmian w treści)')))),
        el('div', { class: 'blad-zapisu ostrzezenie', hidden: true }),
        el('div', { class: 'rzad' }, przycisk, el('button', { onclick: () => d.close() }, 'Anuluj')));
      const blad = d.querySelector('.blad-zapisu');
      new MutationObserver(() => (blad.hidden = !blad.textContent)).observe(blad, { childList: true });
      d.showModal();
      d.scrollTop = 0; // fokus na „Zapisz” przewija na dół, a ostrzeżenia są na górze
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
    centrala: 'to sama centrala, pomijana',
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
    // Same zbędne wpisy (projekt i tak jest w folderze bazowym, powtórka, centrala): po linii na wpis, bez opisu sekcji.
    s.classList.toggle('zwiezla', reszta.length > 0 && !reszta.some(w => w.stan === 'projekt'));
    if (s.classList.contains('zwiezla')) {
      s.replaceChildren(...reszta.map(w => el('div', { class: 'wpis-listy', title: `${w.sciezka} (z pliku ${stan.lista.plik})` },
        el('span', { class: 'male' }, w.stan === 'w-bazie'
          ? [el('b', {}, nazwa(w.miejsce) || w.sciezka), ' jest na liście i w folderze bazowym']
          : [el('code', {}, w.sciezka), ' · ' + STANY_LISTY[w.stan]]),
        przyciskUsun(w.sciezka))));
      s.hidden = false;
      return;
    }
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

  // Rozjazd ogólnych: ~/.claude różni się od centrali (zmiana z innego projektu albo ręczna). Ramka nad tabelą
  // w zakładkach skilli i zasad, z akcjami „Przejmij do centrali” (podgląd i commit) i „Przywróć z centrali”.
  const OPIS_ROZJAZDU = {
    rozjazd: 'zmienione w ~/.claude, nie w centrali',
    'nie-wgrany': 'jest w centrali, ale nie ma go w ~/.claude/skills',
    'tylko-w-claude': 'jest tylko w ~/.claude/skills, nie z centrali',
    'nie-wgrane': 'brak ~/.claude/CLAUDE.md',
    'nieznana-wersja': 'treść ~/.claude/CLAUDE.md nie pasuje ani do krótkiej, ani do pełnej wersji z centrali, a wybór wersji nie jest zapamiętany (./wgraj-ogolne go zapisze); „Przejmij” zapisze ją jako pełną',
  };
  const przejmij = (rodzaj, id) => zapisz(stan.ogolne.id, 'przejmij', id ? { id } : {});
  async function przywroc(rodzaj, id, opis) {
    if (!confirm(`Przywrócić z centrali: ${opis}? Obecna wersja z ~/.claude trafi do ~/.claude/skille-poprzednie/.`)) return;
    try {
      const w = await api('ogolne/przywroc', { rodzaj, id });
      komunikat(`Przywrócone z centrali: ${w.wgrane.join(' ')}`);
      odswiez();
    } catch (e) {
      komunikat(e.message, true);
    }
  }
  function akcjeRozjazdu(rodzaj, id, st, opis) {
    return [
      st === 'nie-wgrany' || st === 'nie-wgrane' ? null
        : el('button', { class: 'maly', onclick: () => przejmij(rodzaj, id) }, 'Przejmij do centrali…'),
      st === 'tylko-w-claude' || st === 'nieznana-wersja' ? null
        : el('button', { class: 'maly', onclick: () => przywroc(rodzaj, id, opis) },
          st === 'nie-wgrany' || st === 'nie-wgrane' ? 'Wgraj z centrali' : 'Przywróć z centrali'),
    ];
  }
  function rysujRozjazd() {
    const r = (stan.ogolne || {}).rozjazd || {};
    const wpisy = stan.rodzaj === 'skille'
      ? Object.entries(r.skille || {}).map(([n, st]) => el('div', { class: 'wpis-listy' },
        el('span', {}, el('b', {}, n), ` · ${OPIS_ROZJAZDU[st]}`), ...akcjeRozjazdu('skille', n, st, `skill ${n}`)))
      : stan.rodzaj === 'zasady' && r.zasady ? [el('div', {},
        el('div', { class: 'wpis-listy' }, el('span', {}, el('b', {}, 'Zasady ogólne'), ` · ${OPIS_ROZJAZDU[r.zasady.stan]}`),
          ...akcjeRozjazdu('zasady', null, r.zasady.stan, 'zasady ogólne')),
        r.zasady.roznica ? el('details', {}, el('summary', { class: 'male' }, `Różnice: ${r.zasady.plik} → ~/.claude/CLAUDE.md`),
          el('pre', {}, ...kolorujRoznice(r.zasady.roznica))) : null)] : [];
    const s = $('#rozjazd');
    s.replaceChildren(...(wpisy.length ? [el('div', { class: 'nazwa' }, 'Ogólne: ~/.claude różni się od centrali'), ...wpisy] : []));
    s.hidden = !wpisy.length;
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
    document.querySelectorAll('[data-ikona]').forEach(e => e.prepend(ikona(e.dataset.ikona)));
    if (!haslo) komunikat('Brak hasła w adresie: otwórz adres wypisany w terminalu przez ./edytor.', true);
    document.querySelectorAll('#bok button[data-rodzaj]').forEach(b => b.addEventListener('click', () => przejdz(b.dataset.rodzaj)));
    document.querySelectorAll('#podkarty button').forEach(b => b.addEventListener('click', () => {
      if (b.dataset.pod !== stan.rodzaj) przejdz(b.dataset.pod);
    }));
    $('#szukaj').addEventListener('input', () => filtruj(true));
    $('#odswiez').addEventListener('click', () => { if (moznaPorzucic()) { stan.niezapisane = null; odswiez(); } });
    $('#menu').addEventListener('click', () => (bokOtwarty() ? zamknijBok(true) : otworzBok()));
    $('#tlo-boku').addEventListener('click', () => zamknijBok(true));
    $('#bok').addEventListener('click', e => { if (e.target.closest('button')) zamknijBok(true); });
    // Ekran poszerzony przy otwartej szufladzie (obrót telefonu, zmiana okna): zamknij, żeby treść nie została bezczynna.
    waskiEkran.addEventListener('change', () => { if (!waskiEkran.matches) zamknijBok(); });
    document.addEventListener('keydown', e => {
      if (e.key !== 'Escape' || $('#podglad').open) return;
      if (bokOtwarty()) zamknijBok(true);
      else zamknijPanelPytajac();
    });
    window.addEventListener('beforeunload', e => { if (maNiezapisane()) e.preventDefault(); });
    odswiez();
  }

  const wiersze = () => stan.macierz.wiersze;
  // Dodatki (np. aktualizacja z centrali): elementy w nagłówkach kolumn i wczytanie danych przy odświeżeniu.
  return { rodzaje: {}, widoki: {}, naglowki: [], przyOdswiezaniu: [], api, el, znak, zapisz, komunikat, zajety, odswiez, start, ustawNiezapisane,
    pokazPanel, zamknijPanel, przejdz, rodzaj: () => stan.rodzaj,
    wiersze, ETYKIETY, akcjeRozjazdu, kolorujRoznice };
})();
window.addEventListener('DOMContentLoaded', Edytor.start);
