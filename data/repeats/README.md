# Repeated-run derived inputs

These files are the transformed repeated-run inputs used by the December 23, 2026 analysis in [`work/2026-12-23/analyze.py`](../../work/2026-12-23/analyze.py). They are a derived subset of [On Randomness in Agentic Evals](https://openreview.net/pdf?id=UFukKhqCpr) by Bjarni Haukur Bjarnason, André Silva and Martin Monperrus, ASSERT at KTH. The [upstream dataset](https://huggingface.co/datasets/ASSERT-KTH/agentic-evals-artifacts/tree/a6c22e2a32d4a326e486fb9f0ce1e11a7a9a5c74) is distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Attribution does not imply endorsement.

The records were reduced to case IDs, outcome groups and counts. The outcome matrix restricts to 345 cases that passed a different, earlier baseline. The public [`data/observations.csv`](../observations.csv) remains the earlier two-setting control (`Mzero`/`Mdefault`); this directory provides the six source-directory labels needed for the full analysis.

## Files

| File | Description |
|---|---|
| `observations.csv` | One row per eligible task (`group,task,M0,M6,Q0,Q6,D0,D6`). Each configuration string contains ten grades in run index order, starting at run 0. |
| `sources.csv` | One row per run (60 rows): the pinned upstream source URL and category counts for all 500 tasks. |
| `by-run/*.json` | Sixty transformed 500-task summaries. Match each filename stem to a `run` value in `sources.csv`. These are derived inputs, not independent copies of the original upstream files. |
| `README.md` | This note. |
| `ATTRIBUTION.md` | Short attribution and license notice for the derived data. |

The first 100 task IDs were frozen using the earlier SWE-bench replay. The remaining 245 also passed that baseline. Concatenating the first 100 task IDs in row order with one line feed after each ID gives SHA-256 `499f3a42bd2324c722a87161d9ea06cf5dcdfb0f45fb67683a0c659331d8ad7b`, matching [`../frozen.txt`](../frozen.txt).

## Outcome encoding

| Matrix code | JSON key | Meaning |
|---|---|---|
| `P` | `y` | Resolved |
| `F` | `n` | Unresolved |
| `E` | `empty` | Empty patch, counted as unsuccessful in the primary analysis |
| `X` | `err` | Evaluation error, unknown outcome |

JSON `counts` follow the order P, F, E, X. The `complete` list combines `y` and `n`. The `ids` list is the full 500-case universe. A 345-row column alone will not reproduce full-source totals.

## Configuration labels

| Columns | Model family in source paths |
|---|---|
| `M0`, `M6` | Devstral-2, also called `devstral-2512`. These match `Mzero` and `Mdefault` in the published two-setting CSV. |
| `Q0`, `Q6` | Qwen3-32B |
| `D0`, `D6` | DeepSWE-Preview |

The suffix `0` refers to the temperature-zero source directory. The suffix `6` is a historical shorthand for the other directory; it does not encode a numeric temperature. A `D6` source filename contains a temperature label that could be misread. Use `sources.csv` for provenance and avoid attributing differences to a particular setting without independent confirmation. Run indexes do not establish chronological order or matched random seeds. Treat the split as an exploratory replay.

## Provenance and redistribution

All 60 source URLs in `sources.csv` point to the same pinned commit (`a6c22e2a32d4a326e486fb9f0ce1e11a7a9a5c74`) of the ASSERT-KTH dataset. The upstream dataset is CC BY 4.0, which permits redistribution and adaptation with attribution; this directory gives attribution, the license link, and the transformation. The original upstream JSON files are not included here: only case IDs, outcome groups and counts needed for reproduction.

The original baseline and target submissions are listed in the historical replay manifest at [`../../work/2026-12-23/reproduction/replay/index.json`](../../work/2026-12-23/reproduction/replay/index.json). Their outcomes and recorded costs belong to a separate study. These repeated-run records do not establish the cost of an additional run.
