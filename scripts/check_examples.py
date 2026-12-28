"""Compile and run the existing lab examples in isolation; no new answers."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def normalise_output(text):
    return "\n".join(line.rstrip() for line in text.strip().splitlines())


def load_expected(path):
    raw = path.read_bytes()
    encoding = "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    return normalise_output(raw.decode(encoding))


def compiler():
    ecj = os.environ.get("ECJ_JAR")
    if ecj:
        if not Path(ecj).is_file():
            raise ValueError("ECJ_JAR must point to an existing compiler JAR.")
        return ["java", "-jar", str(Path(ecj).resolve()), "-17", "-proc:none"]
    javac = shutil.which("javac")
    if not javac:
        raise ValueError("Install a JDK (javac and java) or set ECJ_JAR.")
    return [javac, "--release", "17", "-proc:none"]


def expected_for(path):
    task = path.stem.split("_")[1]
    return path.with_name(f"Task_{task}_Expected_Output.txt")


def inventory_errors(files, outputs):
    """Find missing, orphaned or ambiguous expected-output pairs."""
    sources = Counter(expected_for(path) for path in files)
    expected = set(outputs)
    errors = []
    for path, count in sorted(sources.items()):
        if count > 1:
            errors.append(f"Multiple Java examples map to {path.as_posix()}")
        if path not in expected:
            errors.append(f"Expected output missing: {path.as_posix()}")
    for path in sorted(expected - sources.keys()):
        errors.append(f"Expected output has no Java example: {path.as_posix()}")
    return errors


def check_example(path, compile_command):
    expected = expected_for(path)
    name = path.relative_to(ROOT).as_posix()
    if not expected.is_file():
        return "expected output missing", name, ""

    # Run the file's public class, not any private/helper class above it.
    source = path.read_text(encoding="utf-8-sig")
    classes = re.findall(r"\bpublic\s+class\s+([A-Za-z_$][\w$]*)", source)
    if len(classes) != 1:
        return "entry class ambiguous", name, ""

    with tempfile.TemporaryDirectory(prefix="dsa-lab-") as dest:
        try:
            build = subprocess.run(
                [*compile_command, "-d", dest, str(path)],
                capture_output=True, text=True, timeout=45
            )
            if build.returncode:
                return "compile failed", name, build.stderr.strip()

            run = subprocess.run(
                ["java", "-cp", dest, classes[0]],
                capture_output=True, text=True, timeout=10
            )
            if run.returncode:
                return "run failed", name, run.stderr.strip()

            if normalise_output(run.stdout) != load_expected(expected):
                return "output mismatch", name, (
                    f"Expected: {load_expected(expected)!r}\n"
                    f"Actual:   {normalise_output(run.stdout)!r}"
                )
        except subprocess.TimeoutExpired:
            return "timed out", name, ""
    return "pass", name, ""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=2,
                        help="parallel compiler workers (default: 2)")
    args = parser.parse_args()
    if args.jobs < 1 or args.jobs > 8:
        parser.error("--jobs must be from 1 through 8")
    files = sorted(ROOT.glob("Lab-*/*/Task_*.java"))
    if not files:
        parser.error("No Java examples found.")
    outputs = ROOT.glob("Lab-*/*/Task_*_Expected_Output.txt")
    errors = inventory_errors(files, outputs)
    if errors:
        for error in errors:
            print(f"FAIL [inventory] {error}")
        return 1
    try:
        command = compiler()
    except ValueError as error:
        parser.error(str(error))

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(lambda f: check_example(f, command), files))

    counts = Counter(status for status, _, _ in results)
    for status, path, detail in results:
        if status != "pass":
            print(f"FAIL [{status}] {path}\n{detail}")
    print(f"{counts['pass']}/{len(results)} existing examples passed.")
    return int(counts["pass"] != len(results))


if __name__ == "__main__":
    raise SystemExit(main())
