# The tests I thought predicted regressions also failed on unchanged runs

I picked 100 SWE-bench Verified tasks using past failures. In a replay, those 100 surfaced 202 of 300 pass-to-fail observations across eight later submissions. That looked promising until I asked how often the same tasks change outcome when the agent stays the same.

I froze the list and checked five public runs of nano-agent with Devstral-2 at temperature zero. **46 of the 100 tasks both passed and failed at least once.** Among the other 245 tasks that had passed the original baseline, 44 did the same. That's 46% versus 18%.

For example, `scikit-learn__scikit-learn-12973` went pass, fail, fail, pass, pass. No version change was needed.

## The control that changed my mind

I compared pairs of outcomes on the same task. A flip means exactly one outcome was a pass. The first five repeats supply ten possible unordered pairs per task. One evaluation error removed four pairs, leaving 996.

| Comparison on the frozen 100 | Disagreeing pairs | Rate |
|---|---:|---:|
| Unchanged, runs 0 through 4 | 236 / 996 | 23.69% |
| Unchanged, runs 5 through 9 | 246 / 1,000 | 24.60% |
| Unchanged, all ten runs | 1,086 / 4,491 | 24.18% |
| Temperature zero versus the default setting, all ten on each side | 2,442 / 9,990 | 24.44% |

Changing the temperature added just 0.26 percentage points of disagreement relative to all ten zero-temperature runs. This comparison changes a setting, not a software version. The pairs reuse tasks and runs. They aren't independent trials.

The original replay asked a directional question. When one zero-temperature attempt passed, the other failed in 236 of 1,172 eligible ordered comparisons across the first five runs (20.14%). The original baseline-to-later figure was 202/800 (25.25%). **Do not subtract those rates.** The original runs used mini-SWE-agent and different models. The public repeats use another scaffold and model. I chose Devstral after inspecting aggregate pass rates because its overall resolution rate was closer to the original baseline than the other public nano-agent models. This is an exploratory control.

I've dropped the claim that the rule predicts regressions. It found a concentration of inconsistent outcomes on this control. The evidence cannot tell us which original losses were real defects. A cleaner test would repeat the exact baseline and candidate on the same tasks, keep the environment fixed and review the differences.

## Try the small audit

If you have a quick list and a complete result from the same revision, you can check which failed cases fell outside the list. Python 3.10 or newer is enough. Everything runs locally.

```sh
python3 audit.py example/smoke.txt example/full.json
```

The example reports `refund` under `failures_outside`. The command only reads the two files and prints JSON. A successful exit means the comparison ran. It does not approve a release.

- [Smoke list](example/smoke.txt) contains one exact case ID per line. Use the list actually selected for that revision.
- [Full results](example/full.json) contain a revision, the expected count from the suite manifest and one final `pass` or `fail` per case. A count cannot prove the identities match. Check the manifest and grader yourself.
- The script rejects duplicates, missing selected IDs, inconsistent counts and ungraded outcomes. It cannot establish that a quick run passed, that an omission caused an incident or that a repeated failure was a regression.

**When did your quick suite pass and the full run fail? Can you show me?** If you'd like to try this on your own history, open an issue with a public example or redacted counts from the same revision. Please keep prompts, raw logs and credentials private.

[Data and calculation notes](data/README.md) · [Frozen list](data/frozen.txt) · [Repeated outcomes](data/observations.csv)
