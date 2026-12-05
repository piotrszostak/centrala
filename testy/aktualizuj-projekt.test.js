// Testy ./aktualizuj-projekt na kopii startera i projekcie próbnym w folderze tymczasowym.
'use strict';
const { test, before, after } = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawnSync } = require('child_process');

const STARTER = path.resolve(__dirname, '..');

function git(dir, ...args) {
  const r = spawnSync('git', ['-C', dir, ...args], { encoding: 'utf8', env: s.env });
  assert.strictEqual(r.status, 0, r.stderr);
  return r.stdout;
}

const czytaj = (...p) => fs.readFileSync(path.join(...p), 'utf8');

// Pliki folderu (bez .git) z treścią, do porównań „nic się nie zmieniło”.
function pliki(dir, pomin = []) {
  const wynik = {};
  (function chodz(wzgl) {
    for (const wpis of fs.readdirSync(path.join(dir, wzgl), { withFileTypes: true })) {
      const p = path.join(wzgl, wpis.name);
      if (wpis.name === '.git' || pomin.includes(p)) continue;
      if (wpis.isDirectory()) chodz(p);
      else wynik[p] = fs.readFileSync(path.join(dir, p), 'utf8');
    }
  })('');
  return wynik;
}

// Wspólne przygotowanie: kopia startera w gicie (wersja A), projekt założony z A,
// commit w projekcie i commit w starterze (wersja B) zmieniające ten sam plik wzoru.
const s = {};
before(() => {
  s.tmp = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), 'aktualizuj-')));
  const gitconfig = path.join(s.tmp, 'gitconfig');
  fs.writeFileSync(gitconfig, '[user]\n\tname = Test\n\temail = test@example.com\n[init]\n\tdefaultBranch = main\n');
  s.env = { ...process.env, GIT_CONFIG_GLOBAL: gitconfig, PROJEKTY_DIR: path.join(s.tmp, 'baza'),
    PROJEKTY_LISTA: path.join(s.tmp, 'projekty.lista') };

  s.starter = path.join(s.tmp, 'starter');
  fs.cpSync(STARTER, s.starter, { recursive: true,
    filter: z => !z.split(path.sep).some(c => ['.git', '__pycache__', 'node_modules'].includes(c)) });
  git(s.starter, 'init', '-q');
  git(s.starter, 'add', '-A');
  git(s.starter, 'commit', '-q', '-m', 'wersja A');
  s.wersjaA = git(s.starter, 'rev-parse', 'HEAD').trim();

  s.projekt = path.join(s.tmp, 'projekt');
  const r = spawnSync(path.join(s.starter, 'zaloz-projekt'), [s.projekt, '--izolacja', '--bez-przegladarki'],
    { encoding: 'utf8', env: s.env, input: '' });
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  fs.rmSync(path.join(s.projekt, '.starter'), { recursive: true });
  s.commitStartu = git(s.projekt, 'rev-parse', 'HEAD').trim();
  fs.appendFileSync(path.join(s.projekt, 'CLAUDE.md'), '\nMoja zasada projektu.\n');
  git(s.projekt, 'commit', '-q', '-am', 'własna zasada');

  fs.appendFileSync(path.join(s.starter, 'wzor', 'CLAUDE.md'), '\nNowa zasada wzoru.\n');
  git(s.starter, 'commit', '-q', '-am', 'wzór: nowa zasada');
  s.wersjaB = git(s.starter, 'rev-parse', 'HEAD').trim();
});
after(() => fs.rmSync(s.tmp, { recursive: true, force: true }));

const uruchom = dir => spawnSync(path.join(s.starter, 'aktualizuj-projekt'), [dir], { encoding: 'utf8', env: s.env });

// Kopia projektu (bez materiału poprzedniej aktualizacji) do przypadków, które go psują.
let licznik = 0;
function kopiaProjektu() {
  const dir = path.join(s.tmp, `kopia-${++licznik}`);
  fs.cpSync(s.projekt, dir, { recursive: true, filter: z => path.basename(z) !== '.starter-aktualizacja' });
  return dir;
}

function odmowa(dir, wzorzec) {
  const przed = pliki(dir);
  const head = git(dir, 'rev-parse', 'HEAD');
  const status = git(dir, 'status', '--porcelain');
  const r = uruchom(dir);
  assert.notStrictEqual(r.status, 0, r.stdout);
  assert.match(r.stderr, wzorzec);
  assert.deepStrictEqual(pliki(dir), przed, 'projekt nietknięty');
  assert.strictEqual(git(dir, 'rev-parse', 'HEAD'), head);
  assert.strictEqual(git(dir, 'status', '--porcelain'), status);
}

