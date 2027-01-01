// Kopie ogólnych skilli nie trafiają do .claude/skille-wylaczone/ (edytor pokazałby je jako wyłączone).
// Uruchom: node --test 'testy/**/*.test.js'
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const CENTRALA = path.join(__dirname, '..', '..');
const INSTRUKCJE = [
  'formularz/START.md',
  'wzor/.claude/skills/aktualizuj-projekt/SKILL.md',
  'wzor/.claude/skills/nowy-projekt/SKILL.md',
];

function zdania(tekst) {
  return tekst.split(/\n|\.\s/).filter(z => z.includes('skille-wylaczone'));
}

test('żadna instrukcja nie odkłada ogólnych skilli do skille-wylaczone', () => {
  for (const plik of INSTRUKCJE) {
    for (const z of zdania(fs.readFileSync(path.join(CENTRALA, plik), 'utf8'))) {
      const oOgolnych = /ogóln|~\/\.claude\/skills/.test(z);
      const dozwolone = /nigdy/.test(z) || /skillOverrides/.test(z); // zakaz albo tabela „Pomiń” (ogólny → skillOverrides)
      assert.ok(!oOgolnych || dozwolone, `${plik}: ${z.trim()}`);
    }
  }
});

test('START.md mówi, co zrobić z kopią ogólnego skilla w projekcie', () => {
  const start = fs.readFileSync(path.join(CENTRALA, 'formularz/START.md'), 'utf8');
  assert.match(start, /Kopia ogólnego skilla w `\.claude\/skills\/` projektu: treść identyczna[^\n]*usuwasz/);
  assert.match(start, /Kopii ogólnych skilli nigdy nie odkładasz do `\.claude\/skille-wylaczone\/`/);
});

test('START.md rozpoznaje pełną i krótką wersję zasad ogólnych po tekstach, które w nich są', () => {
  const czytaj = p => fs.readFileSync(path.join(CENTRALA, p), 'utf8');
  const start = czytaj('formularz/START.md');
  const pelna = czytaj('skrypty/globalne/osobiste/CLAUDE.md');
  const krotka = czytaj('skrypty/globalne/CLAUDE.md');
  for (const sekcja of ['Jak ze mną pracować', 'Praca z kodem']) {
    assert.ok(start.includes(`„${sekcja}”`), sekcja);
    assert.ok(pelna.includes(`# ${sekcja}\n`), sekcja);
    assert.ok(!krotka.includes(`# ${sekcja}\n`), sekcja);
  }
  const znak = 'Zasady pracy są w `CLAUDE.md` projektu i wygrywają z tymi';
  assert.ok(start.includes(znak) && krotka.includes(znak));
});
