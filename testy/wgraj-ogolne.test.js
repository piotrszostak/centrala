// Testy ./wgraj-ogolne na próbnym katalogu domowym w folderze tymczasowym.
'use strict';
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawnSync } = require('child_process');

const CENTRALA = path.resolve(__dirname, '..');
const SKRYPT = path.join(CENTRALA, 'wgraj-ogolne');
const ZRODLO = path.join(CENTRALA, 'skrypty', 'globalne', 'skills');

function dom() {
  return fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), 'globalne-')));
}

// Odpowiedź na pytanie o zasady ogólne idzie na wejście; domyślnie Enter (zostaw). Zapamiętany wybór wersji
// trafia do pliku w próbnym katalogu domowym zamiast do centrali (GLOBALNE_WYBOR).
const wybor = home => path.join(home, 'zasady-globalne.wybor');
function uruchom(home, wejscie = '') {
  return spawnSync(SKRYPT, [], { encoding: 'utf8', input: wejscie, env: { ...process.env, HOME: home, GLOBALNE_WYBOR: wybor(home) } });
}

const KROTKA = path.join(CENTRALA, 'skrypty', 'globalne', 'CLAUDE.md');
const PELNA = path.join(CENTRALA, 'skrypty', 'globalne', 'osobiste', 'CLAUDE.md');
const czytaj = plik => fs.readFileSync(plik, 'utf8');

const HOOK_DLUGOSCI = 'node "$HOME/.claude/hooks/dlugosc-sesji.js"';
const WPIS_HOOKA = { hooks: [{ type: 'command', command: HOOK_DLUGOSCI }] };
const skille = () => fs.readdirSync(ZRODLO).sort();

test('pusty katalog domowy dostaje wszystkie skille globalne', () => {
  const home = dom();
  const r = uruchom(home);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  const cel = path.join(home, '.claude', 'skills');
  assert.deepStrictEqual(fs.readdirSync(cel).sort(), skille());
  assert.strictEqual(fs.readFileSync(path.join(cel, 'post-mortem', 'scripts', 'session_digest.py'), 'utf8'),
    fs.readFileSync(path.join(ZRODLO, 'post-mortem', 'scripts', 'session_digest.py'), 'utf8'));
  assert.ok(!fs.existsSync(path.join(cel, 'post-mortem', 'scripts', '__pycache__')));
});

test('drugie uruchomienie niczego nie zmienia ani nie odkłada', () => {
  const home = dom();
  assert.strictEqual(uruchom(home).status, 0);
  const r = uruchom(home);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.ok(!fs.existsSync(path.join(home, '.claude', 'skille-poprzednie')));
  assert.match(r.stdout, /bez zmian/);
});

test('zmieniony skill: stara wersja odłożona, nowa z centrali; cudze skille zostają', () => {
  const home = dom();
  const cel = path.join(home, '.claude', 'skills');
  fs.mkdirSync(path.join(cel, 'wypytaj'), { recursive: true });
  fs.writeFileSync(path.join(cel, 'wypytaj', 'SKILL.md'), 'moja wersja\n');
  fs.mkdirSync(path.join(cel, 'moj-wlasny'), { recursive: true });
  fs.writeFileSync(path.join(cel, 'moj-wlasny', 'SKILL.md'), 'cudzy\n');
  const r = uruchom(home);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.strictEqual(fs.readFileSync(path.join(cel, 'wypytaj', 'SKILL.md'), 'utf8'),
    fs.readFileSync(path.join(ZRODLO, 'wypytaj', 'SKILL.md'), 'utf8'));
  assert.strictEqual(fs.readFileSync(path.join(cel, 'moj-wlasny', 'SKILL.md'), 'utf8'), 'cudzy\n');
  const odlozone = path.join(home, '.claude', 'skille-poprzednie');
  const [folder] = fs.readdirSync(odlozone);
  assert.strictEqual(fs.readFileSync(path.join(odlozone, folder, 'wypytaj', 'SKILL.md'), 'utf8'), 'moja wersja\n');
  assert.match(r.stdout, /wypytaj/);
  assert.match(r.stdout, /skille-poprzednie/);
});

