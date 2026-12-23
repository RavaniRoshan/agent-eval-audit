# Decision memo · Does historical instability improve repeat allocation?

Date: 2026-12-23 (UTC)  
Scope: retrospective offline analysis of the supplied 345 repeated-run records. No model calls, network access, outreach or product work.

## Decision

**Do not recommend a fresh independent replication or product development on this evidence.** The protocol's decision rule is not met: historical mixing improves the primary point estimate over all three simple comparators, but its paired bootstrap intervals include zero against the first-result and recent-pair rules, and the result is not consistent across configurations and pools. The cheaper first-result rule, which needs no historical runs, finds 85% as many observed disagreements on the primary comparison (6.67 versus 7.83 with 20 repeats). The only comparison that clears zero in the primary setting is against uniform selection, which is the weakest baseline.

The instability itself is real and persistent in these records: on the frozen 100, 33 of 46 tasks mixed in runs 0–4 were mixed again in runs 5–9, versus 17 of 54 tasks not mixed in the first block. That persistence does not translate into a decisive selection advantage over information already in the current first result or the two most recent runs.

## Primary comparison

M0, frozen 100, history runs 0–4, first result run 5, repeat run 6, budget 20 repeats. All 100 cases are eligible; 25 observed run-5/run-6 disagreements exist in the pool; there are no missing run-6 grades. Historical mixing uses five historical runs whose cost is excluded from the budget; the recent-pair rule uses two (runs 3–4); the first-result rule uses the given run 5; uniform uses none.

| Policy | Discovered disagreements | Per allocated repeat | Share of 25 observed | Repeats spent on first-run passes | Missing repeats |
|---|---:|---:|---:|---:|---:|
| Historical mixing | **7.83** | 39.1% | 31.3% | 9.13 / 20 | 0 |
| First-result failure | 6.67 | 33.3% | 26.7% | 0 / 20 | 0 |
| Recent pair (runs 3/4) | 6.96 | 34.8% | 27.8% | 8.70 / 20 | 0 |
| Uniform | 5.00 | 25.0% | 20.0% | 11.00 / 20 | 0 |

Paired differences (historical mixing minus comparator), with 2,000-resample paired-bootstrap descriptive 95% intervals:

| Comparator | Count difference | Count 95% interval | Yield difference | Yield 95% interval |
|---|---:|---:|---:|---:|
| First-result | +1.16 | [-1.64, 3.89] | +5.8 pp | [-8.2, 19.5] pp |
| Recent pair | +0.87 | [-1.82, 3.91] | +4.3 pp | [-9.1, 19.5] pp |
| Uniform | +2.83 | [0.97, 4.93] | +14.1 pp | [4.9, 24.7] pp |

The budget sweep on the frozen 100 is consistent with these rates: at budgets 10, 20 and 40, historical mixing finds 3.91, 7.83 and 15.65 disagreements, while first-result finds 3.33, 6.67 and 13.33, recent pair finds 3.48, 6.96 and 11.80, and uniform finds 2.50, 5.00 and 10.00. Historical mixing's yield stays at 39.1% because the mixed stratum has 46 cases and is not exhausted until a budget of 46; at budget 40 it has already spent 18.3 of 40 repeats on cases that passed run 5.

Pool checks at the 20% budget (`floor(0.20*n)`):

| Pool | Eligible | Observed disagreements | Budget | Historical | First-result | Recent pair | Uniform |
|---|---:|---:|---:|---:|---:|---:|---:|
| Frozen 100 | 100 | 25 | 20 | 7.83 | 6.67 | 6.96 | 5.00 |
| Other 245 | 245 | 17 | 49 | 12.12 | 7.46 | 6.50 | 3.40 |
| Combined 345 | 345 | 42 | 69 | 23.00 | 21.37 | 15.42 | 8.40 |

On the other 245 and combined pool, historical mixing beats the simple policies pointwise, with paired count intervals versus recent pair and uniform excluding zero; the interval versus first-result still includes zero on both pools. The other-245 result spends 37.8 of 49 repeats on cases that passed run 5, showing the coverage cost of a mixed-first queue.

## Persistence of instability

Two-block persistence (mixed in runs 0–4 versus mixed in runs 5–9), frozen 100:

| Configuration label | Mixed first block | Mixed second block | Mixed again given first mixed | Mixed second given first not mixed | Risk difference (95% bootstrap interval) |
|---|---:|---:|---:|---:|---:|
| M0 | 46 | 50 | 33/46 = 71.7% | 17/54 = 31.5% | +40.3 pp [21.8, 58.5] |
| M6 | 51 | 46 | 35/51 = 68.6% | 11/49 = 22.4% | +46.2 pp [29.1, 62.6] |
| Q0 | 9 | 12 | 7/9 = 77.8% | 5/91 = 5.5% | +72.3 pp [41.1, 96.8] |
| Q6 | 15 | 11 | 6/15 = 40.0% | 5/85 = 5.9% | +34.1 pp [8.2, 61.6] |
| D0 | 23 | 23 | 14/23 = 60.9% | 9/77 = 11.7% | +49.2 pp [27.6, 71.2] |
| D6 | 30 | 43 | 22/30 = 73.3% | 21/70 = 30.0% | +43.3 pp [23.2, 62.1] |

