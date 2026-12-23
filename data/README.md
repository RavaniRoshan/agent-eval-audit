# Data and calculation notes

## Repeated-run control

The [outcome matrix](observations.csv) is a transformed subset of [On Randomness in Agentic Evals](https://openreview.net/pdf?id=UFukKhqCpr) by Bjarni Haukur Bjarnason, André Silva and Martin Monperrus, ASSERT at KTH. The [source dataset](https://huggingface.co/datasets/ASSERT-KTH/agentic-evals-artifacts/tree/a6c22e2a32d4a326e486fb9f0ce1e11a7a9a5c74) is distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We filtered to baseline successes, aligned task IDs, encoded results and calculated the comparisons. Attribution does not imply endorsement. See [source files and counts](sources.csv).

Each string gives runs 0 to 9 from left to right. Mzero is nano-agent with Devstral-2 at temperature zero. Mdefault is the corresponding default directory. Table 1 in the paper reports temperature 0.2 for Devstral's default, which we use over the dataset card's generic description. All 20 files have the same 500 submitted IDs. The full-run resolution ranges match the paper. The matrix shows the 345 IDs that passed our earlier baseline.

- P means resolved, F unresolved, E empty patch, X evaluation error.
- Treat F and E as unsuccessful. Exclude pairs touching X. In the first 500 cells of the selected group there are 18 empty patches and one error. Excluding empty patches too gives 212/938 = 22.60% disagreement in the first five.
- For a task with p passes and f unsuccessful attempts, count p × f disagreements out of (p + f) × (p + f − 1) / 2 pairs. Sum counts before dividing. For the directional question use p × (p + f − 1) as the denominator.
- For a setting change, count p₁ × f₂ + f₁ × p₂ disagreements out of (p₁ + f₁) × (p₂ + f₂). There is no same-run pairing across settings.
- For the other 245 baseline successes, the first five zero-temperature runs disagree on 206/2,450 pairs (8.41%). All ten disagree on 994/11,025 pairs (9.02%). The groups were selected for different failure histories. This is descriptive, not randomized.

The public data allow a check of task instability under another agent. They cannot isolate decoding noise, test nondeterminism, infrastructure or the cause of a particular failure. See also [known limits of Verified](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/).

## Full six-configuration inputs

The December 23 equal-budget analysis uses a broader derived matrix with six configuration columns (`M0`, `M6`, `Q0`, `Q6`, `D0`, `D6`), 60 per-run source records and transformed 500-task summaries. These are in [`repeats/`](repeats/README.md) and come from the same pinned upstream dataset under CC BY 4.0; see [`repeats/ATTRIBUTION.md`](repeats/ATTRIBUTION.md). This two-setting CSV remains the earlier published control.

## Recovering the earlier list

The [frozen 100](frozen.txt) are the original selection, before inspecting the public repeats. File SHA-256 including the final LF is `499f3a42bd2324c722a87161d9ea06cf5dcdfb0f45fb67683a0c659331d8ad7b`.

From the pinned [SWE-bench experiments](https://github.com/SWE-bench/experiments/tree/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified), retain all 345 cases resolved on the baseline. Rank by descending number of unresolved runs in the three older files. Break ties by ascending SHA-256 of UTF-8 `aperture1/` followed immediately by the ID. Take 100. The other 245 form the comparison group. Dates are submission directory labels.

For each target, count baseline successes marked unresolved. Summing across the eight targets yields 300 losses, 202 inside the frozen list and 98 outside. One task can contribute multiple times. Scores are published observations, not verified bugs. The ranking was never trained on the KTH outcomes.

- History [20250807_mini-v1.7.0_gpt-5-mini](https://github.com/SWE-bench/experiments/blob/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20250807_mini-v1.7.0_gpt-5-mini/per_instance_details.json)
- History [20251124_mini-v1.16.0_gpt-5.1-codex](https://github.com/SWE-bench/experiments/blob/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20251124_mini-v1.16.0_gpt-5.1-codex/per_instance_details.json)
- History [20251201_mini-v1.17.1_glm-4.6](https://github.com/SWE-bench/experiments/blob/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20251201_mini-v1.17.1_glm-4.6/per_instance_details.json)
- Baseline [20251211_mini-v1.17.2_gpt-5.2-2025-12-11](https://github.com/SWE-bench/experiments/blob/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20251211_mini-v1.17.2_gpt-5.2-2025-12-11/per_instance_details.json)
- Target [20260217_mini-v2.0.0_claude-4-6-opus](https://github.com/SWE-bench/experiments/blob/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20260217_mini-v2.0.0_claude-4-6-opus/per_instance_details.json)
- Target [20260217_mini-v2.0.0_deepseek-3-2-high](https://github.com/SWE-bench/experiments/blob/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20260217_mini-v2.0.0_deepseek-3-2-high/per_instance_details.json)
- Target [20260217_mini-v2.0.0_gemini-3-flash-high](https://github.com/SWE-bench/experiments/blob/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20260217_mini-v2.0.0_gemini-3-flash-high/per_instance_details.json)
- Target [20260217_mini-v2.0.0_glm-5-high](https://github.com/SWE-bench/experiments/blob/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20260217_mini-v2.0.0_glm-5-high/per_instance_details.json)
- Target [20260217_mini-v2.0.0_gpt-5-2-high](https://github.com/SWE-bench/experiments/blob/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20260217_mini-v2.0.0_gpt-5-2-high/per_instance_details.json)
- Target [20260217_mini-v2.0.0_gpt-5-mini](https://github.com/SWE-bench/experiments/blob/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20260217_mini-v2.0.0_gpt-5-mini/per_instance_details.json)
- Target [20260217_mini-v2.0.0_kimi-k2-5-high](https://github.com/SWE-bench/experiments/blob/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20260217_mini-v2.0.0_kimi-k2-5-high/per_instance_details.json)
- Target [20260217_mini-v2.0.0_minimax-2-5-high](https://github.com/SWE-bench/experiments/blob/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20260217_mini-v2.0.0_minimax-2-5-high/per_instance_details.json)
