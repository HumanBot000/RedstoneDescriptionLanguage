# Benchmarks

    python -m benchmarks.run                        # working copy
    python -m benchmarks.run e74117b HEAD worktree  # compare, first = baseline
    python -m benchmarks.run HEAD --only xor --seeds 0
    python -m benchmarks.run HEAD --limit 4 --seeds 0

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
    python -m benchmarks.run $h --seeds 0 --timeout 3600 --json "results/$h.json"

The `Benchmarks` workflow runs the first four circuits on each push to `master`
with hash seed `0`. It stores one JSON file per commit under `results/` on the
`benchmark-results` branch; each file includes the full commit hash and runner
hardware metadata. The workflow pins the GitHub-hosted OS image to
`ubuntu-24.04`; GitHub does not guarantee identical physical CPUs over time, so
compare results only when their recorded runner metadata matches.



