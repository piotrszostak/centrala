// Testy przejmij-ogolne: kopia centrali i próbny katalog domowy w folderze tymczasowym.
'use strict';
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawnSync } = require('child_process');

const CENTRALA = path.resolve(__dirname, '..');

function git(dir, ...args) {
  const r = spawnSync('git', ['-C', dir, ...args], { encoding: 'utf8' });
  assert.strictEqual(r.status, 0, r.stderr);
  return r.stdout;
}

// Kopia centrali (bez .git) jako osobne repozytorium i katalog domowy z zainstalowanymi skillami globalnymi.
function srodowisko() {
  const tmp = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), 'przejmij-')));
  const centrala = path.join(tmp, 'centrala');
  fs.cpSync(CENTRALA, centrala, { recursive: true, filter: z => !z.split(path.sep).includes('.git') && !z.includes('__pycache__') });
  fs.rmSync(path.join(centrala, 'zasady-globalne.wybor'), { force: true });  // wybór wersji zasad ustawia test
  git(centrala, 'init', '-q', '-b', 'main');
  git(centrala, 'config', 'user.name', 'Test');
  git(centrala, 'config', 'user.email', 'test@example.com');
  git(centrala, 'add', '-A');
  git(centrala, 'commit', '-q', '-m', 'start');
  const home = path.join(tmp, 'home');
  const skille = path.join(home, '.claude', 'skills');
  fs.mkdirSync(skille, { recursive: true });
  fs.cpSync(path.join(centrala, 'skrypty', 'globalne', 'skills'), skille, { recursive: true });
  return { centrala, home, skille, zrodlo: path.join(centrala, 'skrypty', 'globalne', 'skills') };
}

function uruchom(s, odpowiedzi = '', cwd = os.tmpdir()) {
  return spawnSync(path.join(s.centrala, 'przejmij-ogolne'), [], {
    encoding: 'utf8', cwd, input: odpowiedzi, env: { ...process.env, HOME: s.home },
  });
}

const commity = s => git(s.centrala, 'rev-list', '--count', 'HEAD').trim();
const czytaj = (...p) => fs.readFileSync(path.join(...p), 'utf8');

test('bez różnic: „Już zgodne”, bez commita', () => {
  const s = srodowisko();
  const r = uruchom(s);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.match(r.stdout, /Już zgodne/);
  assert.strictEqual(commity(s), '1');
});

test('zmieniony skill: różnice, „t” → kopia w centrali i commit tylko tego skilla', () => {
  const s = srodowisko();
  fs.appendFileSync(path.join(s.skille, 'wypytaj', 'SKILL.md'), '\nNowa linia z projektu.\n');
  fs.mkdirSync(path.join(s.skille, 'wypytaj', '__pycache__'));
  fs.writeFileSync(path.join(s.skille, 'wypytaj', '__pycache__', 'x.pyc'), 'x');
  fs.writeFileSync(path.join(s.centrala, 'niezwiazany.txt'), 'nie do commita\n');
  const r = uruchom(s, 't\n');
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.match(r.stdout, /\+Nowa linia z projektu\./);
  assert.match(czytaj(s.zrodlo, 'wypytaj', 'SKILL.md'), /Nowa linia z projektu\./);
  assert.ok(!fs.existsSync(path.join(s.zrodlo, 'wypytaj', '__pycache__')));
  assert.strictEqual(commity(s), '2');
  assert.deepStrictEqual(git(s.centrala, 'show', '--name-only', '--format=', 'HEAD').trim().split('\n'),
    ['skrypty/globalne/skills/wypytaj/SKILL.md']);
  assert.match(git(s.centrala, 'log', '-1', '--format=%s'), /wypytaj/);
  assert.match(git(s.centrala, 'status', '--porcelain'), /niezwiazany\.txt/);
});

test('odmowa (Enter albo „n”): centrala bez zmian', () => {
  const s = srodowisko();
  fs.appendFileSync(path.join(s.skille, 'naprawa', 'SKILL.md'), 'ZMIANA-Z-PROJEKTU\n');
  for (const odp of ['\n', 'n\n', '']) {
    const r = uruchom(s, odp);
    assert.strictEqual(r.status, 0, r.stderr + r.stdout);
    assert.match(r.stdout, /naprawa/);
    assert.doesNotMatch(czytaj(s.zrodlo, 'naprawa', 'SKILL.md'), /ZMIANA-Z-PROJEKTU/);
    assert.strictEqual(commity(s), '1');
  }
});

test('usunięty plik w skillu znika też w centrali', () => {
  const s = srodowisko();
  const plik = path.join('post-mortem', 'scripts', 'session_digest.py');
  fs.rmSync(path.join(s.skille, plik));
  const r = uruchom(s, 't\n');
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.ok(!fs.existsSync(path.join(s.zrodlo, plik)));
  assert.strictEqual(commity(s), '2');
});

