# Project Aperture: historical evaluation instability and repeat allocation

**Status:** research artifact maintained; product investment closed on 23 December 2026. This repository is a retrospective research record. It does not claim production readiness, monetary savings, confirmed bug prediction or peer review.

## The research question

Agent evaluations are often repeated, and the same case can pass on one run and fail on another even when the agent and configuration are unchanged. This project asked two questions in sequence:

1. Can historical failure patterns predict future agent regressions?
2. If a team has one result for every case and can afford repeats for only some cases, does a case's historical instability help allocate that limited repeat budget better than simpler selection rules?

The first question was investigated and withdrawn. The second was tested on 345 task records with ten repeated runs under each of six configuration labels. The result is a qualified negative: instability persists, but historical mixing does not show a large or consistent selection advantage over the current first result or a recent pair of runs.

## Why evaluation cost makes the question relevant

Running an agent benchmark or regression suite consumes model inference, sandbox time and engineer attention. A team that cannot afford to repeat every case may repeat only a subset. A useful selector would find more outcome disagreements per repeat than cheap alternatives, without requiring more historical data or adding blind spots. This study tests whether historical instability provides that benefit. It does not estimate prices, hours saved or return on investment, because the records do not contain a controlled cost of an additional run.

## Definitions used throughout

- **Observed failure / pass-to-fail observation:** a recorded grade change in the available benchmark records. It is not a confirmed software defect.
- **Confirmed software regression:** a change shown to be caused by a software revision under controlled conditions. These records do not establish that.
- **Coverage omission:** a full-suite failure outside a selected smoke list. The audit utility can list such cases; it cannot establish why they failed or whether the quick suite passed.
- **Outcome disagreement:** opposite observed grades for the same case and configuration (for example pass in one run and fail in another), or between a first result and a repeat. It can arise from decoding noise, nondeterminism, infrastructure or many other causes.
- **Task-level instability:** a task that has both a pass and a failure/empty result among repeated runs.
- **Evaluation infrastructure error:** an evaluation error (`X`), treated as a missing outcome rather than a pass or failure.

## Original historical replay

The earlier public analysis selected 100 SWE-bench Verified tasks using past failures in eight later submissions, then replayed that list against the recorded outcomes. Across the eight dated comparisons there were 300 pass-to-fail observations on tasks that had passed the baseline. The frozen 100 surfaced 202 and missed 98. On the 65 losses that occurred on previously stable tasks (no observed failure in the designated history), it surfaced 0.

That looked like useful prioritization until the same tasks were checked for stability. The original claim that this history predicted regressions was withdrawn.

## Unchanged-agent noise control

Five public runs of nano-agent with Devstral-2 at temperature zero were followed by five more. On the frozen 100, 46 tasks had both a pass and a failure/empty result in runs 0–4, 50 did so in runs 5–9, and 63 did so across all ten. Paired comparisons gave:

| Comparison on the frozen 100 | Disagreeing pairs | Rate |
|---|---:|---:|
| Runs 0–4 | 236 / 996 | 23.69% |
| Runs 5–9 | 246 / 1,000 | 24.60% |
| All ten runs | 1,086 / 4,491 | 24.18% |
| M0 versus default setting, all ten | 2,442 / 9,990 | 24.44% |

Changing a setting added less than a third of a percentage point relative to all ten temperature-zero runs; that comparison changes a setting, not a software version. The pairs share tasks and runs, so they are not independent trials. On the other 245 baseline successes, disagreement was lower but still present: 206/2,450 (8.41%) in runs 0–4 and 994/11,025 (9.02%) across all ten. The frozen group had been selected for a different failure history and the Devstral model was chosen after inspecting aggregate pass rates, so this is an exploratory control.

No version change was needed for 63 of the 100 frozen tasks to change outcome. The records cannot tell which original losses were genuine defects.

## The repeat-allocation hypothesis

The later question was narrower: with one current result per case and a fixed budget of extra runs, does a task's history of mixed outcomes select better cases to repeat than simpler rules? The December 23 study used 345 baseline-success tasks (100 frozen, 245 comparison), six configuration labels (`M0`, `M6`, `Q0`, `Q6`, `D0`, `D6`), 60 source records and 20,700 aligned outcome cells. The primary comparison was `M0` on the frozen 100: runs 0–4 as history, run 5 as the first result, run 6 as the repeat, and a budget of 20 repeats.

