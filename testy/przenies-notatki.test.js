// Testy ./przenies-notatki: HANDOVER.md z projektów do jednej paczki (z instrukcją) i z powrotem na miejsca.
'use strict';
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawnSync } = require('child_process');

const SKRYPT = path.resolve(__dirname, '..', 'przenies-notatki');

function git(dir, ...args) {
  const r = spawnSync('git', ['-C', dir, ...args], { encoding: 'utf8' });
  assert.strictEqual(r.status, 0, r.stderr);
}

// Komputer: własny HOME z ~/sandbox; projekty to repozytoria gita (notatka poza gitem, jak we wzorze).
function komputer() {
  const home = fs.mkdtempSync(path.join(os.tmpdir(), 'notatki-home-'));
  fs.mkdirSync(path.join(home, 'sandbox'));
  return home;
}
function projekt(home, nazwa, notatka) {
  const dir = path.join(home, 'sandbox', nazwa);
  fs.mkdirSync(dir, { recursive: true });
  git(dir, 'init', '-q', '-b', 'main');
  git(dir, 'config', 'user.name', 'Test');
  git(dir, 'config', 'user.email', 'test@example.com');
  fs.writeFileSync(path.join(dir, '.gitignore'), 'HANDOVER.md\n');
  git(dir, 'add', '-A');
  git(dir, 'commit', '-q', '-m', 'start');
  if (notatka !== undefined) fs.writeFileSync(path.join(dir, 'HANDOVER.md'), notatka);
  return dir;
}
function uruchom(home, ...args) {
  const env = { ...process.env, HOME: home, PROJEKTY_LISTA: path.join(home, 'brak.lista') };
  delete env.PROJEKTY_DIR;
  return spawnSync(SKRYPT, args, { encoding: 'utf8', input: '', env });
}
const zawartosc = paczka => spawnSync('tar', ['-tzf', paczka], { encoding: 'utf8' }).stdout.split('\n').filter(Boolean);
const czytaj = (paczka, plik) => spawnSync('tar', ['-xzOf', paczka, plik], { encoding: 'utf8' }).stdout;

test('spakuj: notatki projektów pod ścieżkami względem HOME i instrukcja w paczce', () => {
  const home = komputer();
  projekt(home, 'centrala', '# centrala\n');
  projekt(home, 'alfa', '# alfa\n');
  projekt(home, 'beta');
  const paczka = path.join(home, 'paczka.tar.gz');
  const r = uruchom(home, 'spakuj', paczka);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  const pliki = zawartosc(paczka);
  assert.ok(pliki.includes('PRZECZYTAJ.txt'), pliki.join(' '));
  assert.ok(pliki.includes('notatki/sandbox/alfa/HANDOVER.md'), pliki.join(' '));
  assert.ok(pliki.includes('notatki/sandbox/centrala/HANDOVER.md'), pliki.join(' '));
  assert.ok(!pliki.some(p => p.includes('beta')), pliki.join(' '));
  assert.strictEqual(czytaj(paczka, 'notatki/sandbox/alfa/HANDOVER.md'), '# alfa\n');
  const instrukcja = czytaj(paczka, 'PRZECZYTAJ.txt');
  assert.match(instrukcja, /przenies-notatki rozpakuj/);
  assert.match(instrukcja, /sandbox\/alfa/);
  assert.match(instrukcja, /GitHub/);
  assert.match(r.stdout, /alfa/);
});

test('spakuj bez ścieżki: paczka w katalogu domowym, poza repozytoriami', () => {
  const home = komputer();
  projekt(home, 'alfa', '# alfa\n');
  const r = uruchom(home, 'spakuj');
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  const paczki = fs.readdirSync(home).filter(n => /^notatki-.*\.tar\.gz$/.test(n));
  assert.strictEqual(paczki.length, 1, fs.readdirSync(home).join(' '));
});

test('spakuj ostrzega o niezacommitowanych zmianach', () => {
  const home = komputer();
  const alfa = projekt(home, 'alfa', '# alfa\n');
  fs.writeFileSync(path.join(alfa, 'kod.js'), 'x\n');
  const r = uruchom(home, 'spakuj', path.join(home, 'p.tar.gz'));
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.match(r.stdout, /alfa.*niezacommitowane/);
});

