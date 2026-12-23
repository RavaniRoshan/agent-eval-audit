#!/usr/bin/env python3
"""Verify the public Aperture research release independently.

Python 3.10+, standard library only. Checks dataset integrity, checksum records,
statistical claims, audit utility behavior, figure integrity, documentation
links and privacy-sensitive strings. Prints the number of checks passed.
"""
from __future__ import annotations

import csv
import hashlib
import itertools
import json
import math
import random
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "work" / "2026-12-23" / "results"
REPLAY = ROOT / "work" / "2026-12-23" / "reproduction" / "replay"
FIGURES = ROOT / "research" / "figures"
CONFIGS = ["M0", "M6", "Q0", "Q6", "D0", "D6"]
POLICIES = ["historical_mixing", "first_result", "recent_pair", "uniform"]
BASELINES = ["first_result", "recent_pair", "uniform"]
POOLS = {"first100": (0, 100), "other245": (100, 345), "all345": (0, 345)}
BUDGET_FRACTIONS = (0.10, 0.20, 0.40)
BUDGETS = {pool: [int(math.floor(f * (end - start))) for f in BUDGET_FRACTIONS]
           for pool, (start, end) in POOLS.items()}
BOOTSTRAP_SEED = 20261223
BOOTSTRAP_RESAMPLES = 2000


class Checker:
    def __init__(self) -> None:
        self.count = 0
        self.sections: list[tuple[str, int]] = []
        self._section_start = 0
        self._section = "general"

    def begin(self, name: str) -> None:
        if self.count != self._section_start:
            self.sections.append((self._section, self.count - self._section_start))
        self._section = name
        self._section_start = self.count

    def check(self, condition: bool, message: str) -> None:
        if not condition:
            raise AssertionError(message)
        self.count += 1

    def finish(self) -> None:
        if self.count != self._section_start:
            self.sections.append((self._section, self.count - self._section_start))


C = Checker()


def read_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def as_float(value: str | None) -> float | None:
    if value is None or value == "":
        return None
    return float(value)


def close(a, b, tol: float = 1e-12) -> bool:
    if a is None or b is None:
        return a is None and b is None
    return abs(float(a) - float(b)) <= tol


def verify_manifest(path: Path, base: Path, label: str, strip: str = "") -> list[str]:
    paths = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, name = line.split("  ", 1)
        if strip and name.startswith(strip):
            name = name[len(strip):]
        if name.startswith("/") or ".." in Path(name).parts:
            raise AssertionError(f"{label}: non-relative manifest path {name!r}")
        target = base / name
        C.check(target.is_file(), f"{label}: missing {name}")
        C.check(sha256_file(target) == digest, f"{label}: hash mismatch {name}")
        paths.append(name)
    return paths


def check_checksum_records() -> None:
    C.begin("checksum records")
    inputs = ROOT / "work" / "2026-12-23" / "INPUTS.sha256"
    input_paths = verify_manifest(inputs, ROOT, "INPUTS.sha256")
    expected_inputs = set()
    for folder in ("data", "example", "work/2026-12-23/reproduction/replay"):
        for path in (ROOT / folder).rglob("*"):
            if path.is_file():
                expected_inputs.add(str(path.relative_to(ROOT)))
    expected_inputs.add("audit.py")
    C.check(set(input_paths) == expected_inputs and len(input_paths) == len(expected_inputs),
            "INPUTS.sha256 does not cover exactly the public input files")
    C.check(len(input_paths) == 96, f"expected 96 input files, got {len(input_paths)}")

    run1 = ROOT / "work" / "2026-12-23" / "results_checksums_run1.txt"
    run2 = ROOT / "work" / "2026-12-23" / "results_checksums_run2.txt"
    C.check(run1.read_bytes() == run2.read_bytes(), "result checksum records differ")
    result_paths = verify_manifest(run1, ROOT / "work" / "2026-12-23", "results checksums")
    C.check(len(result_paths) == 13, f"expected 13 result files, got {len(result_paths)}")
    actual_results = sorted(f"results/{p.name}" for p in RESULTS.iterdir() if p.is_file())
    C.check(sorted(result_paths) == actual_results, "results directory does not match checksum manifest")

    replay_supplied = REPLAY / "supplied_replay_hashes.txt"
    supplied_paths = verify_manifest(replay_supplied, REPLAY, "supplied replay hashes", "replay/")
    C.check(len(supplied_paths) == 6, "expected 6 supplied replay outputs")
    replay_rerun = REPLAY / "rerun_replay_hashes.txt"
    rerun_paths = verify_manifest(replay_rerun, REPLAY, "rerun replay hashes")
    C.check(len(rerun_paths) == 5, "expected 5 rerun replay outputs")
    C.check((REPLAY / "rerun_console.txt").read_bytes() == (REPLAY / "result.txt").read_bytes(),
            "rerun replay console differs from supplied result.txt")

    fig_manifest = FIGURES / "SHA256SUMS.txt"
    fig_paths = verify_manifest(fig_manifest, FIGURES, "figure checksums")
    actual_figs = sorted(p.name for p in FIGURES.glob("*.svg"))
    C.check(sorted(fig_paths) == actual_figs and len(fig_paths) == 6, "figure manifest mismatch")
    for name in fig_paths:
        raw = (FIGURES / name).read_text(encoding="utf-8")
        C.check('role="img"' in raw and "<title" in raw and "<desc" in raw,
                f"figure missing accessible title/desc: {name}")


def parse_data():
    frozen = (ROOT / "data" / "frozen.txt").read_text(encoding="utf-8").splitlines()
    pub = read_csv(ROOT / "data" / "observations.csv")
    repeats = read_csv(ROOT / "data" / "repeats" / "observations.csv")
    for idx, row in enumerate(repeats):
        row["_gidx"] = idx
    sources = read_csv(ROOT / "data" / "repeats" / "sources.csv")
    return frozen, pub, repeats, sources


