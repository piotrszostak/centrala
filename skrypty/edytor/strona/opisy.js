// Opisy poziomów pod tabelą zestawów (karta „Poziomy” → „Zestawy”): zdanie i punkty „+ zaleta”, „− wada”,
// „! ograniczenie” każdego poziomu; zapis w starterze, commit przyciskiem na dole strony (pod wzorem).
'use strict';
(() => {
  const { el, api, komunikat } = Edytor;
  let opisy = null;

  Edytor.przyOdswiezaniu.push(async () => {
    if (Edytor.rodzaj() !== 'zestawy') return;
    try {
      opisy = await api('zestawy/opisy');
    } catch (e) {
      opisy = null;
      komunikat(e.message, true);
    }
    rysuj();
  });

  const naLinie = szczegoly => szczegoly.map(s => `${s.rodzaj} ${s.tekst}`).join('\n');

  // Linia „+ tekst”; zwykły łącznik na początku to wada (−), bo na klawiaturze nie ma minusa.
  function zLinii(tekst) {
    return tekst.split('\n').map(l => l.trim()).filter(Boolean).map((l, i) => {
      const rodzaj = l[0] === '-' ? '−' : l[0];
      if (!['+', '−', '!'].includes(rodzaj)) throw new Error(`Punkt ${i + 1} musi zaczynać się od +, − (albo -) lub !: „${l}”.`);
      return { rodzaj, tekst: l.slice(1).trim() };
    });
  }

  function karta(p) {
    const zdanie = el('input', { type: 'text', 'aria-label': `Zdanie poziomu ${p.numer}. ${p.nazwa}` });
    zdanie.value = p.zdanie;
    const punkty = el('textarea', { class: 'punkty-poziomu', spellcheck: 'false', 'aria-label': `Punkty poziomu ${p.numer}. ${p.nazwa}` });
    punkty.value = naLinie(p.szczegoly);
    const blad = el('div', { class: 'ostrzezenie', hidden: true });
    const zapisz = el('button', { class: 'glowny maly', disabled: true }, 'Zapisz opis');
    const zmieniony = () => zdanie.value !== p.zdanie || punkty.value !== naLinie(p.szczegoly);
    const przyZmianie = () => { zapisz.disabled = !zmieniony(); blad.hidden = true; };
    zdanie.addEventListener('input', przyZmianie);
    punkty.addEventListener('input', przyZmianie);
    zapisz.addEventListener('click', async () => {
      zapisz.disabled = true;
      try {
        await api('zestawy/opis', { poziom: p.id, zdanie: zdanie.value, szczegoly: zLinii(punkty.value) });
        komunikat(`Zapisany opis poziomu ${p.numer}. ${p.nazwa}. Commit zrobisz przyciskiem na dole strony.`);
        Edytor.odswiez();
      } catch (e) {
        blad.textContent = e.message;
        blad.hidden = false;
        zapisz.disabled = false;
      }
    });
    return el('div', { class: 'opis-poziomu' },
      el('div', { class: 'nazwa' }, ikona('tarcza'), ` ${p.numer}. ${p.nazwa}`),
      el('label', { class: 'male' }, 'Zdanie pod nazwą', zdanie),
      el('label', { class: 'male' }, 'Punkty, po jednym w linii: + zaleta, − wada (albo -), ! ograniczenie albo wymaganie', punkty),
      blad,
      el('div', { class: 'rzad' }, zapisz));
  }

  function rysuj() {
    const s = document.querySelector('#opisy-sekcja');
    if (!opisy) { s.replaceChildren(); return; }
    s.replaceChildren(
      el('div', { class: 'nazwa' }, 'Opisy poziomów'),
      el('p', { class: 'male' }, `Widać je przy wyborze poziomu w edytorze i w ./zaloz-projekt (${opisy.plik}). `
        + 'Po zmianie zestawu sprawdź, czy opis dalej się zgadza.'),
      el('div', { class: 'opisy-poziomow' }, opisy.poziomy.map(karta)));
  }
})();