test('spakuj bez żadnej notatki: błąd, paczki nie ma', () => {
  const home = komputer();
  projekt(home, 'alfa');
  const paczka = path.join(home, 'p.tar.gz');
  const r = uruchom(home, 'spakuj', paczka);
  assert.notStrictEqual(r.status, 0);
  assert.ok(!fs.existsSync(paczka));
});

test('rozpakuj na drugim komputerze: notatki na miejsca, brakujący projekt pominięty, stara notatka odłożona', () => {
  const pierwszy = komputer();
  projekt(pierwszy, 'alfa', '# alfa nowa\n');
  projekt(pierwszy, 'beta', '# beta\n');
  projekt(pierwszy, 'gamma', '# gamma\n');
  const paczka = path.join(pierwszy, 'p.tar.gz');
  assert.strictEqual(uruchom(pierwszy, 'spakuj', paczka).status, 0);

  const drugi = komputer();
  const alfa = projekt(drugi, 'alfa', '# alfa stara\n');
  const beta = projekt(drugi, 'beta');
  const r = uruchom(drugi, 'rozpakuj', paczka);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.strictEqual(fs.readFileSync(path.join(alfa, 'HANDOVER.md'), 'utf8'), '# alfa nowa\n');
  assert.strictEqual(fs.readFileSync(path.join(beta, 'HANDOVER.md'), 'utf8'), '# beta\n');
  assert.ok(!fs.existsSync(path.join(drugi, 'sandbox', 'gamma')));
  assert.match(r.stdout, /gamma/);
  const odlozone = path.join(drugi, 'notatki-poprzednie');
  const znalezione = spawnSync('find', [odlozone, '-name', 'HANDOVER.md'], { encoding: 'utf8' }).stdout.trim().split('\n');
  assert.strictEqual(znalezione.length, 1, znalezione.join(' '));
  assert.strictEqual(fs.readFileSync(znalezione[0], 'utf8'), '# alfa stara\n');
  // projekt nie dostaje nowych plików w gicie (notatka jest w .gitignore)
  assert.strictEqual(spawnSync('git', ['-C', alfa, 'status', '--porcelain'], { encoding: 'utf8' }).stdout, '');
});

test('rozpakuj tej samej paczki drugi raz niczego nie odkłada', () => {
  const home = komputer();
  projekt(home, 'alfa', '# alfa\n');
  const paczka = path.join(home, 'p.tar.gz');
  assert.strictEqual(uruchom(home, 'spakuj', paczka).status, 0);
  const r = uruchom(home, 'rozpakuj', paczka);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.ok(!fs.existsSync(path.join(home, 'notatki-poprzednie')));
});

test('rozpakuj odrzuca paczkę ze ścieżką wychodzącą poza katalog domowy', () => {
  const home = komputer();
  projekt(home, 'alfa');
  const zrodlo = fs.mkdtempSync(path.join(os.tmpdir(), 'zla-paczka-'));
  fs.mkdirSync(path.join(zrodlo, 'notatki', 'sandbox', 'alfa'), { recursive: true });
  fs.writeFileSync(path.join(zrodlo, 'notatki', 'sandbox', 'alfa', 'HANDOVER.md'), 'x\n');
  fs.writeFileSync(path.join(zrodlo, 'PRZECZYTAJ.txt'), 'x\n');
  const paczka = path.join(zrodlo, 'zla.tar.gz');
  const t = spawnSync('tar', ['-czf', paczka, '-C', zrodlo, 'PRZECZYTAJ.txt', 'notatki/sandbox/alfa/HANDOVER.md',
    '--transform', 's,notatki/sandbox/alfa,notatki/../../alfa,'], { encoding: 'utf8' });
  assert.strictEqual(t.status, 0, t.stderr);
  const r = uruchom(home, 'rozpakuj', paczka);
  assert.notStrictEqual(r.status, 0);
  assert.ok(!fs.existsSync(path.join(home, 'sandbox', 'alfa', 'HANDOVER.md')));
});

test('złe wywołanie: błąd z opisem użycia', () => {
  const home = komputer();
  for (const args of [[], ['inne'], ['rozpakuj'], ['rozpakuj', path.join(home, 'nie-ma.tar.gz')]]) {
    const r = uruchom(home, ...args);
    assert.notStrictEqual(r.status, 0, args.join(' '));
    assert.match(r.stderr, /Użycie|nie ma|Błąd/, args.join(' '));
  }
});
