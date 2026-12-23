#!/usr/bin/env python3
"""One-command, offline reproduction for the Project Aperture research artifact.

Runs with the Python standard library only (Python 3.10 or newer). Steps:
1. verify all public inputs against the recorded manifest;
2. regenerate the December 23 results and compare their hashes;
3. regenerate the SVG figures and compare their hashes;
4. rerun the bundled historical replay in a temporary copy;
5. run the independent release verification suite and the audit example.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WORK = ROOT / "work" / "2026-12-23"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_manifest(path: Path) -> list[tuple[str, str]]:
    entries = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        if not raw.strip():
            continue
        digest, name = raw.split("  ", 1)
        entries.append((digest, name))
    return entries


def fail(message: str) -> None:
    print(f"\nFAILED: {message}", file=sys.stderr)
    raise SystemExit(1)


def check_hashes(manifest_path: Path, base: Path, label: str,
                 expected_count: int | None = None) -> int:
    if not manifest_path.is_file():
        fail(f"missing {label} manifest: {manifest_path.relative_to(ROOT)}")
    entries = parse_manifest(manifest_path)
    if expected_count is not None and len(entries) != expected_count:
        fail(f"{label} manifest has {len(entries)} entries, expected {expected_count}")
    bad = []
    for digest, name in entries:
        target = base / name
        if not target.is_file():
            bad.append(f"{name} (missing)")
        elif sha256(target) != digest:
            bad.append(f"{name} (hash mismatch)")
    if bad:
        fail(f"{label} verification failed for: " + ", ".join(bad[:10]))
    return len(entries)


def run(args: list[str], cwd: Path, label: str, timeout: int = 900) -> subprocess.CompletedProcess:
    try:
        proc = subprocess.run(args, cwd=cwd, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        fail(f"{label} timed out after {timeout}s")
    if proc.returncode != 0:
        stderr = proc.stderr.decode("utf-8", "replace").strip()
        stdout = proc.stdout.decode("utf-8", "replace").strip()
        detail = stderr or stdout or "(no output)"
        fail(f"{label} exited with {proc.returncode}:\n{detail}")
    return proc


def main() -> None:
    if sys.version_info < (3, 10):
        fail("Python 3.10 or newer is required")
    started = time.time()
    print(f"Repository: {ROOT}")
    print(f"Python: {sys.version.split()[0]}")

    # 1. Inputs.
    inputs = check_hashes(WORK / "INPUTS.sha256", ROOT, "input", expected_count=96)
    print(f"[1/6] {inputs} public input files match INPUTS.sha256")

    # 2. Results.
    run1 = WORK / "results_checksums_run1.txt"
    run2 = WORK / "results_checksums_run2.txt"
    if not run1.is_file() or not run2.is_file():
        fail("missing result checksum records")
    if run1.read_bytes() != run2.read_bytes():
        fail("results_checksums_run1.txt and results_checksums_run2.txt differ")
    result_entries = parse_manifest(run1)
    result_names = {name for _, name in result_entries}
    expected_results = {
        "results/counterexample_summary.csv",
        "results/counterexamples_primary.csv",
        "results/decision_summary.json",
        "results/missingness_by_block.csv",
        "results/paired_differences.csv",
        "results/persistence_complete_case.csv",
        "results/persistence_primary.csv",
        "results/policy_comparison.csv",
        "results/reproduction_checks.json",
        "results/run_counts_345.csv",
        "results/selection_bias.csv",
        "results/stratified_risk.csv",
        "results/tie_sensitivity.csv",
    }
    if result_names != expected_results:
        fail("result checksum manifest does not list the expected 13 files")
    t0 = time.time()
    run([sys.executable, "-I", str(WORK / "analyze.py")], ROOT,
        "analysis", timeout=600)
    checked = check_hashes(run1, WORK, "result", expected_count=13)
    print(f"[2/6] analysis regenerated {checked} result files byte-identically "
          f"({time.time() - t0:.1f}s)")

    # 3. Figures.
    t0 = time.time()
    run([sys.executable, "-I", str(ROOT / "research" / "make_figures.py")],
        ROOT, "figure generation", timeout=300)
    figures = check_hashes(ROOT / "research" / "figures" / "SHA256SUMS.txt",
                           ROOT / "research" / "figures", "figure", expected_count=6)
    print(f"[3/6] regenerated {figures} SVG figures byte-identically "
          f"({time.time() - t0:.1f}s)")

    # 4. Historical replay in a temporary copy; all raw inputs must already exist.
    replay_src = WORK / "reproduction" / "replay"
    index_path = replay_src / "index.json"
    if not index_path.is_file():
        fail("missing replay index.json")
    index = json.loads(index_path.read_text(encoding="utf-8"))
    raw_ids = [str(row["id"]) for row in index.get("data", [])]
    if len(raw_ids) != 13:
        fail(f"replay index lists {len(raw_ids)} raw files, expected 13")
    missing_raw = [rid for rid in raw_ids if not (replay_src / "raw" / rid).is_file()]
    if missing_raw:
        fail("replay raw inputs are missing (no download will be attempted): "
             + ", ".join(missing_raw))
    rerun_manifest = replay_src / "rerun_replay_hashes.txt"
    rerun_entries = parse_manifest(rerun_manifest)
    expected_csvs = {"comparisons.csv", "early.csv", "matched.csv",
                     "sensitivity.csv", "summary.csv"}
    if {name for _, name in rerun_entries} != expected_csvs:
        fail("replay checksum manifest does not list the expected five CSVs")
    if not (replay_src / "result.txt").is_file():
        fail("missing replay result.txt")
    t0 = time.time()
    with tempfile.TemporaryDirectory(prefix="aperture-replay-") as tmp:
        tmp_path = Path(tmp)
        shutil.copytree(replay_src, tmp_path / "replay")
        proc = run([sys.executable, "-I", str(tmp_path / "replay" / "study.py")],
                   tmp_path / "replay", "historical replay", timeout=300)
        console = proc.stdout
        if console != (replay_src / "result.txt").read_bytes():
            fail("replay console output differs from result.txt")
        for digest, name in rerun_entries:
            generated = tmp_path / "replay" / name
            if not generated.is_file() or sha256(generated) != digest:
                fail(f"replay output mismatch: {name}")
    print(f"[4/6] historical replay reproduced from 13 local raw files "
          f"({time.time() - t0:.1f}s)")

    # 5. Audit example.
    audit = run([sys.executable, "-I", str(ROOT / "audit.py"),
                 str(ROOT / "example" / "smoke.txt"),
                 str(ROOT / "example" / "full.json")], ROOT, "audit example")
    try:
        audit_json = json.loads(audit.stdout.decode("utf-8"))
    except json.JSONDecodeError:
        fail("audit example did not print valid JSON")
    expected_audit = {
        "revision": "demo-1", "cases": 4, "selected": 2, "failures": 1,
        "failures_inside": [], "failures_outside": ["refund"]}
    if audit_json != expected_audit:
        fail(f"audit example output changed: {audit_json!r}")
    print("[5/6] audit example printed expected JSON (refund outside smoke list)")

    # 6. Full verification suite.
    t0 = time.time()
    verify = run([sys.executable, "-I", str(ROOT / "research" / "verify_release.py")],
                 ROOT, "release verification", timeout=900)
    verify_text = verify.stdout.decode("utf-8")
    print(verify_text.rstrip())
    if "All " not in verify_text or "verification checks passed." not in verify_text:
        fail("verification suite did not report completion")
    print(f"[6/6] verification suite passed ({time.time() - t0:.1f}s)")
    print(f"\nReproduction complete in {time.time() - started:.1f}s. No network, "
          "model inference or paid services were used.")


if __name__ == "__main__":
    main()
