// Testy ./zaloz-projekt na folderach próbnych w folderze tymczasowym.
'use strict';
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawnSync } = require('child_process');

const STARTER = path.resolve(__dirname, '..');
const SKRYPT = path.join(STARTER, 'zaloz-projekt');
const BEZ_IZOLACJI = path.join(STARTER, 'skrypty', 'ustawienia-bez-izolacji.json');

function git(dir, ...args) {
  const r = spawnSync('git', ['-C', dir, ...args], { encoding: 'utf8' });
  assert.strictEqual(r.status, 0, r.stderr);
  return r.stdout;
}

function srodowisko() {
  const tmp = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), 'zaloz-')));
  // Autor z własnego ~/.gitconfig testu: skrypt czyta go z konfiguracji gita, nie ze zmiennych GIT_AUTHOR_*.
  const gitconfig = path.join(tmp, 'gitconfig');
  fs.writeFileSync(gitconfig, '[user]\n\tname = Test\n\temail = test@example.com\n[init]\n\tdefaultBranch = main\n');
  const env = { ...process.env, GIT_CONFIG_GLOBAL: gitconfig, PROJEKTY_DIR: path.join(tmp, 'baza'),
    PROJEKTY_LISTA: path.join(tmp, 'projekty.lista') };
  return { tmp, env };
}

function uruchom(env, ...args) {
  return spawnSync(SKRYPT, [...args, '--bez-przegladarki'], { encoding: 'utf8', env, input: '' });
}

function folderZPlikami(tmp, nazwa, pliki, zGitem = false) {
  const dir = path.join(tmp, nazwa);
  for (const [p, tresc] of Object.entries(pliki)) {
    fs.mkdirSync(path.dirname(path.join(dir, p)), { recursive: true });
    fs.writeFileSync(path.join(dir, p), tresc);
  }
  if (zGitem) {
    git(dir, 'init', '-q', '-b', 'main');
    git(dir, 'config', 'user.name', 'Test');
    git(dir, 'config', 'user.email', 'test@example.com');
    git(dir, 'add', '-A');
    git(dir, 'commit', '-q', '-m', 'start');
  }
  return dir;
}

const czytaj = (...p) => fs.readFileSync(path.join(...p), 'utf8');
const projektJs = dir => JSON.parse(czytaj(dir, '.starter/formularz/projekt.js').replace(/^window\.STARTER_PROJECT = /, '').replace(/;\s*$/, ''));
const sledzone = dir => git(dir, 'ls-files').split('\n').filter(Boolean);

