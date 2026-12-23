#!/usr/bin/env python3
"""Generate deterministic accessible SVG figures from recorded December 23 results.

Python 3.10+, standard library only. Reads machine-readable result tables and
the supplied historical replay summary; writes SVG files under research/figures.
No timestamps, random ids or external resources are used.
"""
from __future__ import annotations

import csv
import html
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "work" / "2026-12-23" / "results"
REPLAY_SUMMARY = ROOT / "work" / "2026-12-23" / "reproduction" / "replay" / "summary.csv"
OUT = Path(__file__).resolve().parent / "figures"

BLUE = "#1f4e79"
ORANGE = "#c55a11"
GREEN = "#2e7d32"
GRAY = "#6b7280"
LIGHT = "#d1d5db"
TEXT = "#111827"
MUTED = "#4b5563"


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def open_svg(width: int, height: int, title: str, desc: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">\n'
        f'<title id="title">{esc(title)}</title>\n<desc id="desc">{esc(desc)}</desc>\n'
        f'<rect width="{width}" height="{height}" fill="#ffffff"/>\n'
        '<style>text{font-family:Arial,Helvetica,sans-serif;fill:' + TEXT + '}</style>\n'
    )


def text(x: float, y: float, value: object, size: int = 14, weight: str = "normal",
         anchor: str = "start", fill: str = TEXT) -> str:
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" '
        f'text-anchor="{anchor}" fill="{fill}">{esc(value)}</text>\n'
    )


def rect(x: float, y: float, w: float, h: float, fill: str, rx: float = 0) -> str:
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}" rx="{rx}"/>\n'


def line(x1: float, y1: float, x2: float, y2: float, stroke: str = LIGHT,
         width: float = 1, dash: str = "") -> str:
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
        f'stroke="{stroke}" stroke-width="{width}"{extra}/>\n'
    )


def polyline(points: list[tuple[float, float]], stroke: str, width: float = 2.5) -> str:
    coords = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    return f'<polyline points="{coords}" fill="none" stroke="{stroke}" stroke-width="{width}"/>\n'


def circle(x: float, y: float, r: float, fill: str) -> str:
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{fill}"/>\n'


def read_rows(name: str) -> list[dict]:
    with (RESULTS / name).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def policy_row(rows: list[dict], scenario: str, budget: int, policy: str) -> dict:
    for row in rows:
        if (row["scenario_id"] == scenario and int(row["budget_proposed"]) == budget
                and row["policy"] == policy):
            return row
    raise KeyError((scenario, budget, policy))


def persistence_row(rows: list[dict], config: str, pool: str = "first100") -> dict:
    for row in rows:
        if row["config"] == config and row["pool"] == pool:
            return row
    raise KeyError((config, pool))


