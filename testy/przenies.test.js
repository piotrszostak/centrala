// Testy ./przenies: dwa katalogi domowe udają dwa komputery, a podstawione ssh uruchamia komendy w drugim (bez sieci).
'use strict';
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawnSync } = require('child_process');

const SKRYPT = path.resolve(__dirname, '..', 'przenies');

// Podstawione ssh: pomija opcje i nazwę komputera, resztę wykonuje w katalogu domowym „drugiego komputera”.
const SSH = `#!/usr/bin/env bash
printf '%s\\n' "$*" >> "$DZIENNIK_SSH"
[ -z "\${SSH_PADA:-}" ] || { echo "ssh: connect to host laptop port 22: Connection refused" >&2; exit 255; }
while [ $# -gt 0 ]; do
  case "$1" in
    -o | -l | -p) shift 2 ;;
    -O) exit 0 ;;
    -*) shift ;;
    *) break ;;
  esac
done
shift
export HOME="$HOME_DRUGIEGO"
cd "$HOME"
exec sh -c "$*"
`;
const PACMAN = `#!/usr/bin/env bash
cat "$HOME/pacman$1" 2>/dev/null || true
`;

function git(dir, ...args) {
  const r = spawnSync('git', ['-C', dir, ...args], { encoding: 'utf8' });
  assert.strictEqual(r.status, 0, r.stderr);
  return r.stdout.trim();
}
function pisz(plik, tresc) {
  fs.mkdirSync(path.dirname(plik), { recursive: true });
  fs.writeFileSync(plik, tresc);
}
const czytaj = plik => fs.readFileSync(plik, 'utf8');

function komputery() {
  const baza = fs.mkdtempSync(path.join(os.tmpdir(), 'przenies-'));
  for (const k of ['tu', 'tam']) fs.mkdirSync(path.join(baza, k, 'sandbox'), { recursive: true });
  for (const [nazwa, tresc] of [['ssh', SSH], ['pacman', PACMAN]]) {
    pisz(path.join(baza, 'bin', nazwa), tresc);
    fs.chmodSync(path.join(baza, 'bin', nazwa), 0o755);
  }
  return { baza, tu: path.join(baza, 'tu'), tam: path.join(baza, 'tam') };
}
function projekt(home, nazwa) {
  const dir = path.join(home, 'sandbox', nazwa);
  pisz(path.join(dir, '.gitignore'), 'HANDOVER.md\n.env\nnode_modules/\n');
  pisz(path.join(dir, 'plik.txt'), 'pierwsza wersja\n');
  git(dir, 'init', '-q', '-b', 'main');
  git(dir, 'config', 'user.name', 'Test');
  git(dir, 'config', 'user.email', 'test@example.com');
  zapisz(dir, 'start');
  return dir;
}
function zapisz(dir, opis) {
  git(dir, 'add', '-A');
  git(dir, 'commit', '-q', '--allow-empty', '-m', opis);
}
function uruchom(k, { odpowiedz = 'tak\n', odwrotnie = false, args = ['laptop'], env = {} } = {}) {
  const [zrodlo, cel] = odwrotnie ? [k.tam, k.tu] : [k.tu, k.tam];
  const srodowisko = {
    ...process.env, HOME: zrodlo, HOME_DRUGIEGO: cel, DZIENNIK_SSH: path.join(k.baza, 'ssh.log'),
    PATH: `${path.join(k.baza, 'bin')}:${process.env.PATH}`, PROJEKTY_LISTA: path.join(k.baza, 'brak.lista'), ...env,
  };
  delete srodowisko.PROJEKTY_DIR;
  return spawnSync(SKRYPT, args, { encoding: 'utf8', input: odpowiedz, env: srodowisko });
}
function udane(r) {
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  return r.stdout;
}
const naDrugim = (k, nazwa, ...reszta) => path.join(k.tam, 'sandbox', nazwa, ...reszta);
function kopie(home) {
  const dir = path.join(home, 'sandbox-kopia');
  return fs.existsSync(dir) ? fs.readdirSync(dir).sort() : [];
}

