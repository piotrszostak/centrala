// Testy ./zabezpiecz-projekt na próbnych repozytoriach w folderze tymczasowym.
'use strict';
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawnSync } = require('child_process');

const STARTER = path.resolve(__dirname, '..');
const SKRYPT = path.join(STARTER, 'zabezpiecz-projekt');

function git(dir, ...args) {
  const r = spawnSync('git', ['-C', dir, ...args], { encoding: 'utf8' });
  assert.strictEqual(r.status, 0, r.stderr);
  return r.stdout;
}

function projekt(pliki = {}) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'zabezpiecz-'));
  git(dir, 'init', '-q', '-b', 'main');
  git(dir, 'config', 'user.name', 'Test');
  git(dir, 'config', 'user.email', 'test@example.com');
  for (const [nazwa, tresc] of Object.entries({ 'README.md': 'x\n', ...pliki })) {
    fs.mkdirSync(path.dirname(path.join(dir, nazwa)), { recursive: true });
    fs.writeFileSync(path.join(dir, nazwa), tresc);
  }
  git(dir, 'add', '-A');
  git(dir, 'commit', '-q', '-m', 'start');
  return dir;
}

function uruchom(dir) {
  return spawnSync(SKRYPT, [dir], { encoding: 'utf8' });
}

// Skille globalne i zapisy rozmów (dla /post-mortem) czytane z ~/.claude.
const SKILLE_I_ROZMOWY = ['~/.claude/skills', '~/.claude/projects'];
// Domyślne wyjątki od sandboxa ze wzoru (scalanie i sprzątanie gałęzi roboczych, telefon przez adb).
const DOMYSLNE_WYJATKI = ['git merge *', 'git worktree remove *', 'git worktree prune', 'git config --remove-section *', 'adb *'];
const ustawienia = dir => JSON.parse(fs.readFileSync(path.join(dir, '.claude', 'settings.json'), 'utf8'));

test('pusty projekt dostaje pełną warstwę uprawnień', () => {
  const dir = projekt();
  const r = uruchom(dir);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  const s = ustawienia(dir);
  assert.strictEqual(s.permissions.blockReadsOutsideWorkingDirectories, true);
  assert.strictEqual(s.permissions.blockWritesOutsideWorkingDirectories, true);
  assert.ok(s.permissions.deny.includes('mcp__terminal__*'));
  assert.strictEqual(s.permissions.disableBypassPermissionsMode, 'disable');
  assert.strictEqual(s.sandbox.enabled, true);
  assert.strictEqual(s.sandbox.allowUnsandboxedCommands, false);
  assert.ok(s.sandbox.network.allowedDomains.includes('registry.npmjs.org'));
  assert.ok(s.sandbox.filesystem.denyWrite.includes('./.githooks'));
  assert.ok(JSON.stringify(s.hooks).includes('blokada-gita.js'));
  assert.deepStrictEqual(s.sandbox.excludedCommands, DOMYSLNE_WYJATKI, 'tylko domyślne wyjątki od sandboxa');
  assert.deepStrictEqual(s.sandbox.filesystem.allowRead, ['.', ...SKILLE_I_ROZMOWY]);
  assert.ok(s.permissions.deny.includes('Read(~/.claude/backups/**)'), 'dane konta w ~/.claude zablokowane');
  assert.ok(!JSON.stringify(s.permissions.ask).includes('post-mortem'));
  assert.ok(!fs.existsSync(path.join(dir, '.claude/skills/post-mortem')), '/post-mortem jest w ~/.claude, nie w projekcie');
  assert.match(fs.readFileSync(path.join(dir, '.gitignore'), 'utf8'), /^\.post-mortem\/$/m);
  assert.ok(fs.existsSync(path.join(dir, '.claude', 'hooks', 'blokada-gita.js')));
  assert.ok(fs.existsSync(path.join(dir, '.claude', 'skills', 'sprawdz-izolacje', 'SKILL.md')));
  assert.ok(fs.statSync(path.join(dir, '.githooks', 'pre-commit')).mode & 0o100);
  assert.strictEqual(git(dir, 'config', '--get', 'core.hooksPath').trim(), '.githooks');
  assert.match(fs.readFileSync(path.join(dir, '.gitignore'), 'utf8'), /^\.claude\/settings\.local\.json$/m);
});

