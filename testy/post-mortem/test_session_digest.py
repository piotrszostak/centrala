"""Tests of the post-mortem digest script kept in skrypty/globalne/skills/post-mortem/."""

import importlib.util
import json
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "skrypty/globalne/skills/post-mortem/scripts/session_digest.py"


def load_digest():
    spec = importlib.util.spec_from_file_location("session_digest", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    # Dataclasses look the module up by name while the class is built.
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


digest = load_digest()


class ErrorHeadTest(unittest.TestCase):
    def test_wrapper_clause_keeps_the_cause(self):
        head = digest.error_head("javascript_tool failed: TypeError: Cannot read properties of null (reading 'x')")
        self.assertTrue(head.startswith("javascript_tool failed: TypeError"), head)
        self.assertLessEqual(len(head), digest.ERROR_HEAD_LIMIT)

    def test_wrapped_causes_differing_in_numbers_group_together(self):
        first = digest.error_head("actions[2] (computer) failed: No element ref_14 found. Try again.")
        second = digest.error_head("actions[5] (computer) failed: No element ref_99 found. Try again.")
        self.assertEqual(first, second)
        self.assertIn("No element", first)

    def test_message_without_wrapper_is_unchanged(self):
        self.assertEqual(digest.error_head("File does not exist. Current dir is /x/y."), "File does not exist")

    def test_bare_wrapper_stays_as_it_is(self):
        self.assertEqual(digest.error_head("javascript_tool failed"), "javascript_tool failed")

    def test_wrapper_ending_in_error_is_matched_case_insensitively(self):
        head = digest.error_head("Browser ERROR: The tab is loading a new page. Retry later.")
        self.assertEqual(head, "Browser ERROR: The tab is loading a new page")


GIT_HOOK = "PreToolUse:Bash hook error: Zablokowane przez .claude/hooks/blokada-gita.js: "


def denied_session(*messages):
    """One session in which every message is the result of a denied Bash call."""
    reader = digest.TranscriptReader("s", datetime(2026, 12, 1, tzinfo=timezone.utc), set())
    for index, message in enumerate(messages):
        stamp = f"2026-12-20T10:00:{index:02d}Z"
        call = {"type": "tool_use", "id": f"t{index}", "name": "Bash", "input": {"command": "tajne"}}
        result = {"type": "tool_result", "tool_use_id": f"t{index}", "is_error": True, "content": message}
        reader.feed(json.dumps({"type": "assistant", "timestamp": stamp, "message": {"content": [call]}}))
        reader.feed(json.dumps({"type": "user", "timestamp": stamp, "toolDenialKind": "permission-rule",
                                "message": {"content": [result]}}))
    return reader.session


class DenialTest(unittest.TestCase):
    def rows(self, *messages):
        session = denied_session(*messages)
        self.assertEqual(session.denials.total, len(messages))
        return [(row.key[2], row.count) for row in digest.ranked([session.denials])]

    def test_different_causes_make_two_rows(self):
        rows = self.rows(GIT_HOOK + "przepisywanie historii. Nie obchodź.", GIT_HOOK + "alias w komendzie. Nie obchodź.")
        self.assertEqual(rows, [("przepisywanie historii", 1), ("alias w komendzie", 1)])

    def test_same_cause_makes_one_row(self):
        self.assertEqual(self.rows(*[GIT_HOOK + "alias w komendzie. Nie obchodź."] * 2), [("alias w komendzie", 2)])

    def test_the_command_is_never_shown(self):
        rows = self.rows("Permission to use Bash with command curl -H 'x: abc'\necho b has been denied.",
                         "Permission to use Bash with command ls has been denied.")
        self.assertEqual(rows, [("denied by a rule for Bash", 2)])

    def test_auto_mode_shows_only_the_rule_name(self):
        prefix = "Permission for this action was denied by the Claude Code auto mode classifier. Reason: "
        self.assertEqual(self.rows(prefix + "[Unauthorized Access] It ran curl with abc."),
                         [("auto mode: [Unauthorized Access]", 1)])

    def test_empty_or_unknown_message_does_not_stop_the_digest(self):
        self.assertEqual(self.rows("", None, {"x": 1}), [("-", 3)])

    def test_summary_has_a_cause_column(self):
        session = denied_session(GIT_HOOK + "alias w komendzie. Nie obchodź.")
        store = digest.SessionStore(Path("/h"), Path("/h/.claude"), Path("/h/p"))
        day = datetime(2026, 12, 20).date()
        summary = digest.render_summary(digest.Digest(store, day, day, [session]), prompt_lines=1)
        self.assertIn("| permission-rule | Bash | alias w komendzie | 1 | 1 |", summary)


if __name__ == "__main__":
    unittest.main()