def check_dataset(frozen, pub, repeats, sources):
    C.begin("dataset integrity")
    C.check(hashlib.sha256((ROOT / "data" / "frozen.txt").read_bytes()).hexdigest()
            == "499f3a42bd2324c722a87161d9ea06cf5dcdfb0f45fb67683a0c659331d8ad7b",
            "frozen.txt hash mismatch")
    C.check(len(frozen) == len(set(frozen)) == 100 and all(frozen), "frozen list invalid")
    C.check(len(pub) == len(repeats) == 345, "expected 345 observation rows")
    C.check(len({r["task"] for r in pub}) == 345, "duplicate public task IDs")
    C.check(len({r["task"] for r in repeats}) == 345, "duplicate repeated-run task IDs")
    C.check(list(pub[0].keys()) == ["group", "task", "Mzero", "Mdefault"], "public header mismatch")
    C.check(list(repeats[0].keys()) == ["group", "task", *CONFIGS, "_gidx"], "repeat header mismatch")
    C.check([r["task"] for r in pub[:100]] == frozen, "first 100 public tasks differ from frozen")
    C.check([r["task"] for r in repeats[:100]] == frozen, "first 100 repeated tasks differ from frozen")
    C.check(sum(r["group"] == "first100" for r in repeats) == 100, "first100 group count")
    C.check(sum(r["group"] == "other245" for r in repeats) == 245, "other245 group count")
    C.check([r["task"] for r in repeats[:100]] == [r["task"] for r in repeats if r["group"] == "first100"],
            "first100 rows not first")
    C.check(all(len(r[k]) == 10 and set(r[k]) <= set("PFEX") for r in pub for k in ("Mzero", "Mdefault")),
            "public outcome encoding/length")
    C.check(all(len(r[k]) == 10 and set(r[k]) <= set("PFEX") for r in repeats for k in CONFIGS),
            "repeated-run outcome encoding/length")
    C.check(all(p["task"] == r["task"] and p["Mzero"] == r["M0"] and p["Mdefault"] == r["M6"]
                for p, r in zip(pub, repeats)), "public Mzero/Mdefault mismatch with repeats M0/M6")
    cells = sum(len(r[c]) for r in repeats for c in CONFIGS)
    C.check(cells == 20700, f"expected 20,700 aligned outcomes, got {cells}")

    C.begin("source and by-run integrity")
    C.check(len(sources) == 60, "expected 60 source rows")
    C.check(len({s["run"] for s in sources}) == 60, "duplicate source run labels")
    expected_labels = {f"{cfg}_{i}" for cfg in CONFIGS for i in range(10)}
    C.check({s["run"] for s in sources} == expected_labels, "source labels incomplete")
    byrun_files = sorted((ROOT / "data" / "repeats" / "by-run").glob("*.json"))
    C.check(len(byrun_files) == 60, "expected 60 by-run JSON files")
    C.check({p.stem for p in byrun_files} == expected_labels, "by-run file labels mismatch")
    pinned = "https://huggingface.co/datasets/ASSERT-KTH/agentic-evals-artifacts/raw/a6c22e2a32d4a326e486fb9f0ce1e11a7a9a5c74/"
    C.check(all(s["source"].startswith(pinned) and len(s["source"]) > len(pinned) for s in sources),
            "source URL is not pinned to the recorded upstream commit")
    C.check(all(int(s["resolved"]) + int(s["unresolved"]) + int(s["empty_patch"]) + int(s["error"]) == 500
                for s in sources), "source counts do not sum to 500")

    obs_by_task = {r["task"]: r for r in repeats}
    full_ids = None
    full_grades = {cfg: {} for cfg in CONFIGS}
    mismatches = 0
    aligned_checked = 0
    for source in sources:
        run_label = source["run"]
        cfg, run_idx_str = run_label.split("_")
        run_idx = int(run_idx_str)
        payload = read_json(ROOT / "data" / "repeats" / "by-run" / f"{run_label}.json")
        C.check(list(payload.keys()) == ["ids", "complete", "y", "n", "empty", "err", "counts"],
                f"by-run keys: {run_label}")
        expected_counts = [int(source[k]) for k in ("resolved", "unresolved", "empty_patch", "error")]
        counted = [len(payload[k]) for k in ("y", "n", "empty", "err")]
        C.check(payload["counts"] == expected_counts == counted, f"by-run counts: {run_label}")
        C.check(len(payload["ids"]) == len(set(payload["ids"])) == 500, f"by-run ids: {run_label}")
        sets = [set(payload[k]) for k in ("y", "n", "empty", "err")]
        C.check(sum(len(s) for s in sets) == 500, f"by-run partition size: {run_label}")
        C.check(set(payload["ids"]) == set().union(*sets), f"by-run partition ids: {run_label}")
        C.check(set(payload["complete"]) == sets[0] | sets[1], f"by-run complete set: {run_label}")
        if full_ids is None:
            full_ids = payload["ids"]
        else:
            C.check(set(payload["ids"]) == set(full_ids), f"by-run universe mismatch: {run_label}")
        grade_map = {}
        for grade, key in (("P", "y"), ("F", "n"), ("E", "empty"), ("X", "err")):
            for task in payload[key]:
                grade_map[task] = grade
        for task in payload["ids"]:
            full_grades[cfg].setdefault(task, ["?"] * 10)[run_idx] = grade_map[task]
        for task, row in obs_by_task.items():
            aligned_checked += 1
            if row[cfg][run_idx] != grade_map[task]:
                mismatches += 1
    C.check(mismatches == 0 and aligned_checked == 20700,
            f"aligned outcome mismatches={mismatches}, checked={aligned_checked}")
    for cfg in CONFIGS:
        C.check(all("".join(full_grades[cfg][task]) == row[cfg] for task, row in obs_by_task.items()),
                f"full-grade reconstruction mismatch for {cfg}")
    return full_ids, full_grades


