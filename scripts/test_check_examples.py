"""Verifier self-tests using synthetic filenames; no coursework solutions."""
import contextlib
import io
from pathlib import Path, PurePosixPath
import tempfile
import sys
import subprocess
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


class CompilerTests(unittest.TestCase):
    @staticmethod
    def successful_probe():
        return subprocess.CompletedProcess([], 0, stdout="javac 21", stderr="")

    def test_prefers_javac_when_available(self):
        with patch.dict(checker.os.environ, {}, clear=True), \
             patch.object(checker.shutil, "which",
                          side_effect={"java": "/test/java", "javac": "/test/javac"}.get), \
             patch.object(checker.subprocess, "run", return_value=self.successful_probe()) as run:
            expected = ["/test/javac", "--release", "17", "-proc:none"]
            self.assertEqual(checker.compiler(), expected)
            run.assert_called_once_with([*expected, "-version"],
                                        capture_output=True, text=True, timeout=10)

    def test_explicit_ecj_override_remains_higher_priority(self):
        with patch.dict(checker.os.environ, {"ECJ_JAR": "/test/ecj.jar"}, clear=True), \
             patch.object(checker.shutil, "which",
                          side_effect={"java": "/test/java", "javac": "/test/javac"}.get), \
             patch.object(checker.Path, "is_file", return_value=True), \
             patch.object(checker.subprocess, "run") as run:
            self.assertEqual(checker.compiler(), [
                "/test/java", "-jar", "/test/ecj.jar", "-17", "-proc:none",
            ])
            run.assert_not_called()
            with self.assertRaisesRegex(ValueError, "unset ECJ_JAR"):
                checker.compiler(runtime_api_check=True)

    def test_uses_existing_compiler_module_without_javac_launcher(self):
        with patch.dict(checker.os.environ, {}, clear=True), \
             patch.object(checker.shutil, "which",
                          side_effect={"java": "/test/java", "javac": None}.get), \
             patch.object(checker.subprocess, "run", return_value=self.successful_probe()) as run:
            expected = [
                "/test/java", "-m", "jdk.compiler/com.sun.tools.javac.Main",
                "--release", "17", "-proc:none",
            ]
            self.assertEqual(checker.compiler(), expected)
            run.assert_called_once_with([*expected, "-version"],
                                        capture_output=True, text=True, timeout=10)

    def test_runtime_api_mode_requires_explicit_opt_in(self):
        with patch.dict(checker.os.environ, {}, clear=True), \
             patch.object(checker.shutil, "which",
                          side_effect={"java": "/test/java", "javac": None}.get), \
             patch.object(checker.subprocess, "run", side_effect=[
                 subprocess.CompletedProcess([], 2, stdout="", stderr="release version 17 not supported"),
                 self.successful_probe(),
             ]) as run:
            with self.assertRaisesRegex(ValueError, "--runtime-api-check"):
                checker.compiler()
            self.assertEqual(run.call_count, 1)
            expected = [
                "/test/java", "-m", "jdk.compiler/com.sun.tools.javac.Main",
                "-source", "17", "-target", "17", "-proc:none",
            ]
            self.assertEqual(checker.compiler(runtime_api_check=True), expected)
            self.assertEqual(run.call_count, 2)
            self.assertEqual(run.call_args.args[0], [*expected, "-version"])

    def test_unavailable_compiler_module_has_actionable_error(self):
        outcomes = (
            subprocess.CompletedProcess([], 1, stdout="", stderr="module not found"),
            subprocess.TimeoutExpired(["java"], 10),
            OSError("synthetic unavailable runtime"),
        )
        for outcome in outcomes:
            with self.subTest(outcome=type(outcome).__name__), \
                 patch.dict(checker.os.environ, {}, clear=True), \
                 patch.object(checker.shutil, "which",
                              side_effect={"java": "/test/java", "javac": None}.get), \
                 patch.object(checker.subprocess, "run",
                              side_effect=[outcome] if isinstance(outcome, Exception) else None,
                              return_value=outcome):
                with self.assertRaisesRegex(ValueError, "Install a full JDK"):
                    checker.compiler()

    def test_missing_runtime_fails_before_any_compiler_probe(self):
        with patch.dict(checker.os.environ, {}, clear=True), \
             patch.object(checker.shutil, "which", return_value=None), \
             patch.object(checker.subprocess, "run") as run:
            with self.assertRaisesRegex(ValueError, "java launcher is required"):
                checker.compiler()
            run.assert_not_called()


class ExampleFailureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "Task_01_Demo.java"
        self.expected = self.root / "Task_01_Expected_Output.txt"
        self.source.write_text("public class Task_01_Demo {}", encoding="utf-8")
        self.expected.write_text("42", encoding="utf-8")
        patcher = patch.object(checker, "ROOT", self.root)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_invalid_expected_encoding_fails_before_compiler(self):
        self.expected.write_bytes(b"\xff bad")
        with patch.object(checker.subprocess, "run") as run:
            status, name, detail = checker.check_example(self.source, ["compiler"])
        self.assertEqual(status, "expected output unreadable")
        self.assertEqual(name, self.source.name)
        run.assert_not_called()

    def test_invalid_source_encoding_fails_individually(self):
        self.source.write_bytes(b"\xff bad")
        with patch.object(checker.subprocess, "run") as run:
            status, _, _ = checker.check_example(self.source, ["compiler"])
        self.assertEqual(status, "source unreadable")
        run.assert_not_called()

    def test_launch_failure_is_an_example_failure(self):
        with patch.object(checker.subprocess, "run", side_effect=OSError("synthetic launch error")):
            status, _, detail = checker.check_example(self.source, ["compiler"])
        self.assertEqual(status, "process unavailable")
        self.assertIn("OSError", detail)

    def test_expected_output_is_read_once_before_running(self):
        ok = subprocess.CompletedProcess([], 0, stdout="42", stderr="")
        with patch.object(checker, "load_expected", wraps=checker.load_expected) as read, \
             patch.object(checker.subprocess, "run", return_value=ok):
            status, _, _ = checker.check_example(self.source, ["compiler"])
        self.assertEqual(status, "pass")
        read.assert_called_once_with(self.expected)


if __name__ == "__main__":
    unittest.main(verbosity=2)