test('istniejące ustawienia: zostają, poluzowania usunięte, kopia obok', () => {
  const stare = {
    model: 'opus',
    permissions: {
      allow: ['Bash(npm test)'],
      deny: ['Read(./.env)'],
      defaultMode: 'bypassPermissions',
    },
    enableAllProjectMcpServers: true,
    sandbox: {
      enabled: false,
      allowUnsandboxedCommands: true,
      excludedCommands: ['docker *'],
      filesystem: { allowRead: ['~/.ssh', './dane', './x/../../', '$HOME/a'], allowWrite: ['/tmp/x'] },
      network: { allowedDomains: ['*', 'example.com'] },
    },
    hooks: { PostToolUse: [{ matcher: 'Edit', hooks: [{ type: 'command', command: 'echo ok' }] }] },
  };
  const dir = projekt({ '.claude/settings.json': JSON.stringify(stare, null, 2) });
  const r = uruchom(dir);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  const s = ustawienia(dir);
  assert.strictEqual(s.model, 'opus');
  assert.deepStrictEqual(s.permissions.allow, ['Bash(npm test)']);
  assert.ok(s.permissions.deny.includes('Read(./.env)'));
  assert.ok(s.permissions.deny.includes('mcp__claude-in-chrome__*'));
  assert.ok(!('defaultMode' in s.permissions));
  assert.ok(!('enableAllProjectMcpServers' in s));
  assert.strictEqual(s.sandbox.enabled, true);
  assert.strictEqual(s.sandbox.allowUnsandboxedCommands, false);
  assert.deepStrictEqual(s.sandbox.excludedCommands, DOMYSLNE_WYJATKI);
  assert.deepStrictEqual(s.sandbox.filesystem.allowRead, ['.', ...SKILLE_I_ROZMOWY, './dane']);
  assert.ok(!('allowWrite' in s.sandbox.filesystem));
  assert.ok(!s.sandbox.network.allowedDomains.includes('*'));
  assert.ok(s.sandbox.network.allowedDomains.includes('example.com'));
  assert.ok(s.hooks.PostToolUse, 'cudze hooki zostają');
  assert.ok(JSON.stringify(s.hooks.PreToolUse).includes('blokada-gita.js'));
  const kopia = path.join(dir, '.claude', 'settings.json.przed-zabezpieczeniem');
  assert.deepStrictEqual(JSON.parse(fs.readFileSync(kopia, 'utf8')), stare);
  for (const slowo of ['./x/../../', '$HOME/a', 'defaultMode', 'enableAllProjectMcpServers', 'docker *', '~/.ssh', '/tmp/x', '"*"'])
    assert.ok(r.stdout.includes(slowo), `raport wymienia usunięte: ${slowo}\n${r.stdout}`);
});

test('drugie uruchomienie niczego nie dubluje', () => {
  const dir = projekt();
  assert.strictEqual(uruchom(dir).status, 0);
  git(dir, 'add', '-A');
  git(dir, 'commit', '-q', '-m', 'zabezpieczenie');
  const przed = fs.readFileSync(path.join(dir, '.claude', 'settings.json'), 'utf8');
  const r = uruchom(dir);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.strictEqual(fs.readFileSync(path.join(dir, '.claude', 'settings.json'), 'utf8'), przed);
  assert.strictEqual(git(dir, 'status', '--porcelain'), '');
  assert.doesNotMatch(r.stdout, /allowRead/, 'ścieżki wzoru nie są zgłaszane jako usunięte');
});