test('sama nazwa zakłada nowy folder w bazie z pełnym wzorem i izolacją', () => {
  const { tmp, env } = srodowisko();
  const r = uruchom(env, 'nowa-apka');
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  const dir = path.join(tmp, 'baza', 'nowa-apka');
  assert.match(czytaj(dir, 'CLAUDE.md'), /^# nowa-apka$/m);
  assert.ok(fs.existsSync(path.join(dir, '.claude/skills/sprawdz-izolacje/SKILL.md')));
  assert.ok(!fs.existsSync(path.join(dir, '.claude/skills/wypytaj')), 'ogólne skille są w ~/.claude/skills');
  assert.ok(fs.existsSync(path.join(dir, 'zbuduj')));
  assert.strictEqual(JSON.parse(czytaj(dir, '.claude/settings.json')).sandbox.enabled, true);
  assert.deepStrictEqual(projektJs(dir), { name: 'nowa-apka', path: dir, isolation: true, hadCode: false, hadClaudeMd: false, hadStarter: false,
    starterVersion: projektJs(dir).starterVersion });
  assert.ok(fs.existsSync(path.join(dir, '.starter/formularz/katalog.js')));
  assert.strictEqual(czytaj(dir, '.starter/.gitignore'), '*\n');
  assert.strictEqual(git(dir, 'config', 'core.hooksPath').trim(), '.githooks');
  assert.match(git(dir, 'log', '--format=%s'), /Start projektu ze startera/);
  assert.ok(!sledzone(dir).some(p => p.startsWith('.starter/')));
  assert.strictEqual(git(dir, 'status', '--porcelain'), '');
  assert.ok(czytaj(env.PROJEKTY_LISTA).split('\n').includes(dir));
});

test('--bez-izolacji daje zwykłe ustawienia z blokadą gita', () => {
  const { tmp, env } = srodowisko();
  const r = uruchom(env, path.join(tmp, 'luzny'), '--bez-izolacji');
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  const dir = path.join(tmp, 'luzny');
  assert.deepStrictEqual(JSON.parse(czytaj(dir, '.claude/settings.json')), JSON.parse(czytaj(BEZ_IZOLACJI)));
  assert.strictEqual(projektJs(dir).isolation, false);
  assert.match(r.stdout, /Izolacja: wyłączona/);
});

test('folder z kodem bez gita: własne pliki nietknięte i poza commitem', () => {
  const { tmp, env } = srodowisko();
  const dir = folderZPlikami(tmp, 'z kodem', { 'CLAUDE.md': 'moje zasady\n', 'app.js': 'x()\n', '.gitignore': 'node_modules/\n' });
  const r = uruchom(env, dir);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.strictEqual(czytaj(dir, 'CLAUDE.md'), 'moje zasady\n');
  assert.strictEqual(czytaj(dir, '.gitignore'), 'node_modules/\n');
  assert.match(czytaj(dir, '.starter/wzor/CLAUDE.md'), /^# z kodem$/m);
  const pj = projektJs(dir);
  assert.strictEqual(pj.hadCode, true);
  assert.strictEqual(pj.hadClaudeMd, true);
  assert.strictEqual(pj.hadStarter, false);
  assert.deepStrictEqual(sledzone(dir), []);
  assert.match(r.stdout, /Bez commita: dodane pliki/);
  assert.match(r.stdout, /nie jest w gicie/);
});

test('czyste repozytorium z własnymi ustawieniami: zostają, podpowiedź o zabezpieczeniu', () => {
  const { tmp, env } = srodowisko();
  const wlasne = '{"permissions":{"allow":["Bash(npm test)"]}}\n';
  const dir = folderZPlikami(tmp, 'repo', { 'README.md': 'x\n', '.claude/settings.json': wlasne, '.claude/MOJA-KONFIGURACJA.md': 'mapa\n' }, true);
  const r = uruchom(env, dir, '--izolacja');
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.strictEqual(czytaj(dir, '.claude/settings.json'), wlasne);
  assert.match(r.stdout, /zabezpiecz-projekt/);
  assert.strictEqual(projektJs(dir).hadStarter, true);
  assert.strictEqual(git(dir, 'log', '--format=%s').trim(), 'start');
  assert.match(git(dir, 'status', '--porcelain'), /^\?\? CLAUDE\.md$/m);
});

test('istniejąca lista: komentarze i inne wpisy zostają, bez powtórek', () => {
  const { tmp, env } = srodowisko();
  fs.writeFileSync(env.PROJEKTY_LISTA, '# moje\n/inny/projekt\n');
  const dir = path.join(tmp, 'p1');
  assert.strictEqual(uruchom(env, dir).status, 0);
  fs.rmSync(path.join(dir, '.starter'), { recursive: true });
  assert.strictEqual(uruchom(env, dir).status, 0);
  assert.strictEqual(czytaj(env.PROJEKTY_LISTA), `# moje\n/inny/projekt\n${dir}\n`);
});

test('odmowy niczego nie zmieniają', () => {
  const { tmp, env } = srodowisko();
  const brudne = folderZPlikami(tmp, 'brudne', { 'a.txt': 'a\n' }, true);
  fs.writeFileSync(path.join(brudne, 'a.txt'), 'zmiana\n');
  let r = uruchom(env, brudne);
  assert.notStrictEqual(r.status, 0);
  assert.match(r.stderr, /niezacommitowane/);
  assert.ok(!fs.existsSync(path.join(brudne, '.starter')));

  const zaczete = folderZPlikami(tmp, 'zaczete', { '.starter/x': '' });
  r = uruchom(env, zaczete);
  assert.match(r.stderr, /już istnieje/);
  assert.deepStrictEqual(fs.readdirSync(zaczete), ['.starter']);

  r = uruchom(env, path.join(STARTER, 'wzor'));
  assert.match(r.stderr, /w starterze/);

  const wewnatrz = path.join(folderZPlikami(tmp, 'nad', { 'a.txt': 'a\n' }, true), 'pod');
  r = uruchom(env, wewnatrz);
  assert.match(r.stderr, /wewnątrz innego repozytorium/);
  assert.ok(!fs.existsSync(wewnatrz));
  assert.ok(!fs.existsSync(env.PROJEKTY_LISTA));
});