test('skill usunięty z ~/.claude zostaje w centrali', () => {
  const s = srodowisko();
  fs.rmSync(path.join(s.skille, 'one-by-one'), { recursive: true });
  const r = uruchom(s);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.ok(fs.existsSync(path.join(s.zrodlo, 'one-by-one', 'SKILL.md')));
  assert.match(r.stdout, /Już zgodne/);
});

test('nowy skill: osobne pytanie; bez wpisu w katalogu formularza kopia zostaje, ale bez commita', () => {
  const s = srodowisko();
  fs.mkdirSync(path.join(s.skille, 'nowy-skill'));
  fs.writeFileSync(path.join(s.skille, 'nowy-skill', 'SKILL.md'), '---\nname: nowy-skill\ndescription: x\n---\n');
  const r = uruchom(s, 't\n');
  assert.notStrictEqual(r.status, 0, r.stdout);
  assert.match(r.stdout, /nowy-skill/);
  assert.match(r.stdout + r.stderr, /katalog/);
  assert.ok(fs.existsSync(path.join(s.zrodlo, 'nowy-skill', 'SKILL.md')));
  assert.strictEqual(commity(s), '1');
});

test('nowy skill odrzucony: centrala bez zmian', () => {
  const s = srodowisko();
  fs.mkdirSync(path.join(s.skille, 'moj-prywatny'));
  fs.writeFileSync(path.join(s.skille, 'moj-prywatny', 'SKILL.md'), 'x\n');
  const r = uruchom(s, 'n\n');
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.ok(!fs.existsSync(path.join(s.zrodlo, 'moj-prywatny')));
  assert.strictEqual(commity(s), '1');
});

test('niezacommitowane zmiany w źródle skilli centrali: zatrzymanie bez kopiowania', () => {
  const s = srodowisko();
  fs.appendFileSync(path.join(s.zrodlo, 'wypytaj', 'SKILL.md'), 'w centrali\n');
  fs.appendFileSync(path.join(s.skille, 'wypytaj', 'SKILL.md'), 'w projekcie\n');
  const r = uruchom(s, 't\n');
  assert.notStrictEqual(r.status, 0, r.stdout);
  assert.match(r.stdout + r.stderr, /niezacommitowane/);
  assert.doesNotMatch(czytaj(s.zrodlo, 'wypytaj', 'SKILL.md'), /w projekcie/);
});

test('działa przez dowiązanie z innego folderu', () => {
  const s = srodowisko();
  fs.appendFileSync(path.join(s.skille, 'wypytaj', 'SKILL.md'), 'z dowiązania\n');
  const bin = path.join(s.home, '.local', 'bin');
  fs.mkdirSync(bin, { recursive: true });
  fs.symlinkSync(path.join(s.centrala, 'przejmij-ogolne'), path.join(bin, 'przejmij-ogolne'));
  const r = spawnSync(path.join(bin, 'przejmij-ogolne'), [], {
    encoding: 'utf8', cwd: s.home, input: 't\n', env: { ...process.env, HOME: s.home },
  });
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.match(czytaj(s.zrodlo, 'wypytaj', 'SKILL.md'), /z dowiązania/);
  assert.strictEqual(commity(s), '2');
});

test('dawna nazwa przejmij-globalne przez stare dowiązanie w ~/.local/bin działa dalej', () => {
  const s = srodowisko();
  fs.appendFileSync(path.join(s.skille, 'wypytaj', 'SKILL.md'), 'ze starej nazwy\n');
  const bin = path.join(s.home, '.local', 'bin');
  fs.mkdirSync(bin, { recursive: true });
  fs.symlinkSync(path.join(s.centrala, 'przejmij-globalne'), path.join(bin, 'przejmij-globalne'));
  const r = spawnSync(path.join(bin, 'przejmij-globalne'), [], {
    encoding: 'utf8', cwd: s.home, input: 't\n', env: { ...process.env, HOME: s.home },
  });
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.match(czytaj(s.zrodlo, 'wypytaj', 'SKILL.md'), /ze starej nazwy/);
  assert.strictEqual(commity(s), '2');
});

// Twoje pełne zasady ogólne: kopia w skrypty/globalne/osobiste/ (skrypty/globalne/CLAUDE.md to krótka wersja dla innych).
const ZASADY = s => path.join(s.centrala, 'skrypty', 'globalne', 'osobiste', 'CLAUDE.md');

