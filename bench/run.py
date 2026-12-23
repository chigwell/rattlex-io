"""Run the fixed BytesIO matrix. Invoke from the rattlex-io project root."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import random
import statistics
import subprocess
import sys

WORKLOADS = ("read", "grow", "reserve", "random", "mixed")
BLOCKS = (16, 256, 4096, 65536)
CELLS = [(work, block) for work in WORKLOADS for block in BLOCKS]
COMMANDS = {
    "rust": [".build/rust"],
    "rx": [".build/rx"],
    "python": [sys.executable, "bench/python.py"],
}


def parse_output(engine, output):
    """Require each expected workload exactly once, in any order."""
    expected = {cell for cell in CELLS if engine != "python" or cell[0] != "reserve"}
    rows = {}
    for line in output.splitlines():
        try:
            work, size, ns, digest = line.split()
            cell, elapsed, digest = (work, int(size)), int(ns), int(digest)
        except ValueError as exc:
            raise ValueError(f"{engine}: malformed result {line!r}") from exc
        if cell not in expected or cell in rows or not 0 < elapsed < 2**64 or digest < 0:
            raise ValueError(f"{engine}: unexpected, duplicate or invalid result {line!r}")
        rows[cell] = (elapsed, digest)
    if rows.keys() != expected:
        raise ValueError(f"{engine}: missing cells {sorted(expected - rows.keys())}")
    return rows


def execute(engine, digests):
    output = subprocess.check_output(COMMANDS[engine], text=True)
    timings = {}
    for cell, (ns, digest) in parse_output(engine, output).items():
        reference = digests.setdefault(cell, digest)
        if digest != reference:
            raise ValueError(f"{engine} {cell}: digest {digest} differs from {reference}")
        timings[cell] = ns
    return timings


def collect(rounds, python_rounds):
    digests = {}
    native = ("rust", "rx")
    times = {name: [] for name in COMMANDS}
    for name in native:
        execute(name, digests)
    for i in range(rounds):
        for name in native if i % 2 == 0 else native[::-1]:
            times[name].append(execute(name, digests))
    # The interpreter runs after all native rounds and has no weight in the score.
    if python_rounds:
        execute("python", digests)
        for _ in range(python_rounds):
            times["python"].append(execute("python", digests))
    return times, digests


def percentile(ordered, q):
    index = q * (len(ordered) - 1)
    low = int(index)
    return ordered[low] + (index - low) * (ordered[math.ceil(index)] - ordered[low])


def summarize(times, digests, seed, resamples):
    cells = []
    ratios = []
    n = len(times["rx"])
    for work, block in CELLS:
        key = work, block
        raw = {name: [r[key] for r in rounds] for name, rounds in times.items()
               if rounds and key in rounds[0]}
        paired = [a / b for a, b in zip(raw["rust"], raw["rx"], strict=True)]
        ratios.append(paired)
        ordered = sorted(paired)
        cells.append({
            "workload": work, "block": block, "digest": digests[key],
            "ns": raw, "median_ns": {k: statistics.median(v) for k, v in raw.items()},
            "ratio": statistics.median(paired),
            "q25": percentile(ordered, 0.25), "q75": percentile(ordered, 0.75),
        })

    estimate = statistics.geometric_mean(c["ratio"] for c in cells)
    # Preserve shared changes in machine load across all cells in a round.
    rng = random.Random(seed)
    distribution = []
    for _ in range(resamples):
        sample = rng.choices(range(n), k=n)
        distribution.append(statistics.geometric_mean(
            statistics.median(column[i] for i in sample) for column in ratios))
    distribution.sort()
    return {"ratio": estimate, "lower95": percentile(distribution, 0.025),
            "upper95": percentile(distribution, 0.975)}, cells


def pin_cpu(cpu):
    if not hasattr(os, "sched_setaffinity"):
        if cpu is not None or sys.platform.startswith("linux"):
            raise RuntimeError("CPU affinity unavailable")
        return None
    allowed = os.sched_getaffinity(0)
    if cpu is None:
        cpu = min(allowed)
    if cpu not in allowed:
        raise ValueError(f"CPU {cpu} is outside the allowed set {sorted(allowed)}")
    os.sched_setaffinity(0, {cpu})
    if os.sched_getaffinity(0) != {cpu}:
        raise RuntimeError("failed to pin CPU")
    return cpu


def rust_version():
    try:
        return subprocess.check_output(["rustc", "--version"], text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unrecorded"


def cpu_model(cpu):
    if sys.platform.startswith("linux") and Path("/proc/cpuinfo").is_file():
        for group in Path("/proc/cpuinfo").read_text().split("\n\n"):
            fields = dict(tuple(part.strip() for part in line.split(":", 1))
                          for line in group.splitlines() if ":" in line)
            if fields.get("processor") == str(cpu):
                return fields.get("model name", platform.machine())
    return platform.machine()


def metadata(args, cpu):
    binaries = {name: Path(COMMANDS[name][0]) for name in ("rx", "rust")}
    version = next(line.split('"')[1] for line in Path("rattle.toml").read_text().splitlines()
                   if line.startswith("version = "))
    return {
        "os": f"{platform.system()} {platform.release()} {platform.machine()}",
        "cpu": cpu, "cpu_model": cpu_model(cpu), "rounds": args.rounds,
        "python_rounds": args.python_rounds,
        "warmups": 1, "first": "Rust on odd rounds, Rattlex on even rounds",
        "resamples": args.resamples, "seed": args.seed,
        "rust": args.rust_version or rust_version(), "rattlex": args.rattlex_version,
        "rattlex_io": version, "python": platform.python_version() if args.python_rounds else None,
        "sha256": {name: hashlib.sha256(binary.read_bytes()).hexdigest()
                   for name, binary in binaries.items()},
    }


def markdown(report):
    meta, summary = report["meta"], report["summary"]
    cpu = f"{meta['cpu_model']}, CPU {meta['cpu']}" if meta["cpu"] is not None else "unpinned"
    python = f", CPython {meta['python']}" if meta["python"] else ""
    label = "Preliminary measurements" if meta["rounds"] < 30 or meta["cpu"] is None else "Measurements"
    lines = [
        f"# {label} for rattlex_io {meta['rattlex_io']}", "",
        f"{meta['os']}, {cpu}. Rattlex {meta['rattlex']}, {meta['rust']}{python}.",
        "",
        f"Across {meta['rounds']} alternating pairs the geometric mean of the 20 median "
        f"Rust/Rattlex time ratios was **{summary['ratio']:.4f}×** "
        f"(95% interval {summary['lower95']:.4f}–{summary['upper95']:.4f}×, "
        f"{meta['resamples']} bootstrap samples of whole rounds).",
        "",
        "Ratios above 1 favor Rattlex. A win requires both the estimate and the lower "
        "bound to exceed 1. Time columns show median microseconds for the timed workload, "
        "excluding process startup, input preparation and final digest comparison. "
        "Each engine had one warmup. The bracketed values are the middle 50% of paired ratios.",
        "",
    ]
    if meta["python_rounds"]:
        lines += [
            f"CPython includes interpreter work. It ran separately ({meta['python_rounds']} "
            f"{'round' if meta['python_rounds'] == 1 else 'rounds'}). It has no equivalent "
            "reservation API and does not contribute to the score.", ""]
    lines += [
        "| Workload | Block (B) | Rust (µs) | Rattlex (µs) | CPython (µs) | Rust/Rattlex [Q1, Q3] |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for c in report["cells"]:
        t = c["median_ns"]
        py = f"{t['python']/1000:.3f}" if "python" in t else "—"
        lines.append(
            f"| {c['workload']} | {c['block']} | {t['rust']/1000:.3f} | "
            f"{t['rx']/1000:.3f} | {py} | {c['ratio']:.4f}× "
            f"[{c['q25']:.4f}, {c['q75']:.4f}] |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rounds", type=int, default=30)
    parser.add_argument("--python-rounds", type=int, default=3)
    parser.add_argument("--no-python", action="store_true")
    parser.add_argument("--resamples", type=int, default=10000)
    parser.add_argument("--seed", type=int, default=1308)
    parser.add_argument("--cpu", type=int)
    parser.add_argument("--rust-version")
    parser.add_argument("--rattlex-version", default=os.environ.get("RATTLEX_VERSION", "unrecorded"))
    parser.add_argument("--output", type=Path, default=Path(".build/report.json"))
    parser.add_argument("--markdown", type=Path)
    args = parser.parse_args()
    if args.rounds < 2 or args.python_rounds < 1 or args.resamples < 2:
        parser.error("need at least two native rounds, one Python round and two resamples")
    if args.no_python:
        args.python_rounds = 0
    cpu = pin_cpu(args.cpu)
    meta = metadata(args, cpu)
    times, digests = collect(args.rounds, args.python_rounds)
    summary, cells = summarize(times, digests, args.seed, args.resamples)
    report = {"meta": meta, "summary": summary, "cells": cells}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    if args.markdown:
        args.markdown.parent.mkdir(parents=True, exist_ok=True)
        args.markdown.write_text(markdown(report))
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
