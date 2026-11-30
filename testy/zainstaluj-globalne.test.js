// Testy ./zainstaluj-globalne na próbnym katalogu domowym w folderze tymczasowym.
'use strict';
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawnSync } = require('child_process');

const STARTER = path.resolve(__dirname, '..');
const SKRYPT = path.join(STARTER, 'zainstaluj-globalne');
const ZRODLO = path.join(STARTER, 'skrypty', 'globalne', 'skills');

function dom() {
  return fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), 'globalne-')));
}

function uruchom(home) {
  return spawnSync(SKRYPT, [], { encoding: 'utf8', env: { ...process.env, HOME: home } });
}

const skille = () => fs.readdirSync(ZRODLO).sort();

test('pusty katalog domowy dostaje wszystkie skille globalne', () => {
  const home = dom();
  const r = uruchom(home);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  const cel = path.join(home, '.claude', 'skills');
  assert.deepStrictEqual(fs.readdirSync(cel).sort(), skille());
  assert.strictEqual(fs.readFileSync(path.join(cel, 'post-mortem', 'scripts', 'session_digest.py'), 'utf8'),
    fs.readFileSync(path.join(ZRODLO, 'post-mortem', 'scripts', 'session_digest.py'), 'utf8'));
  assert.ok(!fs.existsSync(path.join(cel, 'post-mortem', 'scripts', '__pycache__')));
});

test('drugie uruchomienie niczego nie zmienia ani nie odkłada', () => {
  const home = dom();
  assert.strictEqual(uruchom(home).status, 0);
  const r = uruchom(home);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.ok(!fs.existsSync(path.join(home, '.claude', 'skille-poprzednie')));
  assert.match(r.stdout, /bez zmian/);
});

test('zmieniony skill: stara wersja odłożona, nowa ze startera; cudze skille zostają', () => {
  const home = dom();
  const cel = path.join(home, '.claude', 'skills');
  fs.mkdirSync(path.join(cel, 'wypytaj'), { recursive: true });
  fs.writeFileSync(path.join(cel, 'wypytaj', 'SKILL.md'), 'moja wersja\n');
  fs.mkdirSync(path.join(cel, 'moj-wlasny'), { recursive: true });
  fs.writeFileSync(path.join(cel, 'moj-wlasny', 'SKILL.md'), 'cudzy\n');
  const r = uruchom(home);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.strictEqual(fs.readFileSync(path.join(cel, 'wypytaj', 'SKILL.md'), 'utf8'),
    fs.readFileSync(path.join(ZRODLO, 'wypytaj', 'SKILL.md'), 'utf8'));
  assert.strictEqual(fs.readFileSync(path.join(cel, 'moj-wlasny', 'SKILL.md'), 'utf8'), 'cudzy\n');
  const odlozone = path.join(home, '.claude', 'skille-poprzednie');
  const [folder] = fs.readdirSync(odlozone);
  assert.strictEqual(fs.readFileSync(path.join(odlozone, folder, 'wypytaj', 'SKILL.md'), 'utf8'), 'moja wersja\n');
  assert.match(r.stdout, /wypytaj/);
  assert.match(r.stdout, /skille-poprzednie/);
});
