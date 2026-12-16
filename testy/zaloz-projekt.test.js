// Testy ./zaloz-projekt na folderach próbnych w folderze tymczasowym.
'use strict';
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawnSync } = require('child_process');

const CENTRALA = path.resolve(__dirname, '..');
const SKRYPT = path.join(CENTRALA, 'zaloz-projekt');
const BEZ_IZOLACJI = path.join(CENTRALA, 'skrypty', 'ustawienia-bez-izolacji.json');
const KONTENER = path.join(CENTRALA, 'skrypty', 'ustawienia-kontener.json');
const SWOBODNIE = path.join(CENTRALA, 'skrypty', 'ustawienia-swobodnie.json');
const POZIOMY = path.join(CENTRALA, 'skrypty', 'poziomy.sh');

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
  // Atrapy plików kontenera (przygotowuje je osobna część centrali, skrypty/kontener/).
  const kontener = path.join(tmp, 'kontener');
  fs.mkdirSync(kontener);
  fs.writeFileSync(path.join(kontener, 'claude-w-kontenerze'), '#!/bin/sh\necho atrapa\n');
  fs.writeFileSync(path.join(kontener, 'Containerfile'), 'FROM atrapa\n');
  const env = { ...process.env, GIT_CONFIG_GLOBAL: gitconfig, PROJEKTY_DIR: path.join(tmp, 'baza'),
    PROJEKTY_LISTA: path.join(tmp, 'projekty.lista'), CENTRALA_KONTENER: kontener };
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
const projektJs = dir => JSON.parse(czytaj(dir, '.centrala/formularz/projekt.js').replace(/^window\.CENTRALA_PROJECT = /, '').replace(/;\s*$/, ''));
const sledzone = dir => git(dir, 'ls-files').split('\n').filter(Boolean);

