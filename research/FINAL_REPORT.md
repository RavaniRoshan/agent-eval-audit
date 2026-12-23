# Historical evaluation instability and equal-budget repeat allocation

**Project Aperture final research report**  
Date: 23 December 2026  
Status: retrospective research artifact; negative finding; no product development recommended  
LaTeX version: [paper/main.pdf](paper/main.pdf) ([source](paper/main.tex))

## Abstract

Agent evaluations consume inference, sandbox and engineering resources, so teams often cannot repeat every case. Two questions were investigated. First, can historical failure patterns predict future agent regressions? That hypothesis was withdrawn after an unchanged-agent control showed substantial outcome disagreement with no software version change: on 100 frozen tasks, 63 changed between pass and failure/empty across ten repeated runs. Second, does historical task-level instability help allocate a limited repeat budget better than simpler selection rules? Using 345 baseline-success tasks, six configuration labels, ten repeated runs each and 20,700 aligned outcome cells, historical mixing achieved 7.83 expected disagreements at the primary budget of 20 repeats, compared with 6.67 for selecting on the current first result, 6.96 for the two most recent runs, and 5.00 for uniform selection. The paired difference versus first-result was +1.16 with a descriptive 95% bootstrap interval [-1.64, 3.89], and +0.87 [-1.82, 3.91] versus the recent pair. Instability is persistent (33/46 previously mixed tasks were mixed again versus 17/54 others), but its marginal selection value over cheap current information is small, uncertain and configuration-dependent. The pre-specified decision rule was not met. The appropriate decision is to close product investment, preserve the research artifact, and reopen only with new prospective evidence.

## 1. Research motivation

Evaluation suites are repeated, yet the same task can pass on one run and fail on another while the agent and configuration are unchanged. If a team can afford only a fraction of a full repeat pass, it must choose which cases to repeat. A selector that identifies likely outcome disagreements could improve coverage per unit of evaluation spend. The project originated from a stronger claim: that failure histories in older submissions could predict which tasks would regress under a new model or software version. That claim was withdrawn after a noise control. This report evaluates the narrower, decision-relevant question of repeat-budget allocation.

The records do not contain a controlled price for one additional run. The analysis therefore compares expected disagreements and yield per allocated repeat. It does not estimate monetary savings, incident costs or return on investment.

## 2. Research questions

1. **RQ1 (withdrawn):** Do historical failure patterns predict future agent regressions?
2. **RQ2 (primary):** Given one current result per case and a fixed budget of extra repeats, does selecting tasks with mixed historical outcomes yield more outcome disagreements than selecting failed cases, recent disagreements, or uniformly?
3. **RQ3:** Is task-level instability persistent across disjoint blocks of repeated runs?
4. **RQ4:** Does any observed allocation advantage generalise across available model families, configuration labels, pools, temporal splits and missingness conventions?

## 3. Prior work

The repeated-run records come from *On Randomness in Agentic Evals* by Bjarni Haukur Bjarnason, André Silva and Martin Monperrus (ASSERT, KTH), which reports nondeterminism in agentic software engineering evaluations. The derived dataset is the pinned `ASSERT-KTH/agentic-evals-artifacts` commit `a6c22e2a32d4a326e486fb9f0ce1e11a7a9a5c74`, distributed under CC BY 4.0. The historical replay uses SWE-bench Verified submissions from the `SWE-bench/experiments` repository pinned at `40f164d5b8f1d249bf95a6df8b74b577fd8e519d`. Public notes on the limits of SWE-bench Verified motivate treating observed failures as observations rather than confirmed defects. No peer review of this report is claimed.

## 4. Data provenance

Two data structures are used.

