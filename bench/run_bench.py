import argparse
import json
import platform
import pstats
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
GROUPS = {
    "P1": ["bench.py", "bench.qya"],
    "P2": ["extra/fibonacci.py", "extra/fibonacci.qya"],
    "P3": ["extra/string_scan.py", "extra/string_scan.qya"],
    "P4": ["extra/pipeline.py", "extra/nested.qya", "extra/pipeline.qya"],
    "empty": ["empty.py", "empty.qya"],
}
EXPECTED = {
    "P1": "333332833333500000",
    "P2": "75025",
    "P3": "200000 260000 40000",
    "P4": "250000 249998000004",
}
UNITS = {"P1": 1000000, "P2": 242785, "P3": 500000, "P4": 500000}


def measure(group, file, folder, profile=False):
    cmd = [sys.executable]
    stats = folder / "sample.prof"
    if profile:
        cmd.extend(["-m", "cProfile", "-o", str(stats)])
    if file.endswith(".qya"):
        cmd.append("qya.py")
    if group == "empty":
        path = folder / file
        path.write_text("", encoding="utf-8")
    else:
        path = HERE / file
    cmd.append(str(path))

    start = time.perf_counter()
    result = subprocess.run(cmd, cwd=ROOT, capture_output=True, encoding="utf-8", timeout=180)
    wall = time.perf_counter() - start
    if result.returncode or result.stderr:
        raise RuntimeError(f"{file}: {result.stderr}")
    if group == "empty":
        if result.stdout:
            raise ValueError(result.stdout)
        return {"wall": wall}

    lines = result.stdout.splitlines()
    if len(lines) != 2 or lines[0] != EXPECTED[group] or not lines[1].startswith("seconds "):
        raise ValueError(f"{file}: {result.stdout!r}")
    seconds = float(lines[1].split()[1])
    if not 0 < seconds <= wall + 0.04:
        raise ValueError(f"{file}: invalid timer {seconds} vs {wall}")

    if profile:
        return hotspots(stats)
    return {"core": seconds, "wall": wall, "check": lines[0]}


def hotspots(path):
    stats = pstats.Stats(str(path))
    rows = []
    for key, values in stats.stats.items():
        filename, line, name = key
        if Path(filename).parent.name != "src":
            continue
        primitive, calls, own, total, callers = values
        rows.append({
            "function": Path(filename).stem + "." + name,
            "line": line, "calls": calls, "self": own, "cumulative": total,
        })
    rows.sort(key=lambda row: row["self"], reverse=True)
    return {"total": stats.total_tt, "functions": rows}


def collect(rounds, warmups, folder):
    data = {"python": platform.python_version(), "system": platform.platform(),
            "warmups": warmups, "samples": [], "profiles": {}}
    for i in range(-warmups, rounds):
        samples = {}
        for group, files in GROUPS.items():
            offset = i % len(files)
            order = files[offset:] + files[:offset]
            for file in order:
                samples[file] = measure(group, file, folder)
        if i >= 0:
            data["samples"].append(samples)
        if i < 0:
            print(f"Warmup {warmups+i+1} verified", flush=True)
        else:
            print(f"Round {i+1} verified", flush=True)
    return data


def summarize(data):
    print("| Group | File | Core ms | Wall ms | Core ratio | us/unit |")
    print("|---|---|---:|---:|---:|---:|")
    for group, files in GROUPS.items():
        for file in files:
            rows = [sample[file] for sample in data["samples"]]
            wall = statistics.median(row["wall"] for row in rows)
            if group == "empty":
                print(f"| empty | {file} | - | {wall*1000:.2f} | - | - |")
                continue
            core = statistics.median(row["core"] for row in rows)
            if file.endswith(".py"):
                baseline = core
            unit = core * 1e6 / UNITS[group]
            print(f"| {group} | {file} | {core*1000:.3f} | {wall*1000:.2f} | "
                  f"{core/baseline:.2f} | {unit:.4f} |")
    for file, profile in data["profiles"].items():
        print(file, "(self time, calls)")
        for item in profile["functions"][:5]:
            print(item["function"], round(item["self"], 3), item["calls"])


def chart(data, path):
    labels = ["P1   平方和", "P2   递归", "P3   字符扫描", "P4   嵌套调用", "P4   管道"]
    rows = []
    for group in EXPECTED:
        files = GROUPS[group]
        python = [sample[files[0]]["core"] for sample in data["samples"]]
        for file in files[1:]:
            qya = [sample[file]["core"] for sample in data["samples"]]
            ratio = statistics.median(qya) / statistics.median(python)
            pairs = [a / b for a, b in zip(qya, python)]
            rows.append((ratio, pairs))

    high = max(max(pairs) for ratio, pairs in rows)
    step = max(1, int(high / 5) + 1)
    scale = 600 / (5 * step)
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 440" width="960" height="440">',
        '<rect width="960" height="440" fill="#f8fafc"/>',
        '<g fill="#183452" font-family="Microsoft YaHei, sans-serif" font-size="17">',
        '<text x="36" y="47" font-size="25" font-weight="bold">QYA 核心耗时相当于 Python 的多少倍？</text>',
        '<text x="36" y="79" fill="#526780">大点为中位数之比，小点为各轮配对比值，横线为观测范围。</text>',
    ]
    for i in range(6):
        x = 200 + 120 * i
        svg.append(f'<path d="M{x} 110 v260" stroke="#d8e2ed"/>')
        svg.append(f'<text x="{x}" y="400" text-anchor="middle">{i * step}×</text>')
    for i, (ratio, pairs) in enumerate(rows):
        y = 130 + 55 * i
        color = "#116B65" if i < 3 else "#375DA1"
        x1 = 200 + min(pairs) * scale
        x2 = 200 + max(pairs) * scale
        svg.append(f'<text x="36" y="{y+6}">{labels[i]}</text>')
        svg.append(f'<path d="M{x1} {y} H{x2}" stroke="{color}" stroke-width="2"/>')
        for value in pairs:
            x = 200 + value * scale
            svg.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{color}" opacity=".55"/>')
        x = 200 + ratio * scale
        svg.append(f'<circle cx="{x}" cy="{y}" r="7" fill="{color}" stroke="white"/>')
        svg.append(f'<text x="922" y="{y+6}" text-anchor="end" font-weight="bold">{ratio:.2f}×</text>')
    svg.append("</g></svg>")
    path.write_text("\n".join(svg), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rounds", type=int, default=10)
    parser.add_argument("--warmups", type=int, default=2)
    parser.add_argument("--output", type=Path, default=HERE / "measurements.json")
    parser.add_argument("--summary", action="store_true")
    parser.add_argument("--chart", action="store_true")
    parser.add_argument("--no-profile", action="store_true")
    args = parser.parse_args()
    if args.summary:
        data = json.loads(args.output.read_text(encoding="utf-8"))
        summarize(data)
        if args.chart:
            chart(data, args.output.with_suffix(".svg"))
        return
    if args.rounds < 1 or args.warmups < 0:
        parser.error("invalid round count")
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        data = collect(args.rounds, args.warmups, folder)
        args.output.write_text(json.dumps(data, indent=2), encoding="utf-8")
        if not args.no_profile:
            for group in EXPECTED:
                for file in GROUPS[group]:
                    if file.endswith(".qya"):
                        print("Profiling", file, flush=True)
                        data["profiles"][file] = measure(group, file, folder, profile=True)
                        args.output.write_text(json.dumps(data, indent=2), encoding="utf-8")
        summarize(data)
        if args.chart:
            chart(data, args.output.with_suffix(".svg"))


if __name__ == "__main__":
    main()