def mixed(grades: str, e_missing: bool = False) -> bool:
    observed = [g for g in grades if g != "X" and not (e_missing and g == "E")]
    return "P" in observed and any(g != "P" for g in observed)


def split_table(subset: list[dict], cfg: str) -> tuple[int, int, int, int]:
    a = b = c = d = 0
    for row in subset:
        m1 = mixed(row[cfg][:5])
        m2 = mixed(row[cfg][5:])
        if m1 and m2:
            a += 1
        elif m1:
            b += 1
        elif m2:
            c += 1
        else:
            d += 1
    return a, b, c, d


def check_missingness_and_persistence(repeats):
    C.begin("missingness and run counts")
    computed_missing = {}
    for cfg in CONFIGS:
        for pool, (start, end) in POOLS.items():
            subset = repeats[start:end]
            counts = Counter(g for r in subset for g in r[cfg])
            computed_missing[(cfg, pool)] = counts
    rows = read_csv(RESULTS / "missingness_by_block.csv")
    C.check(len(rows) == 18, "expected 18 missingness rows")
    for row in rows:
        key = (row["config"], row["pool"])
        start, end = POOLS[row["pool"]]
        subset = repeats[start:end]
        counts = computed_missing[key]
        mixed_all10 = sum(mixed(r[row["config"]]) for r in subset)
        complete_n = sum(not any(ch in "EX" for ch in r[row["config"]]) for r in subset)
        C.check(int(row["n"]) == len(subset)
                and all(int(row[c]) == counts.get(c, 0) for c in ("P", "F", "E", "X"))
                and int(row["mixed_all10"]) == mixed_all10
                and int(row["complete_case_no_EX"]) == complete_n
                and close(float(row["missing_cells_fraction"]),
                          round((counts.get("E", 0) + counts.get("X", 0)) / (10 * len(subset)), 6)),
                f"missingness row mismatch: {key}")
    C.check(computed_missing[("M0", "first100")].get("E") == 26
            and computed_missing[("M0", "first100")].get("X") == 1,
            "M0 first100 E/X counts")
    C.check(computed_missing[("Q0", "first100")].get("E") == 145, "Q0 first100 E count")
    C.check(computed_missing[("D0", "first100")].get("E") == 297
            and computed_missing[("D0", "first100")].get("X") == 1, "D0 first100 E/X counts")
    C.check(computed_missing[("D6", "other245")].get("E") == 180
            and computed_missing[("D6", "other245")].get("X") == 16, "D6 other245 E/X counts")

    run_rows = read_csv(RESULTS / "run_counts_345.csv")
    C.check(len(run_rows) == 60, "expected 60 run count rows")
    for row in run_rows:
        cfg, idx = row["config"], int(row["run_index"])
        counts = Counter(r[cfg][idx] for r in repeats)
        C.check(row["run"] == f"{cfg}_{idx}"
                and all(int(row[c]) == counts.get(c, 0) for c in ("P", "F", "E", "X")),
                f"run count row mismatch: {row['run']}")

    C.begin("persistence tables")
    for filename, mode in (("persistence_primary.csv", "primary"),
                           ("persistence_complete_case.csv", "complete_case")):
        rows = read_csv(RESULTS / filename)
        C.check(len(rows) == 18, f"expected 18 rows in {filename}")
        for row in rows:
            cfg = row["config"]
            start, end = POOLS[row["pool"]]
            data = repeats[start:end]
            if mode == "complete_case":
                data = [r for r in data if not any(ch in "EX" for ch in r[cfg])]
            table = split_table(data, cfg)
            a, b, c, d = table
            p1 = a / (a + b) if a + b else None
            p0 = c / (c + d) if c + d else None
            rd = p1 - p0 if p1 is not None and p0 is not None else None
            C.check(row["mode"] == mode and int(row["n"]) == len(data)
                    and (int(row["both"]), int(row["first_only"]), int(row["second_only"]),
                         int(row["neither"])) == table
                    and int(row["mixed_first"]) == a + b and int(row["mixed_second"]) == a + c
                    and close(as_float(row["p_second_given_first_mixed"]), p1)
                    and close(as_float(row["p_second_given_first_not"]), p0)
                    and close(as_float(row["risk_difference"]), rd)
                    and as_float(row["rd_ci_low"]) is not None
                    and -1.0 <= float(row["rd_ci_low"]) <= float(row["rd_ci_high"]) <= 1.0,
                    f"persistence row mismatch: {filename} {cfg} {row['pool']}")
    C.check(split_table(repeats[:100], "M0") == (33, 13, 17, 37), "M0 split table")
    complete = [r for r in repeats[:100] if not any(ch in "EX" for ch in r["M0"])]
    C.check(len(complete) == 89 and split_table(complete, "M0") == (28, 11, 16, 34),
            "M0 complete-case split table")


def pair_counts(subset, column, start, end, valid="PFE", changed=False):
    mixed_n = flips = total = directed = 0
    for row in subset:
        x = row[column][start:end]
        y = row["Mdefault" if column == "Mzero" else column][start:end]
        if "P" in x and set(x).intersection(set(valid) - {"P"}):
            mixed_n += 1
        pairs = itertools.product(x, y) if changed else itertools.combinations(x, 2)
        for a, b in pairs:
            if a not in valid or b not in valid:
                continue
            total += 1
            flips += (a == "P") != (b == "P")
            directed += (a == "P") + (b == "P")
    return mixed_n, flips, total, directed