**Historical replay.** From the eight pinned SWE-bench Verified submissions (one baseline, three older history submissions, four targets), the 345 cases resolved on the baseline were retained. The frozen 100 were ranked by descending number of unresolved runs in the three older files, with ties broken by ascending SHA-256 of `aperture1/` followed by the case ID; the other 245 form the comparison pool. The frozen list SHA-256 (UTF-8 IDs each followed by LF) is `499f3a42bd2324c722a87161d9ea06cf5dcdfb0f45fb67683a0c659331d8ad7b`. Summing baseline-success losses in the targets gives 300 loss observations; the frozen 100 cover 202 and miss 98. On the 65 losses whose task had no earlier recorded failure, the frozen list covers 0. Details and source URLs are in `data/README.md` and `work/2026-12-23/reproduction/replay/method.md`; the replay is regenerated from 13 bundled raw files.

**Repeated runs.** The derived matrix `data/repeats/observations.csv` has 345 rows and six ten-character outcome strings (`M0`, `M6`, `Q0`, `Q6`, `D0`, `D6`), giving 20,700 cells. `sources.csv` has 60 rows, one per run, and `by-run/` has 60 transformed 500-task summaries. Codes are `P` (resolved), `F` (unresolved), `E` (empty patch) and `X` (evaluation error). The 345 IDs match the baseline-success subset; the frozen 100 IDs match `data/frozen.txt`. The public two-setting `data/observations.csv` (`Mzero`/`Mdefault`) maps to `M0`/`M6`; all published M0/M6 pair counts match. The six labels span three model families: Devstral-2 (`M0`, `M6`), Qwen3-32B (`Q0`, `Q6`) and DeepSWE-Preview (`D0`, `D6`). Suffixes are source-directory labels: `0` is the temperature-zero directory and `6` is a historical shorthand, not a numeric temperature; one `D6` path contains a temperature label that could be misread. Run indexes do not establish chronological order or matched random seeds.

## 5. Experimental design

- **Task pool:** 345 baseline successes; primary pool is the frozen 100; comparison pools are the other 245 and the combined 345.
- **Configurations:** six source-directory labels. Primary configuration is `M0` (nano-agent with Devstral-2 at temperature zero).
- **Repeat structure:** ten runs per task, indexed 0–9. Primary history is runs 0–4; the given first result is run 5; the repeat outcome is run 6; the primary budget is 20 repeats. Temporal sensitivities use first/repeat 7/8 and 8/9. Persistence compares mixed status in runs 0–4 versus runs 5–9.
- **Outcome convention:** `F` and `E` count as unsuccessful; pairs containing `X` are excluded; `X` is missing. An `E`-as-missing sensitivity is reported for the primary M0 comparison. Missing repeat grades are charged to the budget and bounded in the policy table.
- **Policies at identical budget:** historical mixing (tasks with both a pass and a failure/empty in the history, ranked ahead of the rest), first-result failure (run-5 failures first), recent pair (opposite grades in runs 3–4 first), and uniform selection. Ties are resolved by exact expectation across tie orderings, with 1,000 seeded orderings (seed 421) as a robustness check.
- **Primary outcome:** expected number of run-5/run-6 outcome disagreements among the selected repeats. Secondary metrics are yield per allocated repeat, share of all observed disagreements in the pool, repeats spent on first-run passes, missing-repeat bounds, and—secondary to expected values—realized counterexample sets.

The protocol is in `work/2026-12-23/PROTOCOL.md`. It was written after both five-run blocks had been inspected; the study is retrospective.

## 6. Selection methodology and historical replay

The historical selection was designed before the repeated-run outcomes were inspected. Figure 1 compares coverage: across 300 observed pass-to-fail losses, the frozen 100 surfaced 202 (67.3%) and missed 98. For the 65 losses on previously stable tasks, coverage was 0. This is a coverage table, not a regression-prevention claim: the replay records observed grade changes, not verified software defects.

![Historical replay coverage](figures/fig1_historical_coverage.svg)

*Figure 1. Historical coverage versus missed pass-to-fail observations across the dated comparisons.*

## 7. Unchanged-agent noise control