def fig1() -> str:
    with REPLAY_SUMMARY.open(newline="", encoding="utf-8") as handle:
        replay = list(csv.DictReader(handle))
    row = next(r for r in replay
               if r["group"] == "dated" and int(r["n"]) == 100 and r["policy"] == "history")
    losses, hits, novel, novel_hits = (int(row[k]) for k in ("losses", "hits", "novel", "novel_hits"))
    missed = losses - hits
    novel_missed = novel - novel_hits
    w, h = 920, 440
    parts = [open_svg(
        w, h,
        "Historical replay coverage versus missed pass-to-fail observations",
        f"Across eight dated comparisons there were {losses} pass-to-fail observations on baseline "
        f"successes. The frozen 100 surfaced {hits} and missed {missed}. Of {novel} losses on "
        f"previously stable tasks, {novel_hits} were surfaced and {novel_missed} were missed.")]
    parts.append(text(30, 36, "Historical replay: 202 of 300 loss events surfaced in the frozen 100", 20, "bold"))
    parts.append(text(30, 60, "Dated SWE-bench Verified comparisons (n=100 selection, 8 targets); observed pass-to-fail events, not confirmed defects.", 13, fill=MUTED))
    left, right = 300, 880
    bar_h = 54
    # Panel 1
    parts.append(text(30, 108, "All loss events on baseline successes", 15, "bold"))
    y1 = 128
    total = losses
    frac = hits / total
    split = left + (right - left) * frac
    parts.append(rect(left, y1, right - left, bar_h, LIGHT))
    parts.append(rect(left, y1, split - left, bar_h, BLUE))
    parts.append(text(left + 8, y1 + 32, f"Surfaced {hits} ({frac*100:.1f}%)", 14, "bold", fill="#ffffff"))
    parts.append(text(right - 8, y1 + 32, f"Missed {missed}", 14, "bold", anchor="end", fill=TEXT))
    parts.append(text(left, y1 + bar_h + 22, f"n = {total} observed loss events", 12, fill=MUTED))
    # Panel 2
    parts.append(text(30, 250, "Losses on previously stable tasks", 15, "bold"))
    y2 = 270
    parts.append(rect(left, y2, right - left, bar_h, LIGHT))
    if novel_hits:
        frac2 = novel_hits / novel
        parts.append(rect(left, y2, (right - left) * frac2, bar_h, BLUE))
        parts.append(text(left + 8, y2 + 32, f"Surfaced {novel_hits}", 14, "bold", fill="#ffffff"))
    else:
        parts.append(text(left + 10, y2 + 32, "Surfaced 0", 14, "bold", fill=BLUE))
    parts.append(text(right - 8, y2 + 32, f"Missed {novel_missed} of {novel}", 14, "bold", anchor="end"))
    parts.append(text(left, y2 + bar_h + 22, "Previously stable = no observed failure in the designated history", 12, fill=MUTED))
    parts.append(text(30, 395, "Source: work/2026-12-23/reproduction/replay/summary.csv (dated, n=100, history).", 12, fill=MUTED))
    parts.append(text(30, 418, "A missed event is outside the selected 100; it does not establish that the event was a real regression.", 12, fill=MUTED))
    parts.append("</svg>\n")
    return "".join(parts)


def fig2() -> str:
    w, h = 960, 500
    parts = [open_svg(
        w, h,
        "Unchanged-agent outcome disagreement rates",
        "On the frozen 100, pairs of repeated Devstral-2 temperature-zero runs disagree 23.69 to 24.60 percent. "
        "The zero-versus-default setting comparison is 24.44 percent. On the other 245 baseline successes the "
        "rates are 8.41 and 9.02 percent.")]
    parts.append(text(30, 36, "Unchanged-agent noise control: about one in four frozen-set task pairs disagree", 20, "bold"))
    parts.append(text(30, 60, "Pairs omit evaluation errors (X). E counts as unsuccessful; M0 vs M6 changes a setting, not a version.", 13, fill=MUTED))
    # Left panel: frozen 100
    panels = [
        ("Frozen 100", 70, [
            ("Runs 0-4", 236, 996, BLUE),
            ("Runs 5-9", 246, 1000, BLUE),
            ("All ten runs", 1086, 4491, BLUE),
            ("M0 vs M6, all ten", 2442, 9990, ORANGE),
        ]),
        ("Other 245", 520, [
            ("Runs 0-4", 206, 2450, GRAY),
            ("All ten runs", 994, 11025, GRAY),
        ]),
    ]
    axis_top, axis_bottom = 120, 420
    for title, x0, items in panels:
        parts.append(text(x0, axis_top - 23, title, 15, "bold"))
        plot_w = 350
        # grid 0..30%
        for pct in (0, 10, 20, 30):
            x = x0 + plot_w * pct / 30
            parts.append(line(x, axis_top, x, axis_bottom, LIGHT, 1))
            parts.append(text(x, axis_bottom + 18, f"{pct}%", 11, anchor="middle", fill=MUTED))
        bar_h = 42
        for i, (label, flips, total, color) in enumerate(items):
            y = axis_top + 14 + i * 68
            rate = flips / total
            bw = plot_w * rate / 30
            parts.append(text(x0, y + 14, label, 12))
            parts.append(rect(x0, y + 22, plot_w, bar_h, "#f3f4f6"))
            parts.append(rect(x0, y + 22, bw, bar_h, color))
            parts.append(text(x0 + bw + 6, y + 30 + bar_h / 2, f"{flips:,}/{total:,}  {rate*100:.2f}%", 12, "bold"))
    parts.append(text(70, 470, "Source: work/2026-12-23/results/reproduction_checks.json and data/observations.csv.", 12, fill=MUTED))
    parts.append(text(70, 489, "Pairs share tasks and runs and are not independent trials. E-only sensitivity is in REPRODUCTION.md.", 12, fill=MUTED))
    parts.append("</svg>\n")
    return "".join(parts)


