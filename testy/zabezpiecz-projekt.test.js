// Testy ./zabezpiecz-projekt na próbnych repozytoriach w folderze tymczasowym.
'use strict';
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawnSync } = require('child_process');

const CENTRALA = path.resolve(__dirname, '..');
const SKRYPT = path.join(CENTRALA, 'zabezpiecz-projekt');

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

// Atrapy plików kontenera (przygotowuje je osobna część centrali, skrypty/kontener/).
const KONTENER = fs.mkdtempSync(path.join(os.tmpdir(), 'kontener-'));
fs.writeFileSync(path.join(KONTENER, 'claude-w-kontenerze'), '#!/bin/sh\necho atrapa\n');
fs.writeFileSync(path.join(KONTENER, 'Containerfile'), 'FROM atrapa\n');

// Domyślnie poziom 1 (izolacja), jak dawne zachowanie skryptu; inne poziomy przez flagi.
function uruchom(dir, flagi = ['--poziom', 'izolacja'], env = {}) {
  return spawnSync(SKRYPT, [dir, ...flagi], { encoding: 'utf8', input: '',
    env: { ...process.env, CENTRALA_KONTENER: KONTENER, ...env } });
}
const zacommituj = dir => { git(dir, 'add', '-A'); git(dir, 'commit', '-q', '-m', 'krok'); };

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
  assert.match(fs.readFileSync(path.join(dir, '.gitignore'), 'utf8'), /^\.izolacja-wynik\.md$/m, 'raport /sprawdz-izolacje poza gitem');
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
  assert.ok(r.stdout.includes('(poprzednie w .claude/settings.json.przed-zabezpieczeniem)'), 'w terminalu wynik wskazuje kopię');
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

// Ustawienia projektu po izolacji z własnymi dodatkami: env, hook projektu, własny zakaz i domena.
function projektZIzolacja() {
  const dir = projekt({ '.claude/settings.json': JSON.stringify({
    env: { FOO: '1' },
    permissions: { deny: ['Read(./.env)'], allow: ['Bash(npm test)'] },
    hooks: { PostToolUse: [{ matcher: 'Edit', hooks: [{ type: 'command', command: 'echo ok' }] }] },
  }) });
  assert.strictEqual(uruchom(dir).status, 0);
  zacommituj(dir);
  return dir;
}

test('izolacja: okno zgody tylko dla sesji poza projektem, nie dla zwykłej karty i odczytu ustawień sesji', () => {
  const { ask } = ustawienia(projektZIzolacja()).permissions;
  const START = 'mcp__ccd_session__start_session';
  for (const pole of ['cwd:*', 'target:cloud', 'target:ssh', 'host:*', 'preset:*', 'environment:*', 'repository:*'])
    assert.ok(ask.includes(`${START}(${pole})`), pole);
  assert.ok(!ask.includes(START));
  assert.ok(!ask.includes('mcp__ccd_session_mgmt__get_session'));
  for (const nazwa of ['SendMessage', 'mcp__ccd_session__move_to_cloud', 'mcp__ccd_session_mgmt__delete_session'])
    assert.ok(ask.includes(nazwa), nazwa);
});

