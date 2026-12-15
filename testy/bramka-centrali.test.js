// Testy lekkiej bramki samej centrali (.githooks/pre-commit): pliki z sekretami i prywatne klucze.
// Uruchom: node --test testy/bramka-centrali.test.js
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');

const BRAMKA = path.join(__dirname, '..', '.githooks', 'pre-commit');

function git(dir, ...args) {
  const r = spawnSync('git', args, { cwd: dir, encoding: 'utf8' });
  return { status: r.status, out: (r.stdout || '') + (r.stderr || '') };
}

function noweRepo(t) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'bramka-centrali-'));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  git(dir, 'init', '-q');
  git(dir, 'config', 'user.name', 'Test Bramki');
  git(dir, 'config', 'user.email', 'bramka@example.test');
  git(dir, 'config', 'commit.gpgsign', 'false');
  const hooki = path.join(dir, '.hooki');
  fs.mkdirSync(hooki);
  fs.copyFileSync(BRAMKA, path.join(hooki, 'pre-commit'));
  fs.chmodSync(path.join(hooki, 'pre-commit'), 0o755);
  git(dir, 'config', 'core.hooksPath', hooki);
  return dir;
}

function commit(dir, nazwa, tresc) {
  const p = path.join(dir, nazwa);
  fs.mkdirSync(path.dirname(p), { recursive: true });
  fs.writeFileSync(p, tresc);
  git(dir, 'add', '--', nazwa);
  return git(dir, 'commit', '-q', '-m', 'test');
}

test('zwykły commit i przykładowy token w teście przechodzą', (t) => {
  const dir = noweRepo(t);
  const token = 'gh' + 'p_' + 'a'.repeat(36);
  const r = commit(dir, 'testy/x.test.js', `const t = '${token}';\n`);
  assert.strictEqual(r.status, 0, r.out);
});

test('plik .env zatrzymany', (t) => {
  const dir = noweRepo(t);
  const r = commit(dir, 'skrypty/.env', 'A=1\n');
  assert.notStrictEqual(r.status, 0);
  assert.match(r.out, /plik z sekretami/);
});

test('prywatny klucz w treści zatrzymany', (t) => {
  const dir = noweRepo(t);
  const r = commit(dir, 'klucz.txt', '-----BEGIN ' + 'OPENSSH PRIVATE KEY-----\nabc\n');
  assert.notStrictEqual(r.status, 0);
  assert.match(r.out, /prywatny klucz/);
});
