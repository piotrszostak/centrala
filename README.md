# Centrala – a home base for Claude Code projects

Centrala ("headquarters" in Polish) sets up new and existing projects for working with [Claude Code](https://docs.claude.com/en/docs/claude-code/overview), and keeps their rules and skills in sync afterwards.

**Note:** the scripts, rules, skills and UI are written in Polish. Full documentation: [README.pl.md](README.pl.md), file overview: [KATALOG.md](KATALOG.md), design decisions: [docs/decyzje.md](docs/decyzje.md).

## What it does

- **`./zaloz-projekt <folder>`** prepares a project: working rules for the agent (`CLAUDE.md`), skills, a git guard, a pre-commit gate (tests and secret scan) and permission settings. It never overwrites your files.
- **Four levels of access** to your computer, recommended after four short questions:
  1. *Isolation* – the project folder only, shell commands in a sandbox,
  2. *Ask* – whole computer, with a prompt for every command and write,
  3. *Free* – whole computer, no prompts (auto mode),
  4. *Container* – the project folder only, inside a rootless Podman container.
- **Start form** (`formularz/`) – a local page that builds the first prompt for the agent from your preferences.
- **`./edytor`** – a local web editor showing skills, rules and permissions across all your projects, with one-click updates in both directions.
- **15 general skills** for `~/.claude/skills` (test-first, bug fixing, prototyping, code review in plain language and more), installed with `./zainstaluj-globalne`.

## Requirements

Linux, git, Python 3, Node.js (tests), Claude Code; Podman for the container level.

## Tests

```bash
node --test testy/
python3 -I -m unittest discover -s testy/edytor
python3 -I -m unittest discover -s testy/formularz
```

## License

[MIT](LICENSE)
