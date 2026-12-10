// Polecane w formularzu startu z odpowiedzi projektów (.claude/odpowiedzi-startu.json, start „Bez formularza”):
// pasek nad tabelą z propozycjami i przyjęcie jednej (zmiana formularz/katalog.js i commit w starterze).
'use strict';
(() => {
  const { el, api, komunikat } = Edytor;
  let propozycje = [];

  Edytor.przyOdswiezaniu.push(async () => {
    try {
      propozycje = (await api('polecane')).propozycje || [];
    } catch (e) {
      propozycje = [];
    }
    rysuj();
  });

  const projektow = n => (n === 1 ? 'projektu' : 'projektów');

  function wpis(p) {
    const przyjmij = el('button', { class: 'maly' }, 'Przyjmij');
    przyjmij.addEventListener('click', async () => {
      przyjmij.disabled = true;
      try {
        const w = await api('polecane/przyjmij', { id: p.id, wartosc: p.wartosc });
        komunikat(`Commit ${w.commit} w starterze: „${p.tytul}” ma teraz polecane „${p.etykieta}”.`);
        Edytor.odswiez();
      } catch (e) {
        przyjmij.disabled = false;
        komunikat(e.message, true);
      }
    });
    return el('div', { class: 'wpis-listy' },
      el('span', {}, el('b', {}, p.tytul), ` · teraz „${p.obecne}”, w ${p.glosy} z ${p.z} ${projektow(p.z)} „${p.etykieta}”`),
      przyjmij);
  }

  function rysuj() {
    const s = document.querySelector('#polecane');
    s.replaceChildren(...(propozycje.length ? [
      el('div', { class: 'nazwa' }, 'Formularz startu: propozycje nowych polecanych ustawień'),
      el('p', { class: 'male' }, 'Z odpowiedzi zapisanych w projektach. „Przyjmij” zmienia polecane w formularzu startera '
        + '(commit w starterze), więc następny projekt dostanie je od razu.'),
      ...propozycje.map(wpis)] : []));
    s.hidden = !propozycje.length;
  }
})();