test('nowy projekt trafia na drugi komputer w całości, z notatką, .env i zależnościami', () => {
  const k = komputery();
  const alfa = projekt(k.tu, 'alfa');
  pisz(path.join(alfa, 'HANDOVER.md'), 'notatka\n');
  pisz(path.join(alfa, '.env'), 'X=1\n');
  pisz(path.join(alfa, 'node_modules/a/index.js'), '1\n');
  pisz(path.join(alfa, 'w-toku.txt'), 'niezacommitowane\n');
  udane(uruchom(k));
  for (const p of ['HANDOVER.md', '.env', 'node_modules/a/index.js', 'w-toku.txt', 'plik.txt']) {
    assert.strictEqual(czytaj(naDrugim(k, 'alfa', p)), czytaj(path.join(alfa, p)));
  }
  assert.strictEqual(git(naDrugim(k, 'alfa'), 'rev-parse', 'HEAD'), git(alfa, 'rev-parse', 'HEAD'));
});

test('bez „tak” nic się nie zmienia na żadnym komputerze', () => {
  for (const odpowiedz of ['', 'nie\n', '\n']) {
    const k = komputery();
    const alfa = projekt(k.tu, 'alfa');
    const przed = fs.readdirSync(path.join(alfa, '.git')).sort();
    const wynik = udane(uruchom(k, { odpowiedz }));
    assert.match(wynik, /alfa/);
    assert.match(wynik, /[Nn]iczego nie wysłano/);
    assert.ok(!fs.existsSync(naDrugim(k, 'alfa')));
    assert.deepStrictEqual(kopie(k.tam), []);
    assert.deepStrictEqual(fs.readdirSync(path.join(alfa, '.git')).sort(), przed);
  }
});

test('commit tylko na drugim komputerze: projekt pominięty i opisany, reszta wysłana', () => {
  const k = komputery();
  const alfa = projekt(k.tu, 'alfa');
  projekt(k.tu, 'beta');
  udane(uruchom(k));
  zapisz(naDrugim(k, 'alfa'), 'zamknięcie projektu');
  const tam = git(naDrugim(k, 'alfa'), 'rev-parse', 'HEAD');
  pisz(path.join(alfa, 'plik.txt'), 'druga\n');
  zapisz(alfa, 'praca tutaj');
  pisz(path.join(k.tu, 'sandbox/beta/plik.txt'), 'druga\n');
  const wynik = udane(uruchom(k));
  assert.match(wynik, /alfa[\s\S]*zamknięcie projektu/);
  assert.strictEqual(git(naDrugim(k, 'alfa'), 'rev-parse', 'HEAD'), tam);
  assert.strictEqual(czytaj(naDrugim(k, 'beta', 'plik.txt')), 'druga\n');
});

test('commit tylko na bocznej gałęzi albo w schowku drugiego komputera też zatrzymuje projekt', () => {
  for (const rodzaj of ['gałąź', 'schowek', 'starszy schowek']) {
    const k = komputery();
    projekt(k.tu, 'alfa');
    udane(uruchom(k));
    const tam = naDrugim(k, 'alfa');
    if (rodzaj === 'gałąź') {
      git(tam, 'checkout', '-q', '-b', 'boczna');
      zapisz(tam, 'na bocznej');
      git(tam, 'checkout', '-q', 'main');
    } else {
      pisz(path.join(tam, 'plik.txt'), 'schowane\n');
      git(tam, 'stash');
    }
    const wynik = udane(uruchom(k));
    assert.match(wynik, /Pomin[\s\S]*alfa/, rodzaj);
    if (rodzaj === 'gałąź') git(tam, 'rev-parse', 'boczna');
    else assert.notStrictEqual(git(tam, 'stash', 'list'), '');
  }
});

