// Ekran główny „Do zrobienia”: trzy kroki po kolei. „1. Przejmij do centrali” – zmiany z ~/.claude i z projektów
// oraz propozycje projektów, „2. Wgraj do ~/.claude” – ogólne nowsze w centrali (te same pozycje z kierunkiem
// „do-claude”), „3. Aktualizuj projekty” – projekty w tyle za centralą z „Aktualizuj” i „Aktualizuj wszystkie”.
// Pod nimi osobna karta „Dopasuj poziom projektów” z audytu poziomu (audyt.js).
'use strict';
(() => {
  const { el, api, komunikat, kolorujRoznice } = Edytor;
  let pozycje = [], pominiete = 0;

  Edytor.przyOdswiezaniu.push(async () => {
    try {
      const w = await api('centrala');
      pozycje = w.pozycje || [];
      pominiete = w.pominiete || 0;
    } catch (e) {
      pozycje = [];
      pominiete = 0;
      komunikat(e.message, true);
    }
  });

  const RODZAJE = { skill: 'skill', zasady: 'zasady', zasada: 'zasada', ustawienie: 'ustawienie', propozycja: 'propozycja' };
  const CELE = { wzor: 'wzór', ogolne: 'ogólne' };

  async function akcja(co, p, przycisk, dodatkowe = {}) {
    przycisk.disabled = true;
    try {
      const w = await api(`centrala/${co}`, { id: p.id, ...dodatkowe });
      komunikat(co === 'przejmij' && !w.commit ? `Bez commita w ${w.gdzie}: ${p.nazwa} wgrane. ${w.uwaga}`
        : co === 'przejmij' ? `Commit ${w.commit} w ${w.gdzie || 'centrali'}: ${p.nazwa} ${w.gdzie ? 'wgrane' : 'przejęty'}.${w.uwaga ? ' ' + w.uwaga : ''}`
        : co === 'scal' ? `Commit ${w.commit} w centrali: ${p.nazwa} scalony do wzoru.`
        : co === 'wgraj' ? (w.wgrane || []).join(' ') : `${p.nazwa}: pominięte do następnej zmiany.`);
    } catch (e) {
      komunikat(e.message, true);
    }
    Edytor.odswiez();
  }

  // Zlecenie dla sesji centrali do schowka; bez dostępu do schowka – zlecenie pokazane i zaznaczone pod wierszem.
  async function kopiujZlecenie(p, przycisk) {
    const napis = przycisk.textContent;
    try {
      await navigator.clipboard.writeText(p.zlecenie);
      przycisk.textContent = 'Skopiowano – wklej w sesji centrali';
    } catch {
      const tresc = przycisk.closest('li').querySelector('.tresc-zmiany');
      const pre = tresc.querySelector('pre.zlecenie') || el('pre', { class: 'zlecenie' }, p.zlecenie);
      tresc.append(pre);
      getSelection().selectAllChildren(pre);
      przycisk.textContent = 'Zaznaczone – Ctrl+C';
    }
    setTimeout(() => { przycisk.textContent = napis; }, 3000);
  }

  // Propozycja z projektu: powód i notatka od Claude'a, przełącznik celu (wzór / ogólne); ustawienie samego projektu
  // (cel „projekt”) – „Wgraj do projektu” z tym, co zmiana otwiera i zamyka. Plik, którego edytor nie naniesie sam,
  // i opis skilla do zbudowania – treść, powód i zlecenie dla sesji centrali do skopiowania, z „Pomiń”.
  function wierszPropozycji(p) {
    let cel = p.cel;
    const bezPrzejecia = p.blad || p.opis_skilla;
    const doProjektu = p.cel === 'projekt';
    const przelacznik = p.zmiana_celu ? el('div', { class: 'rzad przelacznik-roznic', role: 'group', 'aria-label': 'Dokąd w centrali' },
      Object.entries(CELE).map(([id, napis]) => el('button', {
        class: 'maly', 'aria-pressed': String(id === cel),
        onclick: e => {
          cel = id;
          e.currentTarget.parentElement.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b === e.currentTarget)));
          roznica.hidden = cel !== p.cel; // różnica policzona dla celu z propozycji
        },
      }, napis))) : null;
    const roznica = p.roznica ? el('details', {}, el('summary', { class: 'male' }, 'Pokaż różnicę'),
      el('pre', {}, ...kolorujRoznice(p.roznica))) : null;
    const przejmij = el('button', { class: 'glowny', onclick: () => akcja('przejmij', p, przejmij, { cel }) },
      doProjektu ? 'Wgraj do projektu' : 'Przejmij');
    const pomin = el('button', { class: 'maly', onclick: () => akcja('pomin', p, pomin) }, 'Pomiń');
    const zlecenie = p.zlecenie ? el('button', { class: 'glowny', type: 'button', onclick: () => kopiujZlecenie(p, zlecenie) },
      "Kopiuj zlecenie dla Claude'a") : null;
    return el('li', { class: 'projekt-start' },
      el('div', { class: 'tresc-zmiany' }, el('div', { class: 'nazwa' }, p.nazwa),
        el('div', { class: 'male' }, `${RODZAJE[p.rodzaj] || p.rodzaj} · ${p.opis}`),
        p.blad ? el('div', { class: 'male notatka' }, `Edytor nie naniesie tego sam. ${p.blad}`) : null,
        p.dlaczego ? el('div', { class: 'male' }, `Dlaczego: ${p.dlaczego}`) : null,
        p.notatka ? el('div', { class: 'male notatka' }, p.notatka) : null,
        ...(p.otwiera || []).map(t => el('div', { class: 'ostrzezenie' }, 'Poluzowanie: ' + t)),
        p.zamyka && p.zamyka.length ? el('div', { class: 'male' }, `Zaostrza: ${p.zamyka.join(', ')}`) : null,
        p.opis_skilla || p.blad ? el('details', {}, el('summary', { class: 'male' }, p.opis_skilla ? 'Pokaż opis' : 'Pokaż treść'),
          el('pre', {}, p.tresc)) : null,
        przelacznik, roznica),
      el('div', { class: 'rzad' }, bezPrzejecia ? zlecenie : przejmij, pomin));
  }

  function wierszZmiany(p) {
    if (p.propozycja) return wierszPropozycji(p);
    const doCentrali = p.kierunek === 'do-centrali';
    const przycisk = (napis, co, klasa) => {
      const b = el('button', { class: klasa, onclick: () => akcja(co, p, b) }, napis);
      return b;
    };
    return el('li', { class: 'projekt-start' },
      el('div', { class: 'tresc-zmiany' }, el('div', { class: 'nazwa' }, p.nazwa),
        el('div', { class: 'male' }, `${RODZAJE[p.rodzaj] || p.rodzaj} · ${p.opis}`),
        p.roznica ? el('details', {}, el('summary', { class: 'male' }, 'Pokaż różnicę'),
          el('pre', {}, ...kolorujRoznice(p.roznica))) : null),
      el('div', { class: 'rzad' },
        // Z projektu tylko „Przejmij” (do projektu nanosi „Aktualizuj”); z projektu bez nowszych linii wzoru „Scal do wzoru”,
        // gdy scalenie przechodzi bez konfliktu, inaczej tylko „Pomiń” (scala /aktualizuj-projekt). „obie” z ~/.claude:
        // przyciski bez wyróżnienia, wybór po obejrzeniu różnicy.
        p.miejsce ? (doCentrali ? przycisk('Przejmij', 'przejmij', 'glowny') : p.scal ? przycisk('Scal do wzoru', 'scal', 'glowny') : null)
          : p.kierunek === 'obie' ? [przycisk('Przejmij', 'przejmij', ''), przycisk('Wgraj do ~/.claude', 'wgraj', '')]
            : doCentrali ? przycisk('Przejmij', 'przejmij', 'glowny') : przycisk('Wgraj do ~/.claude', 'wgraj', 'glowny'),
        przycisk('Pomiń', 'pomin', 'maly')));
  }

  // Krok ekranu „Do zrobienia”: numer w kółku, tytuł, opcjonalny przycisk w nagłówku; bez spraw krótki stan
  // „Nic do zrobienia” – karta zostaje, żeby kolejność kroków była zawsze widoczna.
  // Przycisk (i) rozwija objaśnienie kroku (teksty z makiety); rozwinięte zostają rozwinięte po odświeżeniu.
  const OBJASNIENIA = {
    'krok-przejmij': () => ['Zmiany zrobione poza centralą (skill poprawiony w sesji innego projektu, propozycja z ',
      el('code', {}, '.claude/do-centrali/'), ') trafiają do centrali i do jej gita. Najpierw to, bo inaczej krok 2 nadpisze je starą wersją z centrali. Ustawienia z ',
      el('code', {}, '.claude/do-projektu/'), ' („Wgraj do projektu”) trafiają tylko do tego projektu, nic nie idzie do centrali.'],
    'krok-wgraj': () => ['Zasady i skille ogólne z centrali kopiowane do ', el('code', {}, '~/.claude'),
      ', czyli do wszystkich Twoich sesji Claude Code. Poprzednia wersja odkładana jest do ', el('code', {}, '~/.claude/skille-poprzednie/'), '.'],
    'krok-projekty': () => [
      el('p', {}, 'Nowy wzór centrali (zasady, skille, ustawienia) trafia do projektu. '
        + 'Na koniec, bo wzór ma już zawierać to, co przejęte w kroku 1.'),
      el('p', {}, el('strong', {}, 'Ile to kosztuje')),
      el('ul', { class: 'kroki' },
        el('li', {}, 'Zmiany w plikach, których projekt nie ruszał: „Aktualizuj” nanosi je sam, z commitem – bez Claude\'a i bez tokenów.'),
        el('li', {}, 'Konflikty i ustawienia czekają na ', el('code', {}, '/aktualizuj-projekt'),
          ' w Claude Code – to już zużywa tokeny, za każdym razem podobnie dużo.')),
      el('p', {}, el('strong', {}, 'Kiedy wpisać /aktualizuj-projekt')),
      el('ul', { class: 'kroki' },
        el('li', {}, 'Drobną zmianę możesz odłożyć: kilka naraz kosztuje niewiele więcej niż jedna.'),
        el('li', {}, 'Od razu, gdy zmiana dotyczy izolacji, ustawień albo hooków (potem restart i ',
          el('code', {}, '/sprawdz-izolacje'), ') albo przeszkadza w bieżącej pracy w projekcie.'),
        el('li', {}, 'Na początku nowej sesji w projekcie, nie w środku długiej rozmowy.'))],
    'krok-poziom': () => ['Edytor porównuje poziom wpływu Claude\'a na komputer z tym, jak projekt naprawdę pracuje: '
      + 'z jego ustawień i z rozmów Claude Code z ostatnich 30 dni (czyta je tylko na tym komputerze, z ',
    el('code', {}, '~/.claude/projects'), '). „Za ciasny” – dużo pytań o zgodę albo powtarzające się blokady sandboksa; '
      + '„za luźny” – poziom daje więcej, niż projekt używa. Niezależne od kroków 1–3.'],
    'krok-podepnij': () => ['Projekt sklonowany z gita (np. na drugim komputerze) nie ma ustawień z ',
      el('code', {}, '.git/config'), ': bramka przed commitem jest wyłączona, a commit Claude\'a w sandboksie kończy się '
      + 'brakiem autora. „Podepnij” uruchamia ', el('code', {}, './podepnij-projekt'),
      ': włącza bramkę i wpisuje autora z Twojej konfiguracji gita. Przed krokami 1–3, bo to bezpieczeństwo projektu.'],
  };
  const rozwiniete = new Set();
  function objasnienie(id, tytul) {
    const tresc = el('div', { class: 'objasnienie', id: `${id}-objasnienie`, hidden: !rozwiniete.has(id) }, OBJASNIENIA[id]());
    const przycisk = el('button', {
      class: 'info', type: 'button', 'aria-expanded': String(rozwiniete.has(id)), 'aria-controls': tresc.id,
      'aria-label': `Objaśnienie: ${tytul}`, title: 'Objaśnienie',
      onclick: () => {
        const otwarte = tresc.hidden;
        tresc.hidden = !otwarte;
        przycisk.setAttribute('aria-expanded', String(otwarte));
        if (otwarte) rozwiniete.add(id); else rozwiniete.delete(id);
      },
    }, 'i');
    return [przycisk, tresc];
  }

  function krok(nr, id, tytul, sprawy, przycisk = null, pusto = 'Nic do zrobienia.') {
    const [info, tresc] = objasnienie(id, tytul);
    return el('section', { class: 'krok', 'aria-labelledby': id },
      el('div', { class: 'rzad naglowek-kroku' },
        el('div', { class: 'tytul-kroku' }, el('h2', { id }, el('span', { class: 'nr', 'aria-hidden': 'true' }, nr), tytul), info), przycisk),
      tresc,
      sprawy.length ? el('ul', { class: 'lista-projektow' }, sprawy) : el('p', { class: 'male' }, pusto));
  }
  const zmian = n => (n === 1 ? 'zmianę'
    : [2, 3, 4].includes(n % 10) && ![12, 13, 14].includes(n % 100) ? 'zmiany' : 'zmian');

  function stanProjektu(s) {
    if (!s) return 'sprawdzam…';
    if (s.stan === 'aktualny') return 'aktualny';
    if (s.stan === 'zmiany') return `centrala nowsza o ${s.liczba} ${zmian(s.liczba)}`;
    return 'wersja centrali nieznana';
  }

  // Konflikty już przygotowane dla Claude'a i nic prostego: „Aktualizuj” nic by nie zmienił.
  const doNaniesienia = s => Boolean(s && s.stan === 'zmiany' && !(s.przygotowane && !s.proste));

  function wierszProjektu(m, s) {
    const A = Edytor.aktualizacja;
    const wTyle = s && s.stan === 'zmiany';
    return el('li', { class: 'projekt-start' + (wTyle ? ' w-tyle' : '') },
      el('div', {}, el('div', { class: 'nazwa' }, m.nazwa), el('div', { class: 'male' }, stanProjektu(s)),
        s && s.przygotowane ? el('div', { class: 'zdanie-panelu' }, 'Czeka na Ciebie: otwórz projekt w Claude Code i wpisz ',
          el('code', {}, '/aktualizuj-projekt'), '.') : null),
      el('div', { class: 'rzad' },
        doNaniesienia(s) ? el('button', { class: 'glowny', onclick: e => A.aktualizuj(m, e.currentTarget) }, 'Aktualizuj') : null,
        s && s.stan !== 'aktualny' ? el('button', { class: 'maly', onclick: () => A.panel(m) }, 'Pokaż zmiany') : null));
  }

  function rysuj(kontener, { miejsca }) {
    const stany = Edytor.aktualizacja.stany();
    // Najpierw projekty w tyle, potem bez znanej wersji centrali (kolejność z listy w obu grupach); aktualne
    // widać w pasku bocznym z ✓.
    const projekty = sprawyProjektow(miejsca);
    const wTyle = projekty.filter(m => stany[m.id].stan === 'zmiany');
    const doZrobienia = wTyle.filter(m => doNaniesienia(stany[m.id]));
    const kolejne = [...wTyle, ...projekty.filter(m => !wTyle.includes(m))];
    kontener.replaceChildren(
      el('p', { class: 'male wstep-krokow' }, 'Rób od góry: każdy krok korzysta z poprzedniego.',
        pominiete ? ` Pominięte do następnej zmiany: ${pominiete}.` : null),
      ...krokPodpiecia(miejsca),
      krok(1, 'krok-przejmij', 'Przejmij do centrali', pozycje.filter(p => p.kierunek !== 'do-claude').map(wierszZmiany)),
      krok(2, 'krok-wgraj', 'Wgraj do ~/.claude', pozycje.filter(p => p.kierunek === 'do-claude').map(wierszZmiany)),
      krok(3, 'krok-projekty', 'Aktualizuj projekty', kolejne.map(m => wierszProjektu(m, stany[m.id])),
        doZrobienia.length > 1 ? el('button', { class: 'glowny', onclick: e => Edytor.aktualizacja.aktualizujWszystkie(doZrobienia, e.currentTarget) },
          `Aktualizuj wszystkie (${doZrobienia.length})`) : null),
      ...krokPoziomu(miejsca));
  }

  // Klony bez bramki i autora (podpiety === false): karta nad krokiem 1, tylko gdy jest co podpiąć.
  const niepodpiete = miejsca => miejsca.filter(m => m.podpiety === false);
  async function podepnij(m, przycisk) {
    przycisk.disabled = true;
    try {
      const w = await api('podepnij', { miejsce: m.id });
      komunikat(w.wyjscie || `${m.nazwa}: podpięty.`);
    } catch (e) {
      komunikat(e.message, true);
    }
    Edytor.odswiez();
  }
  function krokPodpiecia(miejsca) {
    const klony = niepodpiete(miejsca);
    if (!klony.length) return [];
    return [krok(ikona('uwaga'), 'krok-podepnij', 'Podepnij sklonowane projekty', klony.map(m =>
      el('li', { class: 'projekt-start w-tyle' },
        el('div', {}, el('div', { class: 'nazwa' }, m.nazwa),
          el('div', { class: 'male' }, 'bramka przed commitem wyłączona albo brak autora commitów')),
        el('div', { class: 'rzad' }, el('button', { class: 'glowny', onclick: e => podepnij(m, e.currentTarget) }, 'Podepnij')))))];
  }

  // Audyt poziomu (audyt.js): osobna karta pod krokami 1–3, z tarczą zamiast numeru, bo nie zależy od nich.
  function krokPoziomu(miejsca) {
    const A = Edytor.audyt;
    if (!A) return [];
    const s = A.stan();
    return [krok(ikona('tarcza'), 'krok-poziom', 'Dopasuj poziom projektów', A.wiersze(miejsca), null,
        s.gotowe ? 'Nic do zrobienia: poziomy pasują albo za mało rozmów do oceny.' : 'Audyt liczy się w tle…')];
  }

  // Projekty ze sprawą w kroku 3: w tyle za centralą albo bez znanej wersji centrali (do jednorazowego dopasowania).
  const sprawyProjektow = miejsca => miejsca.filter(m => !m.wzor && Edytor.aktualizacja.stany()[m.id]
    && Edytor.aktualizacja.stany()[m.id].stan !== 'aktualny');

  // Widok projektu z paska bocznego: to, co ekran „Do zrobienia” pokazuje dla tego projektu – jego wiersz
  // aktualizacji i zmiany z niego do przejęcia do centrali – oraz plakietka poziomu jak nad kolumną projektu.
  let wybrany = null;
  function rysujProjekt(kontener, { miejsca }) {
    const m = miejsca.find(x => x.id === wybrany);
    if (!m) {
      kontener.replaceChildren(el('p', { class: 'male' }, 'Nie ma takiego projektu (może usunięty z listy?).'));
      return;
    }
    const zmiany = pozycje.filter(p => p.miejsce === m.id);
    kontener.replaceChildren(...[ // replaceChildren wstawia null jako tekst „null”
      el('section', { class: 'krok', 'aria-labelledby': 'krok-projekt' },
        el('div', { class: 'rzad naglowek-kroku' }, el('h2', { id: 'krok-projekt' }, m.nazwa),
          // plakietka poziomu i obok werdykt audytu poziomu (audyt.js)
          el('div', { class: 'rzad plakietki-projektu' }, Edytor.poziom ? Edytor.poziom.plakietka(m) : null,
            Edytor.audyt ? Edytor.audyt.plakietka(m) : null)),
        el('div', { class: 'male' }, el('code', {}, m.sciezka)),
        el('ul', { class: 'lista-projektow' }, wierszProjektu(m, Edytor.aktualizacja.stany()[m.id]))),
      Edytor.audyt && Edytor.audyt.werdykt(m) ? el('section', { class: 'krok', 'aria-labelledby': 'krok-projekt-poziom' },
        el('h2', { id: 'krok-projekt-poziom' }, 'Audyt poziomu'),
        el('ul', { class: 'lista-projektow' }, Edytor.audyt.wiersz(m))) : null,
      zmiany.length ? el('section', { class: 'krok', 'aria-labelledby': 'krok-projekt-zmiany' },
        el('h2', { id: 'krok-projekt-zmiany' }, 'Do przejęcia do centrali'),
        el('ul', { class: 'lista-projektow' }, zmiany.map(wierszZmiany))) : null].filter(Boolean));
  }

  // Licznik „Do zrobienia” w pasku bocznym: tyle spraw, ile wierszy w krokach (z audytem poziomu).
  Edytor.doZrobienia = miejsca => pozycje.length + sprawyProjektow(miejsca).length + niepodpiete(miejsca).length + (Edytor.audyt ? Edytor.audyt.ile(miejsca) : 0);
  Edytor.widoki.start = { rysuj };
  Edytor.widoki.projekt = { rysuj: rysujProjekt, ustaw: ({ miejsce }) => { wybrany = miejsce; } };
})();
