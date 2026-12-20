"""Audit the logged runs independently of the six blind cases per task."""
import json
import re
import tempfile
from collections import Counter
from pathlib import Path

from probe import HERE, execute

SYMBOLS = dict(zip("+-*/%(),=", "PLUS MINUS STAR SLASH PERCENT LPAREN RPAREN COMMA ASSIGN".split()))
TOKEN = re.compile(r"[0-9]+(?:\.[0-9]+)?|[A-Za-z_][A-Za-z_0-9]*|[^ \t]")


def lex(data):
    counts = Counter()
    rows = []
    for n, line in enumerate(data.splitlines(), 1):
        for m in TOKEN.finditer(line):
            word = m.group()
            if word == "let":
                kind = "LET"
            elif word[0] in "0123456789":
                kind = "FLOAT" if "." in word else "INT"
            elif re.match("[a-zA-Z_]", word):
                kind = "IDENT"
                counts[word] += 1
            else:
                kind = SYMBOLS.get(word, "ERROR")
            rows.append(f"{n}:{m.start()+1} {kind} {word}\n")
    for name in sorted(counts):
        rows.append(f"ID {name} {counts[name]}\n")
    return "".join(rows)


syntax = "Error: SyntaxError\n"
zero = "Error: DivisionByZeroError\n"
expr_expected = [
    "7\n9\n2.0\n2.0\n2\n10\n18\n3.75\n" + syntax*4 + zero*2 + syntax*3 + "7\n",
    "0\n-0.0\n12\n0.15\n-8.0\n8.0\n-2\n-1.75\n-1.0\n3\n" + syntax*21 + zero*2 + "4.0\n7.875\n17\n",
    "",
]


def check():
    for data, expected in json.loads((HERE / "cases.json").read_text(encoding="utf8"))["lex"]:
        if lex(data) != expected:
            raise ValueError("Fixed expectation and regex reference disagree")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "probe.qya"
        for log in sorted(HERE.glob("*/runs.jsonl")):
            group = log.parent.name
            lines = log.read_text(encoding="utf8").splitlines()
            checked = 0
            for i, line in enumerate(lines):
                run = json.loads(line)
                path.write_text(run["source"], encoding="utf8")
                result = execute(path, run["stdin"])
                if any(run[key] != result[key] for key in result):
                    raise ValueError((group, i+1, "replay differs", result))
                if run["code"] == 0:
                    expected = expr_expected[i] if group == "expr" else lex(run["stdin"])
                    if run["stdout"] != expected or run["stderr"]:
                        raise ValueError((group, i+1, "wrong output", result))
                    checked += 1
            print(f"{group}: reproduced {len(lines)} runs, checked {checked} successful outputs")


if __name__ == "__main__":
    check()
