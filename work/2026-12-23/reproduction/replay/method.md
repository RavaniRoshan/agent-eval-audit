# Reproducing the public-record study

This directory contains analytical work only. It does not implement the proposed product. No model calls, customer data or API keys are needed. The source register and Chapter 04 describe the findings and limitations.

## Reading the outputs

- `summary.csv` contains 48 grouped rows. Filter group to dated and n to 100 for the main table. Micro is pooled loss-event recall. Macro is the mean across comparisons. Cost share uses the sum of selected costs divided by the sum of full costs.
- `comparisons.csv` contains 1,536 rows, one per group, baseline, target, prefix and policy. Filter to dated, n=100 and history to see the eight target rows. Cross uses the same agent files repeatedly, so full costs must never be interpreted as a unique invoice.
- `sensitivity.csv` contains 1,500 rows covering six tie or substitution methods and 250 deterministic seeds. Cost is summed across eight targets. Cases labeled novel in the tables mean no earlier observed failure in the designated history. They are existing tasks.
- `matched.csv` contains 12 rows for four policies at three planned cost fractions. The first task that would exceed the ceiling ends the prefix. The selection sees only historical costs. A common forecast can yield different realized shares.
- `early.csv` contains 12,000 rows across six orderings, eight targets and 250 tie seeds. First is a one-based position. First8 and first32 are binary indicators. These rows are correlated and do not represent independent releases.
- `result.txt` is a saved console summary. `index.json` lists run folders, reported scores, costs and Git blob IDs. In that manifest, score is from the run metadata and reported_score was recomputed from the task rows. ID 29 is an intentionally excluded disagreement. Run numbers are local labels.

## Re-run in a clean directory

Copy study.py and index.json to a new, writable folder. Run the following using ordinary Python 3.10 or later with assertions enabled.

```bash
python3 study.py
```

On Windows a Python installation with the launcher can use `py -3 study.py`. Dependencies are all in the standard library. The script writes the five CSVs beside itself and overwrites those filenames in that folder. Use a new folder if you want to compare with the supplied output files.

The script expects each public source file as a local raw file named after its numeric ID, for example `raw/19`, or retrieves it from raw.githubusercontent.com at the pinned revision. Preserve the original file bytes. It verifies the Git object identifier before parsing. The original data can also be obtained by following the source register and downloading the raw per-instance file for each row. The included τ² calculation uses three published aggregate triples in the source code and can be verified against S44. Data retrieval via GitHub connector and local replay were tested. The remote fallback requires network access and was not exercised here.

## Controls and interpretation

The baseline-pass pool is 345 cases in the dated comparison. Uniform sampling is computed by linearity of expectation. Reserve selects an 80% core and assigns the remaining inclusion probability uniformly across the other baseline successes. The midpoint policy ranks by absolute distance from half the number of older failures possible. History per cost uses prior failures plus one, divided by mean normalized historical cost including the baseline. These are simple study-specific heuristics. They are not reproductions of any paper's method.

For an independent check, 345 baseline successes minus 25 losses plus 58 gains gives 378 successes in target 20. Across the eight main comparisons, the history prefix of 100 sees 202 losses and 0 previously stable losses. Across alternate tie orders it sees 186–217 losses. Numerical floating-point differences in the last decimal can vary by Python version. Counts, denominators and recommendations are the important checks.

No policy uses the held-out target's actual outcomes or costs to choose the tasks. Several follow-up variants were chosen after inspecting the sample. All comparisons are exploratory. Real deployment needs a new prospective dataset with an agreed current policy, human-confirmed failures and visible feedback timestamps.