The noise control asks how often outcomes disagree with no software version change. On the frozen 100 under M0, 46 tasks had both a pass and a failure/empty in runs 0–4, 50 did so in runs 5–9, and 63 did so across all ten runs. Paired disagreement counts were 236/996 (23.69%) in runs 0–4, 246/1,000 (24.60%) in runs 5–9, and 1,086/4,491 (24.18%) across all ten. Comparing M0 with M6 across all ten runs produced 2,442/9,990 disagreements (24.44%); changing this setting added less than one percentage point relative to all ten temperature-zero runs. On the other 245 baseline successes, disagreement was lower but present: 206/2,450 (8.41%) in runs 0–4 and 994/11,025 (9.02%) across all ten. These pair counts share tasks and runs and are not independent trials. The frozen group was selected for a different failure history, and the model was chosen after inspecting aggregate pass rates, so this control is exploratory.

This result withdrew RQ1: 63 of 100 tasks changed outcome without a version change, so an observed grade change cannot be treated as a confirmed regression and the historical regression-prediction claim was not supported. Figure 2 shows the disagreement rates.

![Unchanged-agent disagreement rates](figures/fig2_noise_control.svg)

*Figure 2. Outcome disagreement rates in the unchanged-agent control.*

## 8. Persistence of instability

If instability were transient noise, historical mixing could not help future repeats. It is persistent in these records. On the M0 frozen 100, 33 of 46 tasks mixed in runs 0–4 were mixed again in runs 5–9 (71.7%), versus 17 of 54 tasks not mixed in the first block (31.5%), a risk difference of +40.3 percentage points with descriptive 95% interval [21.8, 58.5]. Excluding every task with any `E` or `X` across its ten cells leaves 89 tasks and gives 28/39 (71.8%) versus 16/50 (32.0%), risk difference +39.8 pp [20.2, 58.9].

Persistence is positive across all six configuration labels on the frozen 100, though Q0's first-block mixed count is only 9:

| Label | Mixed first block | Mixed second block | Mixed again if first mixed | Mixed second if first not mixed | Risk difference (95% interval) |
|---|---:|---:|---:|---:|---:|
| M0 | 46 | 50 | 33/46 = 71.7% | 17/54 = 31.5% | +40.3 pp [21.8, 58.5] |
| M6 | 51 | 46 | 35/51 = 68.6% | 11/49 = 22.4% | +46.2 pp [29.1, 62.6] |
| Q0 | 9 | 12 | 7/9 = 77.8% | 5/91 = 5.5% | +72.3 pp [41.1, 96.8] |
| Q6 | 15 | 11 | 6/15 = 40.0% | 5/85 = 5.9% | +34.1 pp [8.2, 61.6] |
| D0 | 23 | 23 | 14/23 = 60.9% | 9/77 = 11.7% | +49.2 pp [27.6, 71.2] |
| D6 | 30 | 43 | 22/30 = 73.3% | 21/70 = 30.0% | +43.3 pp [23.2, 62.1] |

Source: `work/2026-12-23/results/persistence_primary.csv` and `persistence_complete_case.csv`. Intervals use 2,000 task bootstrap resamples with seed 20261223. Because both blocks had been inspected, this is not prospective confirmation. Figure 3 plots the transition.

![Persistence of instability](figures/fig3_persistence.svg)

*Figure 3. Persistence of task-level mixing between two five-run blocks.*

## 9. Equal-budget comparisons

### 9.1 Primary comparison

M0, frozen 100, history 0–4, first result 5, repeat 6, budget 20. All 100 tasks are eligible; 25 observed disagreements exist in the pool; no run-6 grade is missing.

| Policy | Expected disagreements | Yield per repeat | Share of 25 observed | Repeats on first-run passes |
|---|---:|---:|---:|---:|
| Historical mixing | 7.8260869565 | 39.1% | 31.3% | 9.13 / 20 |
| First-result failure | 6.6666666667 | 33.3% | 26.7% | 0 / 20 |
| Recent pair (runs 3–4) | 6.9565217391 | 34.8% | 27.8% | 8.70 / 20 |
| Uniform | 5.0000000000 | 25.0% | 20.0% | 11.00 / 20 |