def fig3() -> str:
    primary = read_rows("persistence_primary.csv")
    complete = read_rows("persistence_complete_case.csv")
    configs = [("M0", "M0 primary"), ("M0", "M0 complete-case"), ("M6", "M6"), ("Q0", "Q0"), ("Q6", "Q6"), ("D0", "D0"), ("D6", "D6")]
    rows = []
    for cfg, label in configs:
        source = complete if label.endswith("complete-case") else primary
        row = persistence_row(source, cfg)
        rows.append((label, row))
    w, h = 940, 560
    parts = [open_svg(
        w, h,
        "Persistence of task-level outcome instability between two five-run blocks",
        "Frozen 100. For each configuration label, the bar pair shows the percentage of tasks mixed in runs 5-9 "
        "among tasks mixed in runs 0-4, and among tasks not mixed in runs 0-4. Mixed means at least one P and "
        "at least one F or E.")]
    parts.append(text(30, 36, "Instability persists: mixed tasks were mixed again in the next five runs", 20, "bold"))
    parts.append(text(30, 60, "Frozen 100; two blocks of five runs. Mixed = at least one P and at least one F/E among observed grades.", 13, fill=MUTED))
    x0, plot_w = 255, 500
    top = 100
    step = 58
    # 0..100% grid
    for pct in (0, 25, 50, 75, 100):
        x = x0 + plot_w * pct / 100
        parts.append(line(x, top - 8, x, top + step * len(rows) - 8, LIGHT, 1))
        parts.append(text(x, top + step * len(rows) + 10, f"{pct}%", 11, anchor="middle", fill=MUTED))
    # legend
    parts.append(rect(650, 72, 12, 12, ORANGE))
    parts.append(text(668, 83, "Mixed in runs 0-4", 12))
    parts.append(rect(650, 92, 12, 12, BLUE))
    parts.append(text(668, 103, "Not mixed in runs 0-4", 12))
    for i, (label, row) in enumerate(rows):
        y = top + i * step
        p1 = float(row["p_second_given_first_mixed"])
        p0 = float(row["p_second_given_first_not"])
        rd = float(row["risk_difference"]) * 100
        n1 = int(row["mixed_first"])
        n0 = int(row["n"]) - n1
        b1 = int(row["both"])
        b0 = int(row["second_only"])
        parts.append(text(x0 - 12, y + 20, label, 13, "bold" if label.startswith("M0") else "normal", anchor="end"))
        parts.append(rect(x0, y + 4, plot_w * p1, 16, ORANGE))
        parts.append(text(x0 + plot_w * p1 + 6, y + 17, f"{b1}/{n1}  {p1*100:.1f}%", 12))
        parts.append(rect(x0, y + 24, plot_w * p0, 16, BLUE))
        parts.append(text(x0 + plot_w * p0 + 6, y + 37, f"{b0}/{n0}  {p0*100:.1f}%", 12))
        parts.append(text(850, y + 20, f"RD +{rd:.1f} pp", 12, "bold", fill=MUTED))
    parts.append(text(30, 520, "Source: work/2026-12-23/results/persistence_primary.csv and persistence_complete_case.csv.", 12, fill=MUTED))
    parts.append(text(30, 541, "Complete-case excludes tasks with any E or X across the ten cells. Both blocks were inspected; not a prospective holdout.", 12, fill=MUTED))
    parts.append("</svg>\n")
    return "".join(parts)