Four policies were compared at the same budget: historical mixing (cases with both pass and failure in runs 0–4 first), first-result failure (cases that failed run 5 first), recent pair (cases with opposite grades in runs 3–4 first), and uniform selection. Ties were resolved by exact expectation, with 1,000 seeded tie orderings as a robustness check. The primary result:

| Policy | Expected disagreements | Yield per repeat | Share of 25 observed | Repeats on first-run passes |
|---|---:|---:|---:|---:|
| Historical mixing | 7.83 | 39.1% | 31.3% | 9.13 / 20 |
| First-result failure | 6.67 | 33.3% | 26.7% | 0 / 20 |
| Recent pair | 6.96 | 34.8% | 27.8% | 8.70 / 20 |
| Uniform | 5.00 | 25.0% | 20.0% | 11.00 / 20 |

There were no missing run-6 grades in this comparison. Detection error on run 5 (`X`) did not exclude any of the 100 tasks here.

## Statistical uncertainty and persistence

Paired differences use 2,000 whole-task bootstrap resamples with seed 20261223; intervals are descriptive percentile intervals and are not corrected for multiplicity.

| Comparison | Count difference | Descriptive 95% interval |
|---|---:|---:|
| Historical minus first-result | +1.16 | [-1.64, 3.89] |
| Historical minus recent pair | +0.87 | [-1.82, 3.91] |
| Historical minus uniform | +2.83 | [0.97, 4.93] |

The rule written before the analysis was to recommend a fresh independent replication only if historical mixing improved the primary outcome over every simple comparator and was consistent across configuration and missingness checks. That rule is not met: the intervals against first-result and recent pair include zero, and the advantage reverses in several configuration/pool combinations.

Instability itself is persistent in these records. On the frozen 100, 33 of 46 tasks mixed in runs 0–4 were mixed again in runs 5–9, versus 17 of 54 tasks not mixed in the first block. Excluding every task with any empty patch or evaluation error across the ten cells gave 89 tasks and 28/39 versus 16/50. Persistence was positive across all six configuration labels, but both blocks had already been inspected; this is not prospective confirmation.

## Generalization and reversals

The historical method did not consistently beat the simpler policies across model/configuration labels or pools. Examples of direct reversals in expected disagreements at equal budget:

- `M6`, all 345 tasks, budget 69: first-result 28.36 versus historical 20.91.
- `M6`, other 245 tasks, budget 49: first-result 10.64 versus historical 10.03.
- `D0`, other 245 tasks, budget 49: recent pair 20.28 versus historical 19.88.
- `D0`, all 345 tasks, budget 69: recent pair 29.00 versus historical 28.35.
- `D6`, frozen 100, budget 20: recent pair 7.07 versus historical 6.67.
- Runs 7/8 sensitivity, frozen 100, budget 20: recent pair 7.83 versus historical 6.96.

On `Q0` and `D0` frozen 100 the historical method had large point advantages, but those pools have only 6 and 15 observed disagreements and wide intervals. Missingness is substantial in some labels: empty/error cells are 14.5% in `Q0` frozen 100 and 29.8% in `D0` frozen 100, so those results are shaped by empty-patch treatment. The labels are source-directory labels, not controlled temperature claims; `0` is the temperature-zero directory, `6` is a historical shorthand, and the `D6` path label is ambiguous. Tasks and runs are shared across comparisons and are not independent releases.

## Strongest competing explanation

The strongest explanation for the result is **task-level difficulty or failure-propensity heterogeneity already visible in the current result or the recent pair**. Cases that fail often are more likely to be historically mixed and more likely to disagree between two runs. The first-result rule captures much of that signal with one grade and no historical overhead (6.67 versus 7.83 expected disagreements); the recent pair captures most of the rest (6.96). Historical mixing looks like a coarse proxy for a high-variance task, not a unique instability signal. The persistence tables show that instability is real; the selection experiment shows that its marginal selectivity over simpler proxies is small, uncertain and configuration-dependent.

## Final research decision

**Do not recommend a fresh independent replication or product development on this evidence.** Preserve this research artifact and stop further benchmark/product investment unless materially new evidence emerges. The smallest new evidence that could change the decision is a new, unseen, pre-registered prospective repeat archive on a task pool not selected by the earlier failure history, with at least two independent model/configuration families, complete repeated grades, a fixed-budget comparison against first-result and recent-pair, an E-as-missing sensitivity, and paired intervals excluding zero against each simple comparator before any larger claim.

