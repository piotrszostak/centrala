// Panel rodzaju „skille”: pliki skilla w komórce, edycja, wyłączanie, usuwanie i kopiowanie między miejscami.
'use strict';
// Stany komórek bez własnych plików skilla w tym miejscu: nie są źródłem kopii.
const SKILLE_BEZ_PLIKOW = ['brak', 'dziala-ogolny', 'tylko-recznie', 'wylaczony-ogolny'];
const NADPISANIA = {
  off: 'Wyłączony w tym projekcie: "skillOverrides": { "%s": "off" } w .claude/settings.json albo settings.local.json.',
  'user-invocable-only': 'Tylko ręcznie: "skillOverrides": { "%s": "user-invocable-only" }; działa na /%s, Claude nie użyje go sam.',
};
Edytor.rodzaje.skille = {
  panel(kontener, { wiersz, miejsce, szczegoly, miejsca }) {
    const { el } = Edytor;
    const nazwa = wiersz.id;
    const inne = miejsca.filter(m => m.id !== miejsce.id);
    const zeSkillem = miejsca.filter(m => m.id !== miejsce.id && !SKILLE_BEZ_PLIKOW.includes(wiersz.komorki[m.id] || 'brak'));
    const ogolny = szczegoly.ogolny;
    const nadpisanie = ogolny && NADPISANIA[ogolny.nadpisanie]
      ? el('p', { class: 'male' }, NADPISANIA[ogolny.nadpisanie].replaceAll('%s', nazwa)) : null;

    const przyciskiKopii = (etykieta, lista, akcja) => lista.length ? el('div', { class: 'rzad', role: 'group', 'aria-label': etykieta },
      el('span', { class: 'male' }, etykieta), lista.map(m => el('button', {
        class: 'maly', 'aria-label': akcja(m)[0], onclick: () => Edytor.zapisz(...akcja(m)[1]),
      }, m.nazwa))) : null;

    const kopiujZ = przyciskiKopii('Kopiuj z:', zeSkillem, m => [
      `Kopiuj skill ${nazwa} z ${m.nazwa} do ${miejsce.nazwa}`, [miejsce.id, 'kopiuj', { id: nazwa, z: m.id }]]);

    // Kolumna ogólnych: rozjazd starter ↔ ~/.claude z akcjami przejęcia i przywrócenia.
    const r = miejsce.ogolne && szczegoly.rozjazd;
    const rozjazd = r ? el('div', { class: 'ostrzezenie' },
      el('div', { class: 'rzad' }, el('span', {}, (Edytor.ETYKIETY[r.stan] || [r.stan, r.stan])[1] + '.'),
        ...Edytor.akcjeRozjazdu('skille', nazwa, r.stan, `skill ${nazwa}`)),
      r.roznica ? el('details', {}, el('summary', { class: 'male' }, 'Różnice: starter → ~/.claude'),
        el('pre', {}, ...Edytor.kolorujRoznice(r.roznica))) : null) : null;
    const tylkoOdczyt = Boolean(szczegoly.tylko_odczyt);

    if (ogolny && !szczegoly.istnieje) {
      const usunKopie = el('button', {
        class: 'maly',
        onclick: () => {
          if (confirm(`Usunąć starą kopię zapasową skilla ${nazwa} z .claude/skille-wylaczone/ w ${miejsce.nazwa}? Zobaczysz jeszcze podgląd.`)) {
            Edytor.zapisz(miejsce.id, 'usun', { id: nazwa });
          }
        },
      }, 'Usuń starą kopię…');
      kontener.append(...[
        el('p', { class: 'male' }, ogolny.stan === 'wylaczony-ogolny'
          ? 'Skill ogólny z ~/.claude/skills, w tym projekcie wyłączony.'
          : 'Działa jako skill ogólny z ~/.claude/skills. Projekt nie ma własnej kopii.'),
        nadpisanie,
        ogolny.stara_kopia ? el('div', { class: 'rzad' },
          el('span', { class: 'male' }, 'Stara kopia zapasowa w .claude/skille-wylaczone/ (nie wyłącza skilla).'), usunKopie) : null,
        el('p', { class: 'male' }, 'Wyłączenie w projekcie: wpis "off" w skillOverrides w ustawieniach projektu (edytor tego nie zmienia).'),
        kopiujZ ? el('p', { class: 'male' }, 'Kopia do projektu tworzy jego własną wersję w .claude/skills/.') : null,
        kopiujZ].filter(Boolean));
      return;
    }

    if (!szczegoly.istnieje) {
      kontener.append(
        el('p', { class: 'male' }, `Tego skilla nie ma w miejscu: ${miejsce.nazwa}.`),
        kopiujZ || el('p', { class: 'male' }, 'Nie ma go też w żadnym innym miejscu.'));
      return;
    }

    const pierwotne = szczegoly.pliki;
    const robocze = { ...pierwotne };
    const sciezki = Object.keys(pierwotne).sort((a, b) => (a === 'SKILL.md' ? -1 : b === 'SKILL.md' ? 1 : a.localeCompare(b)));
    let wybrany = sciezki[0];
    if (!tylkoOdczyt) Edytor.ustawNiezapisane(() => sciezki.some(s => robocze[s] !== pierwotne[s]));

    const etykieta = el('label', { for: 'skill-tresc', class: 'male' });
    const pole = el('textarea', { id: 'skill-tresc', spellcheck: 'false', readonly: tylkoOdczyt });
    pole.addEventListener('input', () => { robocze[wybrany] = pole.value; rysujListe(); });
    const lista = el('div', { class: 'rzad pliki-skilla', role: 'group', 'aria-label': 'Pliki skilla' }, el('span', { class: 'male' }, 'Pliki:'));

    const przyciskiPlikow = Object.fromEntries(sciezki.map(s => [s, el('button', { class: 'maly', onclick: () => wybierz(s) })]));
    lista.append(...Object.values(przyciskiPlikow));

    function rysujListe() {
      for (const [s, b] of Object.entries(przyciskiPlikow)) {
        const zmieniony = robocze[s] !== pierwotne[s];
        b.setAttribute('aria-pressed', s === wybrany ? 'true' : 'false');
        b.setAttribute('aria-label', `Pokaż plik ${s}` + (zmieniony ? ' (zmieniony, niezapisany)' : ''));
        b.textContent = s + (zmieniony ? ' •' : '');
      }
    }

    function wybierz(s) {
      wybrany = s;
      etykieta.textContent = `Treść pliku ${s}`;
      pole.value = robocze[s];
      rysujListe();
    }

    const zapisz = el('button', {
      class: 'glowny', 'aria-label': `Zapisz zmiany w plikach skilla ${nazwa}`,
      onclick: () => {
        const pliki = Object.fromEntries(sciezki.filter(s => robocze[s] !== pierwotne[s]).map(s => [s, robocze[s]]));
        if (!Object.keys(pliki).length) return Edytor.komunikat('Nic nie zmieniono w plikach tego skilla.', true);
        Edytor.zapisz(miejsce.id, 'edytuj', { id: nazwa, pliki });
      },
    }, 'Zapisz…');
    // Kolumna ogólnych: zmiana idzie do startera (commit) i od razu do ~/.claude/skills (stara wersja do skille-poprzednie).
    const og = Boolean(miejsce.ogolne);
    const przelacz = szczegoly.wlaczony
      ? el('button', { onclick: () => Edytor.zapisz(miejsce.id, 'wylacz', { id: nazwa }) },
        og ? 'Wyłącz w starterze i zdejmij z ~/.claude…' : 'Wyłącz…')
      : el('button', { onclick: () => Edytor.zapisz(miejsce.id, 'wlacz', { id: nazwa }) },
        og ? 'Włącz w starterze i wgraj do ~/.claude…' : 'Włącz…');
    const usun = el('button', {
      onclick: () => {
        const pytanie = og
          ? `Usunąć skill ${nazwa} ze startera (commit) i z ~/.claude/skills? Wersja z ~/.claude trafi do ~/.claude/skille-poprzednie/. Zobaczysz jeszcze podgląd zmian.`
          : `Usunąć skill ${nazwa} z miejsca ${miejsce.nazwa}? Zobaczysz jeszcze podgląd zmian.`;
        if (confirm(pytanie)) Edytor.zapisz(miejsce.id, 'usun', { id: nazwa });
      },
    }, og ? 'Usuń ze startera i z ~/.claude…' : 'Usuń…');

    const kopiujDo = przyciskiKopii('Kopiuj do:', inne, m => [
      `Kopiuj skill ${nazwa} z ${miejsce.nazwa} do ${m.nazwa}`, [m.id, 'kopiuj', { id: nazwa, z: miejsce.id }]]);

    const opisStanu = tylkoOdczyt
      ? 'Treść z ~/.claude/skills (tylko do odczytu): przejmij skill do startera, żeby go zmieniać.'
      : miejsce.ogolne
      ? 'Skill ogólny: źródło w starterze (skrypty/globalne/skills/). Zapis robi tam commit i od razu wgrywa skill do ~/.claude/skills.'
        + (szczegoly.wlaczony ? '' : ' Wyłączony: leży w skrypty/globalne/skille-wylaczone/ i nie ma go w ~/.claude/skills.')
      : szczegoly.wlaczony ? 'Włączony.' : 'Wyłączony: leży w .claude/skille-wylaczone/ i Claude go nie widzi.';
    kontener.replaceChildren(...[
      el('p', { class: 'male' }, opisStanu),
      rozjazd,
      ogolny ? el('p', { class: 'male' }, 'Projekt ma własną kopię skilla, który jest też ogólny (~/.claude/skills). Działa ogólny: skill osobisty wygrywa z projektowym o tej samej nazwie.') : null,
      nadpisanie,
      lista,
      szczegoly.pominiete && szczegoly.pominiete.length
        ? el('p', { class: 'male' }, 'Pliki pominięte (binarne albo dowiązania): ' + szczegoly.pominiete.join(', ')) : null,
      el('div', { class: 'rzad' }, etykieta), pole,
      tylkoOdczyt ? null : el('div', { class: 'rzad' }, zapisz, przelacz, usun),
      tylkoOdczyt ? null : kopiujZ, kopiujDo].filter(Boolean));
    wybierz(wybrany);
  },
};
