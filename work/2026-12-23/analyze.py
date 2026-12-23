#!/usr/bin/env python3
"""Offline retrospective analysis of repeated-run evaluation stability.

Python 3.10+, standard library only. Running this script writes machine-readable
results under ./results and does not modify any supplied input.
"""
from __future__ import annotations

import csv
import hashlib
import itertools
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]  # repository root
DATA_DIR = ROOT / "data"
REPEATS_DIR = DATA_DIR / "repeats"
OBS_PATH = REPEATS_DIR / "observations.csv"
SOURCES_PATH = REPEATS_DIR / "sources.csv"
BYRUN_DIR = REPEATS_DIR / "by-run"
PUBLIC_DATA = DATA_DIR
REPLAY_SUMMARY = HERE / "reproduction" / "replay" / "summary.csv"
OUT = HERE / "results"

REQUIRED_INPUTS = (
    OBS_PATH,
    SOURCES_PATH,
    BYRUN_DIR,
    PUBLIC_DATA / "frozen.txt",
    PUBLIC_DATA / "observations.csv",
    REPLAY_SUMMARY,
)

CONFIGS = ["M0", "M6", "Q0", "Q6", "D0", "D6"]
POLICIES = ["historical_mixing", "first_result", "recent_pair", "uniform"]
BASELINES = [p for p in POLICIES if p != "historical_mixing"]
POOLS = {"first100": (0, 100), "other245": (100, 345), "all345": (0, 345)}
BUDGET_FRACTIONS = (0.10, 0.20, 0.40)
BUDGETS = {
    pool: [int(math.floor(f * (end - start))) for f in BUDGET_FRACTIONS]
    for pool, (start, end) in POOLS.items()
}
PRIMARY_BUDGET = 20
BOOTSTRAP_SEED = 20261223
BOOTSTRAP_RESAMPLES = 2000
TIE_SEED = 421
TIE_ORDERINGS = 1000


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fields = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def write_json(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def check_inputs() -> None:
    missing = []
    for path in REQUIRED_INPUTS:
        if not path.exists():
            try:
                label = str(path.relative_to(ROOT))
            except ValueError:
                label = str(path)
            missing.append(label)
    if missing:
        raise SystemExit(
            "Missing required input(s):\n  "
            + "\n  ".join(missing)
            + "\nUse a complete checkout of the public research release; see REPRODUCIBILITY.md."
        )


def read_rows() -> list[dict]:
    with OBS_PATH.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for idx, row in enumerate(rows):
        row["_gidx"] = idx
    return rows


def is_missing(grade: str, e_missing: bool) -> bool:
    return grade == "X" or (e_missing and grade == "E")


def classify(grade: str, e_missing: bool) -> str:
    """Return P (pass), F (unsuccessful) or M (missing)."""
    if is_missing(grade, e_missing):
        return "M"
    return "P" if grade == "P" else "F"


def mixed(grades: str, e_missing: bool = False) -> bool:
    observed = [g for g in grades if not is_missing(g, e_missing)]
    return "P" in observed and any(g != "P" for g in observed)


def pair_counts(subset: list[dict], column: str, start: int, end: int,
                valid: str = "PFE", changed: bool = False) -> tuple[int, int, int, int]:
    """Match the published pair calculations for one column or a cross-setting pair."""
    mixed_n = flips = total = directed = 0
    for row in subset:
        x = row[column][start:end]
        y = row["M6" if column == "M0" else column][start:end]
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


def reproduction_checks(rows: list[dict]) -> dict:
    result: dict = {}
    result["rows"] = len(rows)
    assert len(rows) == len({r["task"] for r in rows}) == 345
    assert sum(r["group"] == "first100" for r in rows) == 100
    assert [r["task"] for r in rows[:100]] == [r["task"] for r in rows if r["group"] == "first100"]
    assert all(len(r[c]) == 10 and set(r[c]) <= set("PFEX") for r in rows for c in CONFIGS)

    frozen_path = PUBLIC_DATA / "frozen.txt"
    frozen_bytes = frozen_path.read_bytes()
    result["frozen_sha256"] = hashlib.sha256(frozen_bytes).hexdigest()
    assert result["frozen_sha256"] == "499f3a42bd2324c722a87161d9ea06cf5dcdfb0f45fb67683a0c659331d8ad7b"
    frozen_ids = frozen_bytes.decode("utf-8").splitlines()
    assert frozen_ids == [r["task"] for r in rows[:100]]
    result["frozen_ids_match"] = True

    public_obs = PUBLIC_DATA / "observations.csv"
    with public_obs.open(newline="", encoding="utf-8") as handle:
        pub = list(csv.DictReader(handle))
    assert len(pub) == 345
    match = all(
        p["task"] == r["task"] and p["Mzero"] == r["M0"] and p["Mdefault"] == r["M6"]
        for p, r in zip(pub, rows)
    )
    assert match
    result["public_Mzero_Mdefault_match"] = True

    with SOURCES_PATH.open(newline="", encoding="utf-8") as handle:
        sources = list(csv.DictReader(handle))
    byrun_files = sorted(BYRUN_DIR.glob("*.json"))
    result["sources_rows"] = len(sources)
    result["byrun_files"] = len(byrun_files)
    assert len(sources) == len(byrun_files) == 60
    assert {s["run"] for s in sources} == {p.stem for p in byrun_files}

    obs_by_task = {r["task"]: r for r in rows}
    run_obs_counts = []
    for source in sources:
        run_label = source["run"]
        cfg, run_idx_str = run_label.split("_")
        run_idx = int(run_idx_str)
        payload = json.loads((BYRUN_DIR / f"{run_label}.json").read_text(encoding="utf-8"))
        expected_counts = [int(source[k]) for k in ("resolved", "unresolved", "empty_patch", "error")]
        counted = [len(payload[k]) for k in ("y", "n", "empty", "err")]
        assert payload["counts"] == expected_counts == counted
        assert sum(counted) == 500 and len(payload["ids"]) == len(set(payload["ids"])) == 500
        sets = [set(payload[k]) for k in ("y", "n", "empty", "err")]
        assert sum(len(s) for s in sets) == 500
        assert set(payload["ids"]) == set().union(*sets)
        assert set(payload["complete"]) == sets[0] | sets[1]
        grade_map = {}
        for grade, key in (("P", "y"), ("F", "n"), ("E", "empty"), ("X", "err")):
            for task in payload[key]:
                grade_map[task] = grade
        for task, row in obs_by_task.items():
            assert row[cfg][run_idx] == grade_map[task], (run_label, task)
        block_counts = Counter(r[cfg][run_idx] for r in rows)
        run_obs_counts.append({
            "run": run_label, "config": cfg, "run_index": run_idx,
            "P": block_counts.get("P", 0), "F": block_counts.get("F", 0),
            "E": block_counts.get("E", 0), "X": block_counts.get("X", 0),
        })
    write_csv(OUT / "run_counts_345.csv", run_obs_counts)
    result["source_and_byrun_consistent"] = True

    top = rows[:100]
    rest = rows[100:]
    checks = {
        "M0_first100_runs0-4_mixed": pair_counts(top, "M0", 0, 5)[0],
        "M0_first100_runs0-4_pairs": pair_counts(top, "M0", 0, 5)[1:3],
        "M0_first100_runs0-4_PF_pairs": pair_counts(top, "M0", 0, 5, "PF")[1:3],
        "M0_first100_runs5-9_mixed": pair_counts(top, "M0", 5, 10)[0],
        "M0_first100_runs5-9_pairs": pair_counts(top, "M0", 5, 10)[1:3],
        "M0_first100_runs0-9_pairs": pair_counts(top, "M0", 0, 10)[1:3],
        "M0_vs_M6_first100_runs0-9_pairs": pair_counts(top, "M0", 0, 10, changed=True)[1:3],
        "M0_other245_runs0-4_pairs": pair_counts(rest, "M0", 0, 5)[1:3],
        "M0_other245_runs0-9_pairs": pair_counts(rest, "M0", 0, 10)[1:3],
    }
    assert checks["M0_first100_runs0-4_mixed"] == 46
    assert tuple(checks["M0_first100_runs0-4_pairs"]) == (236, 996)
    assert tuple(checks["M0_first100_runs0-4_PF_pairs"]) == (212, 938)
    assert checks["M0_first100_runs5-9_mixed"] == 50
    assert tuple(checks["M0_first100_runs5-9_pairs"]) == (246, 1000)
    assert tuple(checks["M0_first100_runs0-9_pairs"]) == (1086, 4491)
    assert tuple(checks["M0_vs_M6_first100_runs0-9_pairs"]) == (2442, 9990)
    assert tuple(checks["M0_other245_runs0-4_pairs"]) == (206, 2450)
    assert tuple(checks["M0_other245_runs0-9_pairs"]) == (994, 11025)

    def split_transition(subset):
        a = b = c = d = 0
        for row in subset:
            m1 = mixed(row["M0"][:5])
            m2 = mixed(row["M0"][5:])
            if m1 and m2:
                a += 1
            elif m1:
                b += 1
            elif m2:
                c += 1
            else:
                d += 1
        return a, b, c, d

    table = split_transition(top)
    assert table == (33, 13, 17, 37)
    complete_case = [r for r in top if not any(ch in "EX" for ch in r["M0"])]
    cc_table = split_transition(complete_case)
    assert len(complete_case) == 89 and cc_table == (28, 11, 16, 34)
    checks["M0_first100_mixed_transition"] = {
        "both": table[0], "first_only": table[1], "second_only": table[2], "neither": table[3],
        "first_mixed_total": table[0] + table[1],
        "second_mixed_given_first_mixed": f"{table[0]}/{table[0]+table[1]}",
        "second_mixed_given_first_not": f"{table[2]}/{table[2]+table[3]}",
        "complete_case_n": len(complete_case),
        "complete_case_both": cc_table[0], "complete_case_first_only": cc_table[1],
        "complete_case_second_only": cc_table[2], "complete_case_neither": cc_table[3],
        "complete_case_first_mixed_total": cc_table[0] + cc_table[1],
        "complete_case_second_given_first": f"{cc_table[0]}/{cc_table[0]+cc_table[1]}",
        "complete_case_second_given_first_not": f"{cc_table[2]}/{cc_table[2]+cc_table[3]}",
    }
    result["repeat_checks"] = checks

    replay_found = False
    with REPLAY_SUMMARY.open(newline="", encoding="utf-8") as handle:
        summary = list(csv.DictReader(handle))
    for row in summary:
        if row["group"] == "dated" and int(row["n"]) == 100 and row["policy"] == "history":
            result["replay_dated_100_history"] = {
                "losses": int(row["losses"]), "hits": int(row["hits"]),
                "micro": float(row["micro"]), "novel_hits": int(row["novel_hits"]),
            }
            assert int(row["losses"]) == 300 and int(row["hits"]) == 202
            assert int(row["novel_hits"]) == 0
            assert abs(float(row["micro"]) - 202 / 300) < 1e-12
            replay_found = True
            break
    assert replay_found, "expected dated n=100 history row not found in replay summary"

    missing_rows = []
    for cfg in CONFIGS:
        for pool, (start, end) in POOLS.items():
            subset = rows[start:end]
            counts = Counter(g for r in subset for g in r[cfg])
            mixed_all10 = sum(mixed(r[cfg]) for r in subset)
            complete_n = sum(not any(ch in "EX" for ch in r[cfg]) for r in subset)
            missing_rows.append({
                "config": cfg, "pool": pool, "n": len(subset),
                "P": counts.get("P", 0), "F": counts.get("F", 0),
                "E": counts.get("E", 0), "X": counts.get("X", 0),
                "mixed_all10": mixed_all10, "complete_case_no_EX": complete_n,
                "missing_cells_fraction": round((counts.get("E", 0) + counts.get("X", 0)) / (10 * len(subset)), 6),
            })
    write_csv(OUT / "missingness_by_block.csv", missing_rows)
    result["missingness_rows"] = len(missing_rows)
    return result


def build_evals(rows: list[dict], scenario: dict) -> list[dict]:
    start, end = POOLS[scenario["pool"]]
    cfg = scenario["config"]
    e_missing = scenario["e_missing"]
    require_all = scenario["require_all_history"]
    hist_runs = scenario["history_runs"]
    first_run = scenario["first_run"]
    repeat_run = scenario["repeat_run"]
    evals = []
    for row in rows[start:end]:
        grades = row[cfg]
        first_grade = grades[first_run]
        repeat_grade = grades[repeat_run]
        first_status = classify(first_grade, e_missing)
        repeat_status = classify(repeat_grade, e_missing)
        hist_grades = [grades[i] for i in hist_runs]
        hist_observed = [g for g in hist_grades if not is_missing(g, e_missing)]
        hist_mixed = ("P" in hist_observed) and any(g != "P" for g in hist_observed)
        hist_all_observed = len(hist_observed) == len(hist_grades)
        r3 = classify(grades[3], e_missing)
        r4 = classify(grades[4], e_missing)
        if r3 == "M" or r4 == "M":
            recent = 2
        elif (r3 == "P") != (r4 == "P"):
            recent = 0
        else:
            recent = 1
        eligible = first_status != "M" and (hist_all_observed if require_all else True)
        disagree = first_status != "M" and repeat_status != "M" and ((first_status == "P") != (repeat_status == "P"))
        missing_repeat = eligible and repeat_status == "M"
        evals.append({
            "gidx": row["_gidx"], "task": row["task"], "group": row["group"], "config": cfg,
            "grades": grades, "first_grade": first_grade, "repeat_grade": repeat_grade,
            "first_status": first_status, "repeat_status": repeat_status,
            "hist_mixed": hist_mixed, "hist_all_observed": hist_all_observed,
            "eligible": eligible, "disagree": disagree, "missing_repeat": missing_repeat,
            "first_pass": eligible and first_status == "P",
            "strata": {
                "historical_mixing": 0 if hist_mixed else 1,
                "first_result": 0 if first_status == "F" else 1,
                "recent_pair": recent,
                "uniform": 0,
            },
        })
    return evals


def metric_record(evals: list[dict], budget: int, policy: str, allocated: int,
                  discoveries: float, missing_selected: float, first_pass_selected: float,
                  hist_mixed_selected: float, all_dis: int) -> dict:
    upper = discoveries + missing_selected
    lower_rate = discoveries / allocated if allocated else None
    upper_rate = upper / allocated if allocated else None
    share = discoveries / all_dis if all_dis else None
    return {
        "eligible_pool": len(evals),
        "budget_allocated": allocated,
        "all_observed_disagreements": all_dis,
        "discoveries": discoveries,
        "discoveries_per_allocated": lower_rate,
        "share_of_observed_disagreements": share,
        "missing_repeat_selected": missing_selected,
        "upper_bound_count": upper,
        "upper_bound_rate": upper_rate,
        "first_pass_selected": first_pass_selected,
        "hist_mixed_selected": hist_mixed_selected,
    }


def compute_exact(evals: list[dict], budgets: list[int]) -> dict[tuple[str, int], dict]:
    n = len(evals)
    all_dis = sum(1 for e in evals if e["disagree"])
    grouped: dict[str, dict[int, list[float]]] = {}
    for policy in POLICIES:
        counts: Counter = Counter()
        sums: dict[int, list[float]] = defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])
        for e in evals:
            s = e["strata"][policy]
            counts[s] += 1
            sums[s][0] += 1.0 if e["disagree"] else 0.0
            sums[s][1] += 1.0 if e["missing_repeat"] else 0.0
            sums[s][2] += 1.0 if e["first_pass"] else 0.0
            sums[s][3] += 1.0 if e["hist_mixed"] else 0.0
        grouped[policy] = (counts, sums)
    results: dict[tuple[str, int], dict] = {}
    for budget in budgets:
        allocated = min(budget, n)
        for policy in POLICIES:
            counts, sums = grouped[policy]
            remaining = allocated
            discoveries = missing_selected = first_pass_selected = hist_mixed_selected = 0.0
            selected = 0.0
            for stratum in sorted(counts):
                count = counts[stratum]
                if remaining <= 0:
                    prob = 0.0
                elif remaining >= count:
                    prob = 1.0
                    remaining -= count
                else:
                    prob = remaining / count
                    remaining = 0.0
                if prob:
                    selected += prob * count
                    values = sums[stratum]
                    discoveries += prob * values[0]
                    missing_selected += prob * values[1]
                    first_pass_selected += prob * values[2]
                    hist_mixed_selected += prob * values[3]
            assert abs(selected - allocated) < 1e-9
            results[(policy, budget)] = metric_record(
                evals, budget, policy, allocated, discoveries, missing_selected,
                first_pass_selected, hist_mixed_selected, all_dis,
            )
    return results


