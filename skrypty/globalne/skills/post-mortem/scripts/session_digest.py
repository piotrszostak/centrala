#!/usr/bin/env python3
"""Condense Claude Code session transcripts into a digest for /post-mortem.

Reads the transcripts of the project in the current directory from the
Claude Code directory this session runs with, keeps what the user typed and the
friction each session recorded, and writes summary.md and prompts.md under
.post-mortem/digest/ in that project. Prints the summary path.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from pathlib import Path

MINIMUM_PYTHON = (3, 11)
DEFAULT_WINDOW_DAYS = 30
PROMPT_LIMIT = 600
PASTED_HEAD_LIMIT = 120
SHORT_PROMPT_LIMIT = 25
REPEAT_THRESHOLD = 3
ERROR_HEAD_LIMIT = 60
DIGEST_DIRECTORIES = (".post-mortem", "digest")
ERROR_CLAUSE_MINIMUM = 12
INTERRUPT_MARKER = "[Request interrupted"
WORKTREE_MARKER = "/.claude/worktrees/"

SYSTEM_REMINDER = re.compile(r"<system-reminder>.*?</system-reminder>", re.DOTALL)
# The desktop app appends tool instructions after this block, so everything from it on is not typed text.
SESSION_MENTIONS = re.compile(r"<session-mentions>.*", re.DOTALL)
PASTED_CONTENT = re.compile(r"<pasted_content\b[^>]*>(.*?)</pasted_content\b[^>]*>", re.DOTALL)
COMMAND_NAME = re.compile(r"<command-name>\s*(/[^<\s]+)\s*</command-name>")
COMMAND_ARGUMENTS = re.compile(r"<command-args>(.*?)</command-args>", re.DOTALL)
TOOL_ERROR_TAG = re.compile(r"</?tool_use_error>")
# The Bash tool runs commands through eval, so the shell reports its own errors with this prefix.
SHELL_ERROR = re.compile(r"^\(eval\):\d+: ([^:\n]+)", re.MULTILINE)
# The three denial messages that put the cause behind a fixed opening. The first one quotes the whole command.
DENIED_COMMAND = re.compile(r"^Permission to use (\S+) with command .* has been denied", re.DOTALL)
AUTO_MODE_RULE = re.compile(r"^Permission for this action was denied by .*?Reason: (\[[^\]\n]*\])", re.DOTALL)
HOOK_WRAPPER = re.compile(r"^PreToolUse:\S+ hook error: (?:Zablokowane przez \S+: )?")
CLAUSE_END = re.compile(r"[.:] ")
# A first clause that only names the failing tool, such as "javascript_tool failed".
WRAPPER_CLAUSE = re.compile(r"\b(?:failed|error)$", re.IGNORECASE)
REPEATED_SYMBOL = re.compile(r"([^\w\s])\1+")
FILE_PATH = re.compile(r"(?:~|/)[\w.@+-]+(?:/[\w.@+-]+)+/?")
NUMBER = re.compile(r"\d+")
NON_WORD = re.compile(r"[^\w]+")
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


class DigestError(Exception):
    pass


@dataclass(frozen=True)
class SessionStore:
    """One project's sessions in the Claude Code directory. The digest is written inside the project."""
    home: Path
    config_dir: Path
    project_dir: Path

    @property
    def transcripts_dir(self) -> Path:
        # Claude Code names a project's transcript folder after its path, every other character a "-".
        return self.config_dir / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(self.project_dir))


@dataclass(frozen=True)
class Prompt:
    moment: datetime
    text: str
    after_interrupt: bool = False
    mid_turn: bool = False


@dataclass
class Tally:
    """Occurrences per key, with the first and the last moment each key was seen."""
    counts: Counter = field(default_factory=Counter)
    first_seen: dict = field(default_factory=dict)
    last_seen: dict = field(default_factory=dict)

    def add(self, key: object, moment: datetime) -> None:
        self.counts[key] += 1
        self.first_seen[key] = min(moment, self.first_seen.get(key, moment))
        self.last_seen[key] = max(moment, self.last_seen.get(key, moment))

    @property
    def total(self) -> int:
        return sum(self.counts.values())


