// Polecane w formularzu startu z odpowiedzi projektów (.claude/odpowiedzi-startu.json, start „Bez formularza”):
// pasek nad tabelą z propozycjami; przyjęcie zmienia formularz/katalog.js, odrzucenie zapisuje
// formularz/polecane-odrzucone.json (w obu przypadkach commit w starterze).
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

  function przycisk(napis, sciezka, dane, sukces) {
    const b = el('button', { class: 'maly' }, napis);
    b.addEventListener('click', async () => {
      b.disabled = true;
      try {
        komunikat(sukces(await api(sciezka, dane)));
        Edytor.odswiez();
      } catch (e) {
        b.disabled = false;
        komunikat(e.message, true);
      }
    });
    return b;
  }

  function wpis(p) {
    const dane = { id: p.id, wartosc: p.wartosc };
    return el('div', { class: 'wpis-listy' },
      el('span', {}, el('b', {}, p.tytul), ` · teraz „${p.obecne}”, w ${p.glosy} z ${p.z} ${projektow(p.z)} „${p.etykieta}”`),
      el('div', { class: 'przyciski-wpisu' },
        przycisk('Przyjmij', 'polecane/przyjmij', dane,
          w => `Commit ${w.commit} w starterze: „${p.tytul}” ma teraz polecane „${p.etykieta}”.`),
        przycisk('Odrzuć', 'polecane/odrzuc', dane,
          w => `Commit ${w.commit} w starterze: propozycja „${p.etykieta}” dla „${p.tytul}” odrzucona; `
            + 'wróci, gdy przybędzie głosów za nią.')));
  }

  function rysuj() {
    const s = document.querySelector('#polecane');
    s.replaceChildren(...(propozycje.length ? [
      el('div', { class: 'nazwa' }, 'Formularz startu: propozycje nowych polecanych ustawień'),
      el('p', { class: 'male' }, 'Z odpowiedzi zapisanych w projektach. „Przyjmij” zmienia polecane w formularzu startera '
        + '(commit w starterze), więc następny projekt dostanie je od razu. „Odrzuć” ukrywa propozycję, '
        + 'dopóki nie przybędzie głosów za tą samą wartością.'),
      ...propozycje.map(wpis)] : []));
    s.hidden = !propozycje.length;
  }
})();
