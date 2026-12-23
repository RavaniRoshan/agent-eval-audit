# Reproduction log

Date: 2026-12-23 (UTC)  
Environment: Python 3.12.3, standard library only  
Work folder: `Aperture-Codex/work/2026-12-23/`

## Input preservation and hashes

- `INPUTS.sha256` lists every supplied research input in `Aperture-Codex/` and `agent-eval-audit/` (100 files, excluding `work/` and `*Zone.Identifier`). Recheck with `cd /home/shiva/projects/apic && sha256sum -c Aperture-Codex/work/2026-12-23/INPUTS.sha256`.
- `sha256sum -c SHA256SUMS.txt` passed for the private package.
- No supplied input was modified.

## Supplied checks reproduced

### Public audit verifier

In a temporary directory, copied `agent-eval-audit/verify.py` and the supplied checkout as `agent-eval-audit/`, then ran:

```sh
python3 -I verify.py
```

Output saved in `reproduction/verify_output.txt`:

```text
Repeated-run counts verified.
16 audit checks passed.
```

### Historical replay

Copied the entire supplied `replay/` directory (including `raw/`) to `reproduction/replay/` and ran `python3 study.py`. The generated `comparisons.csv`, `summary.csv`, `sensitivity.csv`, `matched.csv` and `early.csv` are byte-identical to the supplied files; the regenerated console output is also identical to `replay/result.txt`. Hashes are recorded in `reproduction/supplied_replay_hashes.txt` and `reproduction/rerun_replay_hashes.txt`.

Key replay checks preserved:

- Dated, n=100, historical policy: 202/300 loss events found; no previously stable losses.
- Frozen 100: 46/100 mixed in runs 0-4; 50/100 mixed in runs 5-9; 63/100 mixed across all ten.
- Pair disagreements: 236/996 (runs 0-4), 246/1000 (runs 5-9), 1,086/4,491 (all ten), 2,442/9,990 (M0 versus M6 cross-setting).
- Other 245: 206/2,450 (runs 0-4) and 994/11,025 (all ten).
- M0 two-block transition: 33/46 historically mixed tasks were mixed again versus 17/54 not previously mixed; complete-case (excluding tasks with any E or X in ten cells, n=89): 28/39 versus 16/50.
- M0 first100 complete-case split is reproduced by `analyze.py` assertions as 28/11/16/34.

### Data integrity

`analyze.py` asserts and records in `results/reproduction_checks.json`:

- 345 unique task IDs, 100 `first100` followed by 245 `other245` in file order; first 100 match the public `frozen.txt` SHA-256 `499f3a42bd2324c722a87161d9ea06cf5dcdfb0f45fb67683a0c659331d8ad7b`.
- Public `observations.csv` `Mzero`/`Mdefault` match private `M0`/`M6`.
- 60 `sources.csv` rows match 60 `by-run/*.json` files: each has 500 unique IDs, counts sum to 500, outcome groups partition the IDs, and every one of the 345 repeated-run cells matches its by-run source list.
- Missingness by block and configuration is in `results/missingness_by_block.csv`; per-run counts for the 345 subset are in `results/run_counts_345.csv`.
- The τ² arithmetic quoted in the historical document was checked from its published aggregate triples (`pass^1 - pass^2` and conditional second failure: 9.80/12.01%, 7.17/11.47%, 3.87/4.04%); no raw τ² rows are in this package.

## New analysis reproduction

From `Aperture-Codex/`:

```sh
python3 work/2026-12-23/analyze.py
```

The script is deterministic, offline, standard-library only, and takes about 38 seconds. A clean rerun produced byte-identical output files; see `results_checksums_run1.txt` and `results_checksums_run2.txt`.

Outputs under `results/`:

| File | Contents |
|---|---|
| `reproduction_checks.json` | Assert-checked baseline counts, hashes and transition tables |
| `missingness_by_block.csv` | P/F/E/X counts, mixedness, complete-case counts by config and pool |
| `run_counts_345.csv` | Per-run outcome counts on the 345-task subset |
| `policy_comparison.csv` | Exact expected metrics for every scenario, budget and policy |
| `paired_differences.csv` | Paired differences versus each baseline plus bootstrap intervals |
| `tie_sensitivity.csv` | 1,000 seed-421 tie-order robustness check |
| `persistence_primary.csv` | Two-block instability persistence tables and bootstrap intervals |
| `persistence_complete_case.csv` | Same, excluding tasks with any E/X in ten cells |
| `stratified_risk.csv` | First/repeat disagreement risk by first result and historical mixing |
| `selection_bias.csv` | Included 345 versus excluded 155 and frozen/remaining splits |
| `counterexamples_primary.csv` | Task-level disagreement counterexamples on M0 frozen100 |
| `counterexample_summary.csv` | Missed/selected disagreement counts across config/pool scenarios |
| `decision_summary.json` | Compact primary facts and row counts |

Seeds: tie orderings 421 (1,000 orderings); paired bootstrap 20261223 (2,000 resamples, shared task ordering within each resample). Tie simulation means were within 0.103 disagreements of exact expectations across all 144 tested rows.

## Checks that did not reveal problems

- No zero allocated budgets or zero observed-disagreement denominators occurred in the tested policy rows, so no undefined primary yield/share arose.
- M0 frozen100 has no missing repeat grade in run 6; M0 other245 and combined 345 also have no missing run-6 grade. Missing-repeat bounds matter for Q6 and the E-as-missing sensitivity, recorded in `policy_comparison.csv` and discussed in `MEMO.md`.
- All runs were offline; no model/API calls, network access, outreach, publication or product work occurred.