@dataclass(frozen=True)
class Ranked:
    """One table row: a key merged across sessions."""
    key: object
    count: int
    sessions: int
    first_seen: datetime
    last_seen: datetime

    @property
    def cells(self) -> tuple:
        return self.count, self.sessions, local_day(self.first_seen), local_day(self.last_seen)


@dataclass
class Session:
    session_id: str
    title: str = ""
    working_directories: Counter[str] = field(default_factory=Counter)
    last_activity: datetime | None = None
    prompts: list[Prompt] = field(default_factory=list)
    interrupts: int = 0
    compactions: int = 0
    api_errors: int = 0
    unclassified_prompts: int = 0
    unparsable_lines: int = 0
    tool_errors: Tally = field(default_factory=Tally)
    denials: Tally = field(default_factory=Tally)
    manual_approvals: Tally = field(default_factory=Tally)
    skills: Tally = field(default_factory=Tally)
    commands: Tally = field(default_factory=Tally)

    @property
    def friction(self) -> int:
        return self.interrupts + self.compactions + self.api_errors + self.tool_errors.total + self.denials.total

    def project(self, home: Path) -> str:
        if not self.working_directories:
            return "(unknown)"
        directory = self.working_directories.most_common(1)[0][0]
        root = directory.split(WORKTREE_MARKER)[0]
        return display_path(Path(root), home)


@dataclass(frozen=True)
class Digest:
    store: SessionStore
    since: date
    until: date
    sessions: list[Session]


def main(argv: list[str] | None = None) -> int:
    arguments = parse_arguments(argv)
    try:
        if sys.version_info < MINIMUM_PYTHON:
            # Older versions cannot parse the "Z" timestamps in transcripts and would report zero sessions.
            raise DigestError(f"Python {MINIMUM_PYTHON[0]}.{MINIMUM_PYTHON[1]} or newer is required")
        store = session_store(os.environ, Path.home(), Path.cwd().resolve())
        digest = build_digest(store, arguments.since, date.today())
        summary_path = write_digest(digest)
    except DigestError as error:
        print(f"session-digest: error: {error}", file=sys.stderr)
        return 1
    print(summary_path)
    return 0


def parse_arguments(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="session-digest", description=__doc__)
    default_since = date.today() - timedelta(days=DEFAULT_WINDOW_DAYS)
    parser.add_argument("--since", type=date.fromisoformat, default=default_since, metavar="YYYY-MM-DD",
                        help=f"ignore activity before this local date (default: {DEFAULT_WINDOW_DAYS} days ago)")
    return parser.parse_args(argv)


def session_store(environ: Mapping[str, str], home: Path, project_dir: Path) -> SessionStore:
    """Return the project's sessions in the Claude Code directory: CLAUDE_CONFIG_DIR, or ~/.claude without it."""
    config_dir = Path(os.path.normpath(environ.get("CLAUDE_CONFIG_DIR") or home / ".claude"))
    return SessionStore(home, config_dir, project_dir)


def build_digest(store: SessionStore, since: date, until: date) -> Digest:
    projects_dir = store.transcripts_dir
    if not projects_dir.is_dir():
        raise DigestError(f"no transcripts directory for this project at {projects_dir}")
    window_start = datetime.combine(since, time.min).astimezone()
    sessions: list[Session] = []
    seen_records: set[str] = set()
    for path in transcript_paths(projects_dir, window_start):
        session = read_session(path, window_start, seen_records)
        if session.last_activity is None:
            continue
        sessions.append(session)
    sessions.sort(key=lambda session: session.last_activity)
    return Digest(store, since, until, sessions)