test('ustawienia globalne: odczyt skilli i rozmów dla sandboxa, reszta ustawień zostaje, bez dublowania', () => {
  const home = dom();
  const plik = path.join(home, '.claude', 'settings.json');
  fs.mkdirSync(path.dirname(plik), { recursive: true });
  fs.writeFileSync(plik, JSON.stringify({ attribution: { commit: '' }, sandbox: { filesystem: { allowRead: ['~/inne'] } } }));
  assert.strictEqual(uruchom(home).status, 0);
  const r = uruchom(home);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  const s = JSON.parse(fs.readFileSync(plik, 'utf8'));
  assert.deepStrictEqual(s.attribution, { commit: '' });
  assert.deepStrictEqual(s.sandbox.filesystem.allowRead, ['~/inne', '~/.claude/skills', '~/.claude/projects']);
});

test('brak podpisu Claude: dopisany, a własny wybór użytkownika zostaje', () => {
  const home = dom();
  const plik = path.join(home, '.claude', 'settings.json');
  const r = uruchom(home);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.match(r.stdout, /bez podpisu Claude/);
  const s = JSON.parse(fs.readFileSync(plik, 'utf8'));
  assert.deepStrictEqual(s.attribution, JSON.parse(czytaj(path.join(CENTRALA, 'wzor', '.claude', 'settings.json'))).attribution);
  fs.writeFileSync(plik, JSON.stringify({ ...s, attribution: { commit: 'Mój podpis' } }));
  assert.strictEqual(uruchom(home).status, 0);
  assert.deepStrictEqual(JSON.parse(fs.readFileSync(plik, 'utf8')).attribution, { commit: 'Mój podpis' });
});

test('brak ustawień globalnych: plik powstaje tylko z ustawieniami centrali', () => {
  const home = dom();
  assert.strictEqual(uruchom(home).status, 0);
  const s = JSON.parse(fs.readFileSync(path.join(home, '.claude', 'settings.json'), 'utf8'));
  assert.deepStrictEqual(s, {
    sandbox: { filesystem: { allowRead: ['~/.claude/skills', '~/.claude/projects'] } },
    attribution: { commit: '', pr: '', sessionUrl: false },
    env: { CLAUDE_CODE_SUBAGENT_MODEL: 'sonnet' },
    hooks: { Stop: [WPIS_HOOKA], PostToolBatch: [WPIS_HOOKA], UserPromptSubmit: [WPIS_HOOKA] },
  });
});

test('przypomnienie o długiej sesji: hook skopiowany do ~/.claude/hooks i wpisany raz, cudze hooki zostają', () => {
  const home = dom();
  const plik = path.join(home, '.claude', 'settings.json');
  fs.mkdirSync(path.dirname(plik), { recursive: true });
  const cudzy = { hooks: [{ type: 'command', command: 'echo cudzy' }] };
  fs.writeFileSync(plik, JSON.stringify({ hooks: { Stop: [cudzy] } }));
  assert.strictEqual(uruchom(home).status, 0);
  const r = uruchom(home);
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  const s = JSON.parse(fs.readFileSync(plik, 'utf8'));
  assert.deepStrictEqual(s.hooks.Stop, [cudzy, WPIS_HOOKA]);
  assert.deepStrictEqual(s.hooks.PostToolBatch, [WPIS_HOOKA]);
  assert.deepStrictEqual(s.hooks.UserPromptSubmit, [WPIS_HOOKA]);
  assert.strictEqual(
    czytaj(path.join(home, '.claude', 'hooks', 'dlugosc-sesji.js')),
    czytaj(path.join(CENTRALA, 'skrypty', 'globalne', 'hooks', 'dlugosc-sesji.js'))
  );
});

test('model podagentów: domyślnie Sonnet, własny wybór użytkownika zostaje', () => {
  const home = dom();
  const plik = path.join(home, '.claude', 'settings.json');
  fs.mkdirSync(path.dirname(plik), { recursive: true });
  fs.writeFileSync(plik, JSON.stringify({ env: { CLAUDE_CODE_SUBAGENT_MODEL: 'haiku', INNA: '1' } }));
  assert.strictEqual(uruchom(home).status, 0);
  assert.deepStrictEqual(JSON.parse(fs.readFileSync(plik, 'utf8')).env, { CLAUDE_CODE_SUBAGENT_MODEL: 'haiku', INNA: '1' });
});

