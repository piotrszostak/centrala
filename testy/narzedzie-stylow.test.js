// Testy narzędzia stylów projektu (wzor/narzedzia/style-zmienne.js) i jego miejsca w bramce, w ./zaloz-projekt
// i w ./aktualizuj-projekt: kolory, odstępy i zaokrąglenia tylko ze zmiennych w :root, stare miejsca z listy wyjątków.
// Uruchom: node --test testy/narzedzie-stylow.test.js
'use strict';
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');

const CENTRALA = path.resolve(__dirname, '..');
const NARZEDZIE = path.join(CENTRALA, 'wzor', 'narzedzia', 'style-zmienne.js');
const SZABLON_LISTY = path.join(CENTRALA, 'wzor', 'narzedzia', 'style-wyjatki.txt');
const S = require(NARZEDZIE);

const czytaj = (...p) => fs.readFileSync(path.join(...p), 'utf8');

function srodowisko(t) {
  const tmp = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), 'style-')));
  t.after(() => fs.rmSync(tmp, { recursive: true, force: true }));
  // Autor z własnego pliku konfiguracji: skrypty i hooki czytają go z gita, nie ze zmiennych GIT_AUTHOR_*.
  const gitconfig = path.join(tmp, 'gitconfig');
  fs.writeFileSync(gitconfig, '[user]\n\tname = Test\n\temail = test@example.com\n[init]\n\tdefaultBranch = main\n[commit]\n\tgpgsign = false\n');
  const env = { ...process.env, GIT_CONFIG_GLOBAL: gitconfig, PROJEKTY_DIR: path.join(tmp, 'baza'),
    PROJEKTY_LISTA: path.join(tmp, 'projekty.lista') };
  return { tmp, env };
}

function git(env, dir, ...args) {
  const r = spawnSync('git', ['-C', dir, ...args], { encoding: 'utf8', env });
  return { status: r.status, out: (r.stdout || '') + (r.stderr || ''), stdout: r.stdout };
}
function gitOk(env, dir, ...args) {
  const r = git(env, dir, ...args);
  assert.strictEqual(r.status, 0, r.out);
  return r.stdout;
}

function zapisz(dir, pliki) {
  for (const [nazwa, tresc] of Object.entries(pliki)) {
    const p = path.join(dir, nazwa);
    fs.mkdirSync(path.dirname(p), { recursive: true });
    fs.writeFileSync(p, tresc);
  }
}

// Zapisuje pliki, dodaje je i próbuje commita (przez bramkę projektu).
function commit(env, dir, pliki) {
  zapisz(dir, pliki);
  gitOk(env, dir, 'add', '--', ...Object.keys(pliki));
  return git(env, dir, 'commit', '-q', '-m', 'test');
}

const narzedzie = (env, cwd, ...args) => spawnSync('node', [NARZEDZIE, ...args], { cwd, encoding: 'utf8', env });

// Repo z bramką i narzędziem stylów ze wzoru (jak w projekcie z centrali).
function repoZBramka(env, tmp, nazwa = 'repo') {
  const dir = path.join(tmp, nazwa);
  fs.mkdirSync(dir);
  gitOk(env, dir, 'init', '-q');
  fs.cpSync(path.join(CENTRALA, 'wzor', '.githooks'), path.join(dir, '.githooks'), { recursive: true });
  fs.cpSync(path.join(CENTRALA, 'wzor', 'narzedzia'), path.join(dir, 'narzedzia'), { recursive: true });
  gitOk(env, dir, 'config', 'core.hooksPath', '.githooks');
  gitOk(env, dir, 'add', '-A');
  gitOk(env, dir, 'commit', '-q', '-m', 'start');
  return dir;
}

