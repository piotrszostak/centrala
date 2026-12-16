// Reguły stylów formularza (formularz/styles.css), których złamanie psuje układ na telefonie.
// Uruchom: node --test 'testy/**/*.test.js'
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const CSS = fs.readFileSync(path.join(__dirname, '..', '..', 'formularz', 'styles.css'), 'utf8');

function regula(selektor) {
  const wzor = new RegExp(`(^|\\n)${selektor.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\s*\\{([^}]*)\\}`);
  const dopasowanie = CSS.match(wzor);
  assert.ok(dopasowanie, `brak reguły ${selektor} w styles.css`);
  return dopasowanie[2];
}

test('nagłówek karty łamie plakietkę do nowej linii (przy 320 px „Izolacja włączona (przykład)” wystawała)', () => {
  assert.match(regula('.card__header'), /flex-wrap:\s*wrap/);
});

test('pole dopisku rośnie z tekstem (na telefonie dłuższy dopisek przewijał się w środku dwóch linii)', () => {
  assert.match(regula('.answer-note__field'), /display:\s*grid/);
  assert.match(regula('.answer-note__field::after'), /content:\s*attr\(data-tekst\)/);
  assert.match(regula('.answer-note__field > textarea'), /overflow:\s*hidden/);
});
