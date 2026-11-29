// Próba bramki z /nowy-projekt (krok 6) w samym projekcie: commit z udawanym tokenem zatrzymany,
// każda komenda próby przechodzi przez blokadę gita, a po sprzątaniu projekt jest jak przed próbą.
'use strict';
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');

const WZOR = path.join(__dirname, '..', 'wzor');
const BLOKADA = path.join(WZOR, '.claude', 'hooks', 'blokada-gita.js');
const PLIK = 'bramka-proba.txt';
// Komendy dokładnie jak w skillu nowy-projekt.
const KOMENDY = [`git add ${PLIK}`, 'git commit -m "Próba bramki"', `git restore --staged ${PLIK}`, `rm ${PLIK}`];

function git(dir, ...args) {
  const r = spawnSync('git', args, { cwd: dir, encoding: 'utf8' });
  return { status: r.status, out: (r.stdout || '') + (r.stderr || '') };
}

function zablokowana(komenda, dir) {
  const env = { ...process.env, CLAUDE_PROJECT_DIR: dir };
  const r = spawnSync(process.execPath, [BLOKADA], { input: JSON.stringify({ tool_input: { command: komenda } }), env });
  const out = r.stdout.toString().trim();
  return out ? JSON.parse(out).hookSpecificOutput?.permissionDecision === 'deny' : false;
}

test('próba bramki w projekcie: token zatrzymany, blokada przepuszcza, projekt czysty po sprzątaniu', t => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'proba-bramki-'));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  fs.cpSync(path.join(WZOR, '.githooks'), path.join(dir, '.githooks'), { recursive: true });
  // Ciężkie sprawdzenie projektu nie może się uruchomić: token zatrzymuje commit wcześniej.
  const bramka = path.join(dir, '.githooks', 'pre-commit');
  fs.writeFileSync(bramka, fs.readFileSync(bramka, 'utf8').replace('SPRAWDZENIE=""', 'SPRAWDZENIE="false"'));
  git(dir, 'init', '-q', '-b', 'main');
  git(dir, 'config', 'core.hooksPath', '.githooks');
  for (const [k, v] of [['user.name', 'Test'], ['user.email', 'test@example.test'], ['commit.gpgsign', 'false']]) git(dir, 'config', k, v);
  git(dir, 'add', '-A');
  assert.strictEqual(git(dir, 'commit', '-q', '--no-verify', '-m', 'start').status, 0);

  for (const k of KOMENDY) assert.ok(!zablokowana(k, dir), `blokada gita zatrzymała: ${k}`);

  fs.writeFileSync(path.join(dir, PLIK), 'gh' + 'p_' + 'a'.repeat(36) + '\n');
  assert.strictEqual(git(dir, 'add', PLIK).status, 0);
  const r = git(dir, 'commit', '-m', 'Próba bramki');
  assert.notStrictEqual(r.status, 0);
  assert.match(r.out, /w zmianach jest token/);
  assert.strictEqual(git(dir, 'restore', '--staged', PLIK).status, 0);
  fs.rmSync(path.join(dir, PLIK));
  assert.strictEqual(git(dir, 'status', '--porcelain').out, '');
  assert.strictEqual(git(dir, 'rev-list', '--count', 'HEAD').out.trim(), '1');
});
