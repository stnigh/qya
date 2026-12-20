"""Replay the fixed blind checks. No arguments verifies the recorded outcomes."""
import json
import sys
import tempfile
from pathlib import Path

from probe import HERE, execute


def read(path):
    return path.read_text(encoding="utf8")


def score(group, cases):
    folder = HERE / group
    runs = [json.loads(s) for s in read(folder / "runs.jsonl").splitlines()]
    first = folder / "first.qya"
    if runs[0]["file"] != first.name or read(first) != runs[0]["source"]:
        raise ValueError(f"{group}: first source differs from run 1")
    scripts = [first]
    final = folder / "final.qya"
    if final.exists() and read(final) != read(first):
        scripts.append(final)
    if not any(read(scripts[-1]) == r["source"] for r in runs):
        raise ValueError(f"{group}: unlogged final source")
    print(f"{group}: {len(runs)} logged runs, {sum(r['code'] != 0 for r in runs)} nonzero")
    results = {}
    for script in scripts:
        rows = []
        for i, (data, want) in enumerate(cases, 1):
            result = execute(script, data)
            ok = result == dict(code=0, stdout=want, stderr="")
            rows.append(dict(case=i, passed=ok, **result))
        results[script.name] = rows
        print(f"  {script.name}: {sum(r['passed'] for r in rows)}/{len(rows)}")
    return results


def diagnose():
    snippets = {
        "declaration": "digits = \"012\"",
        "block": "while true:\n    break",
        "boolean": "print(True)",
        "null": "print(None)",
        "or": "print(true or false)",
        "and": "print(true and false)",
        "in_string": "print(\"1\" in \"012\")",
        "in_object": "let ids = {}\nprint(\"a\" in ids)",
        "elif": "if false { print(1) } elif true { print(2) }",
        "sorted": "let ids = {}\nprint(sorted(ids))",
        "sort_object": "let ids = {}\nprint(sort(ids))",
    }
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "snippet.qya"
        for name, code in snippets.items():
            path.write_text(code, encoding="utf8")
            results[name] = dict(source=code, stdin="", **execute(path, ""))
    return results


if __name__ == "__main__":
    cases = json.loads(read(HERE / "cases.json"))
    results = {}
    for name in ("control", "guided", "light", "expr"):
        results[name] = score(name, cases["expr" if name == "expr" else "lex"])
    results["diagnostics"] = diagnose()
    evidence = HERE / "results.json"
    if sys.argv[1:] == ["--record"]:
        with evidence.open("x", encoding="utf8") as output:
            json.dump(results, output, ensure_ascii=False, indent=2)
            output.write("\n")
    elif results != json.loads(read(evidence)):
        sys.exit("Replay differs from the recorded results.")
    else:
        print("Reproduced the recorded results, including expected failures.")
