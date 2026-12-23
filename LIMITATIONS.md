# Limitations and threat model

This document records the limits of the evidence, the analysis and the conclusions. It is intended to be read alongside the [final research report](research/FINAL_REPORT.md) and the [protocol](work/2026-12-23/PROTOCOL.md).

## What the data can and cannot establish

- **Observed outcome changes are not confirmed regressions.** Pass-to-fail changes in benchmark records can arise from decoding noise, nondeterminism, environment or infrastructure differences, harness behavior, grading issues or real software changes. The records do not attribute a cause to any individual observation.
- **No software revision experiment.** The unchanged-agent noise control shows that tasks change outcome without a code change. The original regression-prediction hypothesis was withdrawn because of this control. No claim is made that any failure is a bug or that any omission caused an incident.
- **No cost data for an additional run.** The historical replay contains recorded costs for its own submissions, but the repeated-run records do not contain a controlled cost per repeat. The study compares counts and yields per allocated repeat; it does not estimate money, wall-clock time, engineer hours or return on investment.
- **No field or customer evidence.** This repository contains no interviews, outreach replies or operational team histories. Nothing here supports a commercial claim or a claim of product readiness.
- **Retrospective, exploratory design.** Both five-run blocks had been inspected during the handoff before the December 23 protocol was written. The frozen 100 task list predates the repeated-run data and was selected from unrelated SWE-bench failure histories, but the primary comparison and the two repeat blocks are retrospective. Nothing here is a prospective pre-registered confirmation.

## Selection and provenance

- **One benchmark family.** The 345 tasks are baseline successes from SWE-bench Verified. They are not a random sample of software tasks, repositories, languages or difficulty levels.
- **Frozen 100 selection.** The frozen 100 were ranked using failure counts in three older SWE-bench submissions on a different baseline, with a deterministic hash tie-break. The remaining 245 are not a control group in the experimental sense; they differ in their earlier failure history. On M0 the run-5/run-6 disagreement rate is 12.2% for the included 345 versus 14.2% for the excluded 155, while Q0 and D0 show differences in the other direction. Selection effects depend on configuration.
- **Model chosen after aggregate rates.** The Devstral-2 / nano-agent configuration was picked after inspecting aggregate pass rates. It is not a randomly selected model family.
- **Configuration labels are directory labels.** `0` refers to a temperature-zero source directory; `6` is a historical shorthand for another directory, not a numeric temperature. A `D6` source filename contains a temperature label that could be misread. The analysis does not claim controlled temperature differences.
- **Shared tasks and runs.** Comparisons across configurations reuse task IDs and, in some cases, source runs. They are correlated observations, not independent releases. Run indexes do not establish time order or matched seeds.
- **Derived data.** The repeated-run inputs are transformed subsets of a CC BY 4.0 dataset. Only identifiers, outcome groups and counts are retained; the original per-run JSONs are not included. Attribution is in `data/repeats/ATTRIBUTION.md`.

## Primary comparison and statistical limits

- **Historical cost is excluded.** Historical mixing requires five prior runs whose cost is not charged to the repeat budget. Recent pair requires two (runs 3–4); first-result requires the given run 5 only; uniform requires none. At the primary budget, historical mixing spent 9.13 of 20 repeats on cases that passed run 5. Treating the historical runs as free favors the historical method in any cost-benefit reading.
- **Tie handling.** Primary results use exact expectations over tie orderings. A realized single-budget run under an arbitrary tie order can differ. Across 1,000 seeded tie orderings (seed 421), the largest absolute mean difference from exact expectation across all 144 tested rows was 0.103 disagreements (D6 frozen 100, budget 40, uniform). Realized counts can vary more than this; tie means were computed across orderings.
- **Bootstrap units and interpretation.** Paired differences use 2,000 whole-task bootstrap resamples with seed 20261223, preserving the task's paired outcome. Intervals are descriptive percentile intervals. They are not corrected for multiplicity, not prospective prediction intervals, and not a hypothesis test with a pre-specified family-wise error rate. They describe these 345 tasks under this resampling scheme.
- **Expected versus realized discoveries.** Expected disagreements average over ties and over the task outcomes. A single realized evaluation can yield a different subset of cases. The study does not model a sequential adaptive policy, repeated allocation of cases, or stopping rules.
- **Multiple comparisons.** The study reports primary, pool, configuration, temporal and missingness comparisons. Several configurations show large point advantages (for example Q0 and D0 frozen 100), but those pools have few observed disagreements and wide intervals. No multiplicity adjustment is applied; config-specific intervals should be read as exploratory.
- **Configuration-specific reversals.** Historical mixing does not dominate simple rules everywhere. Direct point reversals include M6 all 345 (first-result 28.36 vs historical 20.91), M6 other 245 (10.64 vs 10.03), D0 other 245 (recent pair 20.28 vs 19.88), D0 all 345 (recent pair 29.00 vs 28.35), D6 frozen 100 (recent pair 7.07 vs 6.67), and runs 7/8 frozen 100 (recent pair 7.83 vs 6.96).
- **Expected-value denominator.** Policy yield is discoveries divided by allocated budget; share is discoveries divided by observed disagreements in the eligible pool. Both are exact rational quantities here. Zero-denominator cases were checked: none occurred in the tested policy rows.
- **Small strata.** Q0 frozen 100 has 9 first-block mixed tasks and 6 observed run-5/run-6 disagreements; D0 frozen 100 has 15 observed disagreements; Q0 has 145/1,000 E cells (14.5%) and D0 has 297/1,000 E cells (29.8%) in that block. Their point estimates are unstable, and the intervals reflect that only partly.

