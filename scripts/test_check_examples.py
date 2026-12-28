"""Verifier self-tests using synthetic filenames; no coursework solutions."""
import contextlib
import io
from pathlib import PurePosixPath
import sys
import unittest
from unittest.mock import patch

import check_examples as checker


class FixtureRoot:
    def __init__(self, paths):
        self.paths = [PurePosixPath("Lab-01/Fixture") / name for name in paths]

    def glob(self, pattern):
        return (path for path in self.paths if path.match(pattern))


class InventoryTests(unittest.TestCase):
    def run_fixture(self, paths):
        root = FixtureRoot(paths)
        stream = io.StringIO()
        with patch.object(checker, "ROOT", root), patch.object(sys, "argv", ["check_examples.py"]), \
             patch.object(checker, "compiler", return_value=["synthetic-compiler"]) as compiler, \
             patch.object(checker, "check_example", return_value=("pass", "synthetic", "")) as runner, \
             contextlib.redirect_stdout(stream):
            code = checker.main()
        return code, stream.getvalue(), compiler.call_count, runner.call_count

    def test_complete_inventory_reaches_compiler(self):
        result, output, compiler_calls, run_calls = self.run_fixture([
            "Task_01_Demo.java", "Task_01_Expected_Output.txt",
            "Task_02.java", "Task_02_Expected_Output.txt",
        ])
        self.assertEqual(result, 0)
        self.assertIn("2/2 existing examples passed.", output)
        self.assertEqual((compiler_calls, run_calls), (1, 2))

    def test_orphan_output_cannot_report_partial_success(self):
        result, output, compiler_calls, run_calls = self.run_fixture([
            "Task_01_Demo.java", "Task_01_Expected_Output.txt",
            "Task_02_Expected_Output.txt",
        ])
        self.assertNotEqual(result, 0)
        self.assertIn("Expected output has no Java example", output)
        self.assertIn("Task_02_Expected_Output.txt", output)
        self.assertEqual((compiler_calls, run_calls), (0, 0))

    def test_missing_or_ambiguous_pairs_fail_before_compilation(self):
        for paths, message in [
            (["Task_01_Demo.java"], "Expected output missing"),
            (["Task_01_A.java", "Task_01_B.java", "Task_01_Expected_Output.txt"],
             "Multiple Java examples map to"),
        ]:
            with self.subTest(paths=paths):
                result, output, compiler_calls, run_calls = self.run_fixture(paths)
                self.assertNotEqual(result, 0)
                self.assertIn(message, output)
                self.assertEqual((compiler_calls, run_calls), (0, 0))


if __name__ == "__main__":
    unittest.main(verbosity=2)
