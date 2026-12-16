// Spójny wygląd edytora i formularza: kolory, odstępy i zaokrąglenia tylko ze zmiennych w :root.
// Nowy element z własnym „#123456” albo „padding: 7px” rozjeżdża styl aplikacji.
// Uruchom: node --test 'testy/**/*.test.js'
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const CENTRALA = path.join(__dirname, '..');
const PLIKI = ['skrypty/edytor/strona/styl.css', 'formularz/styles.css'];

// Te same reguły, co narzędzie stylów projektów z centrali (wzor/narzedzia/style-zmienne.js).
const { deklaracje, naruszenia: miejsca } = require('../wzor/narzedzia/style-zmienne.js');
const naruszenia = (css, plik) => miejsca(css, plik).map(n => n.komunikat);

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
  assert.match(naruszenia(css, 'proba.css')[0], /^proba\.css:3: color: #abc – surowy kolor; użyj zmiennej z :root \(albo dopisz nową do skali\)$/);
});
