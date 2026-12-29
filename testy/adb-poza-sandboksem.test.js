// Testy hooka wzor/.claude/hooks/adb-poza-sandboksem.js: adb w postaci, która trafi do sandboksa, dostaje odmowę z podpowiedzią.
// Postacie blokowane pochodzą z zapisów rozmów projektów (docs/decyzje.md, 2026-12-29).
'use strict';
const { test } = require('node:test');
const assert = require('node:assert');
const { spawnSync } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const HOOK = path.join(__dirname, '..', 'wzor', '.claude', 'hooks', 'adb-poza-sandboksem.js');
const WZOR = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'wzor', '.claude', 'settings.json'), 'utf8'));

function projekt(ustawienia) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'adb-hook-'));
  fs.mkdirSync(path.join(dir, '.claude'));
  if (ustawienia !== undefined)
    fs.writeFileSync(
      path.join(dir, '.claude', 'settings.json'),
      typeof ustawienia === 'string' ? ustawienia : JSON.stringify(ustawienia)
    );
  return dir;
}
const zWyjatkami = (...lista) => projekt({ sandbox: { enabled: true, excludedCommands: lista } });
const IZOLACJA = zWyjatkami('git merge *', 'adb *', 'sh scripts/smoke.sh *');

function uruchom(input, dir) {
  const env = { ...process.env, CLAUDE_PROJECT_DIR: dir };
  const r = spawnSync(process.execPath, [HOOK], { input, env });
  assert.strictEqual(r.status, 0, r.stderr.toString());
  const out = r.stdout.toString().trim();
  return out ? JSON.parse(out).hookSpecificOutput : null;
}
const wynik = (command, dir = IZOLACJA) => uruchom(JSON.stringify({ tool_input: { command } }), dir);

const BLOKOWANE = {
  potok: ['adb shell dumpsys window | grep mCurrentFocus', /potok/],
  'przekierowanie >': ['adb exec-out screencap -p > zrzut.png', /przekierowanie/],
  'przekierowanie 2>&1': ['adb devices -l 2>&1', /przekierowanie/],
  '$(…) poza cudzysłowem': ['adb -s $(cat serial.txt) shell ls', /\$\(…\)/],
  '$(…) w cudzysłowie': ['adb shell "echo $(date)"', /\$\(…\)/],
  '`…`': ['adb -s `cat serial.txt` shell ls', /\$\(…\)/],
  '\\$(…) w cudzysłowie adb shell': ['adb shell "logcat -d --pid=\\$(pidof app.x) | wc -l"', /\\\$\(…\)/],
  '\\$((…)) w cudzysłowie adb shell': ['adb shell "i=0; i=\\$((i+1)); echo \\$i"', /\\\$\(…\)/],
  'adb po ;': ['which adb; adb devices', /which/],
  'adb przed ;': ['adb pull /sdcard/a.png a.png; ls -l a.png', /ls/],
  'adb && inna komenda': ['adb shell input tap 5 5 && sleep 1 && adb pull /sdcard/a.png a.png', /sleep/],
  'adb w nowej linii po innej komendzie': ['git status --short\nadb devices', /git/],
  'adb w pętli komputera': ['for i in 1 2; do adb shell input tap 5 5; done', /for/],
  'adb po heredocu': ["python3 - <<'E'\nprint(1)\nE\nadb devices", /python3/],
};
for (const [nazwa, [komenda, powod]] of Object.entries(BLOKOWANE))
  test(`blokuje: ${nazwa}`, () => {
    const w = wynik(komenda);
    assert.strictEqual(w?.permissionDecision, 'deny');
    assert.strictEqual(w.hookEventName, 'PreToolUse');
    assert.match(w.permissionDecisionReason, powod);
  });

const PRZEPUSZCZANE = {
  'proste adb': 'adb devices -l',
  'adb z numerem telefonu': 'adb -s 0014 install -r app/build/app-debug.apk',
  'adb shell z ; | > w cudzysłowie': 'adb shell "input tap 5 5; sleep 1; dumpsys window 2>&1 | grep mCurrentFocus > /sdcard/a.txt"',
  'adb shell z apostrofami': "adb shell 'dumpsys window | grep mCurrentFocus; ls > /sdcard/a.txt'",
  '\\$zmienna w cudzysłowie': 'adb shell "for i in 1 2; do echo \\$i; done"',
  '\\" w cudzysłowie': 'adb shell "echo \\"a | b\\""',
  'adb && adb': 'adb shell screencap -p /sdcard/a.png && adb pull /sdcard/a.png zrzut.png',
  'średnik na końcu': 'adb pull /sdcard/a.png a.png;',
  'adb w kilku liniach z \\': 'adb -s 0014 \\\n  shell ls',
  'skrypt z excludedCommands': 'sh scripts/smoke.sh 0014',
  'adb && skrypt z excludedCommands': 'adb install -r app.apk && sh scripts/smoke.sh 0014',
  'słowo adb w szukaniu': 'grep -rn "adb devices" docs | head -5',
  'słowo adb w tekście': 'git commit -m "Hook: adb devices | head trafia do sandboksa" > /dev/null',
  'which adb': 'which adb | cat',
  'adb w treści heredoca': "cat <<'E' > notatka.md\nadb devices | head\nE",
  'adb w komentarzu': 'ls | head # adb devices',
  'komenda bez adb': 'npm test 2>&1 | tail -5',
};
for (const [nazwa, komenda] of Object.entries(PRZEPUSZCZANE))
  test(`przepuszcza: ${nazwa}`, () => assert.strictEqual(wynik(komenda), null));

test('powód podaje poprawną postać: osobne adb, Write, skrypt przez adb push', () => {
  const powod = wynik('adb shell dumpsys window | grep x').permissionDecisionReason;
  assert.match(powod, /osobnym wywołaniu/);
  assert.match(powod, /adb shell "…; … \| grep …"/);
  assert.match(powod, /Write/);
  assert.match(powod, /adb push/);
  assert.match(powod, /shell sh/);
});

test('milczy, gdy adb i tak nie wychodzi poza sandbox albo sandboksa nie ma', () => {
  const zla = 'which adb; adb devices | head';
  assert.strictEqual(wynik(zla, projekt({})), null, 'poziom bez izolacji');
  assert.strictEqual(wynik(zla, projekt({ sandbox: { enabled: false, excludedCommands: ['adb *'] } })), null);
  assert.strictEqual(wynik(zla, zWyjatkami('git merge *')), null, 'bez wyjątku adb');
  assert.strictEqual(wynik(zla, projekt()), null, 'bez pliku ustawień');
  assert.strictEqual(wynik(zla, projekt('{ zepsute')), null, 'zepsuty JSON');
});

test('zepsute wejście nie zatrzymuje pracy', () => {
  assert.strictEqual(uruchom('', IZOLACJA), null);
  assert.strictEqual(uruchom('{}', IZOLACJA), null);
});

test('hook jest w ustawieniach wzoru i działa z nimi', () => {
  const komendy = WZOR.hooks.PreToolUse.filter(g => g.matcher === 'Bash').flatMap(g => g.hooks.map(h => h.command));
  assert.ok(komendy.some(k => k.endsWith('/.claude/hooks/adb-poza-sandboksem.js')));
  assert.ok(komendy.some(k => k.endsWith('/.claude/hooks/blokada-gita.js')));
  assert.strictEqual(wynik('adb devices | head', projekt(WZOR))?.permissionDecision, 'deny');
});
