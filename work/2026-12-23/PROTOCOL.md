# Frozen protocol · Aperture repeated-run study

Date: 2026-12-23 (UTC)
Working directory: `work/2026-12-23/`
Status: retrospective analysis of already-inspected records. Nothing in this
analysis is a prospective holdout. The original regression-prediction claim
remains withdrawn.

> Public-release path note (2026-12-23): This protocol text is preserved from
> the pre-analysis freeze with repository-relative input paths. In the public
> release, the repeated-run inputs are under `data/repeats/`, the historical
> replay copy is under `work/2026-12-23/reproduction/replay/`, and the
> independent verification suite is `research/verify_release.py`; see
> [`../../REPRODUCIBILITY.md`](../../REPRODUCIBILITY.md). No scientific
> definition, scenario, metric or decision rule was changed.

## Inputs and preservation

Primary input: `data/repeats/observations.csv` (345 baseline-success tasks, six
configuration columns, ten run grades each). Supporting inputs:
`data/repeats/sources.csv`, `data/repeats/by-run/*.json`,
`data/repeats/README.md`, `work/2026-12-23/reproduction/replay/`, and the
audit utility and example. Input hashes are in `INPUTS.sha256`. No supplied
file is modified.

## Outcome and missingness definitions

- `P` = resolved; `F` = unresolved; `E` = empty patch; `X` = evaluation error.
- Primary analysis: `F` and `E` are unsuccessful; `X` is missing. A task is
  **mixed** in a set of runs iff it has at least one observed `P` and at least
  one other observed grade (`F` or `E`).
- Sensitivity `E-as-missing`: `E` and `X` are missing. Mixed requires both `P`
  and `F`; first-result failure means `F` only; a repeat `E` is a missing
  repeat grade. This sensitivity is applied consistently to history,
  first-result eligibility, recent pairs and repeat outcomes.
- Primary eligibility for a scenario: the first-result grade is observed
  (not `X`). A repeat grade of `X` is missing and is charged against the
  allocated budget. Missing repeat grades are not replaced.
- All-five-history sensitivity: additionally require all five historical
  grades to be observed (no `X`; under E-as-missing, no `E` either). The
  restricted pool is then used for every policy.
- Complete-case split sensitivity (reproduction only): exclude a task with any
  `E` or `X` in its ten M0 cells before computing the two-block mixing table.

## Policies (all at the same allocated budget)

Eligible cases are ordered by a policy stratum; ties inside a stratum are
uniform. At most one repeat is allocated per eligible case.

1. **Historical mixing**: mixed in the designated history first, not mixed
   second.
2. **First-result rule**: failed (`F` or `E`; `F` only under E-as-missing) in
   the designated first result first, passed second.
3. **Recent-pair rule**: opposite observed grades in runs 3 and 4 first,
   observed same grades second, missing pairs (`X`; also `E` under
   E-as-missing) last. Runs 3/4 are before first run 5 for the main scenarios.
4. **Uniform**: all eligible cases tied.

Budget allocation: `allocated = min(proposed_budget, eligible_pool_size)`.
Weights are one per selected case. Primary point estimates are exact
expectations within strata (full strata selected, boundary stratum selected
fractionally). As a tie-robustness check, 1,000 deterministic tie orderings
use seed 421 and the same seeded task ordering for every policy.

## Scenarios

- **Main**: M0, frozen 100, history runs 0-4, first result run 5, repeat run 6,
  proposed budgets 10, 20 (primary), 40.
- **Pools**: `other245` and combined `345` use the same run design with budgets
  `floor(0.10*n)`, `floor(0.20*n)`, `floor(0.40*n)` (24/49/98 and 34/69/138).
- **Temporal checks**: M0 frozen 100, history 0-4 unchanged; first 7/repeat 8;
  separate first 8/repeat 9 sensitivity with the shared run 8 disclosed.
- **Configuration checks**: Q0 and D0 with their own histories (runs 0-4,
  first 5, repeat 6), frozen 100 at 10/20/40; all six source labels
  (`M0,M6,Q0,Q6,D0,D6`) on the three pools as a secondary generalization
  matrix. Labels are source-directory labels: `0` is the temperature-zero
  directory; `6` is a historical shorthand, not a numeric temperature; the D6
  source path contains a temperature label that could be misread.
- **Sensitivities**: all-five-history-grades; E-as-missing.

## Metrics and inference

For each scenario/budget/policy:

- Eligible pool size, allocated repeats, selected counts by policy stratum.
- Observed disagreements in selected set: opposite observed grades between
  first result and repeat (only pairs where both grades are observed).
- Disagreements per allocated repeat (undefined when allocated is zero).
- Fraction of all observed first/repeat disagreements in the eligible pool
  found by the selection (undefined when the pool has zero observed
  disagreements).
- Number/probability of selected missing repeat grades (charged against the
  budget).
- Lower bound: missing repeats treated as agreements; upper bound: missing
  repeats treated as disagreements. Rates use allocated repeats as denominator.
- Repeats spent on cases that passed the first result.
- Paired differences in discovered-disagreement counts: historical mixing
  minus each simpler policy, with the same budget and pool.

Uncertainty: descriptive 95% paired-bootstrap interval for each primary
difference, resampling whole task records with all runs retained, 2,000
resamples, seed 20261223, recomputing eligibility and exact tie expectations
within every resample. Intervals are percentile intervals and descriptive, not
confirmatory. One thousand tie orderings with seed 421 are reported separately;
they measure tie variation only, not sampling uncertainty.

## Persistence and falsification checks

- Split-half mixing table for each configuration and pool: runs 0-4 versus
  runs 5-9, primary and complete-case (no E/X in ten cells), with bootstrap
  descriptive intervals. Both blocks were already inspected.
- Stratify first/repeat disagreement risk by the first-result grade to test
  whether historical mixing adds information beyond the simpler first-result
  rule.
- Record task-level counterexamples where the historical-mixing policy misses a
  disagreement selected by a simpler policy, and conditions where policies tie
  or reverse.
- Decision rule (from the pre-analysis research protocol): recommend fresh
  independent replication only if historical mixing improves the primary
  outcome over every simple comparator and is reasonably consistent across
  configuration and missingness checks. State disagreements and whether intervals include zero; say so if a
  cheaper rule performs similarly or the result is inconclusive, and name the
  smallest new evidence that could change the decision.

## Post-freeze supplementary checks

After the primary equal-budget analysis was specified, two descriptive checks
were added for the broader research brief without changing the primary
policies or decision rule: (1) `selection_bias.csv` compares the 345 included
baseline-success tasks with the 155 excluded full-suite tasks using the same
by-run source files; (2) `counterexamples_primary.csv`,
`counterexample_summary.csv` and `stratified_risk.csv` document task-level
misses and disagreement risk conditional on the first result. They are
exploratory and do not alter the pre-specified primary comparison.

## Deviations/operational choices

- Exact expectations are primary; tie simulations are a robustness check.
- All-six-label analysis is secondary to the specified Q0/D0 check and is not
  pooled across labels.
- No model calls, network access, outreach, publication or product work.

