# Reproducibility guide

This repository contains a retrospective, offline research artifact. Beginning with a clean checkout, the documented commands reproduce the published results, figures, verification checks and the bundled historical replay using only the Python standard library. No model inference, network access, credentials or paid services are required.

## Requirements

- Python 3.10 or newer.
- A POSIX shell for the optional checksum command; the bundled `reproduce.py` and `research/verify_release.py` use only Python and work without shell utilities beyond the Python interpreter.
- About 4.4 MB of disk space for the repository, plus roughly 1.6 MB of temporary space for the replay copy used during reproduction.

The release was produced and verified with Python 3.12.3 on Linux. Outputs were byte-identical across repeated runs in that environment.

## One-command reproduction

From the repository root:

```sh
python3 reproduce.py
```

The script performs these steps and stops with a non-zero status and an explanatory message if any check fails:

1. Verifies every public input against `work/2026-12-23/INPUTS.sha256` (96 files). No file is downloaded.
2. Runs `python3 -I work/2026-12-23/analyze.py`, which regenerates the 13 files under `work/2026-12-23/results/` (about 37 seconds).
3. Compares all 13 result files against `work/2026-12-23/results_checksums_run1.txt` and confirms that the run-1 and run-2 checksum records are identical.
4. Runs `python3 -I research/make_figures.py`, which deterministically writes the six SVG figures under `research/figures/`, and verifies them against `research/figures/SHA256SUMS.txt`.
5. Copies `work/2026-12-23/reproduction/replay/` to a temporary directory, confirms all 13 pinned raw input files are present before running anything, runs `study.py` there, and compares the five regenerated CSV hashes and the recorded console output.
6. Runs `python3 -I research/verify_release.py`, an independent standard-library verification suite covering dataset integrity, frozen-ID hashes, alignment, missingness, replay counts, policy arithmetic, independent bootstrap recomputation, trade-off tables, audit behavior, figures, documentation links and privacy checks.
7. Prints a summary of passed checks. The temporary replay directory is removed.

## Individual commands

Run these from the repository root, in the order shown, if you want to inspect each stage separately.

```sh
# 1. Verify the public inputs
python3 - <<'PY'
import hashlib, pathlib
missing = []
for line in pathlib.Path("work/2026-12-23/INPUTS.sha256").read_text().splitlines():
    digest, name = line.split("  ", 1)
    p = pathlib.Path(name)
    if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != digest:
        missing.append(name)
assert not missing, missing
print("all input hashes match")
PY

# 2. Regenerate the December 23 results
python3 -I work/2026-12-23/analyze.py

# 3. Check the 13 recorded result hashes
(cd work/2026-12-23 && sha256sum -c results_checksums_run1.txt)

# 4. Regenerate and check the figures
python3 -I research/make_figures.py
(cd research/figures && sha256sum -c SHA256SUMS.txt)

# 5. Verify the release independently
python3 -I research/verify_release.py

# 6. Check the original audit utility example
python3 audit.py example/smoke.txt example/full.json
```

The audit example prints one JSON object with `"failures_outside": ["refund"]`. A zero exit status means the files were compared successfully; see `README.md` for what the utility can and cannot establish.

## Reproducing the historical replay separately

The bundled replay includes the 13 pinned per-instance files under `reproduction/replay/raw/`, so executing it does not download anything. `study.py` writes five CSV files beside itself; run it in a copy so the supplied outputs stay untouched.

```sh
REPO=$(pwd)
tmp=$(mktemp -d)
cp -a work/2026-12-23/reproduction/replay "$tmp/replay"
(cd "$tmp/replay" && python3 -I study.py)
(cd "$tmp" && sha256sum -c "$REPO/work/2026-12-23/reproduction/replay/supplied_replay_hashes.txt")
```

`supplied_replay_hashes.txt` lists the five CSVs plus `result.txt` under a `replay/` prefix so it can be checked from the temporary parent directory. `rerun_replay_hashes.txt` records the same five CSV hashes relative to the replay directory, and `rerun_console.txt` matches `result.txt`. The replay is a Bash/Python study from an earlier analysis; `study.py` is invoked with `-I` here to isolate it from user site packages. No raw input is fetched when all files already exist.

## Recorded expected outputs

### Inputs

- `work/2026-12-23/INPUTS.sha256`: 96 files — the original two-setting data, the derived six-configuration inputs under `data/repeats/`, the audit example, `audit.py` and the bundled replay directory.
- `data/frozen.txt`: SHA-256 of the 100 IDs with a trailing LF after each ID is `499f3a42bd2324c722a87161d9ea06cf5dcdfb0f45fb67683a0c659331d8ad7b`.
- Derived outcomes: 345 tasks × 6 configuration labels × 10 runs = 20,700 outcome cells; 60 source records; 60 `by-run` JSON summaries.

### Results

`work/2026-12-23/results_checksums_run1.txt` and `results_checksums_run2.txt` are identical and list the 13 generated files:

| File | SHA-256 |
|---|---|
| `results/counterexample_summary.csv` | `9da54938f22da6f15074575a0031eeb96dbb862222bd484e9c9382aaea4b86d3` |
| `results/counterexamples_primary.csv` | `c726208962f730e643f10a8b68328801f0712899125773e8401fa4fdfc3b8124` |
| `results/decision_summary.json` | `d3fe3c958f4e47f234f79b75d215233007099238c7aa3eb3d936aa00eed66a89` |
| `results/missingness_by_block.csv` | `560461ca1a77bee690c800192af245611859637d6a56ca370d77921abb25c705` |
| `results/paired_differences.csv` | `72e037f2751eae7cca990c2197f58da6e35a9f8d9a4f2d4a451fb8fbf003e6b1` |
| `results/persistence_complete_case.csv` | `ae19d6c4a4ec3e70f57abfa1311686e5e70742c325453b17c3bb7f86ca1a3e42` |
| `results/persistence_primary.csv` | `70b654ea111cf4f4f37cc957028811221f2ad0c2d001610146e5a4fbb62462a6` |
| `results/policy_comparison.csv` | `8cf1b23484a383bf82254e73057b55b92124d63cc5939dae0e5156bbe31a61cb` |
| `results/reproduction_checks.json` | `ccf7a66eea5c9e12174991c0e856add92f5d41dfd53b821e01def29d582963c3` |
| `results/run_counts_345.csv` | `ef5c7984930f7504de34a3d5c197104c6a8e49ba96554d26b11d3ccc58b8e0ca` |
| `results/selection_bias.csv` | `661edb0f051d484decac6cfbc2538120b6708a5b4bcb41fa896a7f3a05701a0f` |
| `results/stratified_risk.csv` | `5ed1923cf9e7e957744a5610e6d7822e7b845a4548f29b283904e69fa7e08b00` |
| `results/tie_sensitivity.csv` | `6178bb11242cc7c34c9752d9e4904271b526f2138b91971a9c772d27d087f7ff` |

### Figures

`research/figures/SHA256SUMS.txt` lists the six deterministic SVGs:

| Figure | SHA-256 |
|---|---|
| `fig1_historical_coverage.svg` | `bda5cbf7392437332240f7995937bcfd82fba42d9fb606fae623f0b2e6bc37d4` |
| `fig2_noise_control.svg` | `5889ed27532ca3f631d2d636e664d84e6bd33079ac7e44c7ba4e69b7def1130b` |
| `fig3_persistence.svg` | `5a779fd0a2af5b8a12a85b0eca8addb88358def74b798083803732d31bc62e1e` |
| `fig4_equal_budget.svg` | `ed4c172d97530f415a9a86a42e86182f392ac36fb81b710bdabb5b93758b98d0` |
| `fig5_paired_intervals.svg` | `728c96a5757a680789c48aa1ebb6db559f2c5de29a507820c9f4199a7e4380a9` |
| `fig6_reversals.svg` | `062b6bc8cb90078a0672ded97847c1d82b6131b0fb6a3bbfbb341e36334989c7` |

### Key independent checks

The verification suite recomputes counts from the raw CSV inputs rather than trusting the recorded summaries. Its published points include:

- 345 eligible tasks, 100 frozen IDs, 245 comparison tasks, 60 source records, 20,700 aligned cells.
- Historical replay: 202/300 loss events surfaced, 0/65 previously stable losses surfaced.
- Noise control: 46/100 mixed in runs 0–4, 50/100 in runs 5–9, 63/100 across all ten; 236/996, 246/1000, 1086/4491 and 2442/9990 disagreements.
- Persistence on M0 frozen 100: 33/46 versus 17/54; complete case 28/39 versus 16/50.
- Primary equal-budget expected disagreements: historical 7.8260869565, first-result 6.6666666667, recent pair 6.9565217391, uniform 5.0000000000; paired differences +1.1594202899, +0.8695652174 and +2.8260869565; independent seeded bootstrap reproduces the recorded descriptive intervals (seed 20261223, 2,000 resamples).
- All 312 policy rows and 234 paired-difference rows are recomputed from first principles, including budgets, eligible pools, missing repeats, ties and counterexample summaries.

`research/verify_release.py` prints the number of checks in each section and a final total. Any failed check raises an error and a non-zero exit status.

## Environment differences

The analysis uses integer counts and exact rational arithmetic converted to floating point only for reporting. The primary numbers are counts and denominators. If another Python version or platform yields a different last decimal digit, the checksum comparison will report a byte difference; inspect whether the difference is formatting-only or numerically material, and rely on the independent recount in `verify_release.py` to determine whether any scientific claim changes. No such difference was observed on the verified Python 3.12.3 Linux environment.

## Missing inputs

If an input is absent, `analyze.py` exits with a message naming each missing repository-relative path and pointing to this guide. `reproduce.py` stops before running the analysis or replay if any manifest file is missing or has a different hash. The historical replay checks that `reproduction/replay/raw/` contains the 13 pinned raw files before invoking `study.py`, so a partial checkout does not trigger a download.

## Related documents

- [Root research overview](README.md)
- [Limitations](LIMITATIONS.md)
- [Final research report](research/FINAL_REPORT.md)
- [December 23 reproduction log](work/2026-12-23/REPRODUCTION.md)
- [Data notes](data/README.md) and [repeated-run provenance](data/repeats/README.md)
- [Historical replay method](work/2026-12-23/reproduction/replay/method.md)