Excluding every M0 frozen-100 task with any empty patch or evaluation error in its ten cells leaves 89 tasks: 28/39 (71.8%) of first-block mixed tasks are mixed again versus 16/50 (32.0%) of the rest, risk difference +39.8 pp [20.2, 58.9]. Persistence is positive in every configuration and pool examined, but Q0's first-block mixed count is only 9 and all intervals are descriptive. Both blocks were already inspected in the handoff, so this is not prospective confirmation.

## Generalization across configuration labels

Frozen 100, budget 20, own histories 0–4, first result 5, repeat 6. Labels are source-directory labels, not claims about numeric temperature: `0` is the temperature-zero directory, `6` is a historical shorthand, and the D6 path contains a temperature label that could be misread.

| Label | Historical | First-result | Recent pair | Uniform | Δ vs first-result [95% interval] | Δ vs recent pair [95% interval] |
|---|---:|---:|---:|---:|---:|---:|
| M0 | 7.83 | 6.67 | 6.96 | 5.00 | +1.16 [-1.64, 3.89] | +0.87 [-1.82, 3.91] |
| M6 | 7.84 | 7.55 | 6.92 | 5.20 | +0.30 [-1.90, 2.53] | +0.92 [-1.63, 3.44] |
| Q0 | 4.24 | 0.65 | 1.05 | 1.20 | +3.60 [0.65, 7.78] | +3.19 [0.73, 6.81] |
| Q6 | 1.18 | 0.82 | 0.52 | 0.80 | +0.35 [-0.86, 2.22] | +0.65 [-0.40, 2.55] |
| D0 | 8.70 | 1.82 | 6.01 | 3.00 | +6.88 [3.12, 10.59] | +2.68 [-0.39, 5.80] |
| D6 | 6.67 | 3.86 | 7.07 | 4.85 | +2.81 [-0.50, 6.05] | -0.40 [-2.77, 2.27] |

Counts are expected disagreements out of 25 (M0), 26 (M6), 6 (Q0), 4 (Q6), 15 (D0) and 24 (D6); D6 has 99 eligible tasks because of a missing run-5 grade. Q0 and D0 have few eligible observed disagreements in the frozen 100 (6 and 15), so their large relative gains have wide intervals. Across the other pools there are direct reversals: on M6, first-result finds 10.64 versus 10.03 for history in the other 245 and 28.36 versus 20.91 in the combined 345; on D0, recent pair finds 20.28 versus 19.88 in the other 245 and 29.00 versus 28.35 in the combined 345; on D6 frozen 100, recent pair finds 7.07 versus 6.67 for history. The advantage is therefore not consistent across the available model families and settings.

## Temporal and missingness sensitivities

- **Runs 7/8** (history 0–4 unchanged, first 7, repeat 8; frozen 100, budget 20): historical 6.96, first-result 6.67, recent pair 7.83, uniform 4.60. Historical versus recent pair is -0.87 [-3.48, 1.84], a point reversal; versus first-result +0.29 [-1.95, 2.55]; versus uniform +2.36 [0.51, 4.36].
- **Runs 8/9** (shared run 8 disclosed; first 8, repeat 9): historical 7.83, first-result 5.64, recent pair 6.09, uniform 5.60; differences versus first +2.19 [-0.67, 5.00], recent +1.74 [-1.01, 4.54], uniform +2.23 [0.40, 4.18].
- **All five historical grades required**: 99 eligible, historical 7.83, first-result 6.82, recent pair 6.96, uniform 5.05; differences versus first +1.01 [-1.65, 3.55], recent +0.87 [-2.00, 3.80], uniform +2.78 [0.93, 4.72].
- **Empty patches treated as missing**: on the frozen 100, 97 eligible and 23 observed disagreements; historical 7.14, first-result 6.67, recent pair 5.71, uniform 4.74; differences versus first +0.48 [-2.27, 3.39], recent +1.43 [-1.19, 4.42], uniform +2.40 [0.37, 4.50]. At the 20% budgets on the other pools, historical 11.15/49 with 1.0 missing repeat (lower-to-upper yield 22.8%–24.8%) and 21.11/69 with 0.81 missing (30.6%–31.8%); its upper-bound advantage over first-result remains small.

Missingness is substantial in some configurations: empty/error cells are 2.7% of M0 frozen-100 cells (26 E, 1 X), 0.2% of M0 other-245 cells (4 E, 0 X), 14.5% of Q0 frozen-100 cells (145 E, 0 X), 29.8% of D0 frozen-100 cells (297 E, 1 X), and 8.0% of D6 other-245 cells (180 E, 16 X). Under the primary E-as-failure convention, Q0/D0/D6 results are heavily shaped by empty patches; the E-as-missing M0 sensitivity does not reverse the primary conclusion. Missing repeat grades are charged to the budget, and Q6 is the only configuration with nontrivial run-6 missingness at the 20% budgets (for example, Q6 combined 345: historical 20.42 lower, 21.12 upper versus first-result 7.91 lower, 8.41 upper).

