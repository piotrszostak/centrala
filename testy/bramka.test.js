// Testy bramki (wzor/.githooks/pre-commit): sekrety po nazwie pliku, klucz PEM, tokeny w dodanych liniach.
// Uruchom: node --test testy/bramka.test.js
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');

const HOOKI = path.join(__dirname, '..', 'wzor', '.githooks');

function git(dir, ...args) {
  const r = spawnSync('git', args, { cwd: dir, encoding: 'utf8' });
  return { status: r.status, out: (r.stdout || '') + (r.stderr || '') };
}

function noweRepo(t) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'bramka-'));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  git(dir, 'init', '-q');
  git(dir, 'config', 'user.name', 'Test Bramki');
  git(dir, 'config', 'user.email', 'bramka@example.test');
  git(dir, 'config', 'commit.gpgsign', 'false');
  const hooki = path.join(dir, '.hooki');
  fs.cpSync(HOOKI, hooki, { recursive: true });
  fs.chmodSync(path.join(hooki, 'pre-commit'), 0o755);
  git(dir, 'config', 'core.hooksPath', hooki);
  return dir;
}

// Zapisuje pliki, dodaje je i próbuje zrobić commit. Zwraca { status, out }.
function commit(dir, pliki) {
  for (const [nazwa, tresc] of Object.entries(pliki)) {
    const p = path.join(dir, nazwa);
    fs.mkdirSync(path.dirname(p), { recursive: true });
    fs.writeFileSync(p, tresc);
    git(dir, 'add', '--', nazwa);
  }
  return git(dir, 'commit', '-q', '-m', 'test');
}

// Tokeny sklejane z kawałków, żeby ten plik nie wyglądał jak sekret.
const TOKENY = {
  github: 'gh' + 'p_' + 'a'.repeat(36),
  githubPat: 'github' + '_pat_' + 'A1b2_'.repeat(5),
  anthropic: 'sk' + '-ant-' + 'api03-' + 'x'.repeat(30),
  openai: 'sk' + '-proj-' + 'Q'.repeat(30),
  aws: 'AK' + 'IA' + 'ABCDEFGHIJ234567',
  slack: 'xo' + 'xb-' + '1234567890-abcdefABCDEF',
  gitlab: 'gl' + 'pat-' + 'z'.repeat(20),
  npm: 'np' + 'm_' + 'n'.repeat(36),
  google: 'AI' + 'za' + 'g'.repeat(35),
  stripe: 'sk' + '_live_' + 's'.repeat(24),
};

test('zwykły commit przechodzi', (t) => {
  const dir = noweRepo(t);
  const r = commit(dir, { 'app.js': 'console.log("ok");\n' });
  assert.strictEqual(r.status, 0, r.out);
});

test('plik .env odrzucony (stare zachowanie)', (t) => {
  const dir = noweRepo(t);
  const r = commit(dir, { '.env': 'A=1\n' });
  assert.notStrictEqual(r.status, 0);
  assert.match(r.out, /plik z sekretami/);
});

test('klucz PEM w dodanej linii odrzucony', (t) => {
  const dir = noweRepo(t);
  const naglowek = '-----BEGIN ' + 'RSA PRIVATE KEY-----';
  const r = commit(dir, { 'klucz.txt': naglowek + '\nabc\n' });
  assert.notStrictEqual(r.status, 0);
  assert.match(r.out, /prywatny klucz/);
});

test('token GitHub odrzucony, komunikat ma plik i rodzaj, bez wartości', (t) => {
  const dir = noweRepo(t);
  const r = commit(dir, { 'src/konfig.js': `const t = "${TOKENY.github}";\n` });
  assert.notStrictEqual(r.status, 0);
  assert.match(r.out, /src\/konfig\.js/);
  assert.match(r.out, /GitHub/);
  assert.ok(!r.out.includes(TOKENY.github), 'komunikat zawiera token');
  assert.ok(!r.out.includes('a'.repeat(36)), 'komunikat zawiera fragment tokenu');
});

test('token Anthropic odrzucony', (t) => {
  const dir = noweRepo(t);
  const r = commit(dir, { 'a.py': `KEY = '${TOKENY.anthropic}'\n` });
  assert.notStrictEqual(r.status, 0);
  assert.match(r.out, /Anthropic/);
  assert.ok(!r.out.includes(TOKENY.anthropic));
});

test('AWS Access Key ID odrzucony', (t) => {
  const dir = noweRepo(t);
  const r = commit(dir, { 'aws.txt': `id=${TOKENY.aws}\n` });
  assert.notStrictEqual(r.status, 0);
  assert.match(r.out, /AWS/);
  assert.ok(!r.out.includes(TOKENY.aws));
});