def fig4() -> str:
    rows = read_rows("policy_comparison.csv")
    policies = [
        ("historical_mixing", "Historical mixing", BLUE),
        ("first_result", "First-result failure", ORANGE),
        ("recent_pair", "Recent pair (runs 3-4)", GREEN),
        ("uniform", "Uniform", GRAY),
    ]
    w, h = 980, 520
    parts = [open_svg(
        w, h,
        "Equal-budget repeat allocation on M0 frozen 100",
        "At budget 20 expected disagreements are 7.83 for historical mixing, 6.67 for first-result, "
        "6.96 for recent pair and 5.00 for uniform out of 25 observed in the pool. The line panel shows "
        "budgets 10, 20 and 40.")]
    parts.append(text(30, 36, "Equal-budget repeat allocation on M0 frozen 100 (primary budget = 20)", 20, "bold"))
    parts.append(text(30, 60, "Expected observed disagreements between runs 5 and 6; exact expectations within tie strata.", 13, fill=MUTED))
    # Left bars
    x0 = 190
    plot_w = 360
    top = 105
    maxv = 10.0
    for v in (0, 2, 4, 6, 8, 10):
        x = x0 + plot_w * v / maxv
        parts.append(line(x, top - 8, x, top + 4 * 58 - 8, LIGHT, 1))
        parts.append(text(x, top + 4 * 58 + 12, str(v), 11, anchor="middle", fill=MUTED))
    for i, (key, label, color) in enumerate(policies):
        row = policy_row(rows, "GEN_M0_first100", 20, key)
        val = float(row["discoveries"])
        rate = float(row["discoveries_per_allocated"]) * 100
        y = top + i * 58
        parts.append(text(x0 - 12, y + 20, label, 13, anchor="end"))
        parts.append(rect(x0, y + 4, plot_w * val / maxv, 26, color))
        parts.append(text(x0 + plot_w * val / maxv + 7, y + 22, f"{val:.2f}  ({rate:.1f}% yield)", 13, "bold"))
    parts.append(text(x0, top - 22, "Disagreements found at budget 20 (pool has 25)", 14, "bold"))
    # Right lines
    lx0, lplot = 650, 280
    ly_top, ly_bottom = 115, 350
    budgets = [10, 20, 40]
    maxy = 18.0
    for v in (0, 6, 12, 18):
        y = ly_bottom - (ly_bottom - ly_top) * v / maxy
        parts.append(line(lx0, y, lx0 + lplot, y, LIGHT, 1))
        parts.append(text(lx0 - 8, y + 4, str(v), 11, anchor="end", fill=MUTED))
    bx = {b: lx0 + lplot * (i / 2) for i, b in enumerate(budgets)}
    for b in budgets:
        parts.append(text(bx[b], ly_bottom + 20, str(b), 11, anchor="middle", fill=MUTED))
    parts.append(text(lx0 + lplot / 2, ly_bottom + 40, "Allocated repeats", 12, anchor="middle", fill=MUTED))
    parts.append(text(lx0, ly_top - 22, "Budget sweep: expected discoveries", 14, "bold"))
    for i, (key, label, color) in enumerate(policies):
        pts = []
        for b in budgets:
            val = float(policy_row(rows, "GEN_M0_first100", b, key)["discoveries"])
            pts.append((bx[b], ly_bottom - (ly_bottom - ly_top) * val / maxy))
        parts.append(polyline(pts, color, 2.5))
        for px, py in pts:
            parts.append(circle(px, py, 4, color))
        parts.append(text(lx0, 390 + i * 20, "— " + label, 12, fill=color))
    parts.append(text(30, 474, "Source: work/2026-12-23/results/policy_comparison.csv (GEN_M0_first100).", 12, fill=MUTED))
    parts.append(text(30, 495, "Historical mixing uses five prior runs whose cost is excluded; recent pair uses two; first-result uses the given run 5.", 12, fill=MUTED))
    parts.append("</svg>\n")
    return "".join(parts)


