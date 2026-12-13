// Testy ./aktualizuj-projekt na kopii centrali i projekcie próbnym w folderze tymczasowym.
'use strict';
const { test, before, after } = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawnSync } = require('child_process');

const CENTRALA = path.resolve(__dirname, '..');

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

// Wspólne przygotowanie: kopia centrali w gicie (wersja A), projekt założony z A,
// commit w projekcie i commit w centrali (wersja B) zmieniające ten sam plik wzoru.
const s = {};
before(() => {
  s.tmp = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), 'aktualizuj-')));
  const gitconfig = path.join(s.tmp, 'gitconfig');
  fs.writeFileSync(gitconfig, '[user]\n\tname = Test\n\temail = test@example.com\n[init]\n\tdefaultBranch = main\n');
  s.env = { ...process.env, GIT_CONFIG_GLOBAL: gitconfig, PROJEKTY_DIR: path.join(s.tmp, 'baza'),
    PROJEKTY_LISTA: path.join(s.tmp, 'projekty.lista') };

  s.centrala = path.join(s.tmp, 'centrala');
  fs.cpSync(CENTRALA, s.centrala, { recursive: true,
    filter: z => !z.split(path.sep).some(c => ['.git', '__pycache__', 'node_modules'].includes(c)) });
  git(s.centrala, 'init', '-q');
  git(s.centrala, 'add', '-A');
  git(s.centrala, 'commit', '-q', '-m', 'wersja A');
  s.wersjaA = git(s.centrala, 'rev-parse', 'HEAD').trim();

  s.projekt = path.join(s.tmp, 'projekt');
  const r = spawnSync(path.join(s.centrala, 'zaloz-projekt'), [s.projekt, '--izolacja', '--bez-przegladarki'],
    { encoding: 'utf8', env: s.env, input: '' });
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  fs.rmSync(path.join(s.projekt, '.centrala'), { recursive: true });
  s.commitStartu = git(s.projekt, 'rev-parse', 'HEAD').trim();
  fs.appendFileSync(path.join(s.projekt, 'CLAUDE.md'), '\nMoja zasada projektu.\n');
  git(s.projekt, 'commit', '-q', '-am', 'własna zasada');

  fs.appendFileSync(path.join(s.centrala, 'wzor', 'CLAUDE.md'), '\nNowa zasada wzoru.\n');
  git(s.centrala, 'commit', '-q', '-am', 'wzór: nowa zasada');
  s.wersjaB = git(s.centrala, 'rev-parse', 'HEAD').trim();
});
after(() => fs.rmSync(s.tmp, { recursive: true, force: true }));

const uruchom = (dir, env = s.env) =>
  spawnSync(path.join(s.centrala, 'aktualizuj-projekt'), [dir], { encoding: 'utf8', env });

// Kopia projektu (bez materiału poprzedniej aktualizacji) do przypadków, które go psują.
let licznik = 0;
function kopiaProjektu() {
  const dir = path.join(s.tmp, `kopia-${++licznik}`);
  fs.cpSync(s.projekt, dir, { recursive: true, filter: z => path.basename(z) !== '.centrala-aktualizacja' });
  return dir;
}

