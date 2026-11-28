"""Measure CPU inference and generate an optional llama.cpp router preset."""
import argparse
import json
import math
import os
import platform
import re
import statistics
import subprocess
import tempfile
from pathlib import Path


def available_models(directory):
    for path in sorted(directory.iterdir()):
        if path.is_dir():
            weights = [f for f in path.glob("*.gguf") if not f.name.startswith("mmproj")]
            if len(weights) != 1:
                continue
            name, model = path.name, weights[0]
        elif path.suffix == ".gguf" and not path.name.startswith("mmproj"):
            name, model = path.stem, path
        else:
            continue
        if not re.fullmatch(r"[A-Za-z0-9._ -]+", name):
            raise ValueError(f"Unsupported preset name {name!r}")
        yield name, model


def atomic_write(path, content):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as out:
        out.write(content)
    os.replace(out.name, path)


def measure(bench, model, threads, repeats):
    args = [str(bench), "-m", str(model), "-ngl", "0", "-p", "128", "-n", "24",
            "-r", str(repeats), "-o", "json"]
    if threads is not None:
        args.extend(["-t", str(threads)])
    rows = json.loads(subprocess.check_output(args, text=True))
    pp = next(r for r in rows if r["n_prompt"] == 128 and not r["n_gen"])
    tg = next(r for r in rows if r["n_gen"] == 24 and not r["n_prompt"])
    samples = []
    for a, b in zip(pp["samples_ts"], tg["samples_ts"], strict=True):
        if not all(math.isfinite(x) and x > 0 for x in (a, b)):
            raise ValueError("Invalid inference timing")
        samples.append(128/a + 24/b)
    return {"threads": tg["n_threads"], "prompt_tps": pp["samples_ts"],
            "generation_tps": tg["samples_ts"], "estimated_seconds": samples,
            "median_seconds": statistics.median(samples)}


def choose(runs):
    baseline = runs[0]
    best = min(runs, key=lambda r: r["median_seconds"])
    # Retain defaults for small differences or overlapping repeat timings.
    if (best["median_seconds"] < baseline["median_seconds"] * 0.93 and
            max(best["estimated_seconds"]) < min(baseline["estimated_seconds"])):
        return best
    return baseline


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("models", type=Path)
    parser.add_argument("bench", type=Path)
    parser.add_argument("output", type=Path, help="Directory for profile.ini and measurements.json")
    parser.add_argument("--repeats", type=int, default=3, choices=range(2, 11))
    args = parser.parse_args()
    models = list(available_models(args.models.resolve()))
    if not models or len({m for m, _ in models}) != len(models):
        parser.error("Provide a directory containing uniquely named GGUF models")
    cpus = len(os.sched_getaffinity(0))
    report = {"platform": platform.platform(), "available_cpus": cpus, "models": {}}
    ini = ["version = 1"]
    for name, model in models:
        print(f"Benchmarking {name}", flush=True)
        baseline = measure(args.bench.resolve(), model, None, args.repeats)
        runs = [baseline]
        for threads in sorted({max(1, baseline["threads"]//2), min(cpus, 2*baseline["threads"])} - {baseline["threads"]}):
            runs.append(measure(args.bench.resolve(), model, threads, args.repeats))
        best = choose(runs)
        report["models"][name] = {"runs": runs, "selected_threads": best["threads"]}
        if best is not baseline:
            ini.extend(["", f"[{name}]", f"threads = {best['threads']}", f"threads-batch = {best['threads']}"])
        print(f"  Default {baseline['median_seconds']:.2f}s, selected {best['median_seconds']:.2f}s "
              f"({best['threads']} threads)", flush=True)
    args.output.mkdir(parents=True, exist_ok=True)
    atomic_write(args.output/"measurements.json", json.dumps(report, indent=2)+"\n")
    atomic_write(args.output/"profile.ini", "\n".join(ini)+"\n")


if __name__ == "__main__":
    main()