def fig5() -> str:
    rows = read_rows("paired_differences.csv")
    primary = {
        r["baseline"]: r for r in rows
        if r["scenario_id"] == "GEN_M0_first100" and int(r["budget_proposed"]) == 20
    }
    labels = [("first_result", "vs First-result"), ("recent_pair", "vs Recent pair"), ("uniform", "vs Uniform")]
    w, h = 920, 420
    parts = [open_svg(
        w, h,
        "Primary paired differences with descriptive bootstrap intervals",
        "On M0 frozen 100 at budget 20, historical mixing minus first-result is plus 1.16 with interval "
        "minus 1.64 to 3.89; minus recent pair is plus 0.87 with interval minus 1.82 to 3.91; minus uniform is "
        "plus 2.83 with interval 0.97 to 4.93.")]
    parts.append(text(30, 36, "Primary paired differences: historical mixing minus simpler rules", 20, "bold"))
    parts.append(text(30, 60, "M0 frozen 100, budget 20; count difference, descriptive 95% paired-bootstrap interval (2,000 resamples).", 13, fill=MUTED))
    x0, plot_w = 220, 620
    xmin, xmax = -3.0, 6.0
    def sx(v: float) -> float:
        return x0 + (v - xmin) / (xmax - xmin) * plot_w
    top = 110
    step = 80
    for tick in (-3, -2, -1, 0, 1, 2, 3, 4, 5, 6):
        x = sx(tick)
        parts.append(line(x, top - 10, x, top + step * 3 - 10, LIGHT, 1))
        parts.append(text(x, top + step * 3 + 16, f"{tick:+d}" if tick else "0", 11, anchor="middle", fill=MUTED))
    parts.append(line(sx(0), top - 20, sx(0), top + step * 3 - 10, TEXT, 1.5, "5 4"))
    parts.append(text(x0 + plot_w / 2, top + step * 3 + 42, "Count difference (historical minus comparator)", 12, anchor="middle", fill=MUTED))
    for i, (key, label) in enumerate(labels):
        r = primary[key]
        diff = float(r["diff_count"])
        lo = float(r["bootstrap_ci_count_low"])
        hi = float(r["bootstrap_ci_count_high"])
        y = top + i * step + 28
        parts.append(text(x0 - 14, y + 5, label, 13, anchor="end"))
        parts.append(line(sx(lo), y, sx(hi), y, BLUE, 3))
        parts.append(line(sx(lo), y - 7, sx(lo), y + 7, BLUE, 2))
        parts.append(line(sx(hi), y - 7, sx(hi), y + 7, BLUE, 2))
        parts.append(circle(sx(diff), y, 6, BLUE))
        parts.append(text(sx(hi) + 10, y + 5, f"{diff:+.2f}  [{lo:+.2f}, {hi:+.2f}]", 12, "bold"))
    parts.append(text(30, 370, "Source: work/2026-12-23/results/paired_differences.csv (GEN_M0_first100, budget 20).", 12, fill=MUTED))
    parts.append(text(30, 391, "Intervals are descriptive and uncorrected for multiple comparisons; they describe sampling variability of these task records.", 12, fill=MUTED))
    parts.append("</svg>\n")
    return "".join(parts)