def write_digest(digest: Digest) -> Path:
    # The script runs outside the sandbox, so every step below is taken relative to an open directory and
    # refuses links: a link planted by the sandboxed agent must not redirect the write outside the project.
    prompts = render_prompts(digest)
    summary = render_summary(digest, prompt_lines=prompts.count("\n"))
    directory_fd = os.open(digest.store.project_dir, os.O_RDONLY | os.O_DIRECTORY)
    try:
        for name in DIGEST_DIRECTORIES:
            parent_fd, directory_fd = directory_fd, open_private_directory(directory_fd, name)
            os.close(parent_fd)
        write_private(directory_fd, "prompts.md", prompts)
        write_private(directory_fd, "summary.md", summary)
    finally:
        os.close(directory_fd)
    return digest.store.project_dir.joinpath(*DIGEST_DIRECTORIES, "summary.md")


def open_private_directory(parent_fd: int, name: str) -> int:
    try:
        os.mkdir(name, mode=0o700, dir_fd=parent_fd)
    except FileExistsError:
        pass
    try:
        directory_fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent_fd)
    except OSError as error:
        raise DigestError(f"{name} must be a directory, not a link or a file ({error.strerror})") from error
    os.fchmod(directory_fd, 0o700)
    return directory_fd


def write_private(directory_fd: int, name: str, text: str) -> None:
    try:
        file_fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o600, dir_fd=directory_fd)
    except OSError as error:
        raise DigestError(f"{name} must be a regular file, not a link ({error.strerror})") from error
    with os.fdopen(file_fd, "w", encoding="utf-8") as file:
        # A hard link would let the write land in a file elsewhere, so only a file with one name is overwritten.
        if os.fstat(file_fd).st_nlink != 1:
            raise DigestError(f"{name} has other hard links; remove it and run again")
        os.fchmod(file_fd, 0o600)
        file.truncate()
        file.write(text)


def transcript_paths(projects_dir: Path, window_start: datetime) -> list[Path]:
    """Top-level session transcripts touched inside the window; subagent transcripts are not included."""
    earliest = window_start.timestamp()
    return sorted(
        path for path in projects_dir.glob("*.jsonl")
        if ".orphaned-" not in path.name and path.stat().st_mtime >= earliest
    )


def read_session(path: Path, window_start: datetime, seen_records: set[str]) -> Session:
    reader = TranscriptReader(path.stem, window_start, seen_records)
    with path.open(encoding="utf-8", errors="replace") as lines:
        for line in lines:
            reader.feed(line)
    return reader.session