def check_public_replay_counts(pub):
    C.begin("original public counts and replay")
    top, rest = pub[:100], pub[100:]
    C.check(pair_counts(top, "Mzero", 0, 5) == (46, 236, 996, 1172), "M0 first five")
    C.check(pair_counts(top, "Mzero", 0, 5, "PF")[1:3] == (212, 938), "PF first five")
    C.check(pair_counts(top, "Mzero", 5, 10)[0:3] == (50, 246, 1000), "M0 second five")
    C.check(pair_counts(top, "Mzero", 0, 10)[0:3] == (63, 1086, 4491), "M0 all ten")
    C.check(pair_counts(top, "Mzero", 0, 10, changed=True)[1:3] == (2442, 9990), "setting comparison")
    C.check(pair_counts(rest, "Mzero", 0, 5)[0:3] == (44, 206, 2450), "other245 first five")
    C.check(pair_counts(rest, "Mzero", 0, 10)[1:3] == (994, 11025), "other245 all ten")
    checks = read_json(RESULTS / "reproduction_checks.json")
    C.check(checks["rows"] == 345 and checks["sources_rows"] == 60
            and checks["byrun_files"] == 60 and checks["frozen_ids_match"] is True
            and checks["public_Mzero_Mdefault_match"] is True
            and checks["source_and_byrun_consistent"] is True,
            "reproduction_checks.json flags")
    C.check(checks["repeat_checks"]["M0_first100_runs0-4_mixed"] == 46
            and checks["repeat_checks"]["M0_first100_runs0-4_pairs"] == [236, 996]
            and checks["repeat_checks"]["M0_first100_runs5-9_mixed"] == 50
            and checks["repeat_checks"]["M0_first100_runs0-9_pairs"] == [1086, 4491]
            and checks["repeat_checks"]["M0_vs_M6_first100_runs0-9_pairs"] == [2442, 9990]
            and checks["repeat_checks"]["M0_other245_runs0-4_pairs"] == [206, 2450]
            and checks["repeat_checks"]["M0_other245_runs0-9_pairs"] == [994, 11025],
            "reproduction_checks.json pair counts")
    C.check(checks["replay_dated_100_history"] == {
        "losses": 300, "hits": 202, "micro": 202 / 300, "novel_hits": 0},
        "reproduction_checks.json replay values")
    replay = read_csv(REPLAY / "summary.csv")
    row = next(r for r in replay if r["group"] == "dated" and r["n"] == "100"
               and r["policy"] == "history")
    C.check(int(row["losses"]) == 300 and int(row["hits"]) == 202
            and int(row["novel"]) == 65 and int(row["novel_hits"]) == 0
            and close(float(row["micro"]), 202 / 300), "replay summary row")


def is_missing(grade: str, e_missing: bool) -> bool:
    return grade == "X" or (e_missing and grade == "E")


def classify(grade: str, e_missing: bool) -> str:
    if is_missing(grade, e_missing):
        return "M"
    return "P" if grade == "P" else "F"


def build_evals(rows: list[dict], cfg: str, pool: str, history_runs: tuple[int, ...],
                first_run: int, repeat_run: int, e_missing: bool, require_all: bool) -> list[dict]:
    start, end = POOLS[pool]
    out = []
    for row in rows[start:end]:
        grades = row[cfg]
        first_status = classify(grades[first_run], e_missing)
        repeat_status = classify(grades[repeat_run], e_missing)
        hist_grades = [grades[i] for i in history_runs]
        hist_observed = [g for g in hist_grades if not is_missing(g, e_missing)]
        hist_mixed = ("P" in hist_observed) and any(g != "P" for g in hist_observed)
        hist_all = len(hist_observed) == len(hist_grades)
        r3 = classify(grades[3], e_missing)
        r4 = classify(grades[4], e_missing)
        if r3 == "M" or r4 == "M":
            recent = 2
        elif (r3 == "P") != (r4 == "P"):
            recent = 0
        else:
            recent = 1
        eligible = first_status != "M" and (hist_all if require_all else True)
        disagree = (first_status != "M" and repeat_status != "M"
                    and ((first_status == "P") != (repeat_status == "P")))
        missing_repeat = eligible and repeat_status == "M"
        out.append({
            "gidx": row["_gidx"], "task": row["task"],
            "first_status": first_status, "disagree": disagree,
            "missing_repeat": missing_repeat,
            "first_pass": eligible and first_status == "P",
            "hist_mixed": hist_mixed,
            "eligible": eligible,
            "strata": {
                "historical_mixing": 0 if hist_mixed else 1,
                "first_result": 0 if first_status == "F" else 1,
                "recent_pair": recent,
                "uniform": 0,
            },
        })
    return out


def expected_metrics(evals: list[dict], budget: int, policy: str) -> dict:
    eligible = [e for e in evals if e["eligible"]]
    n = len(eligible)
    all_dis = sum(1 for e in eligible if e["disagree"])
    groups: dict[int, list[dict]] = defaultdict(list)
    for e in eligible:
        groups[e["strata"][policy]].append(e)
    allocated = min(budget, n)
    remaining = allocated
    discoveries = missing = first_pass = hist_mixed = 0.0
    selected = 0.0
    for stratum in sorted(groups):
        items = groups[stratum]
        if remaining <= 0:
            prob = 0.0
        elif remaining >= len(items):
            prob = 1.0
            remaining -= len(items)
        else:
            prob = remaining / len(items)
            remaining = 0.0
        if prob:
            selected += prob * len(items)
            discoveries += prob * sum(1 for e in items if e["disagree"])
            missing += prob * sum(1 for e in items if e["missing_repeat"])
            first_pass += prob * sum(1 for e in items if e["first_pass"])
            hist_mixed += prob * sum(1 for e in items if e["hist_mixed"])
    assert abs(selected - allocated) < 1e-9
    upper = discoveries + missing
    return {
        "eligible_pool": n,
        "budget_allocated": allocated,
        "all_observed_disagreements": all_dis,
        "discoveries": discoveries,
        "discoveries_per_allocated": discoveries / allocated if allocated else None,
        "share_of_observed_disagreements": discoveries / all_dis if all_dis else None,
        "missing_repeat_selected": missing,
        "upper_bound_count": upper,
        "upper_bound_rate": upper / allocated if allocated else None,
        "first_pass_selected": first_pass,
        "hist_mixed_selected": hist_mixed,
    }