Source: `work/2026-12-23/results/policy_comparison.csv` (rows `GEN_M0_first100`, primary, budget 20).

![Equal-budget policy comparison](figures/fig4_equal_budget.svg)

*Figure 4. Expected disagreements at equal budget across the four policies.*

### 9.2 Statistical methodology and paired uncertainty

Paired differences use 2,000 whole-task bootstrap resamples with seed 20261223, preserving paired outcomes across policies. Intervals are descriptive percentile intervals and are not corrected for multiplicity.

| Comparison | Count difference | Count 95% interval | Rate difference | Rate 95% interval |
|---|---:|---:|---:|---:|
| Historical − first-result | +1.1594202899 | [-1.6368, 3.8919] | +5.8 pp | [-8.2, 19.5] pp |
| Historical − recent pair | +0.8695652174 | [-1.8182, 3.9095] | +4.3 pp | [-9.1, 19.5] pp |
| Historical − uniform | +2.8260869565 | [0.9691, 4.9326] | +14.1 pp | [4.9, 24.7] pp |

Source: `work/2026-12-23/results/paired_differences.csv` and `decision_summary.json`. Only the comparison with uniform selection excludes zero; uniform is the weakest baseline. Figure 5 displays the intervals.

![Paired differences and intervals](figures/fig5_paired_intervals.svg)

*Figure 5. Primary paired count differences with descriptive bootstrap intervals.*

### 9.3 Budget sweep and alternative pools

On the frozen 100, expected disagreements at budgets 10, 20 and 40 were: historical 3.913, 7.826, 15.652; first-result 3.333, 6.667, 13.333; recent pair 3.478, 6.957, 11.803; uniform 2.500, 5.000, 10.000. At budget 40 historical mixing has already spent 18.3 of 40 repeats on first-run passes, and its yield stays at 39.1% until its 46-task mixed stratum is exhausted.

At the 20% budget (`floor(0.20 × n)`):

| Pool | Eligible | Observed disagreements | Budget | Historical | First-result | Recent pair | Uniform |
|---|---:|---:|---:|---:|---:|---:|---:|
| Frozen 100 | 100 | 25 | 20 | 7.83 | 6.67 | 6.96 | 5.00 |
| Other 245 | 245 | 17 | 49 | 12.12 | 7.46 | 6.50 | 3.40 |
| Combined 345 | 345 | 42 | 69 | 23.00 | 21.37 | 15.42 | 8.40 |

On the other 245 and combined pools the point estimate favours historical mixing, and paired intervals versus recent pair and uniform exclude zero; the interval versus first-result still includes zero on both pools. The other-245 result spends 37.8 of 49 repeats on first-run passes.

### 9.4 Realized counterexamples

Expected values average over ties. The realized task-level summary (`counterexample_summary.csv`) records direct disagreements at the 20% budgets. In the primary M0 frozen-100 comparison, historical mixing missed 5 disagreement tasks selected by first-result, 0 selected by recent pair, and 7 selected by uniform; it selected 8 disagreement tasks missed by first-result, 10 missed by recent pair, and 0 missed by uniform. Thus the selection differences are bidirectional at task level, not a uniform improvement. Figure 6 shows configuration-specific reversals.

![Configuration-specific reversals](figures/fig6_reversals.svg)

*Figure 6. Cases where a simpler rule beats historical mixing at equal budget.*

## 10. Generalization across model families and configurations

Frozen 100, budget 20, own histories 0–4, first result 5, repeat 6:

| Label | Historical | First-result | Recent pair | Uniform | Δ vs first [95% interval] | Δ vs recent [95% interval] |
|---|---:|---:|---:|---:|---:|---:|
| M0 | 7.83 | 6.67 | 6.96 | 5.00 | +1.16 [-1.64, 3.89] | +0.87 [-1.82, 3.91] |
| M6 | 7.84 | 7.55 | 6.92 | 5.20 | +0.30 [-1.90, 2.53] | +0.92 [-1.63, 3.44] |
| Q0 | 4.24 | 0.65 | 1.05 | 1.20 | +3.60 [0.65, 7.78] | +3.19 [0.73, 6.81] |
| Q6 | 1.18 | 0.82 | 0.52 | 0.80 | +0.35 [-0.86, 2.22] | +0.65 [-0.40, 2.55] |
| D0 | 8.70 | 1.82 | 6.01 | 3.00 | +6.88 [3.12, 10.59] | +2.68 [-0.39, 5.80] |
| D6 | 6.67 | 3.86 | 7.07 | 4.85 | +2.81 [-0.50, 6.05] | -0.40 [-2.77, 2.27] |

Counts are expected disagreements out of 25 (M0), 26 (M6), 6 (Q0), 4 (Q6), 15 (D0) and 24 (D6); D6 has 99 eligible tasks because one run-5 grade is missing. Q0 and D0 have few eligible observed disagreements, so their large relative gains have wide intervals. Direct reversals occur across pools and configurations: M6 all 345 (first-result 28.36 vs historical 20.91), M6 other 245 (10.64 vs 10.03), D0 other 245 (recent pair 20.28 vs 19.88), D0 all 345 (recent pair 29.00 vs 28.35), D6 frozen 100 (recent pair 7.07 vs 6.67), and runs 7/8 frozen 100 (recent pair 7.83 vs 6.96). The advantage is not consistent across the available model families and settings.

## 11. Temporal, missingness and tie sensitivity

- **Runs 7/8:** historical 6.96, first-result 6.67, recent pair 7.83, uniform 4.60; historical minus recent pair −0.87 [−3.48, 1.84], a point reversal.
- **Runs 8/9:** historical 7.83, first-result 5.64, recent pair 6.09, uniform 5.60; differences vs first +2.19 [−0.67, 5.00], recent +1.74 [−1.01, 4.54], uniform +2.23 [0.40, 4.18].
- **All five history grades required:** 99 eligible; historical 7.83, first-result 6.82, recent pair 6.96, uniform 5.05; difference vs first +1.01 [−1.65, 3.55].
- **Empty patches treated as missing (M0 frozen 100):** 97 eligible and 23 observed disagreements; historical 7.14, first-result 6.67, recent pair 5.71, uniform 4.74; difference vs first +0.48 [−2.27, 3.39], vs recent +1.43 [−1.19, 4.42].
- **Missingness:** `E`/`X` cells are 2.7% of M0 frozen-100 cells (26 E, 1 X), 0.2% of M0 other-245 cells (4 E, 0 X), 14.5% of Q0 frozen-100 cells (145 E, 0 X), 29.8% of D0 frozen-100 cells (297 E, 1 X), and 8.0% of D6 other-245 cells (180 E, 16 X). Results for Q0/D0/D6 are shaped by empty-patch treatment. Q6 is the only configuration with nontrivial run-6 missingness at 20% budgets; lower and upper bounds are recorded in `policy_comparison.csv`.
- **Tie robustness:** across 144 policy rows, the mean over 1,000 seeded tie orderings was within 0.103 disagreements of the exact expectation; the largest difference was 0.10303 for D6 frozen 100, budget 40, uniform. Exact expectations are primary; a single realized tie order can differ more.

## 12. Selection bias and stratified risk

Selection effects vary by configuration. On M0, the included 345 have a run-5/run-6 disagreement rate of 42/345 = 12.2% versus 22/155 = 14.2% among the excluded 155. Within the included group, the frozen 100 rate is 25% versus 6.9% in the other 245. On Q0 the rates are 6% frozen, 16.8% other 245, and 4.5% excluded; on D0 they are 15% frozen, 24.1% other 245, and 4.5% excluded. The comparator pool is therefore not uniformly more or less stable, and the frozen list's selection interacts with configuration.