test('powłoka agenta: bash tylko przy pełnej wersji zasad (także zapamiętanej), własny wybór zostaje', () => {
  const home = dom();
  const plik = path.join(home, '.claude', 'settings.json');
  const powloka = () => JSON.parse(czytaj(plik)).env.CLAUDE_CODE_SHELL;
  assert.strictEqual(uruchom(home, '1\n').status, 0);
  assert.strictEqual(powloka(), undefined, 'wersja krótka');
  assert.strictEqual(uruchom(home).status, 0);
  assert.strictEqual(powloka(), undefined, 'Enter po wersji krótkiej');
  const r = uruchom(home, '2\n');
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.strictEqual(powloka(), '/bin/bash');
  assert.match(r.stdout, /komendy agenta w bashu/);
  const s = JSON.parse(czytaj(plik));
  delete s.env.CLAUDE_CODE_SHELL;
  fs.writeFileSync(plik, JSON.stringify(s));
  assert.strictEqual(uruchom(home).status, 0);
  assert.strictEqual(powloka(), '/bin/bash', 'Enter po wersji pełnej');
  s.env.CLAUDE_CODE_SHELL = '/usr/bin/zsh';
  fs.writeFileSync(plik, JSON.stringify(s));
  assert.strictEqual(uruchom(home, '2\n').status, 0);
  assert.strictEqual(powloka(), '/usr/bin/zsh');
});

test('dowiązanie komendy zwrotnej w ~/.local/bin, bez komunikatu przy drugim uruchomieniu', () => {
  const home = dom();
  const r1 = uruchom(home);
  assert.strictEqual(r1.status, 0, r1.stderr + r1.stdout);
  const link = path.join(home, '.local', 'bin', 'przejmij-ogolne');
  assert.strictEqual(fs.readlinkSync(link), path.join(CENTRALA, 'przejmij-ogolne'));
  assert.match(r1.stdout, /przejmij-ogolne/);
  const r2 = uruchom(home);
  assert.doesNotMatch(r2.stdout, /Komenda przejmij-ogolne/);
});

test('dawna nazwa ./zainstaluj-globalne działa dalej (te same argumenty i wejście)', () => {
  const home = dom();
  const r = spawnSync(path.join(CENTRALA, 'zainstaluj-globalne'), [], {
    encoding: 'utf8', input: '', env: { ...process.env, HOME: home, GLOBALNE_WYBOR: wybor(home) },
  });
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.deepStrictEqual(fs.readdirSync(path.join(home, '.claude', 'skills')).sort(), skille());
  assert.ok(fs.existsSync(path.join(home, '.local', 'bin', 'przejmij-ogolne')));
});

test('zasady ogólne: 1 wgrywa krótką, 2 pełną, a poprzednie odkłada obok', () => {
  const home = dom();
  const zasady = path.join(home, '.claude', 'CLAUDE.md');
  fs.mkdirSync(path.dirname(zasady), { recursive: true });
  fs.writeFileSync(zasady, 'moje stare\n');
  const r1 = uruchom(home, '1\n');
  assert.strictEqual(r1.status, 0, r1.stderr + r1.stdout);
  assert.strictEqual(czytaj(zasady), czytaj(KROTKA));
  const odlozone = path.join(home, '.claude', 'skille-poprzednie');
  const [folder] = fs.readdirSync(odlozone);
  assert.strictEqual(czytaj(path.join(odlozone, folder, 'CLAUDE.md')), 'moje stare\n');
  assert.match(r1.stdout, /CLAUDE\.md/);
  const r2 = uruchom(home, '2\n');
  assert.strictEqual(r2.status, 0, r2.stderr + r2.stdout);
  assert.strictEqual(czytaj(zasady), czytaj(PELNA));
});

