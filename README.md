# Applied DSA Lab

Existing Java classroom examples for arrays, sorting, searching, object-oriented
programming and basic data structures. Each task is standalone and has a matching
`Task_XX_Expected_Output.txt`.

To run one task, use the Java filename without the `.java` extension as the
class name. Compile to a temporary output directory if possible to avoid leaving
`.class` files in the source tree.

## Check the existing examples

Install Java 17 or later and Python 3:

```sh
python scripts/check_examples.py
```

The verifier first requires exactly one Java example per checked-in expected
output file and fails on missing, orphaned or ambiguous pairs. It then
compiles every existing task in its own temporary directory to avoid
collisions between helper classes, executes the public entry class, and compares
standard output against the checked-in expected output. Only trailing whitespace
and newline differences are ignored. It does not add or solve new assignments.

Run `python scripts/test_check_examples.py` for the verifier's own synthetic
inventory tests. These do not invoke Java or change any coursework files.

If `javac` is unavailable but an Eclipse Java compiler is already installed,
set `ECJ_JAR` to the compiler file and run the same command.

## Scope

The PDFs are references for the original coursework. Task source and expected
output are preserved except for a standalone entry-point naming correction that
makes the selection-sort example compile as a Java file.

Maintained by Ayush Sharma.