test('poziom 2 (pytania) po izolacji: sandbox i wpisy izolacji znikają, własne dodatki, blokada gita i bramka zostają', () => {
  const dir = projektZIzolacja();
  const r = uruchom(dir, ['--poziom', 'pytania']);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  const s = ustawienia(dir);
  assert.strictEqual(s.sandbox, undefined);
  assert.ok(!('blockReadsOutsideWorkingDirectories' in s.permissions));
  assert.ok(!('blockWritesOutsideWorkingDirectories' in s.permissions));
  assert.ok(!('disableBypassPermissionsMode' in s.permissions));
  assert.deepStrictEqual(s.permissions.deny, ['Read(./.env)'], 'zostaje tylko własny zakaz projektu');
  assert.deepStrictEqual(s.permissions.allow, ['Bash(npm test)']);
  assert.ok(!s.permissions.ask.includes('mcp__scheduled-tasks__*'));
  assert.ok(s.permissions.ask.includes('Edit(/.githooks/**)'));
  assert.strictEqual(s.permissions.defaultMode, 'default');
  assert.deepStrictEqual(s.env, { FOO: '1' });
  assert.ok(s.hooks.PostToolUse, 'hook projektu zostaje');
  assert.ok(JSON.stringify(s.hooks.PreToolUse).includes('blokada-gita.js'));
  assert.strictEqual(git(dir, 'config', '--get', 'core.hooksPath').trim(), '.githooks');
  assert.ok(fs.existsSync(path.join(dir, '.githooks', 'pre-commit')));
  assert.ok(fs.existsSync(path.join(dir, '.claude', 'settings.json.przed-zabezpieczeniem')), 'stary plik obok');
  assert.match(r.stdout, /2\. Projekt i pytania/);
  assert.match(r.stdout, /sekcja sandbox/);
  assert.doesNotMatch(r.stdout, /sprawdz-izolacje/);
  zacommituj(dir);
  const drugi = uruchom(dir, ['--poziom', '2']);
  assert.strictEqual(drugi.status, 0, drugi.stderr);
  assert.match(drugi.stdout, /już aktualne/);
  assert.strictEqual(git(dir, 'status', '--porcelain'), '');
});

test('pytania bez ustawień w projekcie: plik poziomu 2 i bez /sprawdz-izolacje', () => {
  const dir = projekt();
  const r = uruchom(dir, ['--bez-izolacji']);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  const wzor2 = JSON.parse(fs.readFileSync(path.join(CENTRALA, 'skrypty', 'ustawienia-bez-izolacji.json'), 'utf8'));
  assert.deepStrictEqual(ustawienia(dir), wzor2);
  assert.ok(!fs.existsSync(path.join(dir, '.claude', 'skills', 'sprawdz-izolacje')));
  assert.ok(fs.existsSync(path.join(dir, '.claude', 'hooks', 'blokada-gita.js')));
});

test('własne hooki gita przy poziomie 2: zmiana ich plików wymaga zgody', () => {
  const dir = projekt({ '.husky/pre-commit': 'npm test\n' });
  git(dir, 'config', 'core.hooksPath', '.husky');
  const r = uruchom(dir, ['--poziom', 'pytania']);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.ok(ustawienia(dir).permissions.ask.includes('Edit(/.husky/**)'));
  assert.ok(!fs.existsSync(path.join(dir, '.githooks')));
});

test('poziom 3 (swobodnie): bez trybu startowego i bez disableAutoMode, potem z powrotem izolacja', () => {
  const dir = projekt({ '.claude/settings.json': JSON.stringify({ permissions: { defaultMode: 'default', disableAutoMode: 'disable' } }) });
  const r = uruchom(dir, ['--poziom', '3']);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  const s = ustawienia(dir);
  assert.ok(!('defaultMode' in s.permissions));
  assert.ok(!('disableAutoMode' in s.permissions));
  assert.strictEqual(s.sandbox, undefined);
  assert.ok(JSON.stringify(s.hooks.PreToolUse).includes('blokada-gita.js'));
  assert.match(r.stdout, /disableAutoMode/);
  assert.match(r.stdout, /--permission-mode auto/);
  zacommituj(dir);
  const iz = uruchom(dir, ['--poziom', '1']);
  assert.strictEqual(iz.status, 0, iz.stderr + iz.stdout);
  assert.strictEqual(ustawienia(dir).sandbox.enabled, true);
  assert.strictEqual(ustawienia(dir).permissions.blockWritesOutsideWorkingDirectories, true);
  assert.ok(fs.existsSync(path.join(dir, '.claude', 'skills', 'sprawdz-izolacje', 'SKILL.md')));
});

