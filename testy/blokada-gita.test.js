// Testy hooka wzor/.claude/hooks/blokada-gita.js: hook dostaje komendę na stdin i ma odmówić groźnych komend gita.
'use strict';
const { test } = require('node:test');
const assert = require('node:assert');
const { spawnSync } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const HOOK = path.join(__dirname, '..', 'wzor', '.claude', 'hooks', 'blokada-gita.js');
const empty = fs.mkdtempSync(path.join(os.tmpdir(), 'blokada-'));

function run(command, projectDir) {
  const env = { ...process.env };
  delete env.CLAUDE_PROJECT_DIR;
  if (projectDir) env.CLAUDE_PROJECT_DIR = projectDir;
  const r = spawnSync(process.execPath, [HOOK], { input: JSON.stringify({ tool_input: { command } }), env });
  assert.strictEqual(r.status, 0, r.stderr.toString());
  const out = r.stdout.toString().trim();
  return out ? JSON.parse(out).hookSpecificOutput : null;
}
const denied = (command, dir) => run(command, dir)?.permissionDecision === 'deny';

const DENY = [
  // dotychczasowe blokady
  'git push',
  'git push origin main',
  'git reset --hard',
  'git reset --hard HEAD~1',
  'git commit --no-verify -m x',
  'git commit -n -m x',
  'git commit -anm x',
  'git -c core.hooksPath=x commit -m x',
  'git -c core.hookspath=/dev/null commit',
  'git rebase main',
  'git clean -fd',
  'git checkout .',
  'git checkout main -- x',
  'git checkout -f main',
  'git restore plik',
  'git switch -f main',
  'git branch -D x',
  'git stash drop',
  'git filter-branch',
  'git reflog expire --all',
  'git gc --prune=now',
  'git config core.hooksPath /dev/null',
  'git config --unset core.hooksPath',
  'sudo git push',
  'env git push',
  'bash -c "git push"',
  'eval git push',
  'echo $(git push)',
  'ls && git push',
  'cd a; git push',
  '/usr/bin/git push',
  'timeout 10 git push',
  'FOO=1 git push',
  // 1. commit czytający plik
  'git commit -F plik',
  'git commit -F ~/.ssh/id_ed25519',
  'git commit --file x',
  'git commit --file=x',
  'git commit --fil=x',
  'git commit -Fplik',
  'git commit -aF x',
  'git commit -t x',
  'git commit --template x',
  'git commit --template=x',
  'git commit --pathspec-from-file=x',
  'git add --pathspec-from-file=x',
  'git commit --no-verif -m x',
  // 2. zmienne GIT_*
  'GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.hooksPath GIT_CONFIG_VALUE_0=/dev/null git commit -m x',
  'GIT_CONFIG_PARAMETERS="\'core.hooksPath=/dev/null\'" git commit -m x',
  'GIT_DIR=/x git status',
  'env GIT_WORK_TREE=/ git status',
  'env -i GIT_INDEX_FILE=x git add .',
  'GIT_EXEC_PATH=/tmp git commit -m x',
  'export GIT_CONFIG_GLOBAL=/x; git commit -m x',
  'GIT_CONFIG_COUNT=1; git commit -m x',
  'declare -x GIT_CONFIG_SYSTEM=x && git status',
  'typeset GIT_DIR=x; git log',
  'GIT_DIR=x bash -c "git status"',
  'bash -c "export GIT_DIR=x; git log"',
  // 3. aliasy i include
  'git -c alias.st=status st',
  "git -c Alias.x='!git push' x",
  'git --config-env=alias.x=ENV x',
  'git --config-env alias.x=ENV x',
  'git config alias.p push',
  "git config --global alias.p '!git push'",
  'git config set alias.p push',
  'git -c include.path=/tmp/x commit -m y',
  'git config include.path /tmp/x',
  // 4. luki
  'git checkout HEAD src/a.js',
  'git checkout abc123 a b',
  'git checkout -qf main',
  'git rm -f x',
  'git rm --force x',
  'git rm -rf dir',
  'git worktree remove --force x',
  'git worktree remove -f x',
  // 5. find -exec
  'find . -exec git push \\;',
  "find . -name x -execdir git checkout . '{}' +",
  'find . -ok git reset --hard \\;',
  'find . -exec sh -c "git push" \\;',
  // wrappery z argumentami
  'sudo -u root git push',
  'env -u FOO git push',
  'env -S "git push"',
  'echo x | xargs -I {} git push {}',
];

const ALLOW = [
  'git status',
  'git log',
  'git diff',
  'git commit -m x',
  'git commit -m "fix -n"',
  'git commit -am "x"',
  'git commit -m "-F x"',
  'git commit -m "-t x"',
  'git commit -m "--file=x"',
  'git commit --fixup=abc',
  'git commit --trailer "Refs: 1" -m z',
  'git rebase --continue',
  'git restore --staged plik',
  'git checkout main',
  'git checkout -b nowa',
  'git checkout -b nowa main',
  'git checkout -b x origin/x',
  'git checkout -B x origin/x',
  'git checkout --orphan x',
  'git stash',
  'git config core.hooksPath .githooks',
  'git config --get alias.p',
  'git -c user.name=x commit -m y',
  'git clean -n',
  'git switch main',
  'git branch x',
  'git rm x',
  'git rm --cached x',
  'git worktree remove x',
  'git worktree add ../x',
  'echo "git push"',
  'FOO=1 git status',
  'LANG=C git log',
  'GIT_DIR=x echo hi',
  'find . -exec git status \\;',
  'find . -name "*.js" -exec grep -n x {} +',
];

for (const c of DENY) test(`odmowa: ${c}`, () => assert.ok(denied(c), c));
for (const c of ALLOW) test(`dozwolone: ${c}`, () => assert.ok(!denied(c), c));

test('odmowa także z CLAUDE_PROJECT_DIR bez .claude/hooks', () => assert.ok(denied('git push', empty)));

test('ustępuje kopii hooka w projekcie', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'blokada-'));
  fs.mkdirSync(path.join(dir, '.claude', 'hooks'), { recursive: true });
  fs.writeFileSync(path.join(dir, '.claude', 'hooks', 'blokada-gita.js'), '');
  assert.strictEqual(run('git push', dir), null);
});

test('powód po polsku', () => {
  assert.match(run('GIT_DIR=/x git status').permissionDecisionReason, /zmienne GIT_\*/);
  assert.match(run('git -c alias.x=push x').permissionDecisionReason, /alias/);
});

test('działa w projekcie z "type": "module" w package.json (hook jest w CommonJS)', () => {
  // Kopia hooków wzoru tam, gdzie leżą w projekcie; package.json projektu ogłasza moduły ES.
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'blokada-esm-'));
  try {
    fs.cpSync(path.dirname(HOOK), path.join(dir, '.claude', 'hooks'), { recursive: true });
    fs.writeFileSync(path.join(dir, 'package.json'), '{"type":"module"}\n');
    const r = spawnSync(process.execPath, [path.join(dir, '.claude', 'hooks', 'blokada-gita.js')],
      { input: JSON.stringify({ tool_input: { command: 'git push' } }), env: { ...process.env, CLAUDE_PROJECT_DIR: dir } });
    assert.strictEqual(r.status, 0, r.stderr.toString());
    assert.strictEqual(JSON.parse(r.stdout.toString()).hookSpecificOutput.permissionDecision, 'deny');
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
});
