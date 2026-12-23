# Research log · 2026-12-23

- Reviewed `Aperture-Codex/AGENTS.md`, `RESEARCH.md`, `repeats/README.md`,
  `replay/method.md`, the relevant historical chapters and the public
  `agent-eval-audit` README/data notes.
- Froze the operational protocol in `PROTOCOL.md` before computing
  equal-budget results. Recorded environment (Python 3.12.3) and input hashes
  in `INPUTS.sha256`.
- Verified `SHA256SUMS.txt`; ran the public `verify.py` in a temporary copy
  (repeated-run counts and all 16 audit checks passed) and reran the supplied
  historical replay in a copied directory (all five generated CSVs are
  byte-identical). See `REPRODUCTION.md`.
- Reproduced the repeated-run baseline claims: 345 unique IDs, frozen 100
  order/hash, 60 source rows and by-run files, M0 split 46/100 first block and
  50/100 second block, transition 33/46 versus 17/54, complete-case 28/39
  versus 16/50, and the published pair counts.
- Wrote and ran `analyze.py` (standard library only, deterministic offline
  analysis). Added a supplementary `selection_bias.csv` comparison of the 345
  included tasks with the 155 excluded full-suite tasks, plus task-level
  counterexamples and stratified risk checks requested by the broader research
  brief.
- Verified the clean rerun: `results_checksums_run1.txt` and
  `results_checksums_run2.txt` are identical; input hashes still pass.
- Wrote `MEMO.md` with the decision: the pre-specified replication rule is not
  met; historical mixing's primary advantage over first-result and recent-pair
  is small with intervals including zero, and it reverses in several
  configurations/pools. No fresh independent replication or product work is
  recommended from these data.

No network calls, paid inference, outreach, publication, private
correspondence, or product implementation were performed.
