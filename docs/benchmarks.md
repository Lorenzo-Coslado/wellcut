# What the benchmark measured

Three Codex CLI configurations completed four out of four held-out tasks on macOS. All 24 candidate results across the full experiment passed an independent functional check. The frozen V3 harness supplied a regression test on every task that required a code change. On one quota task, it reached the time limit with a correct patch already on disk.

| Result | Native Codex | Four guidelines only | Frozen V3 core |
| --- | ---: | ---: | ---: |
| Passed the independent functional check | 8/8 | 8/8 | 8/8 |
| Delivered within the 180-second budget | 8/8 | 8/8 | 7/8 |
| Demonstrated a regression test on a change task | 6/7 | 4/7 | 7/7 |
| Delivered on the four held-out tasks | 4/4 | 4/4 | 4/4 |
| Demonstrated a regression test on a held-out change task | 3/3 | 0/3 | 3/3 |

## Method

The December 2026 experiment compared native Codex, the four Karpathy-inspired principles alone, and the frozen V3 core. Each block used the same starting project, task, requested model (GPT-6.2-sol), reasoning effort (high) and time budget. S1 and S2 tested quota admission and HTTP caching. R1 and R2 repeated the selected quota task. The four final tasks F1–F4 were fixed in advance and covered seat reporting, retries, version comparison and a read-only diagnosis.

A delivery required a completed turn within the budget, a passing functional check, changes inside the requested scope and preservation of the starting commit. A demonstrated regression test needed a submitted assertion that failed on the original code and passed after the change. The read-only task F4 required no code change. The final grades include a correction to the scope check for edits to existing test files and a correction to the temporary-path handling used to score regression tests. The candidate results were rescored after those fixes.

These results describe six synthetic tasks, including repeated runs on the same task. The native configuration passed every functional check. The sample supports a limited observation about test discipline. It cannot establish a general quality or speed advantage. V3.1 subsequently fixed verification after an interrupted or failed turn. V3.2 packages the harness for distribution. The experiment predates both changes.

## Recalculate the counts

Each row records one configuration in one block. The numeric columns use 1 for a positive observation and 0 for a negative one. A blank regression field marks the read-only task. These records support recomputing the published counts. They contain no source diffs, prompts, model output or private project data. [Download the 24 observations](benchmark-runs.csv)

Run from the root of the source distribution with Python 3.

```sh
python3 - <<'PY'
import csv
from pathlib import Path

with Path("docs/benchmark-runs.csv").open(newline="") as file:
    rows = list(csv.DictReader(file))

for arm in ("native", "guidelines", "v3_core"):
    runs = [row for row in rows if row["arm"] == arm]
    final = [row for row in runs if row["block"].startswith("F")]
    def count(records, field):
        values = [int(row[field]) for row in records if row[field] != ""]
        return f"{sum(values)}/{len(values)}"
    print(arm, "oracle", count(runs, "oracle_passed"),
          "delivered", count(runs, "delivered"),
          "regression", count(runs, "regression_demonstrated"),
          "final delivery", count(final, "delivered"),
          "final regression", count(final, "regression_demonstrated"))
PY
```
