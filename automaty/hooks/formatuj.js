// Ogólne formatowanie Prettierem pliku zmienionego przez Claude'a (hook PostToolUse): tylko w projektach z konfiguracją Prettiera, bez Markdowna, ustępuje kopii .claude/hooks/formatuj.js w projekcie.
'use strict';
const fs = require('fs'),
  path = require('path'),
  { spawnSync } = require('child_process');

const CONFIGS = ['.prettierrc', '.prettierrc.json', '.prettierrc.yaml', '.prettierrc.yml', '.prettierrc.toml'];
for (const ext of ['js', 'cjs', 'mjs']) CONFIGS.push(`.prettierrc.${ext}`, `prettier.config.${ext}`);

let input = '';
process.stdin.on('data', d => (input += d));
process.stdin.on('end', () => {
  const root = process.env.CLAUDE_PROJECT_DIR || '';
  let file = '',
    pkg = {};
  try {
    file = String(JSON.parse(input).tool_input.file_path || '');
    if (root && fs.existsSync(path.join(root, 'package.json')))
      pkg = JSON.parse(fs.readFileSync(path.join(root, 'package.json'), 'utf8'));
  } catch (e) {
    process.exit(0);
  }
  const own = path.join(root, '.claude', 'hooks', 'formatuj.js');
  if (!root || !file || (fs.existsSync(own) && fs.realpathSync(own) !== fs.realpathSync(__filename))) process.exit(0);
  const configured = CONFIGS.some(c => fs.existsSync(path.join(root, c))) || 'prettier' in pkg;
  const bin = path.join(root, 'node_modules', '.bin', 'prettier');
  const abs = path.resolve(root, file);
  const rel = path.relative(root, abs);
  const outside = rel.startsWith('..') || path.isAbsolute(rel) || rel.split(path.sep)[0] === 'node_modules';
  if (!configured || outside || /\.mdx?$/i.test(rel) || !fs.existsSync(abs) || !fs.existsSync(bin)) process.exit(0);
  const r = spawnSync(bin, ['--write', '--ignore-unknown', '--log-level', 'warn', rel], { cwd: root, encoding: 'utf8' });
  if (r.status !== 0) {
    process.stderr.write(`Prettier nie sformatował ${rel}:\n${(r.stderr || r.stdout || '').slice(0, 1500)}\n`);
    process.exit(2);
  }
  process.exit(0);
});
