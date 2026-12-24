import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests"

COUNTS = {
    "L1": 3, "L2": 3, "L3": 3, "L4": 4, "T1": 2, "T2": 9,
    "T3": 9, "T4": 7, "T5": 10, "T6": 5, "T7": 7, "T8": 2,
    "A1": 7, "A2": 8, "A3": 5, "O1": 3, "O2": 4, "O3": 3,
    "V1": 5, "V2": 6, "F1": 4, "F2": 2, "F3": 6, "F4": 4,
    "F5": 2, "C1": 2, "C2": 2, "C3": 5, "C4": 2, "P1": 4,
    "P2": 4, "N1": 4, "E1": 4, "E2": 10, "B1": 7, "B2": 9,
    "B3": 4, "B4": 13, "B5": 9, "B6": 4, "B7": 11, "B8": 4,
}

SYNTAX = [
    "L4_call",
    "missing_rhs",
    "L4_empty",
    "L4_index",
    "L4_expr",
    "V2_params",
    "C2_missing_else",
    "C2_missing_last",
    "S1_character",
    "S1_escape",
    "S1_unclosed",
    "S1_bracket",
    "S1_break",
    "S1_continue",
    "S1_boundary",
    "S1_return",
    "S1_pipe_fn",
    "S1_pipe_index",
    "S1_pipe_group",
    "S1_pipe_call",
    "S1_slice_step",
    "S1_slice_assign",
    "S1_assign_expr",
    "S1_no_separator",
    "S1_delete",
    "S1_decimal",
    "S1_number",
    "S1_condition",
]

RUNTIME = [
    "TypeError", "NameError", "IndexError", "KeyError", "DivisionByZeroError",
    "ArgumentError", "OverflowError", "ValueError", "RecursionError", "Error",
]


def run(args, text=""):
    return subprocess.run(
        [sys.executable, str(ROOT / "qya.py")] + args,
        cwd=ROOT, input=text, capture_output=True, encoding="utf-8", timeout=30,
    )


def check_suite(result, required, passed):
    expected = set()
    for cases in required.values():
        expected.update(cases)

    ok = True
    duplicates = set()
    summary = f"SUMMARY {len(expected)} 0"
    lines = result.stdout.splitlines()
    if lines and lines[-1] == summary:
        lines.pop()
    else:
        print("FAIL missing or incorrect summary:", lines[-1:])
        ok = False

    for line in lines:
        if not line.startswith("PASS "):
            print("Unexpected output:", line)
            ok = False
            continue
        case = line[5:]
        if case not in expected or case in passed:
            print("FAIL unknown or duplicate:", case)
            duplicates.add(case)
            ok = False
            continue
        passed.add(case)

    passed.difference_update(duplicates)
    missing = expected - passed
    if missing:
        print("Missing or failed:", " ".join(sorted(missing)))
        ok = False
    if result.returncode != 0 or result.stderr:
        print("FAIL tests.qya:", result.returncode, result.stderr)
        ok = False
    print(f"QYA assertions: {len(expected) - len(missing)}/{len(expected)}")
    return ok


def check_process(case, args, code, output, error=None, text=""):
    try:
        result = run(args, text)
    except (subprocess.TimeoutExpired, OSError, UnicodeError) as exc:
        print("FAIL", case, exc)
        return False

    ok = result.returncode == code and result.stdout == output
    if error:
        pattern = rf"{error}: [^\n]* \(line 2\)\n?"
        if not re.fullmatch(pattern, result.stderr):
            ok = False
    elif code == 0 and result.stderr:
        ok = False

    if not ok:
        print("FAIL", case, args)
        print("Expected:", code, repr(output), error)
        print("Received:", result.returncode, repr(result.stdout), repr(result.stderr))
    return ok


def main():
    spec = (ROOT / "docs/SPEC.md").read_text(encoding="utf-8")
    groups = re.findall(r"^\| ([A-Z]\d+) \|", spec, re.MULTILINE)
    required = {}
    for group, count in COUNTS.items():
        required[group] = []
        for i in range(1, count + 1):
            required[group].append(f"{group}-{i:02d}")
    required["E3"] = []
    required["S1"] = []
    if len(groups) != 44 or set(groups) != set(required):
        print("FAIL: SPEC appendix A does not match the test inventory")
        return 1

    passed = set()
    try:
        suite_ok = check_suite(run(["tests/tests.qya"]), required, passed)
    except (subprocess.TimeoutExpired, OSError, UnicodeError) as exc:
        print("FAIL tests.qya", exc)
        suite_ok = False

    external = []
    for name in SYNTAX:
        group = name.split("_")[0]
        if name == "missing_rhs":
            group = "S1"
        path = f"tests/syntax_errors/{name}.qya"
        external.append((group, name, [path], 1, "", "SyntaxError", ""))

    for kind in RUNTIME:
        path = f"tests/runtime_errors/{kind}.qya"
        external.append(("E3", kind, [path], 1, "before\n", kind, ""))

    output = '姓名> 小林 0 nil\n\nok 7 1.0 true false nil ["x", "a\\nb"] {k: "v"}\n'
    output += 'inner\nnil\na\tb " \\ ${raw} \0\n'
    external.append(("B1", "io", ["tests/io.qya"], 0, output, None, "小林\n\n"))
    external.append(("E3", "normal", ["tests/smoke.qya"], 0, "14\n", None, ""))
    external.append(("E3", "usage", [], 2, "", None, ""))
    external.append(("E3", "missing", ["tests/missing-file.qya"], 2, "", None, ""))

    count = 0
    for group, case, args, code, output, error, text in external:
        required[group].append(case)
        if check_process(case, args, code, output, error, text):
            passed.add(case)
            count += 1

    print(f"CLI cases: {count}/{len(external)}")
    failures = []
    for group in groups:
        cases = required[group]
        missing = set(cases) - passed
        if missing or not cases:
            failures.append(group)
            print("FAIL", group, sorted(missing))
        else:
            print("PASS", group, len(cases))

    print(f"Features: {len(groups) - len(failures)}/44")
    if failures or not suite_ok:
        print("FAILED")
        return 1
    print("ALL PASSED")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