test('bloki <style> w .html, .svelte i .vue z prawdziwymi numerami linii; reszta pliku i inne rozszerzenia pominięte', () => {
  const html = '<p style="x">#fff</p>\n<style>\n.a { color: #fff; }\n</style>\n<script>const k = "#000";</script>\n<style lang="scss">\n.b { gap: 3px; }\n</style>\n';
  assert.deepStrictEqual(S.naruszenia(html, 'a.html').map(n => `${n.linia} ${n.deklaracja}`), ['3 color: #fff', '7 gap: 3px']);
  assert.deepStrictEqual(S.naruszenia('<script>\nlet c = "#123";\n</script>\n<style>\n:root { --c: #123; }\n.x { margin: 0 1px; }\n</style>\n', 'A.svelte'), []);
  assert.strictEqual(S.naruszenia('<template><div/></template>\n<style scoped>\n.y { border-radius: 4px; }\n</style>\n', 'b.vue')[0].linia, 3);
  assert.deepStrictEqual(S.naruszenia('const kolor = "#fff";\n', 'a.js'), []);
  assert.ok(S.plikStylu('src/x.css') && S.plikStylu('a.svelte') && S.plikStylu('b.vue') && S.plikStylu('c.html'));
  assert.ok(!S.plikStylu('Main.kt') && !S.plikStylu('a.scss') && !S.plikStylu('a.js'));
});

test('komunikat: plik, linia, co jest źle i „użyj zmiennej z :root (albo dopisz nową do skali)”', () => {
  const [kolor, odstep] = S.naruszenia('.a {\n  color: #abc;\n  padding:   7px  2px;\n}\n', 'src/app.css');
  assert.strictEqual(kolor.komunikat, 'src/app.css:2: color: #abc – surowy kolor; użyj zmiennej z :root (albo dopisz nową do skali)');
  assert.strictEqual(odstep.komunikat, 'src/app.css:3: padding: 7px 2px – odstęp albo zaokrąglenie na sztywno; użyj zmiennej z :root (albo dopisz nową do skali)');
});

test('wyjątki: klucz to plik i deklaracja (odporny na przesunięcie linii i białe znaki), liczone sztukami; nieaktualne nie blokują', () => {
  const wyjatki = S.czytajWyjatki('# komentarz\n\napp.css: padding: 8px\napp.css: padding: 8px\napp.css: color: #fff\ninny.css: gap: 2px\n');
  const tekst = '\n\n.a { padding:8px; }\n.b {\n  padding:  8px;\n}\n.c { padding: 8px; color: red; }\n';
  const wynik = S.sprawdz([{ plik: 'app.css', tekst }], wyjatki);
  assert.deepStrictEqual(wynik.nowe.map(n => n.linia), [7], 'trzecie „padding: 8px” jest nowe');
  assert.deepStrictEqual(wynik.nieaktualne, ['app.css: color: #fff'], 'poprawiony kolor; plik spoza sprawdzenia się nie liczy');
});

test('--wyjatki: lista z obecnego stanu (git i folder bez gita), bez node_modules i ukrytych folderów; pusty projekt = szablon wzoru', (t) => {
  const { tmp, env } = srodowisko(t);
  const pusty = path.join(tmp, 'pusty');
  fs.mkdirSync(pusty);
  const r0 = narzedzie(env, tmp, '--wyjatki', pusty);
  assert.strictEqual(r0.status, 0, r0.stderr);
  assert.strictEqual(r0.stdout, czytaj(SZABLON_LISTY));

  const bezGita = path.join(tmp, 'bez gita');
  zapisz(bezGita, { 'b.css': '.b { gap: 3px; }\n', 'a/index.html': '<style>\n.a { color: #fff; }\n</style>\n',
    'node_modules/x/x.css': '.x { color: #000; }\n', '.centrala/f.css': '.f { color: #000; }\n', 'ok.css': ':root { --k: #fff; }\n' });
  const r1 = narzedzie(env, tmp, '--wyjatki', bezGita);
  assert.strictEqual(r1.status, 0, r1.stderr);
  assert.ok(r1.stdout.startsWith(czytaj(SZABLON_LISTY)));
  assert.deepStrictEqual(r1.stdout.slice(czytaj(SZABLON_LISTY).length).split('\n').filter(Boolean),
    ['a/index.html: color: #fff', 'b.css: gap: 3px']);

  const zGitem = path.join(tmp, 'z gitem');
  zapisz(zGitem, { '.gitignore': 'build/\n', 'build/w.css': '.w { color: #000; }\n', 'n.css': '.n { margin: 2rem; }\n' });
  gitOk(env, zGitem, 'init', '-q');
  const r2 = narzedzie(env, tmp, '--wyjatki', zGitem);
  assert.deepStrictEqual(r2.stdout.slice(czytaj(SZABLON_LISTY).length).split('\n').filter(Boolean), ['n.css: margin: 2rem']);
});