test('poziom 4 (kontener): własny zestaw ustawień i pliki kontenera; inna wersja pliku zostaje obok', () => {
  const dir = projekt({ '.claude/kontener/Containerfile': 'FROM moje\n' });
  const r = uruchom(dir, ['--poziom', 'kontener', '--ogolne', '1']);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  const wzor4 = JSON.parse(fs.readFileSync(path.join(CENTRALA, 'skrypty', 'ustawienia-kontener.json'), 'utf8'));
  assert.deepStrictEqual(ustawienia(dir), wzor4);
  assert.strictEqual(ustawienia(dir).sandbox, undefined);
  assert.strictEqual(ustawienia(dir).permissions.defaultMode, 'default');
  assert.strictEqual(fs.readFileSync(path.join(dir, 'claude-w-kontenerze'), 'utf8'), '#!/bin/sh\necho atrapa\n');
  assert.ok(fs.statSync(path.join(dir, 'claude-w-kontenerze')).mode & 0o100, 'wykonywalny');
  assert.strictEqual(fs.readFileSync(path.join(dir, '.claude/kontener/Containerfile'), 'utf8'), 'FROM atrapa\n');
  assert.strictEqual(fs.readFileSync(path.join(dir, '.claude/kontener/Containerfile.przed-zabezpieczeniem'), 'utf8'), 'FROM moje\n');
  assert.match(fs.readFileSync(path.join(dir, '.claude/kontener/ogolne'), 'utf8'), /^ZRODLO=centrala-krotkie$/m);
  assert.match(fs.readFileSync(path.join(dir, '.claude/poziom'), 'utf8'), /^kontener$/m);
  assert.match(r.stdout, /\.\/claude-w-kontenerze/);
});

test('poziom 4 bez plików kontenera w centrali: odmowa bez zmian', () => {
  const pusty = fs.mkdtempSync(path.join(os.tmpdir(), 'kontener-pusty-'));
  const dir = projekt();
  const r = uruchom(dir, ['--poziom', '4'], { CENTRALA_KONTENER: pusty });
  assert.notStrictEqual(r.status, 0);
  assert.match(r.stderr, /brak pliku kontenera/);
  assert.strictEqual(git(dir, 'status', '--porcelain'), '');
  assert.ok(!fs.existsSync(path.join(dir, '.claude')));
});

test('bez flagi i bez terminala: błąd z podpowiedzią --poziom, bez zmian; zły poziom: odmowa', () => {
  const dir = projekt();
  let r = uruchom(dir, []);
  assert.notStrictEqual(r.status, 0);
  assert.match(r.stderr, /--poziom/);
  assert.ok(!fs.existsSync(path.join(dir, '.claude')));
  r = uruchom(dir, ['--poziom', '9']);
  assert.notStrictEqual(r.status, 0);
  assert.match(r.stderr, /nieznany poziom: 9/);
  assert.strictEqual(git(dir, 'status', '--porcelain'), '');
});