test('niezacommitowana zmiana tylko na drugim komputerze: projekt pominięty, plik nazwany', () => {
  for (const plik of ['plik.txt', 'nowy.txt', 'folder ze spacją/żółw.txt']) {
    const k = komputery();
    projekt(k.tu, 'alfa');
    udane(uruchom(k));
    pisz(naDrugim(k, 'alfa', plik), 'praca na laptopie\n');
    const wynik = udane(uruchom(k));
    assert.match(wynik, /Pomin[\s\S]*alfa/);
    assert.ok(wynik.includes(plik), wynik);
    assert.strictEqual(czytaj(naDrugim(k, 'alfa', plik)), 'praca na laptopie\n');
  }
});

test('praca tam i z powrotem: zmiany z poprzednich przenosin nie blokują', () => {
  const k = komputery();
  const alfa = projekt(k.tu, 'alfa');
  pisz(path.join(alfa, 'plik.txt'), 'w toku\n');
  udane(uruchom(k));
  // Na drugim: dokończone i zacommitowane; tutaj dalej leży wersja „w toku”.
  pisz(naDrugim(k, 'alfa', 'plik.txt'), 'gotowe\n');
  zapisz(naDrugim(k, 'alfa'), 'gotowe');
  assert.doesNotMatch(udane(uruchom(k, { odwrotnie: true })), /Pomin/);
  assert.strictEqual(czytaj(path.join(alfa, 'plik.txt')), 'gotowe\n');
  assert.strictEqual(git(alfa, 'log', '-1', '--format=%s'), 'gotowe');
  // Dalsza praca w toku tutaj nadpisuje poprzednią wersję w toku na drugim.
  for (const wersja of ['a\n', 'b\n', 'c\n']) {
    pisz(path.join(alfa, 'plik.txt'), wersja);
    assert.doesNotMatch(udane(uruchom(k)), /Pomin/);
    assert.strictEqual(czytaj(naDrugim(k, 'alfa', 'plik.txt')), wersja);
  }
});

test('commit poprawiony tutaj (amend) po przenosinach nie blokuje', () => {
  const k = komputery();
  const alfa = projekt(k.tu, 'alfa');
  zapisz(alfa, 'literówka');
  udane(uruchom(k));
  git(alfa, 'commit', '-q', '--amend', '--allow-empty', '-m', 'poprawione');
  assert.doesNotMatch(udane(uruchom(k)), /Pomin/);
  assert.strictEqual(git(naDrugim(k, 'alfa'), 'log', '-1', '--format=%s'), 'poprawione');
});

test('tutaj commit tylko pobrany (origin), a na drugim już w gałęzi: projekt pominięty', () => {
  const k = komputery();
  const alfa = projekt(k.tu, 'alfa');
  udane(uruchom(k));
  zapisz(naDrugim(k, 'alfa'), 'nowszy');
  git(alfa, 'fetch', '-q', naDrugim(k, 'alfa'), 'main:refs/remotes/origin/main');
  assert.match(udane(uruchom(k)), /Pomin[\s\S]*nowszy/);
  assert.strictEqual(git(naDrugim(k, 'alfa'), 'log', '-1', '--format=%s'), 'nowszy');
});

test('zmiana w dodatkowym drzewie roboczym (worktree) na drugim zatrzymuje projekt', () => {
  const k = komputery();
  const alfa = projekt(k.tu, 'alfa');
  pisz(path.join(alfa, '.gitignore'), 'HANDOVER.md\n.claude/worktrees/\n');
  zapisz(alfa, 'ignorowane');
  udane(uruchom(k));
  const drzewo = naDrugim(k, 'alfa', '.claude/worktrees/x');
  git(naDrugim(k, 'alfa'), 'worktree', 'add', '-q', '-b', 'x', drzewo);
  pisz(path.join(drzewo, 'plik.txt'), 'praca podagenta\n');
  assert.match(udane(uruchom(k)), /Pomin[\s\S]*worktrees\/x\/plik\.txt/);
  assert.strictEqual(czytaj(path.join(drzewo, 'plik.txt')), 'praca podagenta\n');
});

