// Start projektu: adresy ekranów, okna i klawisze. Ekrany rysuje ekrany.js, logika jest w prompt.js.
'use strict';
(function start() {
  const E = window.CentralaEkrany;
  if (!E) {
    document.getElementById('blad').hidden = false;
    return;
  }
  const strona = document.getElementById('strona');
  let poprzedni = null;

  E.wypelnijOkno();
  pokaz({ fokus: false });

  window.addEventListener('hashchange', () => pokaz({ fokus: true }));
  document.addEventListener('click', kliknieciePrzejscia);
  document.addEventListener('keydown', klawisz);
  document.querySelector('#okno-od-nowa form').addEventListener('submit', odNowa);

  // #start, #rozdzial, #rozdzial/pytanie, #zasady, #zasady/grupa, #sprawdz
  function trasa() {
    const [id, szczegol] = window.location.hash.slice(1).split('/');
    return { ekran: E.EKRANY.find(e => e.id === id) || null, szczegol: szczegol || null };
  }

  function pokaz({ fokus }) {
    const t = trasa();
    const s = E.stan();
    if (poprzedni && poprzedni !== t.ekran && !s.odwiedzone.includes(poprzedni.id)) s.odwiedzone.push(poprzedni.id);
    poprzedni = t.ekran;
    if (t.ekran) s.miejsce = window.location.hash;
    E.zapisz();

    document.body.dataset.ekran = t.ekran ? t.ekran.id : 'start';
    document.title = t.ekran ? `${t.ekran.tytul} – Start projektu` : 'Start projektu';

    const { cel, przewin } = E.rysuj(strona, t);
    if (przewin) przewin.scrollIntoView({ block: 'start' });
    else window.scrollTo(0, 0);
    if (fokus) cel.focus({ preventScroll: true });
  }

  function kliknieciePrzejscia(e) {
    const a = e.target.closest('a[href^="#"]');
    if (!a || e.ctrlKey || e.metaKey || e.shiftKey) return;
    e.preventDefault();
    if (a.id === 'do-tresci') document.getElementById('tresc').focus();
    else if (a.hash === window.location.hash) pokaz({ fokus: true });
    else window.location.hash = a.hash;
  }

  // Escape wewnątrz otwartej grupy zasad zamyka ją.
  function klawisz(e) {
    if (e.key !== 'Escape' || !E.otwartaGrupa() || document.querySelector('dialog[open]')) return;
    const grupa = document.getElementById(`grupa-${E.otwartaGrupa()}`);
    if (!grupa || !grupa.contains(e.target)) return;
    E.otworzGrupe(null);
    grupa.querySelector('button').focus();
  }

  function odNowa(e) {
    if (e.submitter.value !== 'wyczysc') return;
    e.target.closest('dialog').close(); // przed fokusem na nagłówku, bo zamknięcie oddaje fokus przyciskowi
    E.odNowa();
    poprzedni = null;
    window.history.pushState(null, '', '#start');
    pokaz({ fokus: true });
  }
})();
