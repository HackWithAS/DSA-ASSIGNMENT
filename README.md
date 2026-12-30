# Applied DSA Lab

Existing Java classroom examples for arrays, sorting, searching, object-oriented
programming and basic data structures. Each task is standalone and has a matching
`Task_XX_Expected_Output.txt`.

To run one task, use the Java filename without the `.java` extension as the
class name. For example, from the root directory, compile the existing first
array example into a local build directory (`.class` files are ignored):

```sh
mkdir -p build
javac --release 17 -d build Lab-01/Assignment_01_Reading_Array_Values/Task_01_Read_first_and_last_array_values.java
java -cp build Task_01_Read_first_and_last_array_values
```

The example's reference output is
[Task_01_Expected_Output.txt](Lab-01/Assignment_01_Reading_Array_Values/Task_01_Expected_Output.txt).
Use `mkdir build` in Windows PowerShell if that directory does not exist.
The same directory can contain previously compiled classes, so the all-task
verifier below uses a fresh temporary directory for each task instead.

## Check the existing examples

Install a JDK 17 or later and Python 3. The all-task verifier needs the
`java` launcher and a Java compiler:

```sh
python scripts/check_examples.py
```

The optional `--jobs` argument selects 1–8 compiler workers (default 2); use
`python scripts/check_examples.py --jobs 1` on a resource-constrained machine.

The verifier first requires exactly one Java example per checked-in expected
output file and fails on missing, orphaned or ambiguous pairs. It then
compiles every existing task in its own temporary directory to avoid
collisions between helper classes, executes the public entry class, and compares
standard output against the checked-in expected output. Only trailing whitespace
and newline differences are ignored. It does not add or solve new assignments.

Run `python scripts/test_check_examples.py` for the verifier's own synthetic
inventory and compiler-selection tests. These mock Java invocations and do
not change any coursework files.

If the standalone `javac` launcher is unavailable, the verifier probes the
existing `jdk.compiler` module through `java`. It does not download anything.
If an Eclipse compiler is already installed, explicitly set `ECJ_JAR` to its
compiler file and run the same command.

The default javac/module path uses strict `--release 17` (including Java 17
API types). A stripped runtime can have the compiler module but lack release
API stubs; this is detected before any lab compilation. For a **limited**
syntax/target regression check with the installed Java APIs, explicitly run:

```sh
python scripts/check_examples.py --runtime-api-check
```

This uses `-source 17 -target 17` and does not establish Java 17 API
compatibility. It is not a replacement for testing with a full JDK.

## Lab index

| Topic | Original examples |
| --- | --- |
| Arrays | [Lab-01](Lab-01), [Lab-02](Lab-02) |
| Sorting | [Lab-03](Lab-03), [Lab-04](Lab-04) |
| Searching and practice | [Lab-05](Lab-05), [Lab-06](Lab-06), [Lab-07](Lab-07) |
| Java OOP | [Lab-08](Lab-08), [Lab-09](Lab-09), [Lab-10](Lab-10), [Lab-11](Lab-11) |
| Recursion and subsets | [Lab-12](Lab-12), [Lab-13](Lab-13), [Lab-14](Lab-14), [Lab-15](Lab-15) |

## Scope

The PDFs are references for the original coursework. Task source and expected
output are preserved except for a standalone entry-point naming correction that
makes the selection-sort example compile as a Java file.

Maintained by Ayush Sharma.