test('commit na odłączonym HEAD drzewa roboczego poza projektem zatrzymuje projekt; tytuł z U+2028 nie psuje porównania', () => {
  const k = komputery();
  const alfa = projekt(k.tu, 'alfa');
  zapisz(alfa, 'tytuł\u2028wklejony');
  udane(uruchom(k));
  assert.doesNotMatch(udane(uruchom(k)), /Pomin/);
  const drzewo = path.join(k.baza, 'poza');
  git(naDrugim(k, 'alfa'), 'worktree', 'add', '-q', '--detach', drzewo);
  zapisz(drzewo, 'odłączony');
  assert.match(udane(uruchom(k)), /Pomin[\s\S]*odłączony/);
});

test('zastąpione i usunięte pliki trafiają do kopii, a pliki spoza gita są nazwane przed pytaniem', () => {
  const k = komputery();
  const alfa = projekt(k.tu, 'alfa');
  udane(uruchom(k));
  pisz(path.join(alfa, 'HANDOVER.md'), 'stąd\n');
  pisz(naDrugim(k, 'alfa', 'HANDOVER.md'), 'z laptopa\n');
  pisz(naDrugim(k, 'alfa', '.env'), 'SEKRET=1\n');
  const proba = udane(uruchom(k, { odpowiedz: 'nie\n' }));
  assert.match(proba, /HANDOVER\.md/);
  assert.match(proba, /\.env/);
  assert.doesNotMatch(proba, /SEKRET/);
  udane(uruchom(k));
  assert.strictEqual(czytaj(naDrugim(k, 'alfa', 'HANDOVER.md')), 'stąd\n');
  assert.ok(!fs.existsSync(naDrugim(k, 'alfa', '.env')));
  const kopia = path.join(k.tam, 'sandbox-kopia', kopie(k.tam).at(-1), 'sandbox/alfa');
  assert.strictEqual(czytaj(path.join(kopia, 'HANDOVER.md')), 'z laptopa\n');
  assert.strictEqual(czytaj(path.join(kopia, '.env')), 'SEKRET=1\n');
});

test('praca w repozytorium w środku projektu i w submodule zatrzymuje projekt', () => {
  const k = komputery();
  const alfa = projekt(k.tu, 'alfa');
  const lib = projekt(path.join(k.baza, 'lib'), 'lib');
  git(alfa, '-c', 'protocol.file.allow=always', 'submodule', '--quiet', 'add', lib, 'sub');
  zapisz(alfa, 'submoduł');
  fs.cpSync(lib, path.join(alfa, 'w-srodku'), { recursive: true });
  udane(uruchom(k));
  assert.doesNotMatch(udane(uruchom(k)), /Pomin/);
  for (const repo of ['sub', 'w-srodku']) {
    const plik = naDrugim(k, 'alfa', repo, 'plik.txt');
    pisz(plik, 'laptop\n');
    assert.match(udane(uruchom(k)), new RegExp(`Pomin[\\s\\S]*${repo}`));
    assert.strictEqual(czytaj(plik), 'laptop\n');
    git(path.dirname(plik), '-c', 'user.name=T', '-c', 'user.email=t@example.com', 'commit', '-qam', 'tam');
    assert.match(udane(uruchom(k)), new RegExp(`Pomin[\\s\\S]*${repo}`));
    git(path.dirname(plik), 'reset', '-q', '--hard', 'HEAD~1');
  }
});

test('zmiana w ignorowanym folderze jest nazwana przed pytaniem i trafia do kopii', () => {
  const k = komputery();
  const alfa = projekt(k.tu, 'alfa');
  pisz(path.join(alfa, 'node_modules/żółw.js'), 'stąd\n');
  udane(uruchom(k));
  assert.doesNotMatch(udane(uruchom(k)), /node_modules/);
  pisz(naDrugim(k, 'alfa', 'node_modules/żółw.js'), 'z laptopa\n');
  pisz(naDrugim(k, 'alfa', 'node_modules/nowy.js'), 'x\n');
  assert.match(udane(uruchom(k)), /node_modules\/ \(2 pliki\)[\s\S]*Wpisz/);
  assert.strictEqual(czytaj(path.join(k.tam, 'sandbox-kopia', kopie(k.tam).at(-1), 'sandbox/alfa/node_modules/żółw.js')), 'z laptopa\n');
});