def scenario_definitions() -> list[dict]:
    scenarios: list[dict] = []
    for cfg in CONFIGS:
        for pool in POOLS:
            scenarios.append({
                "id": f"GEN_{cfg}_{pool}", "pool": pool, "config": cfg,
                "history_runs": (0, 1, 2, 3, 4), "first_run": 5, "repeat_run": 6,
                "e_missing": False, "require_all_history": False,
                "sensitivity": "primary", "budgets": BUDGETS[pool],
                "bootstrap": pool == "first100" or cfg in ("M0", "Q0", "D0"),
                "ties": pool == "first100" or cfg == "M0",
                "note": "main configuration/pool scenario",
            })
    for pool in POOLS:
        scenarios.append({
            "id": f"M0_{pool}_all5history", "pool": pool, "config": "M0",
            "history_runs": (0, 1, 2, 3, 4), "first_run": 5, "repeat_run": 6,
            "e_missing": False, "require_all_history": True,
            "sensitivity": "all_five_history", "budgets": BUDGETS[pool],
            "bootstrap": pool == "first100",
            "ties": pool == "first100",
            "note": "require all five history grades observed",
        })
        scenarios.append({
            "id": f"M0_{pool}_emissing", "pool": pool, "config": "M0",
            "history_runs": (0, 1, 2, 3, 4), "first_run": 5, "repeat_run": 6,
            "e_missing": True, "require_all_history": False,
            "sensitivity": "e_as_missing", "budgets": BUDGETS[pool],
            "bootstrap": pool == "first100",
            "ties": pool == "first100",
            "note": "empty patches treated as missing",
        })
    scenarios.append({
        "id": "M0_first100_runs78", "pool": "first100", "config": "M0",
        "history_runs": (0, 1, 2, 3, 4), "first_run": 7, "repeat_run": 8,
        "e_missing": False, "require_all_history": False,
        "sensitivity": "temporal_7_8", "budgets": BUDGETS["first100"],
        "bootstrap": True, "ties": True,
        "note": "history 0-4 unchanged; first result run 7, repeat run 8",
    })
    scenarios.append({
        "id": "M0_first100_runs89", "pool": "first100", "config": "M0",
        "history_runs": (0, 1, 2, 3, 4), "first_run": 8, "repeat_run": 9,
        "e_missing": False, "require_all_history": False,
        "sensitivity": "temporal_8_9", "budgets": BUDGETS["first100"],
        "bootstrap": True, "ties": True,
        "note": "separate sensitivity; shares run 8 with 7/8; history 0-4 unchanged",
    })
    return scenarios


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