class TranscriptReader:
    """Folds the records of one transcript into a Session, ignoring activity before the window.

    A forked or continued session starts with a copy of its parent's records. `seen_records`
    is shared between the readers of one run so each record is counted for one session only.
    """

    def __init__(self, session_id: str, window_start: datetime, seen_records: set[str]) -> None:
        self.session = Session(session_id)
        self._window_start = window_start
        self._seen_records = seen_records
        self._tool_names: dict[str, str] = {}
        self._interrupted = False

    def feed(self, line: str) -> None:
        if not line.strip():
            return
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            # A session that is still running can end in a half-written line.
            self.session.unparsable_lines += 1
            return
        if not isinstance(record, dict):
            self.session.unparsable_lines += 1
            return
        if directory := record.get("cwd"):
            self.session.working_directories[directory] += 1
        copied = self._is_copied(record)
        record_type = record.get("type")
        if record_type == "custom-title":
            self.session.title = record.get("customTitle") or self.session.title
        elif record_type == "assistant":
            self._read_assistant(record, copied)
        elif copied:
            return
        elif record_type == "user":
            self._read_in_window(record, self._read_user, counts_as_activity=True)
        elif record_type == "attachment":
            self._read_in_window(record, self._read_attachment, counts_as_activity=False)
        elif record_type == "system":
            self._read_in_window(record, self._read_system, counts_as_activity=False)

    def _is_copied(self, record: dict) -> bool:
        record_id = record.get("uuid")
        if not record_id:
            return False
        if record_id in self._seen_records:
            return True
        self._seen_records.add(record_id)
        return False

    def _read_in_window(self, record: dict, read: Callable[[dict, datetime], None],
                        counts_as_activity: bool) -> None:
        moment = record_moment(record)
        if moment is None or moment < self._window_start:
            return
        if counts_as_activity:
            self.session.last_activity = moment
        read(record, moment)

    def _read_assistant(self, record: dict, copied: bool) -> None:
        moment = record_moment(record)
        counted = not copied and moment is not None and moment >= self._window_start
        if counted:
            self.session.last_activity = moment
            if record.get("isApiErrorMessage"):
                self.session.api_errors += 1
        for block in content_blocks(record):
            if block.get("type") != "tool_use":
                continue
            # Remembered even when not counted: a later result may answer a copied or earlier call.
            self._tool_names[block.get("id")] = block.get("name") or "unknown"
            if counted and block.get("name") == "Skill":
                self.session.skills.add((block.get("input") or {}).get("skill") or "unknown", moment)

    def _read_user(self, record: dict, moment: datetime) -> None:
        results = [block for block in content_blocks(record) if block.get("type") == "tool_result"]
        if results:
            for result in results:
                self._read_tool_result(record, result, moment)
            return
        if record.get("isMeta") or record.get("isCompactSummary"):
            return
        text = text_of(message_content(record))
        if text.startswith(INTERRUPT_MARKER):
            self.session.interrupts += 1
            self._interrupted = True
            return
        origin = origin_kind(record)
        if origin == "human":
            self._read_typed(text, moment, mid_turn=False)
        elif origin is None:
            self._read_unattributed(record, text, moment)

    def _read_typed(self, text: str, moment: datetime, mid_turn: bool) -> None:
        if text.lstrip().startswith("<bash-input>"):
            return
        command = typed_command(text)
        if command:
            name, arguments = command
            self.session.commands.add(name, moment)
            text = f"{name} {arguments}"
        self._add_prompt(clean_prompt(text), moment, mid_turn)

    def _read_unattributed(self, record: dict, text: str, moment: datetime) -> None:
        command = typed_command(text)
        if command:
            self.session.commands.add(command[0], moment)
        elif record.get("turnOrigin") is None and text.strip() and not text.lstrip().startswith("<"):
            # Looks typed but carries no origin marker: the transcript format may have changed.
            self.session.unclassified_prompts += 1

    def _read_tool_result(self, record: dict, result: dict, moment: datetime) -> None:
        tool = self._tool_names.get(result.get("tool_use_id"), "unknown")
        denial = record.get("toolDenialKind")
        if denial:
            self.session.denials.add((denial, tool, denial_head(result.get("content"))), moment)
        elif result.get("is_error"):
            self.session.tool_errors.add((tool, error_head(result.get("content"))), moment)
        if (record.get("permissionDecision") or {}).get("source") == "user_temporary":
            self.session.manual_approvals.add(tool, moment)

    def _read_attachment(self, record: dict, moment: datetime) -> None:
        attachment = record.get("attachment") or {}
        if attachment.get("type") == "queued_command" and origin_kind(attachment) == "human":
            self._read_typed(text_of(attachment.get("prompt")), moment, mid_turn=True)

    def _read_system(self, record: dict, moment: datetime) -> None:
        if record.get("subtype") == "compact_boundary":
            self.session.compactions += 1

    def _add_prompt(self, text: str, moment: datetime, mid_turn: bool) -> None:
        if not text:
            return
        self.session.prompts.append(Prompt(moment, text, after_interrupt=self._interrupted, mid_turn=mid_turn))
        self._interrupted = False


def record_moment(record: dict) -> datetime | None:
    stamp = record.get("timestamp")
    if not isinstance(stamp, str):
        return None
    try:
        moment = datetime.fromisoformat(stamp)
    except ValueError:
        return None
    return moment if moment.tzinfo else None


