# Reproduction log

Date: 2026-12-23 (UTC)  
Environment: Python 3.12.3, standard library only  
Repository root: checkout root (public release)

The original private-workspace note is preserved in the private research archive. This public version maps the same inputs and checks to repository-relative paths and documents the additions required for independent reproduction.

## Input preservation and hashes

- [`INPUTS.sha256`](INPUTS.sha256) lists the public research inputs: the original two-setting data, the six-configuration derived repeated-run inputs, the audit example, `audit.py`, and the bundled historical replay directory (96 files). Check from the repository root with `sha256sum -c work/2026-12-23/INPUTS.sha256`.
- `results_checksums_run1.txt` and `results_checksums_run2.txt` are identical. They record the 13 December 23 output hashes under `results/`.
- `research/figures/SHA256SUMS.txt` records the six deterministic SVG figure hashes.
- No supplied input file was modified by the analysis.

Relative to the earlier private working note, the public release:

1. adds the attributed six-configuration derived inputs under [`data/repeats/`](../../data/repeats/README.md);
2. makes `analyze.py` resolve all inputs relative to the repository root and fail loudly if any required input is absent;
3. points the replay check at the bundled copy under `reproduction/replay/`;
4. replaces the private-workspace verifier reference with the public [`research/verify_release.py`](../../research/verify_release.py).

No scientific definition, scenario, metric, seed, result or decision rule changed. The 13 recorded result files reproduce byte-identically.

## Reproduce everything

From the repository root:

```sh
python3 reproduce.py
```

This runs the analysis, regenerates the figures, reproduces the bundled historical replay in a temporary directory without network access, and runs the verification suite. It uses only the Python standard library. The analysis itself takes about 37 seconds on the recorded environment; the whole command takes roughly 45 seconds.

The individual commands are:

```sh
python3 -I work/2026-12-23/analyze.py
python3 -I research/make_figures.py
python3 -I research/verify_release.py
```

The audit example is:

```sh
python3 audit.py example/smoke.txt example/full.json
```

It prints JSON with `refund` under `failures_outside`. A successful exit means the two files were compared successfully; it does not approve a release or establish a cause.

## Historical replay

The bundled replay is under `work/2026-12-23/reproduction/replay/`. To reproduce it without touching the supplied outputs:

```sh
REPO=$(pwd)
tmp=$(mktemp -d)
cp -a work/2026-12-23/reproduction/replay "$tmp/replay"
(cd "$tmp/replay" && python3 -I study.py)
(cd "$tmp" && sha256sum -c "$REPO/work/2026-12-23/reproduction/replay/supplied_replay_hashes.txt")
```

The 13 pinned raw per-instance files are included, so no network request is required. The supplied and rerun hashes are recorded in `supplied_replay_hashes.txt` and `rerun_replay_hashes.txt`; the regenerated console output matches `result.txt`. `replay/study.py` writes the five CSVs beside itself, so always run it in a fresh copy.

Key replay checks preserved:

- Dated, n=100, historical policy: 202/300 loss events surfaced; 0/65 previously stable losses surfaced.
- Frozen 100: 46/100 mixed in runs 0–4; 50/100 mixed in runs 5–9; 63/100 mixed across all ten.
- Pair disagreements: 236/996 (runs 0–4), 246/1000 (runs 5–9), 1,086/4,491 (all ten), 2,442/9,990 (M0 versus M6 cross-setting).
- Other 245: 206/2,450 (runs 0–4) and 994/11,025 (all ten).
- M0 two-block transition: 33/46 previously mixed tasks mixed again versus 17/54 not previously mixed. Complete-case excluding any E or X in ten cells (n=89): 28/39 versus 16/50.
- M0 first100 complete-case split is reproduced by `analyze.py` assertions as 28/11/16/34.

## Data integrity checks

`analyze.py` asserts and records in `results/reproduction_checks.json`:

- 345 unique task IDs, 100 `first100` followed by 245 `other245` in file order; the first 100 match the public `frozen.txt` SHA-256 `499f3a42bd2324c722a87161d9ea06cf5dcdfb0f45fb67683a0c659331d8ad7b`.
- Public `data/observations.csv` `Mzero`/`Mdefault` match the derived `data/repeats/observations.csv` `M0`/`M6`.
- 60 `sources.csv` rows match 60 `by-run/*.json` files: each has 500 unique IDs, counts sum to 500, outcome groups partition the IDs, and every one of the 345 repeated-run cells matches its by-run source list.

The τ² arithmetic quoted in the historical document was checked from its published aggregate triples (`pass^1 - pass^2` and conditional second failure: 9.80/12.01%, 7.17/11.47%, 3.87/4.04%); no raw τ² rows are in this package.

## New analysis reproduction

From the repository root:

```sh
python3 work/2026-12-23/analyze.py
```

The script is deterministic, offline and standard-library only. It recreates all 13 files under `results/`, byte-identically to `results_checksums_run1.txt`:

| File | Contents |
|---|---|
| `reproduction_checks.json` | Assertion-checked baseline counts, hashes and transition tables |
| `missingness_by_block.csv` | P/F/E/X counts, mixedness and complete-case counts by configuration and pool |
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

Seeds: tie orderings 421 (1,000 orderings); paired bootstrap 20261223 (2,000 resamples, shared task ordering within each resample). Exact tie expectations are primary. Tie-simulation means were within 0.103 disagreements of exact expectations across all 144 tested rows; the largest difference is 0.10303 for D6 frozen100 budget 40 under uniform selection.

## Checks that did not reveal problems

- No zero allocated budgets or zero observed-disagreement denominators occurred in the tested policy rows, so no undefined primary yield/share arose.
- M0 frozen100 has no missing repeat grade in run 6; M0 other245 and combined 345 also have no missing run-6 grade. Missing-repeat bounds matter for Q6 and the E-as-missing sensitivity, recorded in `policy_comparison.csv` and discussed in `MEMO.md`.
- The 202/300 replay result, 0/65 previously stable losses, all published M0 pair counts and the two-block transition counts are reproduced by the dataset checks and the independent verification script.
- The audit example returns `failures_outside: ["refund"]`; malformed lists and result files are rejected with exit status 2.
- All runs were offline; no model calls, paid inference, network access, outreach, publication or product work occurred.

## Related documents

- [Protocol](PROTOCOL.md)
- [Decision memo](MEMO.md)
- [Research log](RESEARCH_LOG.md)
- [Data provenance](../../data/repeats/README.md)
- [Repository reproduction guide](../../REPRODUCIBILITY.md)
- [Limitations](../../LIMITATIONS.md)
- [Final research report](../../research/FINAL_REPORT.md)
