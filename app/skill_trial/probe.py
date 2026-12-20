"""Record every participant run, including the exact source and standard input."""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def execute(script, data):
    try:
        p = subprocess.run(
            [sys.executable, "-X", "utf8", "qya.py", str(script)],
            cwd=ROOT, input=data, encoding="utf-8", capture_output=True, timeout=5,
        )
        return dict(code=p.returncode, stdout=p.stdout, stderr=p.stderr)
    except subprocess.TimeoutExpired as exc:
        return dict(code="timeout", stdout=(exc.stdout or b"").decode("utf8", "replace"),
                    stderr=(exc.stderr or b"").decode("utf8", "replace"))


if __name__ == "__main__":
    group, name, *inputs = sys.argv[1:]
    folder = HERE / group
    path = folder / name
    data = (folder / inputs[0]).read_text(encoding="utf8") if inputs else ""
    log = folder / "runs.jsonl"
    n = len(log.read_text(encoding="utf8").splitlines()) + 1 if log.exists() else 1
    if n > 10:
        sys.exit("Run limit reached")
    entry = dict(run=n, file=name, source=path.read_text(encoding="utf8"), stdin=data)
    result = execute(path, data)
    with log.open("a", encoding="utf8") as f:
        f.write(json.dumps({**entry, **result}, ensure_ascii=False) + "\n")
    print(json.dumps(dict(run=n, **result), ensure_ascii=False))