test('sama nazwa zakłada nowy folder w bazie z pełnym wzorem i izolacją', () => {
  const { tmp, env } = srodowisko();
  const r = uruchom(env, 'nowa-apka', '--poziom', 'izolacja');
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  const dir = path.join(tmp, 'baza', 'nowa-apka');
  assert.match(czytaj(dir, 'CLAUDE.md'), /^# nowa-apka$/m);
  assert.ok(fs.existsSync(path.join(dir, '.claude/skills/sprawdz-izolacje/SKILL.md')));
  assert.ok(!fs.existsSync(path.join(dir, '.claude/skills/wypytaj')), 'ogólne skille są w ~/.claude/skills');
  assert.ok(fs.existsSync(path.join(dir, 'zbuduj')));
  assert.strictEqual(JSON.parse(czytaj(dir, '.claude/settings.json')).sandbox.enabled, true);
  assert.deepStrictEqual(projektJs(dir), { name: 'nowa-apka', path: dir, level: 'izolacja', levelName: 'Izolacja', isolation: true,
    hadCode: false, hadClaudeMd: false, hadCentrala: false,
    centralaVersion: projektJs(dir).centralaVersion });
  assert.ok(fs.existsSync(path.join(dir, '.centrala/formularz/katalog.js')));
  assert.strictEqual(czytaj(dir, '.centrala/.gitignore'), '*\n');
  assert.strictEqual(git(dir, 'config', 'core.hooksPath').trim(), '.githooks');
  assert.match(git(dir, 'log', '--format=%s'), /Start projektu z centrali/);
  assert.ok(!sledzone(dir).some(p => p.startsWith('.centrala/')));
  assert.strictEqual(git(dir, 'status', '--porcelain'), '');
  assert.ok(czytaj(env.PROJEKTY_LISTA).split('\n').includes(dir));
  assert.match(r.stdout, /Wpływ Claude'a na komputer: 1\. Izolacja\./);
  assert.ok(!fs.existsSync(path.join(dir, 'claude-w-kontenerze')));
});

test('--bez-izolacji (dawna flaga) daje poziom 2: zwykłe ustawienia z pytaniami i blokadą gita', () => {
  const { tmp, env } = srodowisko();
  const r = uruchom(env, path.join(tmp, 'luzny'), '--bez-izolacji');
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  const dir = path.join(tmp, 'luzny');
  const s = JSON.parse(czytaj(dir, '.claude/settings.json'));
  assert.deepStrictEqual(s, JSON.parse(czytaj(BEZ_IZOLACJI)));
  assert.strictEqual(s.sandbox, undefined);
  assert.strictEqual(s.permissions.defaultMode, 'default', 'tryb startowy z pytaniami');
  assert.ok(JSON.stringify(s.hooks).includes('blokada-gita.js'));
  assert.strictEqual(projektJs(dir).isolation, false);
  assert.strictEqual(projektJs(dir).level, 'pytania');
  assert.strictEqual(projektJs(dir).levelName, 'Projekt i pytania');
  assert.match(r.stdout, /Wpływ Claude'a na komputer: 2\. Projekt i pytania\./);
});

test('--izolacja (dawna flaga) i --poziom 1 dają izolację', () => {
  const { tmp, env } = srodowisko();
  for (const flagi of [['--izolacja'], ['--poziom', '1'], ['--poziom=izolacja']]) {
    const dir = path.join(tmp, 'p' + flagi.join(''));
    const r = uruchom(env, dir, ...flagi);
    assert.strictEqual(r.status, 0, r.stderr + r.stdout);
    assert.strictEqual(JSON.parse(czytaj(dir, '.claude/settings.json')).sandbox.enabled, true);
    assert.strictEqual(projektJs(dir).level, 'izolacja');
  }
});

test('poziom 3 (swobodnie): bez sandboksa i bez trybu startowego, z blokadą gita i podpowiedzią o trybie auto', () => {
  const { tmp, env } = srodowisko();
  const dir = path.join(tmp, 'swobodny');
  const r = uruchom(env, dir, '--poziom', '3');
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  const s = JSON.parse(czytaj(dir, '.claude/settings.json'));
  assert.deepStrictEqual(s, JSON.parse(czytaj(SWOBODNIE)));
  assert.strictEqual(s.sandbox, undefined);
  assert.ok(!('defaultMode' in s.permissions), 'tryb auto w pliku projektu nie działa, a "default" by go blokował');
  assert.ok(JSON.stringify(s.hooks).includes('blokada-gita.js'));
  assert.strictEqual(projektJs(dir).level, 'swobodnie');
  assert.strictEqual(projektJs(dir).isolation, false);
  assert.match(r.stdout, /--permission-mode auto/);
});

test('poziom 4 bez terminala i bez --ogolne: odmowa, folder nie powstaje', () => {
  const { tmp, env } = srodowisko();
  const dir = path.join(tmp, 'bez-ogolnych');
  const r = uruchom(env, dir, '--poziom', 'kontener');
  assert.notStrictEqual(r.status, 0);
  assert.match(r.stderr, /--ogolne centrala-krotkie/);
  assert.ok(!fs.existsSync(dir));
  assert.match(uruchom(env, dir, '--poziom', 'kontener', '--ogolne', 'zle').stderr, /nieznane źródło ogólnych/);
});

test('poziom 4 (kontener): własny zestaw ustawień, pliki kontenera w projekcie i w commicie startu', () => {
  const { tmp, env } = srodowisko();
  const dir = path.join(tmp, 'w-kontenerze');
  // Katalog domowy nad centralą: ścieżka centrali w pliku ogólnych od katalogu domowego.
  const dom = path.dirname(fs.realpathSync(CENTRALA));
  const r = uruchom({ ...env, HOME: dom }, dir, '--poziom', 'kontener', '--ogolne', 'centrala-pelne');
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.deepStrictEqual(JSON.parse(czytaj(dir, '.claude/settings.json')), JSON.parse(czytaj(KONTENER)));
  assert.strictEqual(czytaj(dir, 'claude-w-kontenerze'), '#!/bin/sh\necho atrapa\n');
  assert.ok(fs.statSync(path.join(dir, 'claude-w-kontenerze')).mode & 0o100, 'wykonywalny');
  assert.strictEqual(czytaj(dir, '.claude/kontener/Containerfile'), 'FROM atrapa\n');
  assert.ok(sledzone(dir).includes('claude-w-kontenerze'));
  assert.ok(sledzone(dir).includes('.claude/kontener/Containerfile'));
  assert.ok(sledzone(dir).includes('.claude/kontener/ogolne'));
  assert.ok(sledzone(dir).includes('.claude/poziom'));
  assert.match(czytaj(dir, '.claude/poziom'), /^kontener$/m);
  assert.match(czytaj(dir, '.claude/kontener/ogolne'), new RegExp(`^ZRODLO=centrala-pelne\nCENTRALA=~/${path.basename(CENTRALA)}\n`, 'm'));
  assert.strictEqual(git(dir, 'status', '--porcelain'), '');
  assert.deepStrictEqual([projektJs(dir).level, projektJs(dir).levelName, projektJs(dir).isolation], ['kontener', 'Kontener', false]);
  assert.match(r.stdout, /\.\/claude-w-kontenerze/);
});

test('poziom 4 bez plików kontenera w centrali: czytelny błąd, nic nie zostaje', () => {
  const { tmp, env } = srodowisko();
  fs.rmSync(path.join(env.CENTRALA_KONTENER, 'Containerfile'));
  const dir = path.join(tmp, 'bez-kontenera');
  const r = uruchom(env, dir, '--poziom', '4');
  assert.notStrictEqual(r.status, 0);
  assert.match(r.stderr, /brak pliku kontenera.*Containerfile/);
  assert.ok(!fs.existsSync(dir));
  assert.ok(!fs.existsSync(env.PROJEKTY_LISTA));
});

test('bez flagi i bez terminala: błąd z podpowiedzią --poziom, nic nie powstaje', () => {
  const { tmp, env } = srodowisko();
  const dir = path.join(tmp, 'bez-wyboru');
  const r = uruchom(env, dir);
  assert.notStrictEqual(r.status, 0);
  assert.match(r.stderr, /--poziom/);
  assert.ok(!fs.existsSync(dir));
});

test('nieznany poziom: odmowa', () => {
  const { tmp, env } = srodowisko();
  for (const zly of ['5', 'luzno']) {
    const r = uruchom(env, path.join(tmp, 'x'), '--poziom', zly);
    assert.notStrictEqual(r.status, 0);
    assert.match(r.stderr, new RegExp(`nieznany poziom: ${zly}`));
  }
  assert.ok(!fs.existsSync(path.join(tmp, 'x')));
});

// Treść pliku .claude/kontener/ogolne prosto z skrypty/poziomy.sh, z wybranym katalogiem domowym.
function trescOgolnych(centrala, dom) {
  const r = spawnSync('bash', ['-c', `. "${POZIOMY}"; tresc_ogolnych brak "$1"`, '-', centrala],
    { encoding: 'utf8', env: { ...process.env, HOME: dom } });
  assert.strictEqual(r.status, 0, r.stderr);
  return r.stdout.match(/^CENTRALA=(.*)$/m)[1];
}

test('plik ogólnych: centrala pod katalogiem domowym od ~, poza nim bezwzględnie', () => {
  assert.strictEqual(trescOgolnych('/home/ala/sandbox/centrala', '/home/ala'), '~/sandbox/centrala');
  assert.strictEqual(trescOgolnych('/home/ala/sandbox/centrala', '/home/ala/'), '~/sandbox/centrala');
  assert.strictEqual(trescOgolnych('/home/ala', '/home/ala'), '~');
  assert.strictEqual(trescOgolnych('/home/alan/centrala', '/home/ala'), '/home/alan/centrala');
  assert.strictEqual(trescOgolnych('/opt/centrala', '/home/ala'), '/opt/centrala');
  assert.strictEqual(trescOgolnych('/opt/centrala', '/'), '/opt/centrala');
  assert.strictEqual(trescOgolnych('/opt/centrala', ''), '/opt/centrala');
});

// Przewodnik czyta odpowiedzi ze standardowego wejścia; tu wywołany wprost z skrypty/poziomy.sh.
// Odpowiedzi na cztery pytania o projekt: własny kod, bez rzeczy spoza folderu, bez sekretów, aplikacja.
const PROJEKT_WLASNY = '1\nn\nn\n1\n';
// Domyślnie z atrapami bwrap i socat na początku PATH, żeby ekran nie zależał od komputera, na którym idą testy.
function przewodnik(wejscie, projekt = PROJEKT_WLASNY, sciezka = sciezkaZSandboksem()) {
  wejscie = projekt + wejscie;
  return spawnSync('bash', ['-c', `. "${POZIOMY}"; przewodnik_poziomu; kod=$?; echo "POZIOM=$POZIOM"; exit $kod`],
    { encoding: 'utf8', input: wejscie, env: { ...process.env, PATH: sciezka } });
}

function sciezkaZSandboksem() {
  const bin = fs.mkdtempSync(path.join(os.tmpdir(), 'sandboks-'));
  for (const n of ['bwrap', 'socat']) fs.writeFileSync(path.join(bin, n), '#!/bin/sh\n', { mode: 0o755 });
  return `${bin}:${process.env.PATH}`;
}

test('przewodnik: cztery poziomy, izolacja polecana, numer wybiera', () => {
  const r = przewodnik('2\n');
  assert.strictEqual(r.status, 0, r.stderr);
  assert.match(r.stdout, /Jaki wpływ ma mieć Claude na komputer\?/);
  assert.match(r.stdout, /Polecam: 1\. Izolacja – kod jest Twój i wszystko mieści się w folderze projektu\./);
  assert.match(r.stdout, /^ 1\. Izolacja – .*\(polecane dla tego projektu\)$/m);
  assert.match(r.stdout, /^ 2\. Projekt i pytania – /m);
  assert.match(r.stdout, /^ 3\. Swobodnie – /m);
  assert.match(r.stdout, /^ 4\. Kontener – /m);
  assert.strictEqual((r.stdout.match(/polecane/g) || []).length, 1);
  assert.match(r.stdout, /Numer wybiera, \?numer pokazuje zalety, wady i ograniczenia\./);
  assert.match(r.stdout, /POZIOM=pytania$/m);
});

test('przewodnik: ?numer pokazuje zalety, wady i ograniczenia i pyta dalej', () => {
  for (const [numer, id] of [[1, 'izolacja'], [2, 'pytania'], [3, 'swobodnie'], [4, 'kontener']]) {
    const r = przewodnik(`?${numer}\n${numer}\n`);
    assert.strictEqual(r.status, 0, r.stderr);
    const szczegoly = r.stdout.split('Wybrano:')[0].split(new RegExp(`: ${numer}\\. .*:$`, 'm'))[1];
    assert.ok(szczegoly, `nagłówek szczegółów poziomu ${numer}`);
    assert.match(szczegoly, /^ {2}\+ /m, `zaleta poziomu ${numer}`);
    assert.match(szczegoly, /^ {2}− /m, `wada poziomu ${numer}`);
    assert.match(szczegoly, /^ {2}! /m, `ograniczenie poziomu ${numer}`);
    assert.match(r.stdout, new RegExp(`POZIOM=${id}$`, 'm'));
  }
});

test('przewodnik: pusty Enter i zła odpowiedź niczego nie wybierają, koniec wejścia to błąd', () => {
  let r = przewodnik('\n');
  assert.notStrictEqual(r.status, 0);
  assert.match(r.stdout, /bez domyślnej/);
  assert.match(r.stdout, /POZIOM=$/m);
  r = przewodnik('7\ntak\n\n4\n');
  assert.strictEqual(r.status, 0);
  assert.match(r.stdout, /Nie rozumiem „7”/);
  assert.match(r.stdout, /Nie rozumiem „tak”/);
  assert.strictEqual((r.stdout.match(/Wybór \(1–4\): /g) || []).length, 4);
  assert.match(r.stdout, /POZIOM=kontener$/m);
});

test('folder z kodem bez gita: własne pliki nietknięte i poza commitem', () => {
  const { tmp, env } = srodowisko();
  const dir = folderZPlikami(tmp, 'z kodem', { 'CLAUDE.md': 'moje zasady\n', 'app.js': 'x()\n', '.gitignore': 'node_modules/\n' });
  const r = uruchom(env, dir, '--poziom', 'izolacja');
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.strictEqual(czytaj(dir, 'CLAUDE.md'), 'moje zasady\n');
  assert.strictEqual(czytaj(dir, '.gitignore'), 'node_modules/\n');
  assert.match(czytaj(dir, '.centrala/wzor/CLAUDE.md'), /^# z kodem$/m);
  const pj = projektJs(dir);
  assert.strictEqual(pj.hadCode, true);
  assert.strictEqual(pj.hadClaudeMd, true);
  assert.strictEqual(pj.hadCentrala, false);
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
  assert.match(r.stdout, /zabezpiecz-projekt ".*" --poziom izolacja/);
  assert.strictEqual(projektJs(dir).hadCentrala, true);
  assert.strictEqual(git(dir, 'log', '--format=%s').trim(), 'start');
  assert.match(git(dir, 'status', '--porcelain'), /^\?\? CLAUDE\.md$/m);
});

test('projekt sprzed zmiany nazwy na „centrala”: .claude/starter-wersja i niedokończony .starter/ rozpoznane', () => {
  const { tmp, env } = srodowisko();
  const dawny = folderZPlikami(tmp, 'dawny', { 'README.md': 'x\n', '.claude/starter-wersja': '0123456789abcdef0123456789abcdef01234567\n' }, true);
  const r = uruchom(env, dawny, '--izolacja');
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.strictEqual(projektJs(dawny).hadCentrala, true);

  const zaczete = folderZPlikami(tmp, 'zaczete-dawniej', { '.starter/x': '' });
  const o = uruchom(env, zaczete, '--poziom', 'izolacja');
  assert.notStrictEqual(o.status, 0);
  assert.match(o.stderr, /\.starter już istnieje/);
  assert.deepStrictEqual(fs.readdirSync(zaczete), ['.starter']);
});

test('dawne nazwy źródła ogólnych (--ogolne starter-krotkie) dają nowe', () => {
  const { tmp, env } = srodowisko();
  const dir = path.join(tmp, 'dawne-ogolne');
  const r = uruchom(env, dir, '--poziom', 'kontener', '--ogolne', 'starter-krotkie');
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.match(czytaj(dir, '.claude/kontener/ogolne'), /^ZRODLO=centrala-krotkie$/m);
});

test('istniejąca lista: komentarze i inne wpisy zostają, bez powtórek', () => {
  const { tmp, env } = srodowisko();
  fs.writeFileSync(env.PROJEKTY_LISTA, '# moje\n/inny/projekt\n');
  const dir = path.join(tmp, 'p1');
  assert.strictEqual(uruchom(env, dir, '--poziom', '2').status, 0);
  fs.rmSync(path.join(dir, '.centrala'), { recursive: true });
  assert.strictEqual(uruchom(env, dir, '--poziom', '2').status, 0);
  assert.strictEqual(czytaj(env.PROJEKTY_LISTA), `# moje\n/inny/projekt\n${dir}\n`);
});

test('odmowy niczego nie zmieniają', () => {
  const { tmp, env } = srodowisko();
  const brudne = folderZPlikami(tmp, 'brudne', { 'a.txt': 'a\n' }, true);
  fs.writeFileSync(path.join(brudne, 'a.txt'), 'zmiana\n');
  let r = uruchom(env, brudne, '--poziom', 'izolacja');
  assert.notStrictEqual(r.status, 0);
  assert.match(r.stderr, /niezacommitowane/);
  assert.ok(!fs.existsSync(path.join(brudne, '.centrala')));

  const zaczete = folderZPlikami(tmp, 'zaczete', { '.centrala/x': '' });
  r = uruchom(env, zaczete, '--poziom', 'izolacja');
  assert.match(r.stderr, /już istnieje/);
  assert.deepStrictEqual(fs.readdirSync(zaczete), ['.centrala']);

  r = uruchom(env, path.join(CENTRALA, 'wzor'), '--poziom', 'izolacja');
  assert.match(r.stderr, /w centrali/);

  const wewnatrz = path.join(folderZPlikami(tmp, 'nad', { 'a.txt': 'a\n' }, true), 'pod');
  r = uruchom(env, wewnatrz, '--poziom', 'izolacja');
  assert.match(r.stderr, /wewnątrz innego repozytorium/);
  assert.ok(!fs.existsSync(wewnatrz));
  assert.ok(!fs.existsSync(env.PROJEKTY_LISTA));
});

test('przewodnik: pytania o projekt bez domyślnych, rekomendacja zmienia dopisek „polecane”', () => {
  // Pusta i zła odpowiedź na każde pytanie, potem: cudzy kod, bez rzeczy spoza folderu, sekrety, terminal.
  const r = przewodnik('4\n', '\n3\n2\n\nx\nn\nmoże\nt\n\n0\n2\n');
  assert.strictEqual(r.status, 0, r.stderr);
  assert.match(r.stdout, /Skąd kod\?/);
  assert.match(r.stdout, /rzeczy spoza folderu projektu \(inne foldery, aplikacje na komputerze, urządzenia, docker\)\? \[t\/n\]/);
  assert.match(r.stdout, /sekretów albo ważnych danych \(klucze, dostęp do serwerów, pieniądze\)\? \[t\/n\]/);
  assert.match(r.stdout, /Gdzie pracujesz z Claude'em\?/);
  assert.strictEqual((r.stdout.match(/Wpisz 1 albo 2\./g) || []).length, 4);
  assert.strictEqual((r.stdout.match(/Wpisz t albo n\./g) || []).length, 3);
  assert.match(r.stdout, /Polecam: 4\. Kontener – /);
  assert.match(r.stdout, /^ 4\. Kontener – .*\(polecane dla tego projektu\)$/m);
  assert.strictEqual((r.stdout.match(/polecane/g) || []).length, 1);
  assert.match(r.stdout, /POZIOM=kontener$/m);
  const koniec = przewodnik('', '1\nt\n');
  assert.notStrictEqual(koniec.status, 0, 'koniec wejścia w pytaniach to błąd');
});

test('rekomendacja: wszystkie 16 kombinacji odpowiedzi', () => {
  const oczekiwane = [];
  for (const kod of ['wlasny', 'cudzy']) for (const poza of ['t', 'n']) for (const sekrety of ['t', 'n'])
    for (const gdzie of ['aplikacja', 'terminal']) {
      let poziom;
      if (poza === 't') poziom = 'izolacja';
      else if (kod === 'cudzy') poziom = gdzie === 'terminal' ? 'kontener' : 'izolacja';
      else poziom = 'izolacja';
      oczekiwane.push([kod, poza, sekrety, gdzie, poziom]);
    }
  assert.strictEqual(oczekiwane.length, 16);
  const skrypt = oczekiwane.map(([k, p, s, g]) => `echo "$(poziom_polecany ${k} ${p} ${s} ${g})|$(poziom_powod ${k} ${p} ${s} ${g})"`).join('\n');
  const r = spawnSync('bash', ['-c', `. "${POZIOMY}"\n${skrypt}`], { encoding: 'utf8' });
  assert.strictEqual(r.status, 0, r.stderr);
  const wyniki = r.stdout.trim().split('\n').map(l => l.split('|'));
  const NUMERY = { izolacja: 1, pytania: 2, swobodnie: 3, kontener: 4 };
  oczekiwane.forEach(([kod, poza, sekrety, gdzie, poziom], i) => {
    const [polecany, powod] = wyniki[i];
    assert.strictEqual(polecany, poziom, `${kod} ${poza} ${sekrety} ${gdzie}`);
    assert.match(powod, new RegExp(`^Polecam: ${NUMERY[poziom]}\\. .+ – .+\\.$`));
    if (kod === 'cudzy' && poza === 'n' && gdzie === 'aplikacja') assert.match(powod, /kontener odpada, bo działa tylko w terminalu/);
    if (poza === 't') assert.match(powod, /wyjątk.*edytor/);
  });
  assert.ok(!wyniki.some(([p]) => p === 'swobodnie'), 'swobodnie nigdy nie jest polecane automatycznie');
  assert.ok(!wyniki.some(([p]) => p === 'pytania'), 'pytania nie są polecane automatycznie (za dużo zgód)');
});

// Stałe zapisy sprzed przeniesienia opisów do skrypty/poziomy-opisy.txt: przewodnik ma wyglądać tak samo.
test('opisy poziomów z pliku danych: zdania, szczegóły i ekran przewodnika bez zmian', () => {
  const dane = path.join(CENTRALA, 'testy', 'dane');
  const opisy = spawnSync('bash', ['-c',
    `. "${POZIOMY}"; for p in "\${POZIOMY[@]}"; do printf '[%s]\\n' "$p"; poziom_zdanie "$p"; poziom_szczegoly "$p"; done`],
  { encoding: 'utf8' });
  assert.strictEqual(opisy.status, 0, opisy.stderr);
  assert.strictEqual(opisy.stdout, czytaj(dane, 'opisy-poziomow.txt'));
  const r = przewodnik('?1\n?2\n?3\n?4\n1\n');
  assert.strictEqual(r.status, 0, r.stderr);
  assert.strictEqual(r.stdout, czytaj(dane, 'przewodnik-poziomow.txt') + 'POZIOM=izolacja\n');
});

// PATH z dowiązaniami do /usr/bin bez wybranych programów (do udawania braku bwrap i socat).
function pathBez(tmp, ...bez) {
  const bin = path.join(tmp, 'bin');
  fs.mkdirSync(bin);
  for (const n of fs.readdirSync('/usr/bin')) if (!bez.includes(n)) fs.symlinkSync(path.join('/usr/bin', n), path.join(bin, n));
  return bin;
}

test('ostrzeżenie o sandboksie: tylko izolacja na Linuksie i tylko z brakującymi programami', { skip: process.platform !== 'linux' }, () => {
  const { tmp } = srodowisko();
  const bin = pathBez(tmp, 'bwrap', 'socat');
  fs.writeFileSync(path.join(bin, 'bwrap'), '#!/bin/sh\n', { mode: 0o755 });
  const r = spawnSync('bash', ['-c', `. "${POZIOMY}"; for p in izolacja pytania kontener; do echo "[$p]"; ostrzezenie_sandboksa $p; done`],
    { encoding: 'utf8', env: { ...process.env, PATH: bin } });
  assert.strictEqual(r.status, 0, r.stderr);
  const [, izolacja, pytania, kontener] = r.stdout.split(/\[\w+\]\n/);
  assert.match(izolacja, /^Uwaga: .*socat/);
  assert.doesNotMatch(izolacja, /brak: bwrap/);
  assert.match(izolacja, /bubblewrap i socat/);
  assert.strictEqual(pytania, '');
  assert.strictEqual(kontener, '');
  fs.writeFileSync(path.join(bin, 'socat'), '#!/bin/sh\n', { mode: 0o755 });
  const pelne = spawnSync('bash', ['-c', `. "${POZIOMY}"; ostrzezenie_sandboksa izolacja`],
    { encoding: 'utf8', env: { ...process.env, PATH: bin } });
  assert.strictEqual(pelne.stdout, '', 'z obydwoma programami bez ostrzeżenia');
});

// Plik w formacie /etc/os-release z podanymi ID i ID_LIKE.
function osRelease(tmp, id, idLike = '') {
  const plik = path.join(tmp, `os-release-${id}`);
  fs.writeFileSync(plik, `NAME="Atrapa"\nID=${id}\n${idLike ? `ID_LIKE="${idLike}"\n` : ''}`);
  return plik;
}

test('komenda instalacji: menedżer pakietów z /etc/os-release, tylko brakujące pakiety', () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'osrel-'));
  const komenda = (plik, ...brak) => spawnSync('bash', ['-c', `. "${POZIOMY}"; komenda_instalacji "$@"`, 'x', ...brak],
    { encoding: 'utf8', env: { ...process.env, OS_RELEASE: plik } }).stdout;
  assert.strictEqual(komenda(osRelease(tmp, 'cachyos', 'arch'), 'bwrap', 'socat'), 'sudo pacman -S --needed bubblewrap socat\n');
  assert.strictEqual(komenda(osRelease(tmp, 'arch'), 'socat'), 'sudo pacman -S --needed socat\n');
  assert.strictEqual(komenda(osRelease(tmp, 'ubuntu', 'debian'), 'bwrap'), 'sudo apt install bubblewrap\n');
  assert.strictEqual(komenda(osRelease(tmp, 'debian'), 'bwrap', 'socat'), 'sudo apt install bubblewrap socat\n');
  assert.strictEqual(komenda(osRelease(tmp, 'fedora'), 'socat'), 'sudo dnf install socat\n');
  assert.strictEqual(komenda(osRelease(tmp, 'opensuse-tumbleweed', 'opensuse suse'), 'socat'), 'sudo zypper install socat\n');
  assert.strictEqual(komenda(osRelease(tmp, 'gentoo'), 'socat'), '', 'nieznany system: bez komendy');
  assert.strictEqual(komenda(path.join(tmp, 'brak'), 'socat'), '', 'brak pliku: bez komendy');
});

test('przewodnik: izolacja bez socat czeka na instalację; Enter sprawdza znowu, p pomija, koniec wejścia idzie dalej', { skip: process.platform !== 'linux' }, () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'pauza-'));
  const bin = pathBez(tmp, 'bwrap', 'socat');
  fs.writeFileSync(path.join(bin, 'bwrap'), '#!/bin/sh\n', { mode: 0o755 });
  let r = przewodnik('1\n\np\n', PROJEKT_WLASNY, bin);
  assert.strictEqual(r.status, 0, r.stderr);
  assert.match(r.stdout, /brak: socat/);
  assert.match(r.stdout, /drugim terminalu/);
  assert.match(r.stdout, /Nadal brak: socat/);
  assert.match(r.stdout, /POZIOM=izolacja\n$/);
  r = przewodnik('1\n', PROJEKT_WLASNY, bin);
  assert.strictEqual(r.status, 0, 'koniec wejścia w pauzie nie przerywa zakładania');
  assert.match(r.stdout, /POZIOM=izolacja\n$/);
  r = przewodnik('2\n', PROJEKT_WLASNY, bin);
  assert.doesNotMatch(r.stdout, /drugim terminalu/, 'inny poziom: bez pauzy');
  assert.doesNotMatch(przewodnik('1\n').stdout, /drugim terminalu/, 'z obydwoma programami: bez pauzy');
});