test('pozostałe rodzaje tokenów odrzucone', async (t) => {
  for (const [rodzaj, token] of Object.entries(TOKENY)) {
    await t.test(rodzaj, (tt) => {
      const dir = noweRepo(tt);
      const r = commit(dir, { 'x.txt': `v: ${token}\n` });
      assert.notStrictEqual(r.status, 0, `${rodzaj} przeszedł`);
      assert.ok(!r.out.includes(token), `${rodzaj}: komunikat zawiera token`);
    });
  }
});

test('token w pliku ze spacją w nazwie wskazany po nazwie', (t) => {
  const dir = noweRepo(t);
  const r = commit(dir, { 'moje notatki.md': `${TOKENY.gitlab}\n` });
  assert.notStrictEqual(r.status, 0);
  assert.match(r.out, /moje notatki\.md/);
  assert.match(r.out, /GitLab/);
});

test('zwykły kod z „sk-” i podobnymi w słowach przechodzi', (t) => {
  const dir = noweRepo(t);
  const kod = [
    'const task-antagonist = 1;',
    'run("task-ant-runner-with-a-long-name-here");',
    'const risk-proj-name = "desk-proj-alpha-beta-gamma-delta";',
    'const ghp = "ghp_short"; const AKIAx = 1;',
    'mask_live_value_long_enough_here_yes = 2;',
    '',
  ].join('\n');
  const r = commit(dir, { 'kod.js': kod });
  assert.strictEqual(r.status, 0, r.out);
});

test('token tylko w usuniętej linii nie blokuje', (t) => {
  const dir = noweRepo(t);
  // Pierwszy commit z tokenem omija bramkę (--no-verify), drugi go usuwa.
  fs.writeFileSync(path.join(dir, 'stary.txt'), `${TOKENY.npm}\n`);
  git(dir, 'add', 'stary.txt');
  assert.strictEqual(git(dir, 'commit', '-q', '--no-verify', '-m', 'stary').status, 0);
  const r = commit(dir, { 'stary.txt': 'czysto\n' });
  assert.strictEqual(r.status, 0, r.out);
});

// gitleaks: bramka woła go, gdy jest w PATH. Zaślepka sprawdza obsługę kodów wyjścia na każdym komputerze.
function commitZGitleaksem(t, dir, kodWyjscia) {
  const bin = fs.mkdtempSync(path.join(os.tmpdir(), 'gitleaks-zaslepka-'));
  t.after(() => fs.rmSync(bin, { recursive: true, force: true }));
  const zaslepka = path.join(bin, 'gitleaks');
  fs.writeFileSync(zaslepka, `#!/bin/sh\necho "RuleID: zaslepka"\nexit ${kodWyjscia}\n`);
  fs.chmodSync(zaslepka, 0o755);
  fs.writeFileSync(path.join(dir, 'kod.js'), 'console.log(1);\n');
  git(dir, 'add', 'kod.js');
  const r = spawnSync('git', ['commit', '-q', '-m', 'test'], {
    cwd: dir, encoding: 'utf8', env: { ...process.env, PATH: `${bin}:${process.env.PATH}` },
  });
  return { status: r.status, out: (r.stdout || '') + (r.stderr || '') };
}

test('gitleaks bez znalezisk: commit przechodzi', (t) => {
  const r = commitZGitleaksem(t, noweRepo(t), 0);
  assert.strictEqual(r.status, 0, r.out);
});

test('gitleaks ze znaleziskiem: commit zatrzymany z jego raportem', (t) => {
  const r = commitZGitleaksem(t, noweRepo(t), 3);
  assert.notStrictEqual(r.status, 0);
  assert.match(r.out, /gitleaks znalazł sekret/);
  assert.match(r.out, /RuleID: zaslepka/);
});

test('gitleaks z błędem: commit zatrzymany z komunikatem', (t) => {
  const r = commitZGitleaksem(t, noweRepo(t), 1);
  assert.notStrictEqual(r.status, 0);
  assert.match(r.out, /gitleaks nie zadziałał/);
});

const maGitleaks = spawnSync('sh', ['-c', 'command -v gitleaks']).status === 0;
test('prawdziwy gitleaks łapie token spoza listy bramki (Hugging Face)', { skip: !maGitleaks && 'brak gitleaks' }, (t) => {
  const dir = noweRepo(t);
  const token = 'h' + 'f_' + 'qwhzkplmvbtrcxyuaioneswdfgjkhqpzlr';
  const r = commit(dir, { 'kod.js': `const k = "${token}";\n` });
  assert.notStrictEqual(r.status, 0);
  assert.match(r.out, /huggingface-access-token/);
  assert.doesNotMatch(r.out, new RegExp(token));
});