def add_point_rows(scenarios: list[dict], rows: list[dict]) -> tuple[list[dict], list[dict]]:
    comparison_rows = []
    paired_rows = []
    for scenario in scenarios:
        evals = build_evals(rows, scenario)
        elig = [e for e in evals if e["eligible"]]
        metrics = compute_exact(elig, scenario["budgets"])
        for budget in scenario["budgets"]:
            for policy in POLICIES:
                m = metrics[(policy, budget)]
                comparison_rows.append({
                    "scenario_id": scenario["id"], "pool": scenario["pool"],
                    "config": scenario["config"],
                    "history_runs": "-".join(str(i) for i in scenario["history_runs"]),
                    "first_run": scenario["first_run"], "repeat_run": scenario["repeat_run"],
                    "sensitivity": scenario["sensitivity"],
                    "budget_proposed": budget, "policy": policy,
                    **m,
                })
            hist = metrics[("historical_mixing", budget)]
            for base in BASELINES:
                bm = metrics[(base, budget)]
                paired_rows.append({
                    "scenario_id": scenario["id"], "pool": scenario["pool"],
                    "config": scenario["config"], "sensitivity": scenario["sensitivity"],
                    "first_run": scenario["first_run"], "repeat_run": scenario["repeat_run"],
                    "budget_proposed": budget, "baseline": base,
                    "history_discoveries": hist["discoveries"],
                    "baseline_discoveries": bm["discoveries"],
                    "diff_count": hist["discoveries"] - bm["discoveries"],
                    "diff_rate": (
                        None if hist["discoveries_per_allocated"] is None or bm["discoveries_per_allocated"] is None
                        else hist["discoveries_per_allocated"] - bm["discoveries_per_allocated"]
                    ),
                    "history_upper": hist["upper_bound_count"],
                    "baseline_upper": bm["upper_bound_count"],
                    "diff_upper_count": hist["upper_bound_count"] - bm["upper_bound_count"],
                    "bootstrap_ci_count_low": None, "bootstrap_ci_count_high": None,
                    "bootstrap_ci_rate_low": None, "bootstrap_ci_rate_high": None,
                    "bootstrap_ci_upper_count_low": None, "bootstrap_ci_upper_count_high": None,
                    "bootstrap_ci_upper_rate_low": None, "bootstrap_ci_upper_rate_high": None,
                })
    return comparison_rows, paired_rows