def fig6() -> str:
    rows = read_rows("policy_comparison.csv")
    cases = [
        ("M6, all 345, budget 69", "GEN_M6_all345", 69, "first_result", "First-result"),
        ("M6, other 245, budget 49", "GEN_M6_other245", 49, "first_result", "First-result"),
        ("D0, other 245, budget 49", "GEN_D0_other245", 49, "recent_pair", "Recent pair"),
        ("D0, all 345, budget 69", "GEN_D0_all345", 69, "recent_pair", "Recent pair"),
        ("D6, frozen 100, budget 20", "GEN_D6_first100", 20, "recent_pair", "Recent pair"),
        ("Runs 7/8, frozen 100, budget 20", "M0_first100_runs78", 20, "recent_pair", "Recent pair"),
    ]
    w, h = 1000, 580
    parts = [open_svg(
        w, h,
        "Configuration-specific reversals where a simpler rule beats historical mixing",
        "Six equal-budget comparisons show a simpler policy finding more expected disagreements than "
        "historical mixing: M6 all 345 and other 245 first-result; D0 other 245 and all 345 recent pair; "
        "D6 frozen 100 recent pair; runs 7/8 frozen 100 recent pair.")]
    parts.append(text(30, 36, "Configuration-specific reversals: historical mixing does not consistently win", 20, "bold"))
    parts.append(text(30, 60, "Expected disagreements at equal budget; selected cases where the named simpler policy is higher.", 13, fill=MUTED))
    x0, plot_w = 380, 380
    top = 100
    step = 72
    maxv = 30.0
    for tick in (0, 10, 20, 30):
        x = x0 + plot_w * tick / maxv
        parts.append(line(x, top - 10, x, top + step * len(cases) - 10, LIGHT, 1))
        parts.append(text(x, top + step * len(cases) + 10, str(tick), 11, anchor="middle", fill=MUTED))
    parts.append(rect(620, 74, 12, 12, BLUE))
    parts.append(text(638, 85, "Historical mixing", 12))
    parts.append(rect(760, 74, 12, 12, ORANGE))
    parts.append(text(778, 85, "Named simpler policy", 12))
    for i, (label, scenario, budget, policy, comparator) in enumerate(cases):
        y = top + i * step
        hist = float(policy_row(rows, scenario, budget, "historical_mixing")["discoveries"])
        base = float(policy_row(rows, scenario, budget, policy)["discoveries"])
        parts.append(text(x0 - 12, y + 14, label, 12, anchor="end"))
        parts.append(rect(x0, y, plot_w * hist / maxv, 17, BLUE))
        parts.append(text(x0 + plot_w * hist / maxv + 6, y + 13, f"{hist:.2f} historical", 11, "bold"))
        parts.append(rect(x0, y + 21, plot_w * base / maxv, 17, ORANGE))
        parts.append(text(x0 + plot_w * base / maxv + 6, y + 34, f"{base:.2f} {comparator}", 11, "bold"))
        parts.append(text(985, y + 27, f"+{base-hist:.2f}", 12, "bold", anchor="end", fill=ORANGE))
    parts.append(text(30, 536, "Source: work/2026-12-23/results/policy_comparison.csv; runs 7/8 uses history 0-4, first 7, repeat 8.", 12, fill=MUTED))
    parts.append(text(30, 557, "Configuration labels are source-directory labels, not controlled temperature claims. Pools share tasks and are not independent.", 12, fill=MUTED))
    parts.append("</svg>\n")
    return "".join(parts)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    outputs = {
        "fig1_historical_coverage.svg": fig1(),
        "fig2_noise_control.svg": fig2(),
        "fig3_persistence.svg": fig3(),
        "fig4_equal_budget.svg": fig4(),
        "fig5_paired_intervals.svg": fig5(),
        "fig6_reversals.svg": fig6(),
    }
    for name, content in outputs.items():
        (OUT / name).write_text(content, encoding="utf-8")
    print(f"Wrote {len(outputs)} figures to {OUT}")


if __name__ == "__main__":
    main()
