"""Tests of the post-mortem digest script kept in skrypty/globalne/skills/post-mortem/."""

import importlib.util
import sys
import unittest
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


if __name__ == "__main__":
    unittest.main()
