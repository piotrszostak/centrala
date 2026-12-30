// Reguły stylów formularza (formularz/styles.css), których złamanie psuje układ na telefonie.
// Uruchom: node --test 'testy/**/*.test.js'
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const CSS = fs.readFileSync(path.join(__dirname, '..', '..', 'formularz', 'styles.css'), 'utf8');

// Deklaracje wszystkich reguł poza @media, których lista selektorów kończy się na podanym.
function regula(selektor) {
  const wzor = new RegExp(`(?:^|\\n)${selektor.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\s*\\{([^}]*)\\}`, 'g');
  const reguly = [...CSS.matchAll(wzor)].map(m => m[1]);
  assert.ok(reguly.length, `brak reguły ${selektor} w styles.css`);
  return reguly.join('\n');
}

test('długa nazwa projektu łamie się w nagłówku strony i w tytule startu (na telefonie wystawała)', () => {
  assert.match(regula('.naglowek strong'), /overflow-wrap:\s*anywhere/);
  assert.match(regula('h1'), /overflow-wrap:\s*anywhere/);
});

test('pole do pisania rośnie z tekstem (na telefonie dłuższy tekst przewijał się w środku dwóch linii)', () => {
  assert.match(regula('.rosnace'), /display:\s*grid/);
  assert.match(regula('.rosnace::after'), /content:\s*attr\(data-tekst\)/);
  assert.match(regula('.rosnace > textarea'), /overflow:\s*hidden/);
});
