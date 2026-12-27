// Audyt poziomu projektów (audyt.py): werdykt przy plakietce poziomu na karcie projektu i wiersze do „Do zrobienia”
// z naprawą jednym kliknięciem (zmiana poziomu albo wyjątek izolacji, z commitem w projekcie) i „Pomiń”.
// Serwer liczy audyt w tle: dopóki liczy, strona pyta co kilka sekund i odświeża się po wyniku.
'use strict';
(() => {
  const { el, api, komunikat } = Edytor;
  let stan = { gotowe: false, liczy: false, projekty: {} };
  let czekanie = null;
  const CO_ILE_MS = 3000;
  // Znacznik werdyktu: te same klasy stanów co w macierzy (app.js), z ikoną.
  const WYGLAD = {
    'za-ciasny': ['s-inny', 'uwaga'], 'za-luzny': ['s-inny', 'uwaga'],
    'do-przejrzenia': ['s-inny', 'pytanie'], 'w-porzadku': ['s-jest', 'ptaszek'], 'za-malo-danych': ['s-brak', 'pytanie'],
  };

  Edytor.przyOdswiezaniu.push(async () => {
    try {
      stan = await api('audyt');
      czekajNaWynik();
    } catch (e) {
      stan = { gotowe: true, liczy: false, projekty: {} }; // bez serwera nie ma na co czekać
    }
  });

  // Póki serwer liczy, pytaj co kilka sekund; po wyniku jedno pełne odświeżenie strony.
  function czekajNaWynik() {
    clearTimeout(czekanie);
    if (stan.gotowe && !stan.liczy) return;
    czekanie = setTimeout(async () => {
      try {
        const teraz = await api('audyt');
        if (teraz.gotowe && !teraz.liczy) Edytor.odswiez();
        else { stan = teraz; czekajNaWynik(); }
      } catch (e) {
        // serwer nie odpowiada: bez dalszego pytania, następne „Odśwież” spróbuje od nowa
      }
    }, CO_ILE_MS);
  }

  const werdykt = m => stan.projekty[m.id] || null;
  const doNaprawy = w => Boolean(w && w.naprawa && !w.pominiety);

  // Znacznik obok plakietki poziomu; przed wynikiem „audyt liczy się…”.
  function plakietka(m) {
    if (m.wzor || !m.poziom) return null;
    const w = werdykt(m);
    if (!w) {
      return stan.gotowe && !stan.liczy ? null
        : el('span', { class: 'znacznik s-brak', title: 'Audyt poziomu liczy się w tle z rozmów Claude Code tego projektu.' },
          'audyt liczy się…');
    }
    const [klasa, ik] = WYGLAD[w.stan];
    return el('span', { class: `znacznik ${klasa}`, title: `Audyt poziomu: ${w.napis}. ${w.powod}` },
      ikona(ik), `poziom ${w.napis}`);
  }

  // Co przycisk otworzy i co zamknie – widoczne przed kliknięciem.
  function skutki(n, w) {
    const lista = (napis, punkty) => (punkty.length
      ? el('div', {}, el('b', {}, napis), el('ul', { class: 'kroki' }, punkty.map(p => el('li', {}, p)))) : null);
    if (n.rodzaj === 'poziom') {
      return el('div', { class: 'zdanie-panelu' }, `Zmiana poziomu na ${n.nazwa} (./zabezpiecz-projekt i commit w projekcie).`,
        lista('Otworzy:', n.otwiera), lista('Zamknie:', n.zamyka),
        w.z_centrali ? null : el('div', { class: 'male' }, Edytor.poziom.BEZ_CENTRALI));
    }
    return el('div', { class: 'zdanie-panelu' },
      `${n.wpisy.length === 1 ? 'Wyjątek' : 'Wyjątki'} w ustawieniach projektu (.claude/settings.json, commit w projekcie).`,
      lista('Otworzy:', n.wpisy.map(x => `${x.opis} (${x.lista}: ${x.wpis})`)));
  }

  async function napraw(m, w, przycisk) {
    przycisk.disabled = true;
    try {
      const wynik = await api('audyt/napraw', { miejsce: m.id, odcisk: w.odcisk });
      if (w.naprawa.rodzaj === 'poziom') Edytor.poziom.wynik(m, wynik);
      else komunikat(`${wynik.commit ? `Commit ${wynik.commit}` : 'Bez commita'} w ${m.nazwa}: ${wynik.wpisy.map(x => x.wpis).join(', ')} dodane do wyjątków. ${wynik.restart}${wynik.powod ? ' ' + wynik.powod : ''}`);
    } catch (e) {
      komunikat(e.message, true);
    }
    Edytor.odswiez();
  }

  async function pomin(m, w, przycisk) {
    przycisk.disabled = true;
    try {
      await api('audyt/pomin', { miejsce: m.id, odcisk: w.odcisk });
      komunikat(`${m.nazwa}: audyt poziomu pominięty do zmiany wyniku.`);
    } catch (e) {
      komunikat(e.message, true);
    }
    Edytor.odswiez();
  }

  // Wiersz jak w krokach „Do zrobienia”: projekt, poziom i werdykt, powód z liczbami, skutki naprawy i przyciski.
  function wiersz(m, w = werdykt(m)) {
    const n = w.naprawa;
    const przycisk = n ? el('button', { class: 'glowny', onclick: () => napraw(m, w, przycisk) },
      n.rodzaj === 'poziom' ? `Zmień na ${n.nazwa}` : n.wpisy.length === 1 ? 'Dodaj wyjątek' : `Dodaj wyjątki (${n.wpisy.length})`) : null;
    const pominB = n && !w.pominiety ? el('button', { class: 'maly', onclick: () => pomin(m, w, pominB) }, 'Pomiń') : null;
    return el('li', { class: 'projekt-start' },
      el('div', { class: 'tresc-zmiany' }, el('div', { class: 'nazwa' }, m.nazwa),
        el('div', { class: 'male' }, `poziom ${m.poziom.numer}. ${m.poziom.nazwa} · ${w.napis}${w.pominiety ? ' (pominięte)' : ''}`),
        el('div', { class: 'male' }, w.powod),
        n ? skutki(n, w) : null),
      n ? el('div', { class: 'rzad' }, przycisk, pominB) : null);
  }

  const doZrobienia = miejsca => miejsca.filter(m => !m.wzor && m.poziom && doNaprawy(werdykt(m)));

  Edytor.audyt = {
    plakietka,
    wiersz,
    // Wiersze kroku w „Do zrobienia” i licznik w pasku bocznym: projekty z naprawą, bez pominiętych.
    wiersze: miejsca => doZrobienia(miejsca).map(m => wiersz(m)),
    ile: miejsca => doZrobienia(miejsca).length,
    stan: () => stan,
    werdykt,
  };
})();