## Counterexamples and conditions where the hypothesis fails

- On the primary M0 frozen-100 comparison, historical mixing gives probability zero to 5 disagreeing tasks that first-result would sometimes select, and 7 that uniform would sometimes select; it does select 8 disagreeing tasks that first-result does not. Examples include `django__django-11276` (`PPPPPFPPPP`, run 5 F to run 6 P), `django__django-14376` (`FFFFFFPFFF`, F to P), `sphinx-doc__sphinx-9658` (`PPPPPFPPPP`, F to P) and `sympy__sympy-13877` (`FFFFFFPFPF`, F to P). These are historically non-mixed or non-passing histories that still switch at the repeat.
- The mixed-first policy spends many repeats on cases that already passed the first result: 9.1/20 on the primary comparison, 37.8/49 on the other 245, and 41.4/69 on the combined 345.
- When most first results fail, the first-result rule can be poor while historical mixing looks strong (Q0/D0 frozen 100); when the first result is informative and the history mixed count is small or noisy, the advantage shrinks or reverses (M6 combined 345, D6 frozen 100, runs 7/8 against recent pair).
- Stratified risk explains part of the mechanism: on M0 frozen 100, disagreement rates are 40.0% versus 25.0% for historical mixed versus not mixed among run-5 failures (+15 pp), and 38.1% versus 5.9% among run-5 passes (+32 pp). On D6 frozen 100 the run-5-failure difference is only 20.0% versus 19.0% (+1 pp). Historical mixing carries some information conditional on the first result, but it is noisy and not consistently additive across configurations.
- At larger budgets the policies converge; the incremental historical-mixing gain at budget 40 on M0 frozen 100 is +2.32 disagreements versus first-result with an interval including zero.

## Uncertainty, missingness and selection bias

- Exact expectations within tie strata are the primary estimates; 1,000 deterministic seed-421 tie orderings agreed with exact expectations within 0.103 disagreements across all tested rows. Intervals are descriptive 95% percentile paired-bootstrap intervals from 2,000 whole-task resamples (seed 20261223), recomputing eligibility and selection inside each resample. They measure sampling variability of these task records, not a prospective guarantee.
- Conclusions apply to the 345 baseline-success tasks, and the frozen 100 were selected using a different SWE-bench failure history. On M0, the frozen 100 have 46% first-block mixed and 25% run-5/run-6 disagreement, versus 18% and 6.9% for the other 245. The excluded 155 full-suite tasks are not uniformly more unstable: M0 run-5/run-6 disagreement is 14.2% for excluded versus 12.2% for included, but Q0 is 4.5% versus 13.7% and D0 is 4.5% versus 21.4%. Selection effects depend on configuration and cannot be assumed away.
- Both repeat blocks were already inspected; historical choices are retrospective and may encode prior selection. The historical mixing method needs five earlier runs whose cost is excluded, recent pair needs two, first-result needs none beyond the given first run. Recorded outcomes do not identify bugs, severity, causality or monetary savings; a disagreement is an observed outcome change, not a confirmed defect.
- The configuration labels describe source directories, not controlled temperature or version comparisons; tasks and runs are shared across comparisons and are not independent releases.

## Strongest competing explanation

The strongest explanation is **task-level difficulty or failure-propensity heterogeneity already visible in simple current or recent results**. Tasks that fail often are more likely to be historically mixed and more likely to disagree between two runs; the first-result rule captures much of that signal with one grade and no historical overhead (6.67 versus 7.83 on the primary comparison), and recent-pair captures most of the rest (6.96). Historical mixing is a coarse proxy for a high-variance task, not a uniquely effective instability signal. The persistence tables show that instability is real, but the selection experiment shows that the marginal selectivity over these simpler proxies is small, uncertain and configuration-dependent.

## Recommended next experiment

No fresh independent replication or product work is justified by this result. If the question is retained, the smallest evidence that could change the decision is a new **unseen prospective** repeat archive, frozen before inspection, with:

- at least two independent model/configuration families and complete repeated grades on a task pool not selected by the earlier failure history;
- the same fixed-budget comparison against first-result and recent-pair (and uniform), with the primary budget and outcome pre-registered;
- an E-as-missing sensitivity and enough observed disagreements to estimate a paired difference against each simple comparator with a descriptive interval excluding zero;
- consistency across configurations and missingness checks before considering any larger claim.

If the field question is pursued separately, the handoff's existing field-validation target remains two independent maintainers with usable quick and full results for the same revision. Neither the current offline result nor the existing field record supports product development or a market/savings claim.

## Reproduction

From the repository root:

```sh
python3 work/2026-12-23/analyze.py
python3 research/make_figures.py
python3 research/verify_release.py
```

Or run the single documented entry point:

```sh
python3 reproduce.py
```

The six-configuration inputs are under `data/repeats/`. See
[`PROTOCOL.md`](PROTOCOL.md), [`REPRODUCTION.md`](REPRODUCTION.md),
[`../../REPRODUCIBILITY.md`](../../REPRODUCIBILITY.md) and `results/` in this
folder for definitions, checks, machine-readable tables and clean-rerun hashes.
