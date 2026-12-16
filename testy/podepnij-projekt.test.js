// Testy ./podepnij-projekt na klonach próbnych repozytoriów w folderze tymczasowym.
'use strict';
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawnSync } = require('child_process');

const CENTRALA = path.resolve(__dirname, '..');
const SKRYPT = path.join(CENTRALA, 'podepnij-projekt');

function git(dir, ...args) {
  const r = spawnSync('git', ['-C', dir, ...args], { encoding: 'utf8', env: srodowisko() });
  assert.strictEqual(r.status, 0, r.stderr);
  return r.stdout.trim();
}
const lokalnie = (dir, klucz) =>
  spawnSync('git', ['-C', dir, 'config', '--local', '--get', klucz], { encoding: 'utf8' }).stdout.trim();

// Autor commitów z własnego pliku konfiguracji (pułapka z CLAUDE.md centrali), bez ~/.gitconfig.
function konfiguracja(autor = true) {
  const plik = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'gitconfig-')), 'config');
  fs.writeFileSync(plik, autor ? '[user]\n\tname = Ktoś Drugi\n\temail = drugi@example.com\n' : '');
  return plik;
}
let GLOBALNA = konfiguracja();
const srodowisko = (env = {}) => ({ ...process.env, GIT_CONFIG_GLOBAL: GLOBALNA, GIT_CONFIG_NOSYSTEM: '1', ...env });

// Projekt z centrali na „pierwszym komputerze”, sklonowany na „drugi” (klon nie ma .git/config źródła).
function klon(pliki = { '.claude/centrala-wersja': 'abc\n', '.githooks/pre-commit': '#!/bin/sh\nexit 0\n' }) {
  const zrodlo = fs.mkdtempSync(path.join(os.tmpdir(), 'podepnij-zrodlo-'));
  git(zrodlo, 'init', '-q', '-b', 'main');
  git(zrodlo, 'config', 'user.name', 'Test');
  git(zrodlo, 'config', 'user.email', 'test@example.com');
  for (const [nazwa, tresc] of Object.entries({ 'README.md': 'x\n', ...pliki })) {
    fs.mkdirSync(path.dirname(path.join(zrodlo, nazwa)), { recursive: true });
    fs.writeFileSync(path.join(zrodlo, nazwa), tresc, { mode: 0o755 });
  }
  git(zrodlo, 'add', '-A');
  git(zrodlo, 'commit', '-q', '-m', 'start');
  const cel = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'podepnij-drugi-')), 'projekt');
  const r = spawnSync('git', ['clone', '-q', zrodlo, cel], { encoding: 'utf8', env: srodowisko() });
  assert.strictEqual(r.status, 0, r.stderr);
  return cel;
}

function uruchom(dir, env = {}) {
  const lista = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'lista-')), 'projekty.lista');
  const r = spawnSync(SKRYPT, [dir], { encoding: 'utf8', input: '',
    env: srodowisko({ PROJEKTY_LISTA: lista, ...env }) });
  r.lista = fs.existsSync(lista) ? fs.readFileSync(lista, 'utf8') : '';
  r.plikListy = lista;
  return r;
}

test('klon projektu z centrali dostaje bramkę, autora i wpis na liście', () => {
  const dir = klon();
  assert.strictEqual(lokalnie(dir, 'core.hooksPath'), '');
  const r = uruchom(dir);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.strictEqual(lokalnie(dir, 'core.hooksPath'), '.githooks');
  assert.strictEqual(lokalnie(dir, 'user.name'), 'Ktoś Drugi');
  assert.strictEqual(lokalnie(dir, 'user.email'), 'drugi@example.com');
  assert.ok(r.lista.split('\n').includes(fs.realpathSync(dir)), r.lista);
  assert.match(r.stdout, /bramka/i);
});

test('drugie uruchomienie niczego nie zmienia i nie dubluje wpisu na liście', () => {
  const dir = klon();
  const lista = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'lista-')), 'projekty.lista');
  const env = srodowisko({ PROJEKTY_LISTA: lista });
  assert.strictEqual(spawnSync(SKRYPT, [dir], { encoding: 'utf8', env }).status, 0);
  const r = spawnSync(SKRYPT, [dir], { encoding: 'utf8', env });
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.match(r.stdout, /już podpięty/i);
  const wpisy = fs.readFileSync(lista, 'utf8').split('\n').filter(l => l === fs.realpathSync(dir));
  assert.strictEqual(wpisy.length, 1);
});

test('projekt sprzed zmiany nazwy (starter-wersja) też się podpina', () => {
  const dir = klon({ '.claude/starter-wersja': 'abc\n', '.githooks/pre-commit': '#!/bin/sh\nexit 0\n' });
  const r = uruchom(dir);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.strictEqual(lokalnie(dir, 'core.hooksPath'), '.githooks');
});

test('folder spoza centrali: błąd z podpowiedzią zaloz-projekt, nic nie zmienione', () => {
  const dir = klon({ 'kod.js': 'x\n' });
  const r = uruchom(dir);
  assert.notStrictEqual(r.status, 0);
  assert.match(r.stderr, /zaloz-projekt/);
  assert.strictEqual(lokalnie(dir, 'core.hooksPath'), '');
  assert.strictEqual(lokalnie(dir, 'user.name'), '');
  assert.strictEqual(r.lista, '');
});

test('folder bez gita i nieistniejący: błąd', () => {
  const pusty = fs.mkdtempSync(path.join(os.tmpdir(), 'podepnij-bez-gita-'));
  assert.notStrictEqual(uruchom(pusty).status, 0);
  assert.notStrictEqual(uruchom(path.join(pusty, 'nie-ma')).status, 0);
  assert.notStrictEqual(spawnSync(SKRYPT, [], { encoding: 'utf8' }).status, 0);
});

test('własne hooki projektu zostają, z uwagą', () => {
  const dir = klon();
  git(dir, 'config', 'core.hooksPath', 'moje-hooki');
  const r = uruchom(dir);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.strictEqual(lokalnie(dir, 'core.hooksPath'), 'moje-hooki');
  assert.match(r.stdout, /moje-hooki/);
});

test('brak bramki w projekcie: hooki nie są włączane, podpowiedź zabezpiecz-projekt', () => {
  const dir = klon({ '.claude/centrala-wersja': 'abc\n' });
  const r = uruchom(dir);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.strictEqual(lokalnie(dir, 'core.hooksPath'), '');
  assert.match(r.stdout, /zabezpiecz-projekt/);
});

test('brak autora także globalnie: bramka włączona, kod 1 z komendą do ustawienia', () => {
  const dir = klon();
  const poprzednia = GLOBALNA;
  GLOBALNA = konfiguracja(false);
  try {
    const r = uruchom(dir, { GIT_CONFIG_GLOBAL: GLOBALNA });
    assert.strictEqual(r.status, 1, r.stderr + r.stdout);
    assert.strictEqual(lokalnie(dir, 'core.hooksPath'), '.githooks');
    assert.match(r.stdout + r.stderr, /config user\.name/);
  } finally {
    GLOBALNA = poprzednia;
  }
});