Stratified risk explains much of the historical signal. Among M0 frozen-100 tasks that failed run 5, the run-6 disagreement rate was 10/25 = 40% for historically mixed tasks versus 5/20 = 25% for others (+15 pp). Among run-5 passes it was 8/21 = 38.1% versus 2/34 = 5.9% (+32 pp). Both strata favour historical mixing, consistent with it capturing task-level failure propensity. D6 frozen 100 shows almost no stratification among run-5 failures: 20% versus 19% (+1 pp). Full tables are in `selection_bias.csv` and `stratified_risk.csv`.

## 13. Strongest competing explanation

Task-level difficulty or failure-propensity heterogeneity already visible in the current result or the recent pair is the strongest alternative to a unique "instability" signal. Cases that fail often are more likely to have mixed historical outcomes and more likely to disagree between two runs. A rule using only the current first grade achieves 6.67 expected disagreements with no historical overhead, 85% of the historical 7.83; the two most recent runs achieve 6.96. Historical mixing requires five prior runs whose cost is excluded and spends 9.13 of 20 repeats on cases that passed run 5. The persistence tables show instability is real; the selection experiment shows that its marginal selectivity over simpler current proxies is small, uncertain and configuration-dependent. A secondary explanation is the binary outcome definition: treating empty patches as failures inflates mixing in Q0/D0/D6 and contributes to their apparent historical gains.

## 14. Threats to validity

- **Retrospective and inspected blocks.** Both repeat blocks were already inspected; the protocol is retrospective. No prospective holdout exists.
- **Single benchmark family and convenience pool.** The 345 tasks are SWE-bench Verified baseline successes, not a random or representative sample.
- **Correlated observations.** Tasks and runs are shared across configurations and comparisons; bootstrap intervals resample whole tasks but cannot remove cross-configuration dependence. Configuration-specific intervals are exploratory.
- **Cost exclusion.** Historical mixing consumes five prior runs not charged to the budget; the comparison is generous to it.
- **Missingness and encoding.** `E` is treated as failure and `X` as missing in the primary analysis; Q0 and D0 have large empty-patch fractions. Q0/D0/other-245 pools have few disagreements.
- **Multiple comparisons.** Many configurations, pools, budgets and sensitivities are reported without multiplicity correction.
- **Expected versus realized.** Exact expectations average tie orderings; a realized allocation under one tie order can yield different task sets.
- **No causal or economic inference.** No claim is made that failures are bugs, that omissions cause incidents, or that savings are realised.

## 15. Operational implications and economic limitations

If a team has one current result per case and a small repeat budget, the cheapest defensible rule in these data is to repeat failing cases first; recent disagreement adds a small increment. Historical mixing offers no reliably large gain over those rules and requires retaining five historical runs. The audit utility (`audit.py`) can list failed cases outside a selected smoke list and validate inputs, but cannot establish why a failure occurred, whether the quick suite passed, or that an omission caused an incident.

No monetary claim is made. The repeated-run records contain no controlled cost of an additional run. The historical replay dataset includes recorded submission costs for its own study, but those costs are not used to price repeats here. Any ROI or production-readiness statement would require controlled cost data and prospective operational evidence that this study does not have.

## 16. Negative findings

1. The original regression-prediction hypothesis is unsupported: unchanged-agent runs produce many outcome changes, and the frozen 100 covered 0 of 65 previously stable losses.
2. Historical mixing does not reliably beat first-result or recent-pair selection. Its primary paired intervals include zero, and direct reversals appear across model families and pools.
3. Its only zero-excluding primary advantage is against uniform selection, the weakest baseline.
4. Persistence of instability does not translate into a large or consistent allocation advantage.
5. Historical mixing's apparent advantage is concentrated in pools with few disagreements and high empty-patch rates (Q0, D0), where conclusions are fragile.
6. No product development, further paid experiments or independent replication is justified by these records.