def all_metrics(evals: list[dict], budgets: list[int]) -> dict:
    out = {}
    for budget in budgets:
        for policy in POLICIES:
            out[(policy, budget)] = expected_metrics(evals, budget, policy)
    return out


def percentile(values: list[float], p: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    pos = (len(ordered) - 1) * p
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(ordered) - 1)
    frac = pos - lo
    return ordered[lo] * (1 - frac) + ordered[hi] * frac


def check_policy_and_paired(repeats):
    C.begin("policy comparison recomputation")
    policy_rows = read_csv(RESULTS / "policy_comparison.csv")
    C.check(len(policy_rows) == 312, "expected 312 policy rows")
    cache: dict[tuple, list[dict]] = {}
    for row in policy_rows:
        history_runs = tuple(int(x) for x in row["history_runs"].split("-"))
        e_missing = row["sensitivity"] == "e_as_missing"
        require_all = row["sensitivity"] == "all_five_history"
        first_run, repeat_run = int(row["first_run"]), int(row["repeat_run"])
        key = (row["config"], row["pool"], history_runs, first_run, repeat_run, e_missing, require_all)
        if key not in cache:
            cache[key] = build_evals(repeats, row["config"], row["pool"], history_runs,
                                     first_run, repeat_run, e_missing, require_all)
        budget = int(row["budget_proposed"])
        computed = expected_metrics(cache[key], budget, row["policy"])
        for field in ("eligible_pool", "budget_allocated", "all_observed_disagreements"):
            C.check(int(row[field]) == int(computed[field]),
                    f"policy {row['scenario_id']} {budget} {row['policy']} {field}")
        for field in ("discoveries", "discoveries_per_allocated",
                      "share_of_observed_disagreements", "missing_repeat_selected",
                      "upper_bound_count", "upper_bound_rate", "first_pass_selected",
                      "hist_mixed_selected"):
            C.check(close(as_float(row[field]), computed[field]),
                    f"policy {row['scenario_id']} {budget} {row['policy']} {field}")

    C.begin("paired differences and primary bootstrap")
    paired_rows = read_csv(RESULTS / "paired_differences.csv")
    C.check(len(paired_rows) == 234, "expected 234 paired rows")
    policy_lookup = {(r["scenario_id"], int(r["budget_proposed"]), r["policy"]): r
                     for r in policy_rows}
    for row in paired_rows:
        sid, budget, base = row["scenario_id"], int(row["budget_proposed"]), row["baseline"]
        hist = policy_lookup[(sid, budget, "historical_mixing")]
        comp = policy_lookup[(sid, budget, base)]
        C.check(close(as_float(row["history_discoveries"]), float(hist["discoveries"]))
                and close(as_float(row["baseline_discoveries"]), float(comp["discoveries"]))
                and close(as_float(row["diff_count"]),
                          float(hist["discoveries"]) - float(comp["discoveries"]))
                and close(as_float(row["diff_rate"]), as_float(hist["discoveries_per_allocated"])
                          - as_float(comp["discoveries_per_allocated"]))
                and close(as_float(row["history_upper"]), float(hist["upper_bound_count"]))
                and close(as_float(row["baseline_upper"]), float(comp["upper_bound_count"]))
                and close(as_float(row["diff_upper_count"]),
                          float(hist["upper_bound_count"]) - float(comp["upper_bound_count"])),
                f"paired arithmetic mismatch: {sid} {budget} {base}")
        ci_fields = ("bootstrap_ci_count_low", "bootstrap_ci_count_high",
                     "bootstrap_ci_rate_low", "bootstrap_ci_rate_high",
                     "bootstrap_ci_upper_count_low", "bootstrap_ci_upper_count_high",
                     "bootstrap_ci_upper_rate_low", "bootstrap_ci_upper_rate_high")
        lows = [as_float(row[k]) for k in ci_fields[0::2]]
        highs = [as_float(row[k]) for k in ci_fields[1::2]]
        C.check(all((lo is None) == (hi is None) and (lo is None or lo <= hi)
                    for lo, hi in zip(lows, highs)), f"invalid bootstrap interval: {sid} {budget} {base}")

    # Independently recompute the primary scenario bootstrap. It is the first
    # bootstrap scenario in analyze.py, so the recorded RNG stream starts here.
    evals = build_evals(repeats, "M0", "first100", (0, 1, 2, 3, 4), 5, 6, False, False)
    budgets = BUDGETS["first100"]
    buckets = {(base, budget): {"count": [], "rate": [], "upper_count": [], "upper_rate": []}
               for base in BASELINES for budget in budgets}
    rng = random.Random(BOOTSTRAP_SEED)
    n = len(evals)
    for _ in range(BOOTSTRAP_RESAMPLES):
        sample = [evals[rng.randrange(n)] for _ in range(n)]
        metrics = all_metrics(sample, budgets)
        for budget in budgets:
            hist = metrics[("historical_mixing", budget)]
            for base in BASELINES:
                bm = metrics[(base, budget)]
                b = buckets[(base, budget)]
                b["count"].append(hist["discoveries"] - bm["discoveries"])
                b["upper_count"].append(hist["upper_bound_count"] - bm["upper_bound_count"])
                if hist["discoveries_per_allocated"] is not None and bm["discoveries_per_allocated"] is not None:
                    b["rate"].append(hist["discoveries_per_allocated"] - bm["discoveries_per_allocated"])
                if hist["upper_bound_rate"] is not None and bm["upper_bound_rate"] is not None:
                    b["upper_rate"].append(hist["upper_bound_rate"] - bm["upper_bound_rate"])
    for base in BASELINES:
        for budget in budgets:
            target = next(r for r in paired_rows
                          if r["scenario_id"] == "GEN_M0_first100"
                          and int(r["budget_proposed"]) == budget and r["baseline"] == base)
            b = buckets[(base, budget)]
            C.check(close(as_float(target["bootstrap_ci_count_low"]), percentile(b["count"], 0.025))
                    and close(as_float(target["bootstrap_ci_count_high"]), percentile(b["count"], 0.975))
                    and close(as_float(target["bootstrap_ci_rate_low"]), percentile(b["rate"], 0.025))
                    and close(as_float(target["bootstrap_ci_rate_high"]), percentile(b["rate"], 0.975))
                    and close(as_float(target["bootstrap_ci_upper_count_low"]), percentile(b["upper_count"], 0.025))
                    and close(as_float(target["bootstrap_ci_upper_count_high"]), percentile(b["upper_count"], 0.975))
                    and close(as_float(target["bootstrap_ci_upper_rate_low"]), percentile(b["upper_rate"], 0.025))
                    and close(as_float(target["bootstrap_ci_upper_rate_high"]), percentile(b["upper_rate"], 0.975)),
                    f"primary bootstrap mismatch: {base} budget {budget}")
    primary = {r["baseline"]: r for r in paired_rows
               if r["scenario_id"] == "GEN_M0_first100" and int(r["budget_proposed"]) == 20}
    expected_primary = {
        "first_result": (1.1594202898550732, -1.6368257038469807, 3.8918699186991867),
        "recent_pair": (0.8695652173913047, -1.8181818181818183, 3.909507563423224),
        "uniform": (2.8260869565217392, 0.9690909090909083, 4.932600680657963),
    }
    for base, (diff, lo, hi) in expected_primary.items():
        r = primary[base]
        C.check(close(as_float(r["diff_count"]), diff)
                and close(as_float(r["bootstrap_ci_count_low"]), lo)
                and close(as_float(r["bootstrap_ci_count_high"]), hi),
                f"primary result changed: {base}")