test('zasady ogólne: pierwszy raz pytanie i commit kopii; krótka wersja centrali nietknięta', () => {
  const s = srodowisko();
  fs.rmSync(path.dirname(ZASADY(s)), { recursive: true, force: true });
  git(s.centrala, 'commit', '-q', '-a', '--allow-empty', '-m', 'bez osobistych');
  const krotka = czytaj(s.centrala, 'skrypty', 'globalne', 'CLAUDE.md');
  fs.writeFileSync(path.join(s.home, '.claude', 'CLAUDE.md'), '# Moje zasady\n\n- pełna wersja\n');
  const r = uruchom(s, 't\n');
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.match(r.stdout, /CLAUDE\.md/);
  assert.strictEqual(czytaj(ZASADY(s)), '# Moje zasady\n\n- pełna wersja\n');
  assert.strictEqual(czytaj(s.centrala, 'skrypty', 'globalne', 'CLAUDE.md'), krotka);
  assert.deepStrictEqual(git(s.centrala, 'show', '--name-only', '--format=', 'HEAD').trim().split('\n'),
    ['skrypty/globalne/osobiste/CLAUDE.md']);
});

test('zasady ogólne: zmiana pokazana jako różnica, przejęta razem ze skillem w jednym commicie', () => {
  const s = srodowisko();
  fs.mkdirSync(path.dirname(ZASADY(s)), { recursive: true });
  fs.writeFileSync(ZASADY(s), '- stara linia\n');
  git(s.centrala, 'add', '-A');
  git(s.centrala, 'commit', '-q', '-m', 'osobiste');
  fs.writeFileSync(path.join(s.home, '.claude', 'CLAUDE.md'), '- stara linia\n- NOWA-ZASADA\n');
  fs.appendFileSync(path.join(s.skille, 'wypytaj', 'SKILL.md'), 'x\n');
  const r = uruchom(s, 't\nt\n');
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.match(r.stdout, /\+- NOWA-ZASADA/);
  assert.match(czytaj(ZASADY(s)), /NOWA-ZASADA/);
  assert.deepStrictEqual(git(s.centrala, 'show', '--name-only', '--format=', 'HEAD').trim().split('\n').sort(),
    ['skrypty/globalne/osobiste/CLAUDE.md', 'skrypty/globalne/skills/wypytaj/SKILL.md']);
});

test('zasady ogólne: bez ~/.claude/CLAUDE.md nic się nie dzieje; odmowa zostawia centralę', () => {
  const s = srodowisko();
  fs.rmSync(path.join(s.home, '.claude', 'CLAUDE.md'), { force: true });
  const przed = fs.existsSync(ZASADY(s)) ? czytaj(ZASADY(s)) : null;
  assert.match(uruchom(s).stdout, /Już zgodne/);
  fs.writeFileSync(path.join(s.home, '.claude', 'CLAUDE.md'), 'ODRZUCONE\n');
  const r = uruchom(s, 'n\n');
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.strictEqual(fs.existsSync(ZASADY(s)) ? czytaj(ZASADY(s)) : null, przed);
  assert.strictEqual(commity(s), '1');
});

const KROTKA = s => path.join(s.centrala, 'skrypty', 'globalne', 'CLAUDE.md');

test('zasady ogólne: zapamiętany wybór „krotka” – przejęcie do krótkiej wersji, pełna nietknięta', () => {
  const s = srodowisko();
  fs.writeFileSync(path.join(s.centrala, 'zasady-globalne.wybor'), 'krotka\n');
  const pelna = fs.existsSync(ZASADY(s)) ? czytaj(ZASADY(s)) : null;
  fs.copyFileSync(KROTKA(s), path.join(s.home, '.claude', 'CLAUDE.md'));
  assert.match(uruchom(s).stdout, /Już zgodne/);
  fs.appendFileSync(path.join(s.home, '.claude', 'CLAUDE.md'), '- KROTKA-NOWA\n');
  const r = uruchom(s, 't\n');
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.match(r.stdout, /\+- KROTKA-NOWA/);
  assert.match(r.stdout, /krótka/);
  assert.match(czytaj(KROTKA(s)), /KROTKA-NOWA/);
  assert.strictEqual(fs.existsSync(ZASADY(s)) ? czytaj(ZASADY(s)) : null, pelna);
  assert.deepStrictEqual(git(s.centrala, 'show', '--name-only', '--format=', 'HEAD').trim().split('\n'),
    ['skrypty/globalne/CLAUDE.md']);
});

test('zasady ogólne: zapamiętany wybór „pelna” – przejęcie do pełnej wersji', () => {
  const s = srodowisko();
  fs.writeFileSync(path.join(s.centrala, 'zasady-globalne.wybor'), 'pelna\n');
  const krotka = czytaj(KROTKA(s));
  fs.writeFileSync(path.join(s.home, '.claude', 'CLAUDE.md'), '- PELNA-NOWA\n');
  const r = uruchom(s, 't\n');
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.match(czytaj(ZASADY(s)), /PELNA-NOWA/);
  assert.strictEqual(czytaj(KROTKA(s)), krotka);
});