test('przygotowuje stary i nowy wzór, listę zmian i wersję, nie ruszając projektu', () => {
  const przed = pliki(s.projekt);
  const r = uruchom(s.projekt);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.match(r.stdout, /Projekt jest nietknięty/);

  const akt = path.join(s.projekt, '.starter-aktualizacja');
  assert.strictEqual(czytaj(akt, '.gitignore'), '*\n');
  assert.ok(czytaj(akt, 'zmiany.txt').split('\n').includes('M\tCLAUDE.md'), czytaj(akt, 'zmiany.txt'));
  assert.match(czytaj(akt, 'historia.txt'), /wzór: nowa zasada/);
  assert.strictEqual(czytaj(akt, 'wersja'), `${s.wersjaB}\n`);

  assert.deepStrictEqual(pliki(s.projekt, ['.starter-aktualizacja']), przed, 'lokalna zmiana nienadpisana');
  assert.match(czytaj(s.projekt, 'CLAUDE.md'), /Moja zasada projektu/);
  assert.strictEqual(git(s.projekt, 'status', '--porcelain'), '');

  // stary/ = pliki wzoru z commitu startu projektu (bez zapisanej wersji, której wzór nie ma).
  const wStarcie = git(s.projekt, 'ls-tree', '-r', '--name-only', s.commitStartu).split('\n')
    .filter(p => p && p !== '.claude/starter-wersja');
  const stary = pliki(path.join(akt, 'stary'));
  assert.deepStrictEqual(Object.keys(stary).sort(), wStarcie.sort());
  for (const p of wStarcie) assert.strictEqual(stary[p], git(s.projekt, 'show', `${s.commitStartu}:${p}`), p);

  // nowy/ = obecny wzór startera po wstawieniu nazwy i ścieżek projektu.
  const oczekiwany = path.join(s.tmp, 'oczekiwany-nowy');
  fs.cpSync(path.join(s.starter, 'wzor'), oczekiwany, { recursive: true });
  const z = spawnSync('python3', ['-I', path.join(s.starter, 'skrypty', 'wstaw_znaczniki.py'), oczekiwany, s.projekt, 'projekt']);
  assert.strictEqual(z.status, 0, String(z.stderr));
  const nowy = pliki(path.join(akt, 'nowy'));
  assert.deepStrictEqual(nowy, pliki(oczekiwany));
  assert.match(nowy['CLAUDE.md'], /^# projekt$/m);
  assert.match(nowy['CLAUDE.md'], /Nowa zasada wzoru/);
  assert.doesNotMatch(JSON.stringify(nowy), /__NAZWA__|__FOLDER_PROJEKTU__|__KATALOG_ROZMOW__/);
});

test('odmowa: niezacommitowane zmiany w projekcie', () => {
  const dir = kopiaProjektu();
  fs.appendFileSync(path.join(dir, 'CLAUDE.md'), 'brudno\n');
  odmowa(dir, /ma niezacommitowane zmiany/);
});

test('odmowa: istniejący .starter-aktualizacja/', () => {
  const dir = kopiaProjektu();
  fs.mkdirSync(path.join(dir, '.starter-aktualizacja'));
  fs.writeFileSync(path.join(dir, '.starter-aktualizacja', '.gitignore'), '*\n');
  odmowa(dir, /\.starter-aktualizacja już istnieje/);
});

test('odmowa: istniejący .starter/ (niedokończony start)', () => {
  const dir = kopiaProjektu();
  fs.mkdirSync(path.join(dir, '.starter'));
  fs.writeFileSync(path.join(dir, '.starter', '.gitignore'), '*\n');
  odmowa(dir, /\.starter istnieje: najpierw dokończ start/);
});

test('odmowa: brak .claude/starter-wersja', () => {
  const dir = kopiaProjektu();
  git(dir, 'rm', '-q', '.claude/starter-wersja');
  git(dir, 'commit', '-q', '-m', 'bez wersji');
  odmowa(dir, /nie ma zapisanej wersji startera/);
});

test('odmowa: niezacommitowany wzór w starterze', () => {
  const dir = kopiaProjektu();
  const plik = path.join(s.starter, 'wzor', 'CLAUDE.md');
  fs.appendFileSync(plik, 'niezacommitowane\n');
  try {
    odmowa(dir, /wzór w starterze ma niezacommitowane zmiany/);
  } finally {
    git(s.starter, 'checkout', '-q', '--', 'wzor/CLAUDE.md');
  }
});

test('po zapisaniu nowej wersji w projekcie: nic do aktualizacji', () => {
  const dir = kopiaProjektu();
  fs.writeFileSync(path.join(dir, '.claude', 'starter-wersja'), `${s.wersjaB}\n`);
  git(dir, 'commit', '-q', '-am', 'aktualizacja ze startera');
  const r = uruchom(dir);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.match(r.stdout, /Nic do aktualizacji/);
  assert.ok(!fs.existsSync(path.join(dir, '.starter-aktualizacja')));
});