test('własna bramka projektu zostaje, a jej folder jest chroniony', () => {
  const dir = projekt({ '.husky/pre-commit': 'npm test\n' });
  git(dir, 'config', 'core.hooksPath', '.husky');
  const r = uruchom(dir);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.strictEqual(fs.readFileSync(path.join(dir, '.husky', 'pre-commit'), 'utf8'), 'npm test\n');
  assert.ok(!fs.existsSync(path.join(dir, '.githooks')));
  assert.strictEqual(git(dir, 'config', '--get', 'core.hooksPath').trim(), '.husky');
  assert.ok(ustawienia(dir).sandbox.filesystem.denyWrite.includes('./.husky'));
  assert.match(r.stdout, /\.husky/);
});

test('stary post-mortem w projekcie: jego wyjątek od sandboxa znika, raport wskazuje ~/.claude', () => {
  const dir = projekt({
    '.claude/skills/post-mortem/scripts/session_digest.py': 'print(1)\n',
    '.claude/settings.json': JSON.stringify({ sandbox: { excludedCommands: ['python3 -I .claude/skills/post-mortem/scripts/session_digest.py *'] } }),
  });
  const r = uruchom(dir);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.deepStrictEqual(ustawienia(dir).sandbox.excludedCommands, DOMYSLNE_WYJATKI);
  assert.match(r.stdout, /session_digest/);
  assert.match(r.stdout, /~\/\.claude\/skills/);
});

test('projekt z kontenerem: wyjątki ./zbuduj i git commit zostają, inne znikają', () => {
  const stare = { sandbox: { excludedCommands: ['./zbuduj *', 'git commit *', 'docker *'] } };
  const dir = projekt({ zbuduj: '#!/bin/sh\n', '.claude/settings.json': JSON.stringify(stare) });
  const r = uruchom(dir);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  const s = ustawienia(dir);
  assert.deepStrictEqual(s.sandbox.excludedCommands, ['./zbuduj *', 'git commit *', ...DOMYSLNE_WYJATKI]);
  assert.ok(s.sandbox.filesystem.denyWrite.includes('./zbuduj'));
  assert.match(r.stdout, /docker \*/);
  assert.doesNotMatch(r.stdout, /wyjątek od sandboxa: \.\/zbuduj/);
});

test('bez zbuduj wyjątki kontenera znikają', () => {
  const dir = projekt({ '.claude/settings.json': JSON.stringify({ sandbox: { excludedCommands: ['./zbuduj *', 'git commit *'] } }) });
  assert.strictEqual(uruchom(dir).status, 0);
  assert.deepStrictEqual(ustawienia(dir).sandbox.excludedCommands, DOMYSLNE_WYJATKI);
});

test('domyślne wyjątki nie dublują się przy ponownym uruchomieniu i nie trafiają do raportu', () => {
  const dir = projekt({ '.claude/settings.json': JSON.stringify({ sandbox: { excludedCommands: ['adb *', 'git merge *'] } }) });
  const r = uruchom(dir);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.deepStrictEqual(ustawienia(dir).sandbox.excludedCommands, ['adb *', 'git merge *', 'git worktree remove *', 'git worktree prune', 'git config --remove-section *']);
  assert.doesNotMatch(r.stdout, /wyjątek od sandboxa/);
});

test('odmowy: bez gita, z niezacommitowanymi zmianami, katalog domowy', () => {
  const bezGita = fs.mkdtempSync(path.join(os.tmpdir(), 'zabezpiecz-'));
  let r = uruchom(bezGita);
  assert.notStrictEqual(r.status, 0);
  assert.match(r.stderr, /nie ma gita/);

  const brudny = projekt();
  fs.writeFileSync(path.join(brudny, 'nowy.txt'), 'x');
  r = uruchom(brudny);
  assert.notStrictEqual(r.status, 0);
  assert.match(r.stderr, /niezacommitowane/);
  assert.ok(!fs.existsSync(path.join(brudny, '.claude')));

  r = uruchom(os.homedir());
  assert.notStrictEqual(r.status, 0);
  assert.match(r.stderr, /katalog domowy/);
});

test('zepsuty JSON ustawień: odmowa bez zmian', () => {
  const dir = projekt({ '.claude/settings.json': '{ "permissions": ' });
  const r = uruchom(dir);
  assert.notStrictEqual(r.status, 0);
  assert.strictEqual(git(dir, 'status', '--porcelain'), '');
});