def bootstrap_intervals(scenarios: list[dict], rows: list[dict], paired_rows: list[dict]) -> None:
    rng = random.Random(BOOTSTRAP_SEED)
    for scenario in scenarios:
        if not scenario["bootstrap"]:
            continue
        evals = build_evals(rows, scenario)
        budgets = scenario["budgets"]
        samples: dict[tuple[str, int], dict[str, list[float]]] = {}
        for baseline in BASELINES:
            for budget in budgets:
                samples[(baseline, budget)] = {
                    "count": [], "rate": [], "upper_count": [], "upper_rate": []
                }
        n = len(evals)
        for _ in range(BOOTSTRAP_RESAMPLES):
            sample = [evals[rng.randrange(n)] for _ in range(n)]
            elig = [e for e in sample if e["eligible"]]
            metrics = compute_exact(elig, budgets)
            for budget in budgets:
                hist = metrics[("historical_mixing", budget)]
                for baseline in BASELINES:
                    bm = metrics[(baseline, budget)]
                    bucket = samples[(baseline, budget)]
                    bucket["count"].append(hist["discoveries"] - bm["discoveries"])
                    bucket["upper_count"].append(hist["upper_bound_count"] - bm["upper_bound_count"])
                    if hist["discoveries_per_allocated"] is not None and bm["discoveries_per_allocated"] is not None:
                        bucket["rate"].append(hist["discoveries_per_allocated"] - bm["discoveries_per_allocated"])
                    if hist["upper_bound_rate"] is not None and bm["upper_bound_rate"] is not None:
                        bucket["upper_rate"].append(hist["upper_bound_rate"] - bm["upper_bound_rate"])
        for row in paired_rows:
            if row["scenario_id"] != scenario["id"]:
                continue
            bucket = samples[(row["baseline"], row["budget_proposed"])]
            row["bootstrap_ci_count_low"] = percentile(bucket["count"], 0.025)
            row["bootstrap_ci_count_high"] = percentile(bucket["count"], 0.975)
            row["bootstrap_ci_rate_low"] = percentile(bucket["rate"], 0.025)
            row["bootstrap_ci_rate_high"] = percentile(bucket["rate"], 0.975)
            row["bootstrap_ci_upper_count_low"] = percentile(bucket["upper_count"], 0.025)
            row["bootstrap_ci_upper_count_high"] = percentile(bucket["upper_count"], 0.975)
            row["bootstrap_ci_upper_rate_low"] = percentile(bucket["upper_rate"], 0.025)
            row["bootstrap_ci_upper_rate_high"] = percentile(bucket["upper_rate"], 0.975)