def check_secondary_tables(repeats, full_ids, full_grades):
    C.begin("tie and stratified sensitivity")
    policy = read_csv(RESULTS / "policy_comparison.csv")
    policy_map = {(r["scenario_id"], int(r["budget_proposed"]), r["policy"]): float(r["discoveries"])
                  for r in policy}
    tie_rows = read_csv(RESULTS / "tie_sensitivity.csv")
    C.check(len(tie_rows) == 144, "expected 144 tie rows")
    max_diff = 0.0
    for row in tie_rows:
        exact = policy_map[(row["scenario_id"], int(row["budget_proposed"]), row["policy"])]
        mean = float(row["tie_mean_discoveries"])
        max_diff = max(max_diff, abs(mean - exact))
        C.check(float(row["tie_min_discoveries"]) <= mean <= float(row["tie_max_discoveries"]),
                f"tie range invalid: {row['scenario_id']} {row['policy']}")
    C.check(max_diff <= 0.104, f"tie expectation difference too large: {max_diff}")

    risk_rows = read_csv(RESULTS / "stratified_risk.csv")
    C.check(len(risk_rows) == 54, "expected 54 stratified risk rows")
    for row in risk_rows:
        evals = [e for e in build_evals(repeats, row["config"], row["pool"], (0, 1, 2, 3, 4),
                                        5, 6, False, False) if e["eligible"]]
        if row["first_status"] in ("P", "F"):
            evals = [e for e in evals if e["first_status"] == row["first_status"]]
        mixed_e = [e for e in evals if e["hist_mixed"]]
        not_e = [e for e in evals if not e["hist_mixed"]]
        dm = sum(1 for e in mixed_e if e["disagree"])
        dn = sum(1 for e in not_e if e["disagree"])
        rm = dm / len(mixed_e) if mixed_e else None
        rn = dn / len(not_e) if not_e else None
        rd = rm - rn if rm is not None and rn is not None else None
        C.check(int(row["n_hist_mixed"]) == len(mixed_e)
                and int(row["n_not_mixed"]) == len(not_e)
                and int(row["disagreements_hist_mixed"]) == dm
                and int(row["disagreements_not_mixed"]) == dn
                and close(as_float(row["rate_hist_mixed"]), rm)
                and close(as_float(row["rate_not_mixed"]), rn)
                and close(as_float(row["risk_difference"]), rd),
                f"stratified risk mismatch: {row['scenario_id']} {row['first_status']}")

    C.begin("selection bias and counterexamples")
    bias_rows = read_csv(RESULTS / "selection_bias.csv")
    C.check(len(bias_rows) == 30, "expected 30 selection-bias rows")
    included = {r["task"] for r in repeats}
    excluded = [task for task in full_ids if task not in included]
    sets = [
        ("frozen100", [r["task"] for r in repeats[:100]]),
        ("other245", [r["task"] for r in repeats[100:]]),
        ("included345", [r["task"] for r in repeats]),
        ("excluded155", excluded),
        ("full500", full_ids),
    ]
    for row in bias_rows:
        cfg = row["config"]
        ids = next(v for name, v in sets if name == row["subset"])
        matrix = {task: "".join(full_grades[cfg][task]) for task in ids}
        counts = Counter(ch for task in ids for ch in matrix[task])
        first_mixed = sum(mixed(matrix[t][:5]) for t in ids)
        second_mixed = sum(mixed(matrix[t][5:]) for t in ids)
        all_mixed = sum(mixed(matrix[t]) for t in ids)
        elig = sum(matrix[t][5] != "X" for t in ids)
        disagree = sum(matrix[t][5] != "X" and matrix[t][6] != "X"
                       and ((matrix[t][5] == "P") != (matrix[t][6] == "P")) for t in ids)
        first_fail = sum(matrix[t][5] in "FE" for t in ids)
        C.check(int(row["n"]) == len(ids)
                and all(int(row[c]) == counts.get(c, 0) for c in ("P", "F", "E", "X"))
                and int(row["mixed_first5"]) == first_mixed
                and int(row["mixed_second5"]) == second_mixed
                and int(row["mixed_all10"]) == all_mixed
                and int(row["hist_mixed_runs0_4"]) == first_mixed
                and int(row["run5_eligible"]) == elig
                and int(row["run5_failures"]) == first_fail
                and int(row["run5_6_disagreements"]) == disagree
                and close(as_float(row["run5_6_disagreement_rate_eligible"]),
                          disagree / elig if elig else None),
                f"selection-bias row mismatch: {cfg} {row['subset']}")
    C.check(len(excluded) == 155, "expected 155 excluded tasks")

    detail = read_csv(RESULTS / "counterexamples_primary.csv")
    C.check(len(detail) == 25, "expected 25 primary disagreement tasks")
    evals = [e for e in build_evals(repeats, "M0", "first100", (0, 1, 2, 3, 4), 5, 6, False, False)
             if e["eligible"]]
    disagree_tasks = {e["task"] for e in evals if e["disagree"]}
    C.check({r["task"] for r in detail} == disagree_tasks, "counterexample task list mismatch")
    probs = {}
    for policy in POLICIES:
        groups = defaultdict(list)
        for e in evals:
            groups[e["strata"][policy]].append(e)
        remaining = 20
        pmap = {}
        for stratum in sorted(groups):
            items = groups[stratum]
            if remaining <= 0:
                prob = 0.0
            elif remaining >= len(items):
                prob = 1.0
                remaining -= len(items)
            else:
                prob = remaining / len(items)
                remaining = 0.0
            for e in items:
                pmap[e["task"]] = prob
        probs[policy] = pmap
    for row in detail:
        task = row["task"]
        C.check(close(as_float(row["prob_historical_mixing"]), probs["historical_mixing"][task])
                and close(as_float(row["prob_first_result"]), probs["first_result"][task])
                and close(as_float(row["prob_recent_pair"]), probs["recent_pair"][task])
                and close(as_float(row["prob_uniform"]), probs["uniform"][task])
                and row["missed_by_history_selected_by_first"].lower()
                == str(probs["historical_mixing"][task] == 0 and probs["first_result"][task] > 0).lower()
                and row["missed_by_history_selected_by_recent"].lower()
                == str(probs["historical_mixing"][task] == 0 and probs["recent_pair"][task] > 0).lower()
                and row["missed_by_history_selected_by_uniform"].lower()
                == str(probs["historical_mixing"][task] == 0 and probs["uniform"][task] > 0).lower(),
                f"counterexample probabilities: {task}")
    summary = read_csv(RESULTS / "counterexample_summary.csv")
    C.check(len(summary) == 18, "expected 18 counterexample summary rows")
    first_row = next(r for r in summary if r["scenario_id"] == "GEN_M0_first100")
    C.check(int(first_row["history_missed_selected_by_first_result"]) == 5
            and int(first_row["history_missed_selected_by_recent_pair"]) == 0
            and int(first_row["history_missed_selected_by_uniform"]) == 7
            and int(first_row["history_selected_missed_by_first_result"]) == 8
            and int(first_row["history_selected_missed_by_recent_pair"]) == 10
            and int(first_row["history_selected_missed_by_uniform"]) == 0,
            "primary counterexample summary values")
    decision = read_json(RESULTS / "decision_summary.json")
    C.check(decision["counts"] == {
        "policy_comparison_rows": 312, "paired_difference_rows": 234, "tie_rows": 144,
        "persistence_primary_rows": 18, "persistence_complete_rows": 18,
        "stratified_risk_rows": 54, "selection_bias_rows": 30,
        "counterexample_disagreement_tasks": 25, "counterexample_summary_rows": 18},
        "decision summary counts")
    C.check(decision["seeds"] == {
        "bootstrap_seed": 20261223, "bootstrap_resamples": 2000,
        "tie_seed": 421, "tie_orderings": 1000},
        "decision summary seeds")