def message_content(record: dict) -> object:
    return (record.get("message") or {}).get("content")


def content_blocks(record: dict) -> list[dict]:
    content = message_content(record)
    if not isinstance(content, list):
        return []
    return [block for block in content if isinstance(block, dict)]


def text_of(content: object) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(block.get("text", "") for block in content
                         if isinstance(block, dict) and block.get("type") == "text")
    return ""


def origin_kind(holder: dict) -> str | None:
    origin = holder.get("origin")
    return origin.get("kind") if isinstance(origin, dict) else None


def typed_command(text: str) -> tuple[str, str] | None:
    name = COMMAND_NAME.search(text)
    if not name:
        return None
    arguments = COMMAND_ARGUMENTS.search(text)
    return name.group(1), " ".join(arguments.group(1).split()) if arguments else ""


def clean_prompt(text: str) -> str:
    """Return what the user typed on one line, without blocks the client injected around it."""
    text = SYSTEM_REMINDER.sub("", text)
    text = SESSION_MENTIONS.sub("", text)
    text = PASTED_CONTENT.sub(pasted_placeholder, text)
    return " ".join(text.split())


def pasted_placeholder(pasted: re.Match[str]) -> str:
    content = " ".join(pasted.group(1).split())
    cut = "…" if len(content) > PASTED_HEAD_LIMIT else ""
    return f'[pasted {len(pasted.group(1))} chars: "{content[:PASTED_HEAD_LIMIT]}{cut}"]'


def error_head(content: object) -> str:
    """Return the first clause of an error message with paths and numbers masked, so repeats group together."""
    text = TOOL_ERROR_TAG.sub("", text_of(content))
    shell_error = SHELL_ERROR.search(text)
    if shell_error:
        message = REPEATED_SYMBOL.sub(r"\1", NUMBER.sub("N", shell_error.group(1)))
        return f"shell: {message.strip()}"[:ERROR_HEAD_LIMIT]
    text = FILE_PATH.sub("<path>", text)
    text = " ".join(NUMBER.sub("N", text).split())
    clause_end = CLAUSE_END.search(text, ERROR_CLAUSE_MINIMUM)
    head = text[:clause_end.start()] if clause_end else text
    if clause_end and WRAPPER_CLAUSE.search(head):
        # "javascript_tool failed: <cause>" says nothing on its own, so keep the cause too.
        next_end = CLAUSE_END.search(text, clause_end.end() + ERROR_CLAUSE_MINIMUM)
        head = text[:next_end.start()] if next_end else text
    return head[:ERROR_HEAD_LIMIT] or "(empty)"


def denial_head(content: object) -> str:
    """Return the cause of a denial without the denied command, which can hold private data."""
    text = text_of(content).strip()
    if not text:
        return "-"
    if command := DENIED_COMMAND.search(text):
        return f"denied by a rule for {command.group(1)}"
    if rule := AUTO_MODE_RULE.search(text):
        return f"auto mode: {rule.group(1)}"[:ERROR_HEAD_LIMIT]
    return error_head(HOOK_WRAPPER.sub("", text))


def is_under(directory: Path, root: Path) -> bool:
    return directory == root or root in directory.parents


def display_path(path: Path, home: Path) -> str:
    text = f"~/{path.relative_to(home)}" if is_under(path, home) and path != home else str(path)
    return UUID.sub("…", text)