function odmowa(dir, wzorzec, env) {
  const przed = pliki(dir);
  const head = git(dir, 'rev-parse', 'HEAD');
  const status = git(dir, 'status', '--porcelain');
  const r = uruchom(dir, env);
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

  const akt = path.join(s.projekt, '.centrala-aktualizacja');
  assert.strictEqual(czytaj(akt, '.gitignore'), '*\n');
  assert.ok(czytaj(akt, 'zmiany.txt').split('\n').includes('M\tCLAUDE.md'), czytaj(akt, 'zmiany.txt'));
  assert.match(czytaj(akt, 'historia.txt'), /wzór: nowa zasada/);
  assert.strictEqual(czytaj(akt, 'wersja'), `${s.wersjaB}\n`);

  assert.deepStrictEqual(pliki(s.projekt, ['.centrala-aktualizacja']), przed, 'lokalna zmiana nienadpisana');
  assert.match(czytaj(s.projekt, 'CLAUDE.md'), /Moja zasada projektu/);
  assert.strictEqual(git(s.projekt, 'status', '--porcelain'), '');

  // stary/ = pliki wzoru z commitu startu projektu (bez wersji i poziomu, których wzór nie ma).
  const wStarcie = git(s.projekt, 'ls-tree', '-r', '--name-only', s.commitStartu).split('\n')
    .filter(p => p && !['.claude/centrala-wersja', '.claude/poziom'].includes(p));
  const stary = pliki(path.join(akt, 'stary'));
  assert.deepStrictEqual(Object.keys(stary).sort(), wStarcie.sort());
  for (const p of wStarcie) assert.strictEqual(stary[p], git(s.projekt, 'show', `${s.commitStartu}:${p}`), p);

  // nowy/ = obecny wzór centrali po wstawieniu nazwy i ścieżek projektu.
  const oczekiwany = path.join(s.tmp, 'oczekiwany-nowy');
  fs.cpSync(path.join(s.centrala, 'wzor'), oczekiwany, { recursive: true });
  const z = spawnSync('python3', ['-I', path.join(s.centrala, 'skrypty', 'wstaw_znaczniki.py'), oczekiwany, s.projekt, 'projekt']);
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

test('odmowa: istniejący .centrala-aktualizacja/', () => {
  const dir = kopiaProjektu();
  fs.mkdirSync(path.join(dir, '.centrala-aktualizacja'));
  fs.writeFileSync(path.join(dir, '.centrala-aktualizacja', '.gitignore'), '*\n');
  odmowa(dir, /\.centrala-aktualizacja już istnieje/);
});

test('odmowa: istniejący .centrala/ (niedokończony start)', () => {
  const dir = kopiaProjektu();
  fs.mkdirSync(path.join(dir, '.centrala'));
  fs.writeFileSync(path.join(dir, '.centrala', '.gitignore'), '*\n');
  odmowa(dir, /\.centrala istnieje: najpierw dokończ start/);
});

for (const folder of ['.starter-aktualizacja', '.starter']) {
  test(`odmowa: istniejący ${folder}/ sprzed zmiany nazwy na „centrala”`, () => {
    const dir = kopiaProjektu();
    fs.mkdirSync(path.join(dir, folder));
    fs.writeFileSync(path.join(dir, folder, '.gitignore'), '*\n');
    odmowa(dir, new RegExp(`${folder.replace('.', '\\.')} (już )?istnieje`));
  });
}

// Projekt sprzed zmiany nazwy: wersja w .claude/starter-wersja, skill (stały przykład fragmentu) szuka .starter-aktualizacja/.
const DAWNY_SKILL = '---\nname: aktualizuj-projekt\n---\n\nBrak `.starter-aktualizacja/` → przerwij.\n'
  + '3. Przenieś `.starter-aktualizacja/wersja` do `.claude/starter-wersja`.\n';

function dawnyProjekt(zDawnymSkillem) {
  const dir = kopiaProjektu();
  git(dir, 'mv', '.claude/centrala-wersja', '.claude/starter-wersja');
  if (zDawnymSkillem) fs.writeFileSync(path.join(dir, '.claude', 'skills', 'aktualizuj-projekt', 'SKILL.md'), DAWNY_SKILL);
  git(dir, 'commit', '-q', '-am', 'projekt sprzed zmiany nazwy');
  return dir;
}

test('projekt sprzed zmiany nazwy z dawnym skillem: wersja z .claude/starter-wersja, materiał w .starter-aktualizacja/', () => {
  const dir = dawnyProjekt(true);
  const r = uruchom(dir);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.ok(!fs.existsSync(path.join(dir, '.centrala-aktualizacja')));
  assert.strictEqual(czytaj(path.join(dir, '.starter-aktualizacja'), 'wersja'), `${s.wersjaB}\n`);
  assert.match(r.stdout, /usunie \.starter-aktualizacja\//);
  assert.strictEqual(git(dir, 'status', '--porcelain'), '');
});

test('projekt sprzed zmiany nazwy z nowym skillem: wersja z .claude/starter-wersja, materiał w .centrala-aktualizacja/', () => {
  const dir = dawnyProjekt(false);
  const r = uruchom(dir);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.ok(!fs.existsSync(path.join(dir, '.starter-aktualizacja')));
  assert.strictEqual(czytaj(path.join(dir, '.centrala-aktualizacja'), 'wersja'), `${s.wersjaB}\n`);
});

test('odmowa: brak .claude/centrala-wersja', () => {
  const dir = kopiaProjektu();
  git(dir, 'rm', '-q', '.claude/centrala-wersja');
  git(dir, 'commit', '-q', '-m', 'bez wersji');
  odmowa(dir, /nie ma zapisanej wersji centrali/);
});

test('odmowa: niezacommitowany wzór w centrali', () => {
  const dir = kopiaProjektu();
  const plik = path.join(s.centrala, 'wzor', 'CLAUDE.md');
  fs.appendFileSync(plik, 'niezacommitowane\n');
  try {
    odmowa(dir, /wzór w centrali ma niezacommitowane zmiany/);
  } finally {
    git(s.centrala, 'checkout', '-q', '--', 'wzor/CLAUDE.md');
  }
});

// Projekt z inną wersją centrali zapisaną w .claude/centrala-wersja (commit w projekcie).
function kopiaZWersja(wersja) {
  const dir = kopiaProjektu();
  fs.writeFileSync(path.join(dir, '.claude', 'centrala-wersja'), `${wersja}\n`);
  git(dir, 'commit', '-q', '-am', 'inna wersja centrali');
  return dir;
}

test('odmowa: w centrala-wersja nie ma numeru commita', () => {
  odmowa(kopiaZWersja('nie-commit'), /nie zawiera numeru commita/);
});

test('odmowa: wersja nieznana centrali (inna kopia centrali)', () => {
  odmowa(kopiaZWersja('0123456789abcdef0123456789abcdef01234567'), /centrala nie zna wersji 0123456/);
});

test('odmowa: wersja projektu nie jest wcześniejsza od wersji centrali', () => {
  // Commit z drzewem wzoru B, ale bez rodzica: centrala go zna, a HEAD od niego nie pochodzi.
  const obca = git(s.centrala, 'commit-tree', 'HEAD^{tree}', '-m', 'obca gałąź').trim();
  odmowa(kopiaZWersja(obca), new RegExp(`wersja ${obca.slice(0, 7)} z projektu nie jest wcześniejsza`));
});

test('brakujący skill aktualizacji: dołożony z nowego wzoru, reszta projektu nietknięta', () => {
  const dir = kopiaProjektu();
  const skill = path.join('.claude', 'skills', 'aktualizuj-projekt');
  git(dir, 'rm', '-q', '-r', skill);
  git(dir, 'commit', '-q', '-m', 'bez skilla aktualizacji');
  const przed = pliki(dir);

  const r = uruchom(dir);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.match(r.stdout, /Dołożony brakujący skill \.claude\/skills\/aktualizuj-projekt/);
  assert.doesNotMatch(r.stdout, /Projekt jest nietknięty/);

  const nowySkill = pliki(path.join(dir, '.centrala-aktualizacja', 'nowy', skill));
  assert.ok(Object.keys(nowySkill).length > 0);
  assert.deepStrictEqual(pliki(path.join(dir, skill)), nowySkill, 'skill z nowego wzoru');
  assert.deepStrictEqual(pliki(dir, ['.centrala-aktualizacja', skill]), przed, 'poza skillem nic się nie zmieniło');
  assert.strictEqual(git(dir, 'status', '--porcelain'), `?? ${skill}/\n`);
});

test('przerwanie w połowie: niedokończony .centrala-aktualizacja/ usunięty, projekt nietknięty', () => {
  // tar, który zawsze się wywraca: skrypt przerywa się po założeniu folderu aktualizacji.
  const atrapy = path.join(s.tmp, 'atrapy');
  fs.mkdirSync(atrapy, { recursive: true });
  fs.writeFileSync(path.join(atrapy, 'tar'), '#!/bin/sh\nexit 1\n', { mode: 0o755 });
  const dir = kopiaProjektu();
  odmowa(dir, /Przerwano\. Usunięto niedokończony folder .*\.centrala-aktualizacja/,
    { ...s.env, PATH: `${atrapy}${path.delimiter}${process.env.PATH}` });
  assert.ok(!fs.existsSync(path.join(dir, '.centrala-aktualizacja')));
});

test('po zapisaniu nowej wersji w projekcie: nic do aktualizacji', () => {
  const dir = kopiaProjektu();
  fs.writeFileSync(path.join(dir, '.claude', 'centrala-wersja'), `${s.wersjaB}\n`);
  git(dir, 'commit', '-q', '-am', 'aktualizacja z centrali');
  const r = uruchom(dir);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.match(r.stdout, /Nic do aktualizacji/);
  assert.ok(!fs.existsSync(path.join(dir, '.centrala-aktualizacja')));
});

test('poziom kontener: pliki kontenera i źródło ustawień poziomu w stary/, nowy/ i liście zmian', () => {
  // Osobna kopia centrali, żeby commit C nie zmienił wersji centrali w pozostałych testach.
  const st = path.join(s.tmp, 'centrala-kontener');
  fs.cpSync(s.centrala, st, { recursive: true });
  const zaloz = (dir, ...args) => {
    const r = spawnSync(path.join(st, 'zaloz-projekt'), [dir, ...args, '--bez-przegladarki'],
      { encoding: 'utf8', env: s.env, input: '' });
    assert.strictEqual(r.status, 0, r.stderr + r.stdout);
    fs.rmSync(path.join(dir, '.centrala'), { recursive: true });
    assert.strictEqual(git(dir, 'status', '--porcelain'), '');
  };
  const kont = path.join(s.tmp, 'projekt-kontener');
  const izo = path.join(s.tmp, 'projekt-izolacja');
  zaloz(kont, '--poziom', 'kontener', '--ogolne', 'brak');
  zaloz(izo, '--poziom', 'izolacja');
  const stareUstawienia = czytaj(st, 'skrypty', 'ustawienia-kontener.json');
  fs.appendFileSync(path.join(st, 'skrypty', 'kontener', 'claude-w-kontenerze'), '# nowa linia\n');
  fs.writeFileSync(path.join(st, 'skrypty', 'ustawienia-kontener.json'), stareUstawienia.replace('{', '{ "nowy": 1,'));
  git(st, 'commit', '-q', '-am', 'kontener: poprawka skryptu i ustawień');
  const uruchomTu = dir => spawnSync(path.join(st, 'aktualizuj-projekt'), [dir], { encoding: 'utf8', env: s.env });

  const r = uruchomTu(kont);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  const akt = path.join(kont, '.centrala-aktualizacja');
  const zmiany = czytaj(akt, 'zmiany.txt').split('\n').filter(Boolean).sort();
  assert.deepStrictEqual(zmiany, ['M\t.claude/settings.json', 'M\tclaude-w-kontenerze']);
  assert.match(czytaj(akt, 'historia.txt'), /kontener: poprawka skryptu i ustawień/);
  assert.strictEqual(czytaj(akt, 'stary', 'claude-w-kontenerze'), czytaj(kont, 'claude-w-kontenerze'));
  assert.strictEqual(czytaj(akt, 'nowy', 'claude-w-kontenerze'), czytaj(st, 'skrypty', 'kontener', 'claude-w-kontenerze'));
  assert.ok(fs.statSync(path.join(akt, 'nowy', 'claude-w-kontenerze')).mode & 0o100, 'wykonywalny');
  assert.strictEqual(czytaj(akt, 'stary', '.claude', 'kontener', 'Containerfile'), czytaj(kont, '.claude', 'kontener', 'Containerfile'));
  assert.strictEqual(czytaj(akt, 'stary', '.claude', 'settings.json'), stareUstawienia);
  assert.match(czytaj(akt, 'nowy', '.claude', 'settings.json'), /"nowy": 1/);

  const ri = uruchomTu(izo);
  assert.strictEqual(ri.status, 0, ri.stderr + ri.stdout);
  assert.match(ri.stdout, /Nic do aktualizacji/);
  assert.ok(!fs.existsSync(path.join(izo, '.centrala-aktualizacja')));
});

test('poziom kontener z wersji sprzed osobnego zestawu ustawień: nowa nazwa pliku to nie zmiana', () => {
  // Kopia centrali cofnięta do stanu, w którym kontener brał ustawienia z pliku poziomu 2.
  const st = path.join(s.tmp, 'centrala-rozdzielenie');
  fs.cpSync(s.centrala, st, { recursive: true });
  fs.rmSync(path.join(st, 'skrypty', 'ustawienia-kontener.json'));
  fs.appendFileSync(path.join(st, 'skrypty', 'poziomy.sh'), `
poziom_plik_ustawien() {
  case "$1" in
    izolacja) echo "wzor/.claude/settings.json" ;;
    pytania | kontener) echo "skrypty/ustawienia-bez-izolacji.json" ;;
    swobodnie) echo "skrypty/ustawienia-swobodnie.json" ;;
  esac
}
`);
  git(st, 'add', '-A');
  git(st, 'commit', '-q', '-m', 'przed rozdzieleniem');
  const kont = path.join(s.tmp, 'projekt-kontener-dawny');
  const z = spawnSync(path.join(st, 'zaloz-projekt'), [kont, '--poziom', 'kontener', '--ogolne', 'brak', '--bez-przegladarki'],
    { encoding: 'utf8', env: s.env, input: '' });
  assert.strictEqual(z.status, 0, z.stderr + z.stdout);
  fs.rmSync(path.join(kont, '.centrala'), { recursive: true });
  assert.strictEqual(git(kont, 'status', '--porcelain'), '');
  git(st, 'checkout', 'HEAD~1', '--', 'skrypty');
  git(st, 'commit', '-q', '-m', 'osobny zestaw kontenera');

  const r = spawnSync(path.join(st, 'aktualizuj-projekt'), [kont], { encoding: 'utf8', env: s.env });
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.match(r.stdout, /Nic do aktualizacji/);
  assert.ok(!fs.existsSync(path.join(kont, '.centrala-aktualizacja')));
});
