#!/usr/bin/env python3
"""Compare compiler performance and output quality across commits.

    python benchmarks/run.py                        # current working copy
    python benchmarks/run.py e74117b HEAD worktree  # first one is the baseline

The circuits and this script always come from the working copy; only the
compiler code is taken from each commit.
"""
import argparse
import contextlib
import json
import os
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def touching_nets(netlist, cells, origins, routes) -> bool:
    """Do the wires of two different nets touch? Then the layout is broken."""
    owner = {node.pos: name for name, nodes in routes.items() for node in nodes}
    for name, net in netlist.nets.items():
        for pin in [net.driver, *net.sinks]:
            origin, local = origins[pin.component], cells[pin.component].pins[pin.port]
            owner[tuple(o + p for o, p in zip(origin, local))] = name
    return any(
        owner.get((x + dx, y + dy, z + dz), name) != name
        for (x, y, z), name in owner.items()
        for dx, dz in ((1, 0), (0, 1), (-1, 0), (0, -1))
        for dy in (-1, 0, 1)
    )


def worker(tree: str, circuit: str) -> None:
    """Compile one circuit with the compiler in `tree`, print metrics as JSON."""
    sys.path.insert(0, tree)
    import compile as compiler

    original_route = compiler.route
    stats = {"layouts_tried": 0, "first_layout_s": None}

    def counting_route(*args, **kwargs):
        stats["layouts_tried"] += 1
        routes = original_route(*args, **kwargs)
        if stats["first_layout_s"] is None:
            stats["first_layout_s"] = time.perf_counter() - start
        return routes

    compiler.route = counting_route
    source = Path(circuit).read_text()
    with open(os.devnull, "w") as devnull, contextlib.redirect_stdout(devnull):
        start = time.perf_counter()
        netlist, cells, origins, routes = compiler.compile_source(source)
        total = time.perf_counter() - start

    nodes = [node for wire in routes.values() for node in wire]
    corners = [node.pos for node in nodes]
    for cid, origin in origins.items():
        corners.append(origin)
        corners.append(tuple(o + s - 1 for o, s in zip(origin, cells[cid].size)))
    xs, _, zs = zip(*corners)
    print(json.dumps({
        **stats,
        "total_s": total,
        "footprint": (max(xs) - min(xs) + 1) * (max(zs) - min(zs) + 1),
        "dust": len({node.pos for node in nodes}),
        "repeaters": len({node.repeater for node in nodes if node.repeater}),
        "valid": not touching_nets(netlist, cells, origins, routes),
    }))


def measure(tree: Path, circuit: Path, seeds: list[int], timeout: float) -> dict:
    """Median over all hash seeds; a failing seed fails the whole circuit."""
    runs = []
    for seed in seeds:
        try:
            done = subprocess.run(
                [sys.executable, __file__, "--worker", str(tree), str(circuit)],
                env={**os.environ, "PYTHONHASHSEED": str(seed)},
                capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return {"error": f"timeout (seed {seed})"}
        if done.returncode:
            lines = done.stderr.strip().splitlines()
            return {"error": lines[-1] if lines else f"exit code {done.returncode}"}
        runs.append(json.loads(done.stdout.splitlines()[-1]))
    result = {key: statistics.median(run[key] for run in runs)
              for key in runs[0] if key != "valid"}
    result["valid"] = all(run["valid"] for run in runs)
    result["spread_s"] = max(r["total_s"] for r in runs) - min(r["total_s"] for r in runs)
    return result


@contextlib.contextmanager
def checkout(ref: str):
    """The source tree of a commit; `worktree` is the uncommitted working copy."""
    if ref == "worktree":
        yield ROOT
        return
    with tempfile.TemporaryDirectory() as directory:
        tree = Path(directory) / "tree"
        subprocess.run(["git", "-C", str(ROOT), "worktree", "add", "--quiet",
                        "--detach", str(tree), ref], check=True)
        try:
            yield tree
        finally:
            subprocess.run(["git", "-C", str(ROOT), "worktree", "remove", "--force",
                            str(tree)], check=True)


def report(ref: str, name: str, result: dict, baseline: dict | None) -> str:
    if "error" in result:
        return f"{name:20} {ref:10} FAILED: {result['error']}"
    change = ""
    if baseline and baseline is not result and "error" not in baseline:
        change = f"{(result['total_s'] / baseline['total_s'] - 1) * 100:+.0f}%"
    return (f"{name:20} {ref:10} {result['total_s']:8.2f}s {change:>6} "
            f"±{result['spread_s']:6.2f}s first {result['first_layout_s']:7.2f}s "
            f"tries {result['layouts_tried']:4g}  area {result['footprint']:6g} "
            f"dust {result['dust']:5g} rep {result['repeaters']:4g}"
            f"{'' if result['valid'] else '  INVALID: nets touch'}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("refs", nargs="*", default=["worktree"])
    parser.add_argument("--only", default="", help="only circuits containing this text")
    parser.add_argument("--limit", type=int, help="run only the first N matching circuits")
    parser.add_argument("--seeds", default="0,1,2", help="PYTHONHASHSEED values")
    parser.add_argument("--timeout", type=float, default=900, help="seconds per run")
    parser.add_argument("--json", type=Path, help="also save the results to this file")
    args = parser.parse_args()

    circuits = [c for c in sorted((HERE / "circuits").glob("*.rdl")) if args.only in c.stem]
    if args.limit is not None:
        circuits = circuits[:args.limit]
    seeds = [int(seed) for seed in args.seeds.split(",")]
    results: dict = {}
    for ref in args.refs:
        with checkout(ref) as tree:
            for circuit in circuits:
                result = measure(tree, circuit, seeds, args.timeout)
                results.setdefault(circuit.stem, {})[ref] = result
                print(report(ref, circuit.stem, result,
                             results[circuit.stem].get(args.refs[0])), flush=True)

    if len(args.refs) > 1:
        print("\nBy circuit (change is relative to", args.refs[0] + ")")
        for name, by_ref in results.items():
            for ref, result in by_ref.items():
                print(report(ref, name, result, by_ref[args.refs[0]]))
    if args.json:
        args.json.write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        worker(*sys.argv[2:4])
    else:
        main()
