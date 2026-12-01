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

test('ustawienia globalne: odczyt skilli i rozmów dla sandboxa, reszta ustawień zostaje, bez dublowania', () => {
  const home = dom();
  const plik = path.join(home, '.claude', 'settings.json');
  fs.mkdirSync(path.dirname(plik), { recursive: true });
  fs.writeFileSync(plik, JSON.stringify({ attribution: { commit: '' }, sandbox: { filesystem: { allowRead: ['~/inne'] } } }));
  assert.strictEqual(uruchom(home).status, 0);
  const r = uruchom(home);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  const s = JSON.parse(fs.readFileSync(plik, 'utf8'));
  assert.deepStrictEqual(s.attribution, { commit: '' });
  assert.deepStrictEqual(s.sandbox.filesystem.allowRead, ['~/inne', '~/.claude/skills', '~/.claude/projects']);
});

test('brak ustawień globalnych: plik powstaje z samym odczytem', () => {
  const home = dom();
  assert.strictEqual(uruchom(home).status, 0);
  const s = JSON.parse(fs.readFileSync(path.join(home, '.claude', 'settings.json'), 'utf8'));
  assert.deepStrictEqual(s, { sandbox: { filesystem: { allowRead: ['~/.claude/skills', '~/.claude/projects'] } } });
});

test('dowiązanie komendy zwrotnej w ~/.local/bin, bez komunikatu przy drugim uruchomieniu', () => {
  const home = dom();
  const r1 = uruchom(home);
  assert.strictEqual(r1.status, 0, r1.stderr + r1.stdout);
  const link = path.join(home, '.local', 'bin', 'przejmij-globalne');
  assert.strictEqual(fs.readlinkSync(link), path.join(STARTER, 'przejmij-globalne'));
  assert.match(r1.stdout, /przejmij-globalne/);
  const r2 = uruchom(home);
  assert.doesNotMatch(r2.stdout, /Komenda przejmij-globalne/);
});