def render_summary(digest: Digest, prompt_lines: int) -> str:
    sessions = digest.sessions
    tool_errors = ranked(session.tool_errors for session in sessions)
    denials = ranked(session.denials for session in sessions)
    manual_approvals = ranked(session.manual_approvals for session in sessions)
    skills = ranked(session.skills for session in sessions)
    commands = ranked(session.commands for session in sessions)
    seen = ("Count", "Sessions", "First", "Last")
    sections = [
        [f"# Session digest: {digest.since} to {digest.until}", "",
         *totals(digest, prompt_lines, tool_errors, denials, manual_approvals)],
        ["## Sessions", "", *sessions_table(digest)],
        [f"## Short prompts repeated {REPEAT_THRESHOLD} or more times", "",
         "They are in `prompts.md` too, in place. A bare \"continue\" marks a turn that stopped early.", "",
         *table(("Prompt", *seen), [(row.key, *row.cells) for row in repeated_short_prompts(sessions)])],
        ["## Tool errors seen more than once", "",
         f"All errors by tool: {errors_by_tool(tool_errors)}.", "",
         *table(("Tool", "Error starts with", *seen),
                [(*row.key, *row.cells) for row in tool_errors if row.count > 1])],
        ["## Tool denials", "",
         *table(("Kind", "Tool", "Denial starts with", *seen), [(*row.key, *row.cells) for row in denials])],
        ["## Calls that waited for the user", "",
         "Permission and question dialogs answered by hand.", "",
         *table(("Tool", *seen), [(row.key, *row.cells) for row in manual_approvals])],
        ["## Skills loaded and commands typed", "",
         *table(("Name", "How", *seen),
                [(row.key, "Skill tool", *row.cells) for row in skills]
                + [(row.key, "typed", *row.cells) for row in commands])],
    ]
    return "\n\n".join("\n".join(section) for section in sections) + "\n"


def totals(digest: Digest, prompt_lines: int, tool_errors: list[Ranked], denials: list[Ranked],
           manual_approvals: list[Ranked]) -> list[str]:
    sessions = digest.sessions
    prompts = [prompt for session in sessions for prompt in session.prompts]
    store = display_path(digest.store.transcripts_dir, digest.store.home)
    return [
        f"- Source: top-level Claude Code sessions in `{store}`",
        f"- Sessions: {len(sessions)} analysed, {sum(1 for session in sessions if session.prompts)} of them with "
        f"typed prompts and {len(listed_sessions(sessions))} listed below (the rest had no typed prompt and no "
        f"friction)",
        f"- Typed prompts: {len(prompts)}, of which {sum(prompt.mid_turn for prompt in prompts)} sent while "
        f"the agent was working and {sum(prompt.after_interrupt for prompt in prompts)} right after an interrupt",
        f"- Interrupts: {sum(session.interrupts for session in sessions)}, compactions: "
        f"{sum(session.compactions for session in sessions)}, API errors: "
        f"{sum(session.api_errors for session in sessions)}",
        f"- Tool errors: {occurrences(tool_errors)}, tool denials: {occurrences(denials)}, "
        f"calls that waited for the user: {occurrences(manual_approvals)}",
        f"- Not read: {sum(session.unparsable_lines for session in sessions)} unparsable lines, "
        f"{sum(session.unclassified_prompts for session in sessions)} prompt-like records without an origin marker",
        f"- Prompts: `prompts.md`, {prompt_lines} lines",
    ]


def sessions_table(digest: Digest) -> list[str]:
    home = digest.store.home
    return table(
        ("Last activity", "Project", "Title", "Session", "Prompts", "Interrupts", "Compactions",
         "Tool errors", "Denials"),
        [(local_day(session.last_activity), session.project(home), session.title or "-",
          session.session_id[:8], len(session.prompts), session.interrupts, session.compactions,
          session.tool_errors.total, session.denials.total)
         for session in listed_sessions(digest.sessions)],
    )


def listed_sessions(sessions: list[Session]) -> list[Session]:
    return [session for session in sessions if session.prompts or session.friction]


def render_prompts(digest: Digest) -> str:
    home = digest.store.home
    by_project: dict[str, list[Session]] = {}
    for session in digest.sessions:
        if session.prompts:
            by_project.setdefault(session.project(home), []).append(session)
    lines = [
        f"# Typed prompts: {digest.since} to {digest.until}",
        "",
        "One line per prompt, in the order typed. `[mid-turn]` was sent while the agent was working, "
        "`[after interrupt]` right after the user stopped it. The client records a clicked suggestion "
        "button the same way as typed text.",
    ]
    for project, sessions in sorted(by_project.items()):
        lines += ["", f"## {project}"]
        for session in sessions:
            lines += ["", session_heading(session), ""]
            lines += [prompt_line(prompt) for prompt in session.prompts]
    return "\n".join(lines) + "\n"


