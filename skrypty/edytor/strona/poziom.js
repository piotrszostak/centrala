// Poziom wpływu Claude'a na komputer: plakietka nad kolumną projektu (prowadzi do karty „Poziomy”) i karta „Poziomy”:
// tabela projektów z panelem zmiany poziomu (./zabezpiecz-projekt).
'use strict';
(() => {
  const { el, api, komunikat, odswiez } = Edytor;
  const widok = { projekt: null, zostaw: false }; // projekt z otwartym panelem; zostaw: nie rysuj panelu przy odświeżeniu
  const RODZAJE = { '+': ['zaleta', 'zaleta'], '−': ['wada', 'wada'], '!': ['ograniczenie', 'ograniczenie albo wymaganie'] };
  const RESTART = 'Nowy poziom działa dopiero po ponownym uruchomieniu Claude Code w tym projekcie.';

  // Wzór i kolumna ogólnych nie mają poziomu: bez plakietki.
  function plakietka(m) {
    const p = m.poziom;
    if (!p) return null;
    const rozpoznany = p.zrodlo === 'rozpoznany';
    const opis = `Wpływ Claude'a na komputer: ${p.numer}. ${p.nazwa}`
      + (rozpoznany ? ' (rozpoznany z ustawień: projekt nie ma zapisanego poziomu)' : '') + '. Kliknij, żeby zmienić w karcie Poziomy.';
    return el('div', {}, el('button', {
      class: 'plakietka-poziomu' + (rozpoznany ? ' rozpoznany' : ''), title: opis, 'aria-label': opis,
      onclick: e => { e.stopPropagation(); Edytor.przejdz('poziomy', { projekt: m.id }); },
    }, ikona(rozpoznany ? 'pytanie' : 'tarcza'), `${p.numer}. ${p.nazwa}`));
  }

  function opcjaPoziomu(p, obecny, wybrany, onchange) {
    return el('label', { class: 'poziom-opcja' },
      el('input', { type: 'radio', name: 'poziom', value: p.id, checked: p.id === wybrany, onchange }),
      el('div', {},
        el('div', { class: 'nazwa' }, `${p.numer}. ${p.nazwa} `,
          p.id === obecny.id ? el('span', { class: 'znacznik s-jest' }, obecny.zrodlo === 'rozpoznany' ? 'obecny (rozpoznany)' : 'obecny') : null),
        el('div', { class: 'male' }, p.zdanie),
        el('ul', { class: 'szczegoly-poziomu' }, p.szczegoly.map(s => el('li', {},
          el('span', { class: `znak-${RODZAJE[s.rodzaj][0]}`, title: RODZAJE[s.rodzaj][1] }, s.rodzaj), ' ', s.tekst)))));
  }

  // poprzedni: wybór i uwaga z okna, które wczytuje stan od nowa po commicie zrobionym w tle.
  async function otworz(m, poprzedni = null) {
    widok.projekt = m.id;
    zaznaczWiersz();
    let o;
    try {
      o = await api(`poziom/opcje?miejsce=${encodeURIComponent(m.id)}`);
    } catch (e) {
      komunikat(e.message, true);
      return;
    }
    let wybrany = poprzedni ? poprzedni.wybrany : o.obecny.id;
    const ogolneWybrane = poprzedni && poprzedni.ogolne ? poprzedni.ogolne : o.obecne_ogolne;
    const ogolne = el('fieldset', { class: 'ogolne-kontenera' },
      el('legend', { class: 'male' }, 'Kontener: skąd Claude ma brać zasady i skille ogólne (tylko do odczytu)?'),
      o.ogolne.map((g, i) => el('label', { class: 'rzad' },
        el('input', { type: 'radio', name: 'ogolne', value: g.id, checked: g.id === ogolneWybrane }),
        `${i + 1}. ${g.opis}${i === 0 ? ' (polecane)' : ''}`)));
    const blad = el('div', { class: 'ostrzezenie', hidden: true });
    const uwaga = poprzedni ? el('div', { class: 'ostrzezenie', role: 'status' }, poprzedni.uwaga) : null;
    const przycisk = el('button', { class: 'glowny', disabled: !o.czysty });
    // Błąd z poprzedniego „Zmień” dotyczy poprzedniego wyboru: każda zmiana wyboru go chowa.
    const aktualizuj = () => {
      blad.hidden = true;
      ogolne.hidden = wybrany !== 'kontener';
      // Rozpoznany poziom nie jest jeszcze zapisany w .claude/poziom: „ponownie” sugerowałoby, że jest.
      przycisk.textContent = wybrany !== o.obecny.id ? 'Zmień'
        : o.obecny.zrodlo === 'rozpoznany' ? 'Zapisz ten poziom' : 'Ustaw ponownie';
    };
    // Uwaga o wczytaniu stanu od nowa znika, gdy użytkownik zmieni wybór, tak jak błąd.
    const zmianaWyboru = () => { if (uwaga) uwaga.hidden = true; aktualizuj(); };
    ogolne.addEventListener('change', zmianaWyboru);
    przycisk.addEventListener('click', async () => {
      const zrodlo = ogolne.querySelector('input:checked');
      przycisk.disabled = true;
      blad.hidden = true;
      try {
        const w = await api('poziom/zmien', { miejsce: m.id, poziom: wybrany, ogolne: zrodlo ? zrodlo.value : null, znacznik: o.znacznik });
        wynik(m, w);
        odswiez();
      } catch (e) {
        // Commit zrobiony w tle (np. w terminalu) unieważnia okno: wczytaj stan od nowa, zachowaj wybór.
        const teraz = await api(`poziom/opcje?miejsce=${encodeURIComponent(m.id)}`).catch(() => null);
        if (teraz && teraz.znacznik !== o.znacznik) {
          otworz(m, { wybrany, ogolne: zrodlo ? zrodlo.value : null,
            uwaga: 'Projekt zmienił się od otwarcia okna (nowy commit), więc okno wczytało jego stan od nowa. '
              + 'Sprawdź wybór i kliknij jeszcze raz.' });
          widok.zostaw = true;
          odswiez();
          return;
        }
        przycisk.disabled = false;
        blad.textContent = e.message;
        blad.hidden = false;
      }
    });
    Edytor.pokazPanel(`Wpływ Claude'a na komputer: ${m.nazwa}`,
      uwaga,
      o.obecny.zrodlo === 'rozpoznany' ? el('p', { class: 'male' },
        `Projekt nie ma zapisanego poziomu; z ustawień wygląda na: ${o.obecny.numer}. ${o.obecny.nazwa}.`) : null,
      o.czysty ? null : el('div', { class: 'ostrzezenie' },
        'Projekt ma niezacommitowane zmiany: zacommituj je (także zmiany z edytora, przycisk na dole strony), potem zmień poziom.'),
      ...o.poziomy.map(p => opcjaPoziomu(p, o.obecny, wybrany, () => { wybrany = p.id; zmianaWyboru(); })),
      ogolne,
      el('div', { class: 'zdanie-panelu' }, `${RESTART} Edytor uruchomi ./zabezpiecz-projekt i zacommituje jego zmiany w projekcie.`),
      blad,
      el('div', { class: 'rzad' }, przycisk, el('button', { onclick: () => Edytor.zamknijPanel() }, 'Anuluj')));
    aktualizuj();
  }

  // Wynik skryptu (zmiany, uwagi, następne kroki) i commit edytora.
  function wynik(m, w) {
    const zamknij = el('button', { class: 'glowny', onclick: () => Edytor.zamknijPanel() }, 'Zamknij');
    widok.zostaw = true; // odświeżenie tabeli po zmianie nie rysuje panelu od nowa (wynik zostaje)
    Edytor.pokazPanel(`${m.nazwa}: ${w.poziom.numer}. ${w.poziom.nazwa}`,
      el('div', { class: 'zdanie-panelu' }, w.commit
        ? `Edytor zacommitował zmiany w projekcie: commit ${w.commit} (różnice: git show ${w.commit}). ${RESTART}`
        : 'Nic się nie zmieniło: ustawienia tego poziomu były aktualne, commita nie ma.'),
      ...(w.uwagi || []).map(t => el('div', { class: 'ostrzezenie' }, 'Uwaga: ' + t)),
      el('div', { class: 'male' }, 'Wynik ./zabezpiecz-projekt:'),
      el('pre', {}, w.wynik),
      el('div', { class: 'rzad' }, zamknij));
    zamknij.focus();
  }

  // --- karta „Poziomy”: tabela projektów -------------------------------------------------------------

  function zaznaczWiersz() {
    document.querySelectorAll('#widok tr[data-projekt]').forEach(tr =>
      tr.classList.toggle('wybrany', tr.dataset.projekt === widok.projekt));
  }

  function komorkaPoziomu(p) {
    const rozpoznany = p.zrodlo === 'rozpoznany';
    return el('span', { class: 'znacznik plakietka-poziomu' + (rozpoznany ? ' rozpoznany' : '') },
      ikona(rozpoznany ? 'pytanie' : 'tarcza'), `${p.numer}. ${p.nazwa}`);
  }

  function rysuj(kontener, { miejsca }) {
    const projekty = miejsca.filter(m => m.poziom);
    const wiersz = m => el('tr', {
      'data-projekt': m.id, tabindex: 0, class: 'wiersz-projektu',
      'aria-label': `${m.nazwa}: ${m.poziom.numer}. ${m.poziom.nazwa}, ${m.poziom.zrodlo}. Enter otwiera zmianę poziomu.`,
      onclick: () => otworz(m),
      onkeydown: e => {
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); otworz(m); }
        else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
          const cel = e.key === 'ArrowDown' ? e.currentTarget.nextElementSibling : e.currentTarget.previousElementSibling;
          if (cel && cel.dataset.projekt) { e.preventDefault(); cel.focus(); }
        }
      },
    },
    el('td', {}, el('div', { class: 'nazwa' }, m.nazwa), el('div', { class: 'male' }, m.sciezka)),
    el('td', {}, komorkaPoziomu(m.poziom)),
    el('td', { class: 'male' }, m.poziom.zrodlo === 'rozpoznany'
      ? 'rozpoznany z ustawień – kliknij, żeby zapisać' : 'zapisany w projekcie'));
    kontener.replaceChildren(
      el('p', { class: 'male opis-widoku' }, 'Wpływ Claude\'a na komputer w każdym projekcie. Kliknij projekt, żeby zobaczyć poziomy z zaletami i wadami i zmienić poziom.'),
      el('div', { class: 'przewijanie' }, el('table', { class: 'tabela-poziomow' },
        el('tr', {}, el('th', {}, 'Projekt'), el('th', {}, 'Poziom'), el('th', {}, 'Zapis')),
        projekty.length ? projekty.map(wiersz)
          : el('tr', {}, el('td', { colspan: 3, class: 'male' }, 'Nie ma jeszcze projektów.')))));
    // Panel otwarty przed odświeżeniem (albo projekt z plakietki) rysuje się od nowa; wynik zmiany
    // i okno wczytane od nowa z uwagą zostają takie, jakie są.
    const otwarty = projekty.find(m => m.id === widok.projekt);
    if (widok.zostaw && otwarty) widok.zostaw = false;
    else if (otwarty) otworz(otwarty);
    else if (widok.projekt) Edytor.zamknijPanel();
    zaznaczWiersz();
  }

  Edytor.widoki.poziomy = {
    rysuj,
    ustaw: ({ projekt = null }) => { widok.projekt = projekt; widok.zostaw = false; },
    przyZamknieciu: () => { widok.projekt = null; widok.zostaw = false; zaznaczWiersz(); },
  };
  Edytor.poziom = { plakietka };
})();