test('folder bez dostępu w jednym projekcie nie zatrzymuje pozostałych', () => {
  const k = komputery();
  const zamkniety = path.join(projekt(k.tu, 'alfa'), 'node_modules/zamkniety');
  projekt(k.tu, 'beta');
  fs.mkdirSync(zamkniety, { recursive: true });
  fs.chmodSync(zamkniety, 0o000);
  const r = uruchom(k);
  fs.chmodSync(zamkniety, 0o755);
  assert.match(udane(r), /Pomin[\s\S]*alfa[\s\S]*Permission denied/);
  assert.ok(fs.existsSync(naDrugim(k, 'beta', 'plik.txt')) && !fs.existsSync(naDrugim(k, 'alfa')));
});

test('zostają trzy ostatnie kopie, cudzych folderów w sandbox-kopia skrypt nie rusza', () => {
  const k = komputery();
  const alfa = projekt(k.tu, 'alfa');
  udane(uruchom(k));
  for (const n of ['2026-01-01-100000', '2026-01-02-100000', '2026-01-03-100000', 'moje']) {
    pisz(path.join(k.tam, 'sandbox-kopia', n, 'x'), 'x');
  }
  pisz(path.join(alfa, 'plik.txt'), 'zmiana\n');
  udane(uruchom(k));
  const zostaly = kopie(k.tam);
  assert.strictEqual(zostaly.length, 4, zostaly.join(' '));
  assert.ok(zostaly.includes('moje') && zostaly.includes('2026-01-03-100000') && !zostaly.includes('2026-01-01-100000'));
});

test('projekt tylko na drugim komputerze zostaje nietknięty i jest wymieniony', () => {
  const k = komputery();
  projekt(k.tu, 'alfa');
  projekt(k.tam, 'gamma');
  assert.match(udane(uruchom(k)), /gamma/);
  assert.strictEqual(czytaj(naDrugim(k, 'gamma', 'plik.txt')), 'pierwsza wersja\n');
});

test('folder bez gita: nowy się kopiuje, istniejący na drugim jest pomijany', () => {
  const k = komputery();
  pisz(path.join(k.tu, 'sandbox/luzem/a.txt'), '1\n');
  udane(uruchom(k));
  assert.strictEqual(czytaj(naDrugim(k, 'luzem', 'a.txt')), '1\n');
  pisz(path.join(k.tu, 'sandbox/luzem/a.txt'), '2\n');
  assert.match(udane(uruchom(k)), /Pomin[\s\S]*luzem/);
  assert.strictEqual(czytaj(naDrugim(k, 'luzem', 'a.txt')), '1\n');
});