## Missingness and outcome encoding

- **Outcome codes.** `P` means resolved, `F` unresolved, `E` empty patch and `X` evaluation error. Primary analysis treats `F` and `E` as unsuccessful and excludes pairs touching `X`; `X` cells are missing, not failures. This convention is consequential: empty patches are 14.5% of Q0 frozen-100 cells and 29.8% of D0 frozen-100 cells.
- **E-as-missing sensitivity.** Treating `E` as missing was pre-specified only for M0 frozen 100 (97 eligible, 23 observed disagreements; historical 7.14 vs first-result 6.67, recent 5.71, uniform 4.74). It does not reverse the primary conclusion. The analogous handling for high-E configurations was not run as a primary analysis and would change Q0/D0 substantially.
- **Missing repeat grades.** Missing run-5 grades reduce eligible pools (D6 frozen 100 has 99 eligible) and missing run-6 grades are charged to the budget. Q6 is the only configuration with nontrivial run-6 missingness at the 20% budgets. Policy metrics in `policy_comparison.csv` include lower and upper bounds for missing repeats; the primary M0 comparison has zero missing repeat grades.
- **M0 frozen 100 missingness.** 26 `E` and 1 `X` among 1,000 cells (2.7%). Complete-case persistence excluding any `E` or `X` in ten cells leaves 89 tasks: 28/39 vs 16/50, risk difference +39.8 pp [20.2, 58.9].

## Alternative explanations and interpretation

- **Task difficulty / failure propensity.** The strongest competing explanation for historical mixing's advantage is that historically mixed tasks are simply hard or high-variance tasks, a property already visible in the current first result or the two most recent runs. The first-result rule needs one grade and achieves 6.67 expected disagreements versus 7.83 for historical mixing; recent pair achieves 6.96. Stratified risk supports this: among M0 frozen-100 tasks that failed run 5, historical mixing doubles the run-6 disagreement rate (10/25 vs 5/20); among run-5 passes it is 8/21 vs 2/34, a smaller absolute but still positive difference. Future work would need to separate duration/severity of instability from current failure propensity.
- **Participant-level nondeterminism.** Repeated runs can differ because of sampling, harness retries, container state or grading; these data do not decompose the variance.
- **Small marginal gains.** Even the point estimate over first-result (+1.16 disagreements per 20 repeats, +5.8 percentage points yield) is small relative to the cost of five historical runs, and the interval includes zero. Against recent pair the point difference is +0.87, interval [-1.82, 3.91]. Only uniform selection is clearly beaten, and it is the weakest baseline.
- **Causal language.** Observed associations in these tables do not establish that historical instability causes a repeat to disagree, nor that selecting mixed tasks would improve a real team's regression detection.

## Audit utility limits

`audit.py` compares a smoke list with a complete result from the same revision. It reports failures outside the smoke list and inside it and validates input formats. It cannot establish that the quick suite actually passed, that an omission caused an incident, that a repeated failure is a software regression, or why any failure occurred. Its example and format checks are tested in the release; it is not a product or a monitoring service.

## Reproduction and environment

- **Python version.** Verified with Python 3.12.3 on Linux. Standard library only; no third-party packages. Different Python versions or platforms could in principle change last-digit float formatting, though counts and denominators are computed from integers and exact rationals. `research/verify_release.py` recomputes counts and the seeded bootstrap independently and should be treated as the authoritative check if a byte hash differs.
- **No network.** The release bundles the replay raw files and the derived repeated-run inputs. `study.py` is run in a temporary copy with all raw inputs present; no download is attempted. `analyze.py` performs no network or model calls.
- **Private research context.** The public release is self-contained. Earlier private-workspace references, the private verifier and internal working notes are not part of it. The public `research/verify_release.py` replaces the private check procedure with an independent implementation.

## Conditions that would justify reopening

The pre-specified decision rule recommends a fresh independent replication only if historical mixing improves the primary outcome over every simple comparator and is consistent across configuration and missingness checks. That rule was not met. New evidence would need to include:

- a new, unseen task pool not selected by earlier failure histories;
- a pre-registered prospective protocol fixing the model families, configurations, budgets, tie rule and primary outcome before inspection;
- complete repeated grades with a pre-specified `E`/`X` handling and adequate power;
- a fixed-budget comparison against first-result and recent-pair, with paired uncertainty intervals excluding zero against each simple comparator;
- independent teams or environments, and ideally operational cost data for an additional run.

Until such evidence exists, the appropriate decision is to preserve this artifact and discontinue product investment.
