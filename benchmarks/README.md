# Benchmarks

    python benchmarks/run.py                        # working copy
    python benchmarks/run.py e74117b HEAD worktree  # compare, first = baseline
    python benchmarks/run.py HEAD --only xor --seeds 0

Run from the repository root. Needs the project's dependencies.

| Column | Meaning |
|---|---|
| total, ± | median compile time over the hash seeds, and max - min |
| first | time until the first routable layout |
| tries | layouts the router attempted |
| area, dust, rep | size of the result; faster should not mean worse |

Timings are only comparable on the same machine, so compare commits in one call.
Do not edit existing circuits, add new ones instead. Commits without a needed
feature (e.g. `or`) show FAILED for that circuit.

    $h = git rev-parse --short HEAD
    python benchmarks/run.py $h --seeds 0 --timeout 3600 --json "results/$h.json"