test('sprawdzenie całego projektu bez argumentów: kod 1 przy nowym miejscu, 0 gdy wszystko ze zmiennych albo z listy', (t) => {
  const { tmp, env } = srodowisko(t);
  const dir = repoZBramka(env, tmp);
  zapisz(dir, { 'a.css': '.a { color: #fff; }\n' });
  const zle = narzedzie(env, dir);
  assert.strictEqual(zle.status, 1);
  assert.match(zle.stderr, /a\.css:1: color: #fff – surowy kolor/);
  fs.appendFileSync(path.join(dir, 'narzedzia', 'style-wyjatki.txt'), 'a.css: color: #fff\n');
  assert.strictEqual(narzedzie(env, dir).status, 0);
});

test('bramka: surowy kolor w nowym CSS zatrzymuje commit, zmienna przechodzi', (t) => {
  const { tmp, env } = srodowisko(t);
  const dir = repoZBramka(env, tmp);
  const zle = commit(env, dir, { 'src/app.css': ':root { --tlo: #fff; }\n\n.a {\n  background: #fafafa;\n}\n' });
  assert.notStrictEqual(zle.status, 0, zle.out);
  assert.match(zle.out, /src\/app\.css:4: background: #fafafa – surowy kolor; użyj zmiennej z :root \(albo dopisz nową do skali\)/);
  assert.match(zle.out, /narzedzia\/style-wyjatki\.txt/);
  assert.strictEqual(gitOk(env, dir, 'log', '--format=%s').trim().split('\n').length, 1, 'bez nowego commita');

  const dobrze = commit(env, dir, { 'src/app.css': ':root { --tlo: #fff; }\n\n.a {\n  background: var(--tlo);\n}\n' });
  assert.strictEqual(dobrze.status, 0, dobrze.out);
});

test('bramka: sprawdza wersję z commitu (git add), nie plik na dysku; inne pliki niż style jej nie dotyczą', (t) => {
  const { tmp, env } = srodowisko(t);
  const dir = repoZBramka(env, tmp);
  zapisz(dir, { 'a.svelte': '<style>\n.a { padding: 5px; }\n</style>\n' });
  gitOk(env, dir, 'add', 'a.svelte');
  zapisz(dir, { 'a.svelte': '<style>\n.a { padding: var(--odstep); }\n</style>\n' });
  const r = git(env, dir, 'commit', '-q', '-m', 'test');
  assert.notStrictEqual(r.status, 0, r.out);
  assert.match(r.out, /a\.svelte:2: padding: 5px/);
  gitOk(env, dir, 'reset', '-q');

  const js = commit(env, dir, { 'app.js': 'const kolor = "#fff";\n', 'Main.kt': 'val c = Color(0xFF00FF00)\n' });
  assert.strictEqual(js.status, 0, js.out);
});

test('bramka: stare miejsca z listy nie blokują, nowe w tym samym pliku tak; poprawione stare miejsce przechodzi', (t) => {
  const { tmp, env } = srodowisko(t);
  const dir = repoZBramka(env, tmp);
  const stary = '.a { color: #123456; }\n.b { padding: 9px; }\n';
  fs.appendFileSync(path.join(dir, 'narzedzia', 'style-wyjatki.txt'), 'style/stary.css: color: #123456\nstyle/stary.css: padding: 9px\n');
  const pierwszy = commit(env, dir, { 'style/stary.css': stary, 'narzedzia/style-wyjatki.txt': czytaj(dir, 'narzedzia', 'style-wyjatki.txt') });
  assert.strictEqual(pierwszy.status, 0, pierwszy.out);

  const przesuniety = commit(env, dir, { 'style/stary.css': '/* nowy komentarz */\n.z { color: var(--c); }\n' + stary });
  assert.strictEqual(przesuniety.status, 0, przesuniety.out);

  const nowe = commit(env, dir, { 'style/stary.css': stary + '.c { margin: 3px; }\n' });
  assert.notStrictEqual(nowe.status, 0, nowe.out);
  assert.match(nowe.out, /style\/stary\.css:3: margin: 3px/);
  assert.doesNotMatch(nowe.out, /#123456/);
  gitOk(env, dir, 'reset', '-q', '--hard');

  const poprawione = commit(env, dir, { 'style/stary.css': '.a { color: var(--c); }\n.b { padding: 9px; }\n' });
  assert.strictEqual(poprawione.status, 0, poprawione.out);
  assert.match(poprawione.out, /można usunąć/);
});

test('./zaloz-projekt: nowy projekt z pustą listą wyjątków w commicie startu; folder z kodem dostaje listę obecnych miejsc', (t) => {
  const { tmp, env } = srodowisko(t);
  const r = spawnSync(path.join(CENTRALA, 'zaloz-projekt'), ['nowy', '--poziom', 'izolacja', '--bez-przegladarki'],
    { encoding: 'utf8', env, input: '' });
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  const nowy = path.join(tmp, 'baza', 'nowy');
  assert.strictEqual(czytaj(nowy, 'narzedzia', 'style-wyjatki.txt'), czytaj(SZABLON_LISTY));
  assert.ok(gitOk(env, nowy, 'ls-files').split('\n').includes('narzedzia/style-wyjatki.txt'));
  const zle = commit(env, nowy, { 'app.css': '.a { color: #fff; }\n' });
  assert.notStrictEqual(zle.status, 0, zle.out);

  const zKodem = path.join(tmp, 'z kodem');
  zapisz(zKodem, { 'app.css': '.a { color: #fff; }\n', 'index.html': '<p>x</p>\n' });
  const r2 = spawnSync(path.join(CENTRALA, 'zaloz-projekt'), [zKodem, '--poziom', 'izolacja', '--bez-przegladarki'],
    { encoding: 'utf8', env, input: '' });
  assert.strictEqual(r2.status, 0, r2.stderr + r2.stdout);
  assert.strictEqual(czytaj(zKodem, 'narzedzia', 'style-wyjatki.txt'), czytaj(SZABLON_LISTY) + 'app.css: color: #fff\n');
});

test('./aktualizuj-projekt przy pierwszym wgraniu narzędzia: lista z obecnych miejsc w nowy/, projekt nietknięty; po naniesieniu stare nie blokują', (t) => {
  const { tmp, env } = srodowisko(t);
  // Centrala w wersji A bez narzędzia stylów, wersja B z nim.
  const centrala = path.join(tmp, 'centrala');
  fs.cpSync(CENTRALA, centrala, { recursive: true,
    filter: z => !z.split(path.sep).some(c => ['.git', '__pycache__', 'node_modules'].includes(c)) });
  const plikiNarzedzia = ['wzor/narzedzia/style-zmienne.js', 'wzor/narzedzia/style-wyjatki.txt'];
  const schowek = path.join(tmp, 'schowek');
  for (const p of plikiNarzedzia) fs.cpSync(path.join(centrala, p), path.join(schowek, p));
  for (const p of plikiNarzedzia) fs.rmSync(path.join(centrala, p));
  gitOk(env, centrala, 'init', '-q');
  gitOk(env, centrala, 'add', '-A');
  gitOk(env, centrala, 'commit', '-q', '-m', 'wersja A');

  const projekt = path.join(tmp, 'projekt');
  const z = spawnSync(path.join(centrala, 'zaloz-projekt'), [projekt, '--poziom', 'izolacja', '--bez-przegladarki'],
    { encoding: 'utf8', env, input: '' });
  assert.strictEqual(z.status, 0, z.stderr + z.stdout);
  fs.rmSync(path.join(projekt, '.centrala'), { recursive: true });
  assert.ok(!fs.existsSync(path.join(projekt, 'narzedzia', 'style-wyjatki.txt')));
  const css = '.a { color: #fff; }\n.b { padding: 6px; }\n';
  assert.strictEqual(commit(env, projekt, { 'web/app.css': css }).status, 0, 'bez narzędzia bramka nie sprawdza stylów');

  for (const p of plikiNarzedzia) fs.cpSync(path.join(schowek, p), path.join(centrala, p));
  gitOk(env, centrala, 'add', '-A');
  gitOk(env, centrala, 'commit', '-q', '-m', 'wersja B: narzędzie stylów');

  const r = spawnSync(path.join(centrala, 'aktualizuj-projekt'), [projekt], { encoding: 'utf8', env });
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  const akt = path.join(projekt, '.centrala-aktualizacja');
  const zmiany = czytaj(akt, 'zmiany.txt').split('\n');
  assert.ok(zmiany.includes('A\tnarzedzia/style-wyjatki.txt'), zmiany.join('\n'));
  assert.ok(zmiany.includes('A\tnarzedzia/style-zmienne.js'), zmiany.join('\n'));
  assert.strictEqual(czytaj(akt, 'nowy', 'narzedzia', 'style-wyjatki.txt'),
    czytaj(SZABLON_LISTY) + 'web/app.css: color: #fff\nweb/app.css: padding: 6px\n');
  assert.ok(!fs.existsSync(path.join(projekt, 'narzedzia', 'style-wyjatki.txt')), 'projekt nietknięty');

  // Naniesienie jak skill /aktualizuj-projekt: nowe pliki z nowy/, commit.
  for (const p of ['narzedzia/style-zmienne.js', 'narzedzia/style-wyjatki.txt']) fs.cpSync(path.join(akt, 'nowy', p), path.join(projekt, p));
  fs.rmSync(akt, { recursive: true });
  gitOk(env, projekt, 'add', 'narzedzia');
  assert.strictEqual(git(env, projekt, 'commit', '-q', '-m', 'aktualizacja').status, 0);

  const stare = commit(env, projekt, { 'web/app.css': '/* zmiana obok starych miejsc */\n' + css + '.c { gap: var(--odstep); }\n' });
  assert.strictEqual(stare.status, 0, stare.out);
  const nowe = commit(env, projekt, { 'web/app.css': css + '.d { color: #000; }\n' });
  assert.notStrictEqual(nowe.status, 0, nowe.out);
  assert.match(nowe.out, /web\/app\.css:3: color: #000/);

  // Projekt ma już listę (np. naniesioną edytorem), a wersja centrali jest dalej stara: nowy/ dostaje jego listę,
  // żeby skill uznał ją za naniesioną, a nie podmieniał na pustą albo świeżą (z nowymi miejscami).
  gitOk(env, projekt, 'reset', '-q', '--hard');
  fs.appendFileSync(path.join(projekt, 'narzedzia', 'style-wyjatki.txt'), 'web/inny.css: gap: 1rem\n');
  gitOk(env, projekt, 'commit', '-q', '-am', 'własny wyjątek');
  const r2 = spawnSync(path.join(centrala, 'aktualizuj-projekt'), [projekt], { encoding: 'utf8', env });
  assert.strictEqual(r2.status, 0, r2.stderr + r2.stdout);
  assert.strictEqual(czytaj(akt, 'nowy', 'narzedzia', 'style-wyjatki.txt'), czytaj(projekt, 'narzedzia', 'style-wyjatki.txt'));
});

test('projekt z "type": "module" w package.json: narzędzie zostaje w CommonJS – bramka i ./zaloz-projekt działają', (t) => {
  const { tmp, env } = srodowisko(t);
  const modul = { 'package.json': '{ "name": "x", "type": "module" }\n' };
  const dir = repoZBramka(env, tmp);
  const dobre = commit(env, dir, { ...modul, 'app.css': ':root { --k: #fff; }\n.a { color: var(--k); }\n' });
  assert.strictEqual(dobre.status, 0, dobre.out);
  const zle = commit(env, dir, { 'app.css': '.a { color: #fff; }\n' });
  assert.notStrictEqual(zle.status, 0, zle.out);
  assert.match(zle.out, /app\.css:1: color: #fff/);

  const zKodem = path.join(tmp, 'z modulem');
  zapisz(zKodem, { ...modul, 'app.css': '.a { color: #fff; }\n' });
  const r = spawnSync(path.join(CENTRALA, 'zaloz-projekt'), [zKodem, '--poziom', 'izolacja', '--bez-przegladarki'],
    { encoding: 'utf8', env, input: '' });
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.strictEqual(czytaj(zKodem, 'narzedzia', 'style-wyjatki.txt'), czytaj(SZABLON_LISTY) + 'app.css: color: #fff\n');
  assert.deepStrictEqual(JSON.parse(czytaj(zKodem, 'narzedzia', 'package.json')), { type: 'commonjs' });
});