## Reproducing the results

Python 3.10 or newer is enough; no dependencies or network calls are required. From the repository root:

```sh
python3 reproduce.py
```

This runs the analysis, regenerates the six figures, reproduces the bundled historical replay in a temporary directory and runs the verification suite. The analysis takes about 37 seconds; all 13 December 23 result files reproduce byte-identically to their recorded hashes in the verified environment (Python 3.12.3, Linux). See [REPRODUCIBILITY.md](REPRODUCIBILITY.md) for individual commands, expected outputs and the checksum records.

Reproduce only the historical replay:

```sh
REPO=$(pwd)
tmp=$(mktemp -d)
cp -a work/2026-12-23/reproduction/replay "$tmp/replay"
(cd "$tmp/replay" && python3 -I study.py)
(cd "$tmp" && sha256sum -c "$REPO/work/2026-12-23/reproduction/replay/supplied_replay_hashes.txt")
```

## Using the audit utility

`audit.py` compares a smoke list with a complete result from the same revision. It reports failures outside the smoke list and failures inside it.

```sh
python3 audit.py example/smoke.txt example/full.json
```

The example reports `refund` under `failures_outside`. The script validates duplicate IDs, missing selected IDs, inconsistent counts and ungraded outcomes. It cannot establish that the quick run passed, that an omission caused an incident, that a repeated failure was a regression, or the cause of any failure. A successful exit means the comparison ran.

## Limitations and unresolved questions

- The 345 tasks are baseline successes from one benchmark family. The frozen 100 were selected using a different benchmark's failure history; the excluded 155 are not uniformly more stable (for example, on M0 the run-5/run-6 disagreement rate is 14.2% excluded versus 12.2% included, while Q0 and D0 differ in the other direction). Selection effects depend on configuration.
- Both repeat blocks were already inspected before the protocol. Nothing here is a prospective holdout.
- Historical mixing needs five prior runs whose cost is excluded; recent pair needs two; first-result needs none beyond the given run. At the primary budget historical mixing spent 9.13 of 20 repeats on cases that passed run 5.
- Ties use exact expectations; actual conclusions under one fixed tie order can differ slightly (the largest mean difference across 1,000 tie orders was 0.103 disagreements). Bootstrap intervals describe these task records and are not a prospective guarantee.
- The data are transformed from a separate public benchmark dataset under CC BY 4.0; run indexes do not establish time order or matched seeds. Recorded outcomes do not identify bugs, severity, causality or monetary savings.
- No customer or field evidence is included in this repository, and no commercial claim is made.
- The release was verified with Python 3.12.3. Different Python versions may in principle produce floating-point last-digit formatting differences; counts and denominators are the primary checks.

See [LIMITATIONS.md](LIMITATIONS.md) for the full list.

## Supporting evidence

- [Final research report](research/FINAL_REPORT.md), [LaTeX research paper (PDF)](research/paper/main.pdf) and [figures](research/figures/)
- [Reproducibility guide](REPRODUCIBILITY.md) and [limitations](LIMITATIONS.md)
- [December 23 decision memo](work/2026-12-23/MEMO.md), [protocol](work/2026-12-23/PROTOCOL.md), [reproduction log](work/2026-12-23/REPRODUCTION.md)
- [Machine-readable results](work/2026-12-23/results/) including `policy_comparison.csv`, `paired_differences.csv` and `persistence_primary.csv`
- [Repeated-run data notes](data/repeats/README.md), [public two-setting data notes](data/README.md), [historical replay method](work/2026-12-23/reproduction/replay/method.md)
- [Citation metadata](CITATION.cff)

## Source attribution

The repeated-run derived records come from *On Randomness in Agentic Evals* by Bjarni Haukur Bjarnason, André Silva and Martin Monperrus, ASSERT at KTH ([paper](https://openreview.net/pdf?id=UFukKhqCpr); [pinned source dataset](https://huggingface.co/datasets/ASSERT-KTH/agentic-evals-artifacts/tree/a6c22e2a32d4a326e486fb9f0ce1e11a7a9a5c74)). The upstream dataset is distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); see the [attribution notice](data/repeats/ATTRIBUTION.md). Attribution does not imply endorsement. The historical replay uses published SWE-bench Verified records pinned to a commit of the SWE-bench experiments repository; see [data/README.md](data/README.md) and [replay method](work/2026-12-23/reproduction/replay/method.md).
