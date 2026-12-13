// Spójny wygląd edytora i formularza: kolory, odstępy i zaokrąglenia tylko ze zmiennych w :root.
// Nowy element z własnym „#123456” albo „padding: 7px” rozjeżdża styl aplikacji.
// Uruchom: node --test testy/
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const CENTRALA = path.join(__dirname, '..');
const PLIKI = ['skrypty/edytor/strona/styl.css', 'formularz/styles.css'];

const SUROWY_KOLOR = /#[0-9a-f]{3,8}\b|\brgba?\(/i;
const WLASCIWOSC_ODSTEPU = /^(scroll-)?(margin|padding|inset)(-|$)|^(row-|column-)?gap$|^border(-[a-z]+)*-radius$/;
const DLUGOSC = /(-?\d*\.?\d+)(px|rem)\b/g;

// Deklaracje „właściwość: wartość” z numerem linii i informacją, czy leżą w bloku :root.
function deklaracje(css) {
  const bezKomentarzy = css.replace(/\/\*[\s\S]*?\*\//g, m => m.replace(/[^\n]/g, ' '));
  const wynik = [];
  const stos = [];
  let fragment = '';
  let poczatek = 0;
  let linia = 1;
  const zamknijDeklaracje = () => {
    const tekst = fragment.trim();
    const dwukropek = tekst.indexOf(':');
    if (stos.length && dwukropek > 0 && !stos[stos.length - 1].startsWith('@')) {
      wynik.push({
        wlasciwosc: tekst.slice(0, dwukropek).trim().toLowerCase(),
        wartosc: tekst.slice(dwukropek + 1).trim(),
        linia: poczatek,
        wRoot: stos.some(s => s === ':root'),
      });
    }
    fragment = '';
  };
  for (const znak of bezKomentarzy) {
    if (znak === '{') { stos.push(fragment.trim()); fragment = ''; }
    else if (znak === '}') { zamknijDeklaracje(); stos.pop(); }
    else if (znak === ';') zamknijDeklaracje();
    else {
      if (!fragment.trim() && znak.trim()) poczatek = linia;
      fragment += znak;
    }
    if (znak === '\n') linia++;
  }
  return wynik;
}

function naruszenia(css, plik) {
  const lista = [];
  for (const d of deklaracje(css)) {
    if (d.wRoot || d.wlasciwosc.startsWith('--')) continue;
    const gdzie = `${plik}:${d.linia}: ${d.wlasciwosc}: ${d.wartosc}`;
    if (SUROWY_KOLOR.test(d.wartosc)) lista.push(`${gdzie} – surowy kolor; użyj zmiennej z :root`);
    if (WLASCIWOSC_ODSTEPU.test(d.wlasciwosc)) {
      const sztywne = [...d.wartosc.matchAll(DLUGOSC)].filter(([, liczba, jednostka]) =>
        Number(liczba) !== 0 && !(Number(liczba) === 1 && jednostka === 'px'));
      if (sztywne.length) lista.push(`${gdzie} – odstęp albo zaokrąglenie na sztywno; użyj zmiennej z :root`);
    }
  }
  return lista;
}

for (const plik of PLIKI) {
  test(`${plik}: kolory, odstępy i zaokrąglenia ze zmiennych w :root`, () => {
    const lista = naruszenia(fs.readFileSync(path.join(CENTRALA, plik), 'utf8'), plik);
    assert.ok(lista.length === 0, `\n${lista.join("\n")}`);
  });
}

test('sprawdzenie łapie surowe wartości poza :root, a przepuszcza :root, 0 i 1px', () => {
  const css = [
    ':root { --a: #fff; --odstep: 4px; }',
    '@media (prefers-color-scheme: dark) { :root { --a: #000; } }',
    '.x { color: #abc; margin: 0 1px; padding: var(--odstep); }',
    '@media (max-width: 9px) { .y { gap: 0.5rem; background: rgb(0 0 0); } }',
    '.z { inset-block-start: 2px; border-top-left-radius: 3px; top: 5px; }',
  ].join('\n');
  const znalezione = deklaracje(css).filter(d => !d.wRoot).map(d => d.wlasciwosc);
  assert.deepStrictEqual(znalezione, ['color', 'margin', 'padding', 'gap', 'background', 'inset-block-start', 'border-top-left-radius', 'top']);
  assert.deepStrictEqual(naruszenia(css, 'proba.css').map(b => b.split(' – ')[0].split(': ')[0]), [
    'proba.css:3', 'proba.css:4', 'proba.css:4', 'proba.css:5', 'proba.css:5',
  ]);
  assert.match(naruszenia(css, 'proba.css')[0], /^proba\.css:3: color: #abc – surowy kolor; użyj zmiennej z :root$/);
});