test('pauza na sandboks: po instalacji Enter potwierdza i kończy pauzę', () => {
  // brak_sandboksa podmieniony: za pierwszym razem brak socat, potem nic.
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'pauza-'));
  const licznik = path.join(tmp, 'licznik');
  const r = spawnSync('bash', ['-c', `. "${POZIOMY}"
    brak_sandboksa() { if [ -e "${licznik}" ]; then return 0; fi; : > "${licznik}"; echo socat; }
    czekaj_na_sandboks izolacja; echo "kod=$?"`], { encoding: 'utf8', input: '\n' });
  assert.match(r.stdout, /brak: socat/);
  assert.match(r.stdout, /Są bubblewrap i socat/);
  assert.match(r.stdout, /kod=0\n$/);
});

test('zakładanie projektu z izolacją bez bwrap i socat kończy się ostrzeżeniem, nie błędem', { skip: process.platform !== 'linux' }, () => {
  const { tmp, env } = srodowisko();
  const r = uruchom({ ...env, PATH: pathBez(tmp, 'bwrap', 'socat') }, 'bez-sandboksa', '--poziom', 'izolacja');
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.match(r.stdout, /Uwaga: .*brak: bwrap socat/);
  const zPytaniami = uruchom({ ...env, PATH: pathBez(fs.mkdtempSync(path.join(tmp, 'p-')), 'bwrap', 'socat') }, 'pytajacy', '--poziom', 'pytania');
  assert.strictEqual(zPytaniami.status, 0, zPytaniami.stderr + zPytaniami.stdout);
  assert.doesNotMatch(zPytaniami.stdout, /bubblewrap/);
});