test('uwaga o istniejącej bramce tylko, gdy różni się od wzoru', () => {
  const dir = projekt();
  assert.strictEqual(uruchom(dir).status, 0);
  zacommituj(dir);
  const UWAGA = /Bramka \.githooks\/pre-commit już jest/;
  const taka_sama = uruchom(dir, ['--poziom', '2']);
  assert.strictEqual(taka_sama.status, 0, taka_sama.stderr + taka_sama.stdout);
  assert.doesNotMatch(taka_sama.stdout, UWAGA);
  zacommituj(dir);
  fs.appendFileSync(path.join(dir, '.githooks', 'pre-commit'), '# moja zmiana\n');
  zacommituj(dir);
  const inna = uruchom(dir, ['--poziom', '3']);
  assert.strictEqual(inna.status, 0, inna.stderr + inna.stdout);
  assert.match(inna.stdout, UWAGA);
  assert.match(fs.readFileSync(path.join(dir, '.githooks', 'pre-commit'), 'utf8'), /# moja zmiana/, 'bramka projektu zostaje');
});

test('zejście z poziomu 4: pliki kontenera znikają (śledzone bez kopii), powrót na 4 je odtwarza', () => {
  const dir = projekt({ '.claude/kontener/Containerfile': 'FROM moje\n' });
  assert.strictEqual(uruchom(dir, ['--poziom', 'kontener', '--ogolne', 'brak']).status, 0);
  zacommituj(dir);  // z kopią Containerfile.przed-zabezpieczeniem, jak po commicie z terminala
  const r = uruchom(dir, ['--poziom', 'pytania']);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.ok(!fs.existsSync(path.join(dir, 'claude-w-kontenerze')));
  assert.ok(!fs.existsSync(path.join(dir, '.claude/kontener')), 'folder kontenera razem z kopiami');
  assert.strictEqual(git(dir, 'ls-files', '--others').trim(), '', 'bez nowych kopii');
  assert.match(r.stdout, /claude-w-kontenerze i \.claude\/kontener\/: pliki kontenera usunięte \(poprzednia wersja jest w gicie\)/);
  assert.match(fs.readFileSync(path.join(dir, '.claude/poziom'), 'utf8'), /^pytania$/m);
  zacommituj(dir);
  const znowu = uruchom(dir, ['--poziom', '4', '--ogolne', 'brak']);
  assert.strictEqual(znowu.status, 0, znowu.stderr + znowu.stdout);
  assert.strictEqual(fs.readFileSync(path.join(dir, 'claude-w-kontenerze'), 'utf8'), '#!/bin/sh\necho atrapa\n');
  assert.ok(fs.statSync(path.join(dir, 'claude-w-kontenerze')).mode & 0o100, 'wykonywalny');
  assert.strictEqual(fs.readFileSync(path.join(dir, '.claude/kontener/Containerfile'), 'utf8'), 'FROM atrapa\n');
  assert.match(fs.readFileSync(path.join(dir, '.claude/kontener/ogolne'), 'utf8'), /^ZRODLO=brak$/m);
  assert.ok(!fs.existsSync(path.join(dir, '.claude/kontener/Containerfile.przed-zabezpieczeniem')));
});

test('zejście z poziomu 4: nieśledzone pliki kontenera zostają obok jako kopie', () => {
  const dir = projekt({ '.gitignore': '.claude/kontener/\n' });
  assert.strictEqual(uruchom(dir, ['--poziom', '4', '--ogolne', 'brak']).status, 0);
  zacommituj(dir);
  const r = uruchom(dir, ['--poziom', 'izolacja']);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.ok(!fs.existsSync(path.join(dir, 'claude-w-kontenerze')), 'śledzony skrypt usunięty');
  assert.ok(!fs.existsSync(path.join(dir, 'claude-w-kontenerze.przed-zabezpieczeniem')));
  assert.ok(!fs.existsSync(path.join(dir, '.claude/kontener/Containerfile')));
  assert.strictEqual(fs.readFileSync(path.join(dir, '.claude/kontener/Containerfile.przed-zabezpieczeniem'), 'utf8'), 'FROM atrapa\n');
  assert.ok(fs.existsSync(path.join(dir, '.claude/kontener/ogolne.przed-zabezpieczeniem')));
  assert.match(r.stdout, /pliki kontenera usunięte \(śledzone są w gicie, nieśledzone zostały obok jako kopie \*\.przed-zabezpieczeniem\)/);
});

test('poziom bez kontenera w projekcie bez plików kontenera: nic o kontenerze', () => {
  const dir = projekt();
  const r = uruchom(dir, ['--poziom', '2']);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.doesNotMatch(r.stdout, /pliki kontenera/);
});

test('hook adb: izolacja dokłada go do starszego projektu raz, a poziom bez sandboksa zdejmuje', () => {
  const blokada = { type: 'command', command: 'node "$CLAUDE_PROJECT_DIR"/.claude/hooks/blokada-gita.js' };
  const dir = projekt({ '.claude/settings.json': JSON.stringify({ hooks: { PreToolUse: [{ matcher: 'Bash', hooks: [blokada] }] } }) });
  const ile = nazwa => JSON.stringify(ustawienia(dir).hooks.PreToolUse).split(nazwa).length - 1;
  const r = uruchom(dir);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.ok(fs.existsSync(path.join(dir, '.claude', 'hooks', 'adb-poza-sandboksem.js')));
  assert.strictEqual(ile('adb-poza-sandboksem.js'), 1);
  assert.strictEqual(ile('blokada-gita.js'), 1);
  zacommituj(dir);
  const drugi = uruchom(dir);
  assert.match(drugi.stdout, /już aktualne/);
  const luz = uruchom(dir, ['--poziom', 'pytania']);
  assert.strictEqual(luz.status, 0, luz.stderr + luz.stdout);
  assert.strictEqual(ile('adb-poza-sandboksem.js'), 0);
  assert.strictEqual(ile('blokada-gita.js'), 1);
});