def run_audit(smoke: str, full: str):
    with tempfile.TemporaryDirectory() as tmp:
        a, b = Path(tmp) / "smoke.txt", Path(tmp) / "full.json"
        a.write_text(smoke, encoding="utf-8")
        b.write_text(full, encoding="utf-8")
        proc = subprocess.run([sys.executable, "-I", str(ROOT / "audit.py"), str(a), str(b)],
                              capture_output=True, text=True)
        return proc


def check_audit():
    C.begin("audit utility")
    good = json.dumps({"revision": "a", "expected": 2,
                       "results": {"a": "pass", "b": "fail"}})
    fixture = run_audit((ROOT / "example" / "smoke.txt").read_text(encoding="utf-8"),
                        (ROOT / "example" / "full.json").read_text(encoding="utf-8"))
    C.check(fixture.returncode == 0, fixture.stderr)
    fixture_json = json.loads(fixture.stdout)
    C.check(fixture_json == {
        "revision": "demo-1", "cases": 4, "selected": 2, "failures": 1,
        "failures_inside": [], "failures_outside": ["refund"]}, "audit example output")
    for smoke, key, expected in (
        ("a", "failures_outside", ["b"]),
        ("b", "failures_inside", ["b"]),
        ("a\nb", "failures_inside", ["b"]),
    ):
        proc = run_audit(smoke, good)
        C.check(proc.returncode == 0, proc.stderr)
        if proc.returncode == 0:
            C.check(json.loads(proc.stdout)[key] == expected, f"audit smoke={smoke!r} {key}")
    all_pass = json.dumps({"revision": "a", "expected": 2,
                           "results": {"a": "pass", "b": "pass"}})
    proc = run_audit("a", all_pass)
    C.check(proc.returncode == 0 and json.loads(proc.stdout)["failures_outside"] == [],
            "audit all-pass handling")
    for bad_smoke in ("", "x", "a\na", "a\n\nb", " a"):
        proc = run_audit(bad_smoke, good)
        C.check(proc.returncode == 2, f"audit should reject smoke {bad_smoke!r}")
    bad_fulls = [
        "{",
        "{}",
        '{"revision":"a","expected":1,"results":{"a":"pass","b":"fail"}}',
        '{"revision":"a","expected":2,"results":{"a":"pass","b":"error"}}',
        '{"revision":"a","expected":2,"results":{"a":"pass","a":"fail"}}',
        '{"revision":"a","expected":2,"results":{"":"pass","b":"fail"}}',
        '{"revision":"a","expected":2,"results":{"a":true,"b":"fail"}}',
        '{"revision":"","expected":2,"results":{"a":"pass","b":"fail"}}',
        '{"revision":"a","expected":2,"results":{}}',
        '{"revision":"a","expected":true,"results":{"a":"pass","b":"fail"}}',
    ]
    for bad_full in bad_fulls:
        proc = run_audit("a", bad_full)
        C.check(proc.returncode == 2, f"audit should reject full {bad_full[:40]!r}")