## 17. Reproduction

From the repository root, `python3 reproduce.py` verifies 96 input files, regenerates the 13 result files under `work/2026-12-23/results/` byte-identically to the recorded hashes, regenerates six deterministic SVG figures, reproduces the bundled historical replay from 13 pinned raw files without network access, and runs `research/verify_release.py`. Individual commands and expected hashes are in `REPRODUCIBILITY.md`; limitations are expanded in `LIMITATIONS.md`; the decision memo is in `work/2026-12-23/MEMO.md`.

## 18. Conclusion

Historical evaluation instability is real and persistent in these records, but it is not a sufficiently strong or general repeat-allocation signal to justify further investment. The simplest rules using the current result or recent pair capture most of the benefit at lower historical cost, and several model-family/pool comparisons reverse. The pre-specified decision rule is not met. The research artifact is preserved and the product investment decision is **CLOSE**, with reopening conditional on genuinely new prospective evidence from independent teams.

## 19. References and data sources

- Bjarni Haukur Bjarnason, André Silva and Martin Monperrus. *On Randomness in Agentic Evals*. ASSERT, KTH. <https://openreview.net/pdf?id=UFukKhqCpr>
- ASSERT-KTH. `agentic-evals-artifacts`, commit `a6c22e2a32d4a326e486fb9f0ce1e11a7a9a5c74`. <https://huggingface.co/datasets/ASSERT-KTH/agentic-evals-artifacts/tree/a6c22e2a32d4a326e486fb9f0ce1e11a7a9a5c74> (CC BY 4.0)
- SWE-bench. `experiments`, commit `40f164d5b8f1d249bf95a6df8b74b577fd8e519d`, `evaluation/verified`. <https://github.com/SWE-bench/experiments/tree/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified>
- OpenAI. "Why we no longer evaluate SWE-bench Verified." <https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/>
- Creative Commons Attribution 4.0 International. <https://creativecommons.org/licenses/by/4.0/>

## 20. Traceability of numerical claims

| Claim | Source |
|---|---|
| Input hashes, 96 files | `work/2026-12-23/INPUTS.sha256`; `research/verify_release.py` |
| 345/100/245 tasks, 60 sources, 20,700 cells, frozen hash | `data/frozen.txt`, `data/repeats/observations.csv`, `sources.csv`, `by-run/*.json`, `work/2026-12-23/results/reproduction_checks.json` |
| 202/300 and 0/65 replay coverage | `work/2026-12-23/reproduction/replay/summary.csv`, `result.txt`, `research/verify_release.py` |
| Noise-control pair counts and mixed counts | `data/observations.csv`, `data/repeats/observations.csv`, `reproduction_checks.json`, `research/verify_release.py` |
| Persistence counts and intervals | `work/2026-12-23/results/persistence_primary.csv`, `persistence_complete_case.csv` |
| Policy expectations, budgets, pools | `work/2026-12-23/results/policy_comparison.csv` |
| Paired differences and bootstrap intervals | `work/2026-12-23/results/paired_differences.csv`, `decision_summary.json` |
| Counterexample counts and reversals | `work/2026-12-23/results/counterexamples_primary.csv`, `counterexample_summary.csv` |
| Missingness, selection bias, stratification | `work/2026-12-23/results/missingness_by_block.csv`, `selection_bias.csv`, `stratified_risk.csv` |
| Tie robustness | `work/2026-12-23/results/tie_sensitivity.csv` |
| Result-file hashes | `work/2026-12-23/results_checksums_run1.txt`, `results_checksums_run2.txt` |
| Figure hashes | `research/figures/SHA256SUMS.txt` |
| Audit example behavior | `audit.py`, `example/`, `research/verify_release.py` |