def tie_robustness(scenarios: list[dict], rows: list[dict]) -> list[dict]:
    # One seeded task ordering per replicate, shared by every policy and scenario.
    tie_ranks = []
    for t in range(TIE_ORDERINGS):
        order = list(range(len(rows)))
        random.Random(TIE_SEED + t).shuffle(order)
        rank = [0] * len(rows)
        for pos, gidx in enumerate(order):
            rank[gidx] = pos
        tie_ranks.append(rank)
    output = []
    for scenario in scenarios:
        if not scenario["ties"]:
            continue
        evals = build_evals(rows, scenario)
        elig = [e for e in evals if e["eligible"]]
        budgets = sorted(scenario["budgets"])
        buckets = {(p, b): {"dis": [], "miss": [], "fp": []} for p in POLICIES for b in budgets}
        for rank in tie_ranks:
            for policy in POLICIES:
                ordered = sorted(elig, key=lambda e: (e["strata"][policy], rank[e["gidx"]]))
                prefix_dis = [0]
                prefix_miss = [0]
                prefix_fp = [0]
                for e in ordered:
                    prefix_dis.append(prefix_dis[-1] + (1 if e["disagree"] else 0))
                    prefix_miss.append(prefix_miss[-1] + (1 if e["missing_repeat"] else 0))
                    prefix_fp.append(prefix_fp[-1] + (1 if e["first_pass"] else 0))
                for budget in budgets:
                    k = min(budget, len(ordered))
                    bucket = buckets[(policy, budget)]
                    bucket["dis"].append(prefix_dis[k])
                    bucket["miss"].append(prefix_miss[k])
                    bucket["fp"].append(prefix_fp[k])
        for budget in budgets:
            for policy in POLICIES:
                bucket = buckets[(policy, budget)]
                output.append({
                    "scenario_id": scenario["id"], "pool": scenario["pool"],
                    "config": scenario["config"], "sensitivity": scenario["sensitivity"],
                    "budget_proposed": budget, "policy": policy,
                    "tie_orderings": TIE_ORDERINGS, "tie_seed": TIE_SEED,
                    "tie_mean_discoveries": sum(bucket["dis"]) / len(bucket["dis"]),
                    "tie_p025_discoveries": percentile([float(x) for x in bucket["dis"]], 0.025),
                    "tie_p975_discoveries": percentile([float(x) for x in bucket["dis"]], 0.975),
                    "tie_min_discoveries": min(bucket["dis"]),
                    "tie_max_discoveries": max(bucket["dis"]),
                    "tie_mean_missing": sum(bucket["miss"]) / len(bucket["miss"]),
                    "tie_mean_first_pass_selected": sum(bucket["fp"]) / len(bucket["fp"]),
                })
    return output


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