def check_figures_and_docs():
    C.begin("figures")
    for path in sorted(FIGURES.glob("*.svg")):
        raw = path.read_text(encoding="utf-8")
        C.check(raw.startswith("<svg ") and raw.rstrip().endswith("</svg>"),
                f"figure not well-formed wrapper: {path.name}")
        C.check(raw.count("<title") == 1 and raw.count("<desc") == 1,
                f"figure accessibility metadata: {path.name}")

    C.begin("documentation links and privacy")
    docs = [
        ROOT / "README.md", ROOT / "REPRODUCIBILITY.md", ROOT / "LIMITATIONS.md",
        ROOT / "research" / "FINAL_REPORT.md", ROOT / "data" / "README.md",
        ROOT / "data" / "repeats" / "README.md", ROOT / "data" / "repeats" / "ATTRIBUTION.md",
        ROOT / "work" / "2026-12-23" / "MEMO.md",
        ROOT / "work" / "2026-12-23" / "REPRODUCTION.md",
        ROOT / "work" / "2026-12-23" / "RESEARCH_LOG.md",
    ]
    link_re = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
    for doc in docs:
        C.check(doc.is_file(), f"missing document: {doc}")
        if not doc.is_file():
            continue
        text = doc.read_text(encoding="utf-8")
        stripped = re.sub(r"```.*?```", "", text, flags=re.S)
        for target in link_re.findall(stripped):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            path_part = target.split("#", 1)[0]
            if not path_part:
                continue
            resolved = (doc.parent / path_part).resolve()
            C.check(resolved.exists(), f"broken link in {doc.relative_to(ROOT)}: {target}")
    cff = ROOT / "CITATION.cff"
    C.check(cff.is_file(), "missing CITATION.cff")
    if cff.is_file():
        cff_text = cff.read_text(encoding="utf-8")
        C.check("cff-version: 1.2.0" in cff_text and "title:" in cff_text
                and "authors:" in cff_text and "repository-code:" in cff_text,
                "CITATION.cff incomplete")
    C.check((ROOT / "README.md").is_file() and len((ROOT / "README.md").read_text(encoding="utf-8")) > 1500,
            "root README is missing or too short")
    C.check((ROOT / "research" / "FINAL_REPORT.md").is_file()
            and len((ROOT / "research" / "FINAL_REPORT.md").read_text(encoding="utf-8")) > 5000,
            "final report missing or too short")
    C.check((ROOT / "LIMITATIONS.md").is_file() and (ROOT / "REPRODUCIBILITY.md").is_file(),
            "limitations or reproducibility document missing")

    forbidden = [
        "/" + "home/" + "shiva",
        "Aperture-" + "Codex",
        "agent-eval-audit/" + "agent-eval-audit",
    ]
    zone_suffix = ":Zone." + "Identifier"
    secret_patterns = [
        re.compile(r"sk-[A-Za-z0-9]{16,}"),
        re.compile(r"ghp_[A-Za-z0-9]{20,}"),
        re.compile(r"AKIA[0-9A-Z]{16}"),
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
        re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    ]
    text_suffixes = {".md", ".py", ".txt", ".csv", ".json", ".cff", ".svg", ".sh", ".yml", ".yaml"}
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file() or ".git" in path.parts:
            continue
        rel = str(path.relative_to(ROOT))
        C.check(zone_suffix not in path.name, f"zone file in release: {rel}")
        if path.suffix not in text_suffixes:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        C.check(not any(bad in text for bad in forbidden), f"private path/string in {rel}")
        hits = [pat.pattern for pat in secret_patterns if pat.search(text)]
        # Public data/source URLs and citation metadata are checked manually;
        # email-looking hits are only allowed in attribution/citation fields.
        if hits:
            allowed = rel in {"CITATION.cff"}
            C.check(allowed, f"potential private/secret pattern in {rel}: {hits}")
        else:
            C.check(True, f"privacy scan clean: {rel}")
    names = {p.name for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts}
    C.check("verify.py" not in names, "private verify.py appears in public release")
    C.check("AGENTS.md" not in names and "RESEARCH.md" not in names,
            "private workspace note appears in public release")
    C.check(not any(n.endswith(".bundle") for n in names), "git bundle appears in public release")


def main() -> None:
    C.check(sys.version_info >= (3, 10), "Python 3.10 or newer required")
    frozen, pub, repeats, sources = parse_data()
    check_checksum_records()
    full_ids, full_grades = check_dataset(frozen, pub, repeats, sources)
    check_missingness_and_persistence(repeats)
    check_public_replay_counts(pub)
    check_policy_and_paired(repeats)
    check_secondary_tables(repeats, full_ids, full_grades)
    check_audit()
    check_figures_and_docs()
    C.finish()
    for name, count in C.sections:
        print(f"{name}: {count} checks passed")
    print(f"All {C.count} verification checks passed.")


if __name__ == "__main__":
    main()