def session_heading(session: Session) -> str:
    facts = [f"prompts {len(session.prompts)}"]
    if session.interrupts:
        facts.append(f"interrupts {session.interrupts}")
    if session.compactions:
        facts.append(f"compactions {session.compactions}")
    title = f" · {session.title}" if session.title else ""
    first_day, last_day = local_day(session.prompts[0].moment), local_day(session.prompts[-1].moment)
    days = first_day if first_day == last_day else f"{first_day} to {last_day}"
    return f"### {days} · {session.session_id[:8]}{title} · {', '.join(facts)}"


def prompt_line(prompt: Prompt) -> str:
    marks = "".join(f"[{mark}] " for mark, applies in (("after interrupt", prompt.after_interrupt),
                                                        ("mid-turn", prompt.mid_turn)) if applies)
    text = prompt.text
    if len(text) > PROMPT_LIMIT:
        text = f"{text[:PROMPT_LIMIT]}… [+{len(text) - PROMPT_LIMIT} chars]"
    return f"- {prompt.moment.astimezone():%m-%d %H:%M} {marks}{text}"


def repeated_short_prompts(sessions: Iterable[Session]) -> list[Ranked]:
    """Short replies typed REPEAT_THRESHOLD or more times across the sessions."""
    replies_per_session = []
    for session in sessions:
        replies = Tally()
        for prompt in session.prompts:
            key = short_prompt_key(prompt.text)
            if key is not None:
                replies.add(key, prompt.moment)
        replies_per_session.append(replies)
    return [row for row in ranked(replies_per_session) if row.count >= REPEAT_THRESHOLD]


def short_prompt_key(text: str) -> str | None:
    if len(text) > SHORT_PROMPT_LIMIT:
        return None
    folded = text.casefold()
    return NON_WORD.sub(" ", folded).strip() or folded


def ranked(session_tallies: Iterable[Tally]) -> list[Ranked]:
    """Merge per-session tallies into one row per key, most frequent first."""
    merged = Tally()
    session_counts: Counter = Counter()
    for tally in session_tallies:
        session_counts.update(tally.counts.keys())
        for key, count in tally.counts.items():
            merged.counts[key] += count
            merged.first_seen[key] = min(tally.first_seen[key], merged.first_seen.get(key, tally.first_seen[key]))
            merged.last_seen[key] = max(tally.last_seen[key], merged.last_seen.get(key, tally.last_seen[key]))
    return [Ranked(key, count, session_counts[key], merged.first_seen[key], merged.last_seen[key])
            for key, count in merged.counts.most_common()]


def errors_by_tool(tool_errors: list[Ranked]) -> str:
    by_tool: Counter[str] = Counter()
    for row in tool_errors:
        tool, _ = row.key
        by_tool[tool] += row.count
    return ", ".join(f"{tool} {count}" for tool, count in by_tool.most_common()) or "none"


def occurrences(rows: list[Ranked]) -> int:
    return sum(row.count for row in rows)


def table(headers: tuple[str, ...], rows: list[tuple]) -> list[str]:
    if not rows:
        return ["None."]
    return [
        "| " + " | ".join(headers) + " |",
        "|" + "---|" * len(headers),
        *("| " + " | ".join(cell_text(cell) for cell in row) + " |" for row in rows),
    ]


def cell_text(cell: object) -> str:
    return str(cell).replace("|", "\\|")


def local_day(moment: datetime) -> str:
    return f"{moment.astimezone():%Y-%m-%d}"


if __name__ == "__main__":
    sys.exit(main())