test('zasady ogólne: Enter albo brak odpowiedzi zostawia obecne, takie same niczego nie odkładają', () => {
  const home = dom();
  const zasady = path.join(home, '.claude', 'CLAUDE.md');
  fs.mkdirSync(path.dirname(zasady), { recursive: true });
  fs.writeFileSync(zasady, 'moje\n');
  assert.strictEqual(uruchom(home, '\n').status, 0);
  assert.strictEqual(uruchom(home).status, 0);
  assert.strictEqual(czytaj(zasady), 'moje\n');
  const pusty = dom();
  assert.strictEqual(uruchom(pusty).status, 0);
  assert.ok(!fs.existsSync(path.join(pusty, '.claude', 'CLAUDE.md')));
  fs.copyFileSync(KROTKA, zasady);
  const r = uruchom(home, '1\n');
  assert.strictEqual(r.status, 0, r.stderr + r.stdout);
  assert.ok(!fs.existsSync(path.join(home, '.claude', 'skille-poprzednie')));
  assert.match(r.stdout, /CLAUDE\.md.*bez zmian/);
});

test('zasady ogólne: wybór wersji zapamiętany dla edytora, Enter go nie zmienia', () => {
  const home = dom();
  assert.strictEqual(uruchom(home).status, 0);
  assert.ok(!fs.existsSync(wybor(home)), 'bez wyboru nic nie zapisuje');
  assert.strictEqual(uruchom(home, '2\n').status, 0);
  assert.strictEqual(czytaj(wybor(home)), 'pelna\n');
  assert.strictEqual(uruchom(home, '\n').status, 0);
  assert.strictEqual(czytaj(wybor(home)), 'pelna\n');
  assert.strictEqual(uruchom(home, '1\n').status, 0);
  assert.strictEqual(czytaj(wybor(home)), 'krotka\n');
});

test('plik zapamiętanego wyboru jest poza gitem', () => {
  const r = spawnSync('git', ['-C', CENTRALA, 'check-ignore', '-q', 'zasady-globalne.wybor']);
  assert.strictEqual(r.status, 0, 'zasady-globalne.wybor w .gitignore');
});

test('skille i zasady wgrywa wspólny skrypt, z którego korzysta też edytor', () => {
  assert.match(czytaj(SKRYPT), /skrypty\/wgraj_globalne\.sh/);
  const home = dom();
  const zasady = path.join(home, '.claude', 'CLAUDE.md');
  fs.mkdirSync(path.join(home, '.claude', 'skills', 'wypytaj'), { recursive: true });
  fs.writeFileSync(path.join(home, '.claude', 'skills', 'wypytaj', 'SKILL.md'), 'stara\n');
  fs.writeFileSync(zasady, 'stare\n');
  const wspolny = path.join(CENTRALA, 'skrypty', 'wgraj_globalne.sh');
  const env = { ...process.env, HOME: home };
  let r = spawnSync('bash', [wspolny, CENTRALA, 'skill', 'wypytaj'], { encoding: 'utf8', env });
  assert.strictEqual(r.status, 0, r.stderr);
  const [stan, odlozone] = r.stdout.trim().split('\n');
  assert.strictEqual(stan, 'zmieniony');
  assert.strictEqual(czytaj(path.join(odlozone, 'wypytaj', 'SKILL.md')), 'stara\n');
  assert.strictEqual(czytaj(path.join(home, '.claude', 'skills', 'wypytaj', 'SKILL.md')), czytaj(path.join(ZRODLO, 'wypytaj', 'SKILL.md')));
  r = spawnSync('bash', [wspolny, CENTRALA, 'zasady', 'krotka'], { encoding: 'utf8', env });
  assert.strictEqual(r.stdout.split('\n')[0], 'wgrane-odlozone', r.stderr);
  assert.strictEqual(czytaj(zasady), czytaj(KROTKA));
  r = spawnSync('bash', [wspolny, CENTRALA, 'skill', '../x'], { encoding: 'utf8', env });
  assert.notStrictEqual(r.status, 0, 'nazwa skilla bez ukośników');
});

test('zasady ogólne: zła odpowiedź niczego nie zmienia i kończy błędem', () => {
  const home = dom();
  const r = uruchom(home, 'x\n');
  assert.notStrictEqual(r.status, 0);
  assert.ok(!fs.existsSync(path.join(home, '.claude', 'CLAUDE.md')));
});

test('obie wersje zasad ogólnych mówią, co przy sprzeczności z zasadami projektu', () => {
  assert.match(czytaj(KROTKA), /`CLAUDE\.md` projektu i wygrywają z tymi/);
  assert.match(czytaj(PELNA), /`CLAUDE\.md` projektu .*Przy sprzeczności pytasz kartą/);
});
