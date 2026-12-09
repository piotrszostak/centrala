// Poziom wpływu Claude'a na komputer: plakietka nad kolumną projektu i okno zmiany poziomu (./zabezpiecz-projekt).
'use strict';
(() => {
  const { el, api, komunikat, odswiez } = Edytor;
  const RODZAJE = { '+': ['zaleta', 'zaleta'], '−': ['wada', 'wada'], '!': ['ograniczenie', 'ograniczenie albo wymaganie'] };
  const RESTART = 'Nowy poziom działa dopiero po ponownym uruchomieniu Claude Code w tym projekcie.';

  // Wzór i kolumna ogólnych nie mają poziomu: bez plakietki.
  function plakietka(m) {
    const p = m.poziom;
    if (!p) return null;
    const rozpoznany = p.zrodlo === 'rozpoznany';
    const opis = `Wpływ Claude'a na komputer: ${p.numer}. ${p.nazwa}`
      + (rozpoznany ? ' (rozpoznany z ustawień: projekt nie ma zapisanego poziomu)' : '') + '. Kliknij, żeby zmienić.';
    return el('div', {}, el('button', {
      class: 'plakietka-poziomu' + (rozpoznany ? ' rozpoznany' : ''), title: opis, 'aria-label': opis,
      onclick: e => { e.stopPropagation(); otworz(m); },
    }, `${p.numer}. ${p.nazwa}`, rozpoznany ? el('span', { 'aria-hidden': 'true' }, ' ?') : null));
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
    const d = document.querySelector('#podglad');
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
        wynik(d, m, w);
        odswiez();
      } catch (e) {
        // Commit zrobiony w tle (np. w terminalu) unieważnia okno: wczytaj stan od nowa, zachowaj wybór.
        const teraz = await api(`poziom/opcje?miejsce=${encodeURIComponent(m.id)}`).catch(() => null);
        if (teraz && teraz.znacznik !== o.znacznik) {
          otworz(m, { wybrany, ogolne: zrodlo ? zrodlo.value : null,
            uwaga: 'Projekt zmienił się od otwarcia okna (nowy commit), więc okno wczytało jego stan od nowa. '
              + 'Sprawdź wybór i kliknij jeszcze raz.' });
          odswiez();
          return;
        }
        przycisk.disabled = false;
        blad.textContent = e.message;
        blad.hidden = false;
      }
    });
    d.replaceChildren(...[ // replaceChildren wstawia null jako tekst „null”, więc puste elementy odpadają
      el('div', { class: 'nazwa' }, `Wpływ Claude'a na komputer: ${m.nazwa}`),
      uwaga,
      o.obecny.zrodlo === 'rozpoznany' ? el('p', { class: 'male' },
        `Projekt nie ma zapisanego poziomu; z ustawień wygląda na: ${o.obecny.numer}. ${o.obecny.nazwa}.`) : null,
      o.czysty ? null : el('div', { class: 'ostrzezenie' },
        'Projekt ma niezacommitowane zmiany: zacommituj je (także zmiany z edytora, przycisk na dole strony), potem zmień poziom.'),
      ...o.poziomy.map(p => opcjaPoziomu(p, o.obecny, wybrany, () => { wybrany = p.id; zmianaWyboru(); })),
      ogolne,
      el('div', { class: 'zdanie-panelu' }, `${RESTART} Edytor uruchomi ./zabezpiecz-projekt i zacommituje jego zmiany w projekcie.`),
      blad,
      el('div', { class: 'rzad' }, przycisk, el('button', { onclick: () => d.close() }, 'Anuluj'))].filter(Boolean));
    aktualizuj();
    if (!d.open) d.showModal(); // ponowne wczytanie stanu rysuje okno od nowa, gdy jest już otwarte
    d.scrollTop = 0;
  }

  // Wynik skryptu (zmiany, uwagi, następne kroki) i commit edytora.
  function wynik(d, m, w) {
    const zamknij = el('button', { class: 'glowny', onclick: () => d.close() }, 'Zamknij');
    d.replaceChildren(
      el('div', { class: 'nazwa' }, `${m.nazwa}: ${w.poziom.numer}. ${w.poziom.nazwa}`),
      el('div', { class: 'zdanie-panelu' }, w.commit
        ? `Edytor zacommitował zmiany w projekcie: commit ${w.commit} (różnice: git show ${w.commit}). ${RESTART}`
        : 'Nic się nie zmieniło: ustawienia tego poziomu były aktualne, commita nie ma.'),
      ...(w.uwagi || []).map(t => el('div', { class: 'ostrzezenie' }, 'Uwaga: ' + t)),
      el('div', { class: 'male' }, 'Wynik ./zabezpiecz-projekt:'),
      el('pre', {}, w.wynik),
      el('div', { class: 'rzad' }, zamknij));
    d.scrollTop = 0;
    zamknij.focus();
  }

  Edytor.poziom = { plakietka };
})();