test('~/.claude: zasady, skille, mapa i hooki tak; ustawienia tylko jako różnice bez wartości; logowanie i rozmowy nie', () => {
  const k = komputery();
  projekt(k.tu, 'alfa');
  const c = path.join(k.tu, '.claude'), d = path.join(k.tam, '.claude');
  for (const p of ['CLAUDE.md', 'MOJA-KONFIGURACJA.md', 'skills/szkic/SKILL.md', 'hooks/h.js', 'projects/r.jsonl', '.credentials.json']) {
    pisz(path.join(c, p), 'nowe\n');
  }
  pisz(path.join(c, 'settings.json'), JSON.stringify({ env: { TOKEN: 'tajne-tu' }, attribution: { commit: '' } }));
  pisz(path.join(d, 'settings.json'), JSON.stringify({ env: { TOKEN: 'tajne-tam' }, model: 'x' }));
  pisz(path.join(d, 'CLAUDE.md'), 'stare\n');
  pisz(path.join(d, 'skills/tylko-tam/SKILL.md'), 'x\n');
  const ustawienia = czytaj(path.join(d, 'settings.json'));
  const wynik = udane(uruchom(k));
  for (const p of ['CLAUDE.md', 'MOJA-KONFIGURACJA.md', 'skills/szkic/SKILL.md', 'hooks/h.js']) {
    assert.strictEqual(czytaj(path.join(d, p)), 'nowe\n');
  }
  assert.ok(!fs.existsSync(path.join(d, 'projects')) && !fs.existsSync(path.join(d, '.credentials.json')));
  assert.ok(fs.existsSync(path.join(d, 'skills/tylko-tam/SKILL.md')));
  assert.strictEqual(czytaj(path.join(d, 'settings.json')), ustawienia);
  assert.match(wynik, /env\.TOKEN/);
  assert.match(wynik, /attribution\.commit/);
  assert.match(wynik, /model/);
  assert.doesNotMatch(wynik, /tajne/);
  assert.strictEqual(czytaj(path.join(k.tam, 'sandbox-kopia', kopie(k.tam)[0], '.claude/CLAUDE.md')), 'stare\n');
});

test('brakujące programy: narzędzia z komendą pacman, AUR osobno', () => {
  const k = komputery();
  projekt(k.tu, 'alfa');
  pisz(path.join(k.tu, 'pacman-Qq'), 'git\njdk21-openjdk\nblender\njakis-aur\nzaleznosc\n');
  pisz(path.join(k.tu, 'pacman-Qqe'), 'git\njdk21-openjdk\nblender\njakis-aur\n');
  pisz(path.join(k.tu, 'pacman-Qqm'), 'jakis-aur\n');
  pisz(path.join(k.tam, 'pacman-Qq'), 'git\n');
  const wynik = udane(uruchom(k));
  assert.match(wynik, /sudo pacman -S --needed jdk21-openjdk\n/);
  assert.match(wynik, /blender/);
  assert.match(wynik, /AUR.*jakis-aur/);
  assert.doesNotMatch(wynik, /zaleznosc/);
});

test('błędy: brak połączenia, brak nazwy komputera, ten sam komputer', () => {
  const k = komputery();
  projekt(k.tu, 'alfa');
  const bez = uruchom(k, { env: { SSH_PADA: '1' } });
  assert.strictEqual(bez.status, 1);
  assert.match(bez.stderr, /Connection refused/);
  assert.match(bez.stderr, /drugi-komputer\.md/);
  assert.strictEqual(uruchom(k, { args: [] }).status, 1);
  assert.strictEqual(uruchom(k, { args: ['-oProxyCommand=x'] }).status, 1);
  const ten = uruchom(k, { env: { HOME_DRUGIEGO: k.tu } });
  assert.strictEqual(ten.status, 1);
  assert.match(ten.stderr, /ten sam komputer/);
});

test('nieudane kopiowanie projektu: kod błędu, bez zapisu o udanych przenosinach, stare kopie zostają', () => {
  const k = komputery();
  const alfa = projekt(k.tu, 'alfa');
  udane(uruchom(k));
  for (const n of ['2026-01-01-100000', '2026-01-02-100000', '2026-01-03-100000']) pisz(path.join(k.tam, 'sandbox-kopia', n, 'x'), 'x');
  const zapis = path.join(alfa, '.git/centrala-przenies.json');
  const przed = czytaj(zapis);
  pisz(path.join(alfa, 'zamkniety.txt'), 'x\n');
  fs.chmodSync(path.join(alfa, 'zamkniety.txt'), 0o000);
  const r = uruchom(k);
  fs.chmodSync(path.join(alfa, 'zamkniety.txt'), 0o644);
  assert.strictEqual(r.status, 1, r.stdout);
  assert.match(r.stdout + r.stderr, /alfa/);
  assert.strictEqual(czytaj(zapis), przed);
  assert.ok(kopie(k.tam).includes('2026-01-01-100000'));
});