def split_rates(table: tuple[int, int, int, int]) -> dict:
    a, b, c, d = table
    p1 = a / (a + b) if a + b else None
    p0 = c / (c + d) if c + d else None
    rd = p1 - p0 if p1 is not None and p0 is not None else None
    return {"p1": p1, "p0": p0, "rd": rd}


def persistence_tables(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    rng = random.Random(BOOTSTRAP_SEED)
    primary_out = []
    complete_out = []
    for cfg in CONFIGS:
        for pool, (start, end) in POOLS.items():
            subset = rows[start:end]
            for mode, data in (("primary", subset), ("complete_case", [
                r for r in subset if not any(ch in "EX" for ch in r[cfg])
            ])):
                table = split_table(data, cfg)
                rates = split_rates(table)
                p1_samples, p0_samples, rd_samples = [], [], []
                n = len(data)
                for _ in range(BOOTSTRAP_RESAMPLES):
                    sample = [data[rng.randrange(n)] for _ in range(n)]
                    t = split_table(sample, cfg)
                    r = split_rates(t)
                    if r["p1"] is not None:
                        p1_samples.append(r["p1"])
                    if r["p0"] is not None:
                        p0_samples.append(r["p0"])
                    if r["rd"] is not None:
                        rd_samples.append(r["rd"])
                record = {
                    "config": cfg, "pool": pool, "mode": mode, "n": n,
                    "both": table[0], "first_only": table[1],
                    "second_only": table[2], "neither": table[3],
                    "mixed_first": table[0] + table[1],
                    "mixed_second": table[0] + table[2],
                    "p_second_given_first_mixed": rates["p1"],
                    "p_second_given_first_not": rates["p0"],
                    "risk_difference": rates["rd"],
                    "p1_ci_low": percentile(p1_samples, 0.025),
                    "p1_ci_high": percentile(p1_samples, 0.975),
                    "p0_ci_low": percentile(p0_samples, 0.025),
                    "p0_ci_high": percentile(p0_samples, 0.975),
                    "rd_ci_low": percentile(rd_samples, 0.025),
                    "rd_ci_high": percentile(rd_samples, 0.975),
                    "bootstrap_resamples": BOOTSTRAP_RESAMPLES,
                    "bootstrap_seed": BOOTSTRAP_SEED,
                }
                if mode == "primary":
                    primary_out.append(record)
                else:
                    complete_out.append(record)
                if cfg == "M0" and pool == "first100":
                    if mode == "primary":
                        assert table == (33, 13, 17, 37)
                    else:
                        assert n == 89 and table == (28, 11, 16, 34)
    return primary_out, complete_out


def stratified_risk(scenarios: list[dict], rows: list[dict]) -> list[dict]:
    out = []
    for scenario in scenarios:
        if not scenario["id"].startswith("GEN_") or scenario["sensitivity"] != "primary":
            continue
        evals = [e for e in build_evals(rows, scenario) if e["eligible"]]
        for first_filter in ("all", "P", "F"):
            subset = evals if first_filter == "all" else [e for e in evals if e["first_status"] == first_filter]
            mixed_evals = [e for e in subset if e["hist_mixed"]]
            not_evals = [e for e in subset if not e["hist_mixed"]]
            dm = sum(1 for e in mixed_evals if e["disagree"])
            dn = sum(1 for e in not_evals if e["disagree"])
            rm = dm / len(mixed_evals) if mixed_evals else None
            rn = dn / len(not_evals) if not_evals else None
            out.append({
                "scenario_id": scenario["id"], "config": scenario["config"],
                "pool": scenario["pool"], "first_status": first_filter,
                "n_hist_mixed": len(mixed_evals), "n_not_mixed": len(not_evals),
                "disagreements_hist_mixed": dm, "disagreements_not_mixed": dn,
                "rate_hist_mixed": rm, "rate_not_mixed": rn,
                "risk_difference": (rm - rn) if rm is not None and rn is not None else None,
            })
    return out


def selection_bias_table(rows: list[dict]) -> list[dict]:
    """Compare the 345 baseline-success tasks with the 155 excluded full-suite tasks."""
    observed_ids = {r["task"] for r in rows}
    full_ids = None
    grades: dict[str, dict[str, list[str]]] = {cfg: {} for cfg in CONFIGS}
    for cfg in CONFIGS:
        for run_idx in range(10):
            payload = json.loads((BYRUN_DIR / f"{cfg}_{run_idx}.json").read_text(encoding="utf-8"))
            ids = payload["ids"]
            if full_ids is None:
                full_ids = ids
            else:
                assert full_ids == ids
            mapping = {}
            for grade, key in (("P", "y"), ("F", "n"), ("E", "empty"), ("X", "err")):
                for task in payload[key]:
                    mapping[task] = grade
            for task in ids:
                grades[cfg].setdefault(task, []).append(mapping[task])
    assert full_ids is not None and len(full_ids) == 500
    excluded_ids = [task for task in full_ids if task not in observed_ids]
    assert len(excluded_ids) == 155
    for row in rows:
        for cfg in CONFIGS:
            assert "".join(grades[cfg][row["task"]]) == row[cfg]

    sets = [
        ("frozen100", [r["task"] for r in rows[:100]]),
        ("other245", [r["task"] for r in rows[100:]]),
        ("included345", [r["task"] for r in rows]),
        ("excluded155", excluded_ids),
        ("full500", full_ids),
    ]
    output = []
    for cfg in CONFIGS:
        for name, ids in sets:
            matrix = {task: "".join(grades[cfg][task]) for task in ids}
            counts = Counter(ch for task in ids for ch in matrix[task])
            first_mixed = sum(mixed(matrix[t][:5]) for t in ids)
            second_mixed = sum(mixed(matrix[t][5:]) for t in ids)
            all_mixed = sum(mixed(matrix[t]) for t in ids)
            elig = sum(matrix[t][5] != "X" for t in ids)
            disagree_56 = sum(
                matrix[t][5] != "X" and matrix[t][6] != "X"
                and ((matrix[t][5] == "P") != (matrix[t][6] == "P"))
                for t in ids
            )
            first_fail_5 = sum(matrix[t][5] in "FE" for t in ids)
            hist_mixed = sum(mixed(matrix[t][:5]) for t in ids)
            output.append({
                "config": cfg, "subset": name, "n": len(ids),
                "P": counts.get("P", 0), "F": counts.get("F", 0),
                "E": counts.get("E", 0), "X": counts.get("X", 0),
                "mixed_first5": first_mixed, "mixed_second5": second_mixed,
                "mixed_all10": all_mixed,
                "hist_mixed_runs0_4": hist_mixed,
                "run5_eligible": elig, "run5_failures": first_fail_5,
                "run5_6_disagreements": disagree_56,
                "run5_6_disagreement_rate_eligible": (
                    disagree_56 / elig if elig else None
                ),
            })
    return output


def counterexamples(scenarios: list[dict], rows: list[dict]) -> tuple[list[dict], list[dict]]:
    main = next(s for s in scenarios if s["id"] == "GEN_M0_first100")
    evals = [e for e in build_evals(rows, main) if e["eligible"]]
    budget = 20
    probs = {}
    for policy in POLICIES:
        groups: dict[int, list[dict]] = defaultdict(list)
        for e in evals:
            groups[e["strata"][policy]].append(e)
        rem = min(budget, len(evals))
        pmap = {}
        for stratum in sorted(groups):
            items = groups[stratum]
            if rem <= 0:
                p = 0.0
            elif rem >= len(items):
                p = 1.0
                rem -= len(items)
            else:
                p = rem / len(items)
                rem = 0.0
            for e in items:
                pmap[e["task"]] = p
        probs[policy] = pmap
    detailed = []
    for e in evals:
        if not e["disagree"]:
            continue
        detailed.append({
            "task": e["task"], "grades_M0": e["grades"],
            "first_grade_run5": e["first_grade"], "repeat_grade_run6": e["repeat_grade"],
            "hist_mixed": e["hist_mixed"], "recent_stratum": e["strata"]["recent_pair"],
            "prob_historical_mixing": probs["historical_mixing"][e["task"]],
            "prob_first_result": probs["first_result"][e["task"]],
            "prob_recent_pair": probs["recent_pair"][e["task"]],
            "prob_uniform": probs["uniform"][e["task"]],
            "missed_by_history_selected_by_first": (
                probs["historical_mixing"][e["task"]] == 0 and probs["first_result"][e["task"]] > 0
            ),
            "missed_by_history_selected_by_recent": (
                probs["historical_mixing"][e["task"]] == 0 and probs["recent_pair"][e["task"]] > 0
            ),
            "missed_by_history_selected_by_uniform": (
                probs["historical_mixing"][e["task"]] == 0 and probs["uniform"][e["task"]] > 0
            ),
        })
    detailed.sort(key=lambda x: (-x["prob_first_result"], x["task"]))
    summary = []
    for scenario in scenarios:
        if scenario["sensitivity"] != "primary" or scenario["first_run"] != 5:
            continue
        ev = [e for e in build_evals(rows, scenario) if e["eligible"]]
        b = scenario["budgets"][1]
        pmaps = {}
        for policy in POLICIES:
            groups = defaultdict(list)
            for e in ev:
                groups[e["strata"][policy]].append(e)
            rem = min(b, len(ev))
            pm = {}
            for stratum in sorted(groups):
                items = groups[stratum]
                if rem <= 0:
                    p = 0.0
                elif rem >= len(items):
                    p = 1.0
                    rem -= len(items)
                else:
                    p = rem / len(items)
                    rem = 0.0
                for e in items:
                    pm[e["task"]] = p
            pmaps[policy] = pm
        disagree = [e for e in ev if e["disagree"]]
        row = {
            "scenario_id": scenario["id"], "pool": scenario["pool"],
            "config": scenario["config"], "eligible": len(ev),
            "budget_20pct": b, "observed_disagreements": len(disagree),
        }
        for base in BASELINES:
            row[f"history_missed_selected_by_{base}"] = sum(
                1 for e in disagree
                if pmaps["historical_mixing"][e["task"]] == 0 and pmaps[base][e["task"]] > 0
            )
            row[f"history_selected_missed_by_{base}"] = sum(
                1 for e in disagree
                if pmaps["historical_mixing"][e["task"]] > 0 and pmaps[base][e["task"]] == 0
            )
        summary.append(row)
    return detailed, summary


def main() -> None:
    check_inputs()
    OUT.mkdir(parents=True, exist_ok=True)
    rows = read_rows()
    checks = reproduction_checks(rows)
    write_json(OUT / "reproduction_checks.json", checks)

    scenarios = scenario_definitions()
    comparison_rows, paired_rows = add_point_rows(scenarios, rows)
    bootstrap_intervals(scenarios, rows, paired_rows)
    tie_rows = tie_robustness(scenarios, rows)
    persistence_primary, persistence_complete = persistence_tables(rows)
    risk_rows = stratified_risk(scenarios, rows)
    bias_rows = selection_bias_table(rows)
    detailed_counter, summary_counter = counterexamples(scenarios, rows)

    write_csv(OUT / "policy_comparison.csv", comparison_rows)
    write_csv(OUT / "paired_differences.csv", paired_rows)
    write_csv(OUT / "tie_sensitivity.csv", tie_rows)
    write_csv(OUT / "persistence_primary.csv", persistence_primary)
    write_csv(OUT / "persistence_complete_case.csv", persistence_complete)
    write_csv(OUT / "stratified_risk.csv", risk_rows)
    write_csv(OUT / "selection_bias.csv", bias_rows)
    write_csv(OUT / "counterexamples_primary.csv", detailed_counter)
    write_csv(OUT / "counterexample_summary.csv", summary_counter)

    # Compact decision-oriented key facts.
    main_rows = [r for r in comparison_rows if r["scenario_id"] == "GEN_M0_first100"]
    primary = {r["policy"]: r for r in main_rows if r["budget_proposed"] == PRIMARY_BUDGET}
    primary_diff = [
        r for r in paired_rows
        if r["scenario_id"] == "GEN_M0_first100" and r["budget_proposed"] == PRIMARY_BUDGET
    ]
    config20 = []
    for cfg in CONFIGS:
        sid = f"GEN_{cfg}_first100"
        diffs = [
            r for r in paired_rows
            if r["scenario_id"] == sid and r["budget_proposed"] == PRIMARY_BUDGET
        ]
        config20.append({
            "config": cfg,
            "diffs": {r["baseline"]: r["diff_count"] for r in diffs},
            "history_discoveries": next(
                r["discoveries"] for r in comparison_rows
                if r["scenario_id"] == sid and r["budget_proposed"] == PRIMARY_BUDGET
                and r["policy"] == "historical_mixing"
            ),
        })
    summary = {
        "primary_scenario": "GEN_M0_first100",
        "primary_budget": PRIMARY_BUDGET,
        "primary_policy_metrics": primary,
        "primary_paired_differences": primary_diff,
        "first100_budget20_config_diffs": config20,
        "counts": {
            "policy_comparison_rows": len(comparison_rows),
            "paired_difference_rows": len(paired_rows),
            "tie_rows": len(tie_rows),
            "persistence_primary_rows": len(persistence_primary),
            "persistence_complete_rows": len(persistence_complete),
            "stratified_risk_rows": len(risk_rows),
            "selection_bias_rows": len(bias_rows),
            "counterexample_disagreement_tasks": len(detailed_counter),
            "counterexample_summary_rows": len(summary_counter),
        },
        "seeds": {
            "bootstrap_seed": BOOTSTRAP_SEED,
            "bootstrap_resamples": BOOTSTRAP_RESAMPLES,
            "tie_seed": TIE_SEED,
            "tie_orderings": TIE_ORDERINGS,
        },
    }
    write_json(OUT / "decision_summary.json", summary)
    print(json.dumps(summary["counts"], indent=2))
    print("Analysis results written to", OUT)


if __name__ == "__main__":
    main()
