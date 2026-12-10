# What we learned benchmarking Codex with Karpathy and Superpowers

On the first quota task, the frozen V3 harness produced a patch that passed the independent functional check and a regression test that caught the original defect. The turn still missed its 180-second deadline. If we had graded only the final files, we would have counted a delivery the developer never received on time.

We compared native Codex CLI, Codex with four Karpathy-inspired guidelines, and the frozen V3 core with its project workflow and two Superpowers skills. Each of eight blocks used the same starting project, task and budget for all three configurations. Four tasks were held out. The experiment ran on macOS and predates the public Wellcut engine. [Protocol and scoring definitions](benchmarks.md#method)

## Read the rows by question

| Question | Native Codex | Guidelines only | Frozen V3 |
|---|---:|---:|---:|
| Did the resulting patch pass the independent functional check? | 8/8 | 8/8 | 8/8 |
| Was it delivered within the budget and scope? | 8/8 | 8/8 | 7/8 |
| On the three held-out change tasks, did a submitted test fail on the original code and pass on the patch? | 3/3 | 0/3 | 3/3 |

The held-out tasks make the distinction concrete. All three configurations delivered all four. On the three that required edits, the guidelines-only arm solved the problems without demonstrating a regression test. Native Codex and V3 each produced one in all three. The fourth task asked for diagnosis without a code change, so its regression-test field is blank in the CSV.

## What we would measure again

**Replay the submitted assertion on the original tree.** A passing suite on the patch can contain nothing that detects the original defect. The replay separates those cases. Getting the scoring tool right mattered too: we corrected its handling of edits to existing tests and of temporary paths, then rescored the candidates. [Recalculate the counts](benchmarks.md#recalculate-the-counts)

**Track completion independently of correctness.** The two further quota runs delivered successfully in all arms. The first timeout is evidence of one missed deadline. Three runs on the same task cannot estimate the probability of another.

**Isolate the feature before attributing the result.** V3 combined instructions, skills and verification. These 24 observations contain no comparison in which only the Superpowers skills were switched on and off. They support reporting the behavior of the complete configurations. They leave the contribution of any individual skill, and the performance of Wellcut 1.0.0 on new tasks, open. [All 24 observations](benchmark-runs.csv) · [Public package qualification](validation.md)
