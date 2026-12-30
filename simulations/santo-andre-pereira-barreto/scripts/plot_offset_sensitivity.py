#!/usr/bin/env python3
"""Draw docs/figures/offset-sensitivity.svg from the committed CSV files. No extra packages needed."""
from __future__ import annotations

import csv
import statistics
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "figures" / "offset-sensitivity.svg"
SEEDS = {str(s) for s in range(42, 47)}
GRAY, BLUE, ORANGE, INK, MUTED, GRID = "#9a9a9a", "#257de0", "#f47230", "#191919", "#666666", "#e3e3e3"
LEFT, RIGHT, WIDTH, HEIGHT = 40, 760, 800, 560
# metric, heading, axis start, axis end, tick step, dot bin width
PANELS = [
    ("person_hours_lost", "Person-hours lost: the green wave beats 38 of the 40 random plans", 350, 600, 50, 4),
    ("cross_max_queue_veh", "Longest side-street queue, in vehicles: the green wave is about average", 30, 40, 2, 1 / 3),
]


def plan_means(metric: str) -> tuple[list[float], float, float]:
    """Return the 40 random-plan means, then EXP-00 and EXP-02, all over seeds 42..46."""
    plans = defaultdict(list)
    with (ROOT / "results" / "offset_sensitivity_runs.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            plans[r["plan_id"]].append(float(r[metric]))
    named = defaultdict(list)
    with (ROOT / "results" / "runs.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["seed"] in SEEDS:
                named[r["exp_id"]].append(float(r[metric]))
    return [statistics.mean(v) for v in plans.values()], statistics.mean(named["EXP-00"]), statistics.mean(named["EXP-02"])


def text(x: float, y: float, s: str, size: int = 13, fill: str = INK, anchor: str = "start", weight: int = 400) -> str:
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>'


def panel(top: int, metric: str, heading: str, lo: float, hi: float, step: float, width: float) -> list[str]:
    values, together, wave = plan_means(metric)
    base = top + 165

    def x(v: float) -> float:
        return LEFT + (v - lo) / (hi - lo) * (RIGHT - LEFT)

    out = [text(LEFT, top, heading, 15, weight=600)]
    tick = lo
    while tick <= hi:
        out.append(f'<line x1="{x(tick):.1f}" x2="{x(tick):.1f}" y1="{top + 50}" y2="{base}" stroke="{GRID}"/>')
        out.append(text(x(tick), base + 18, f"{tick:g}", 12, MUTED, "middle"))
        tick += step
    out.append(f'<line x1="{LEFT}" x2="{RIGHT}" y1="{base}" y2="{base}" stroke="{MUTED}"/>')
    stacks: dict[int, int] = defaultdict(int)
    for v in sorted(values):
        b = int((v - lo) / width)
        out.append(f'<circle cx="{x(lo + (b + 0.5) * width):.1f}" cy="{base - 9 - stacks[b] * 13}" r="5.5" fill="{GRAY}"/>')
        stacks[b] += 1
    for v, color, label in ((wave, BLUE, "Green wave"), (together, ORANGE, "All start together")):
        out.append(f'<line x1="{x(v):.1f}" x2="{x(v):.1f}" y1="{top + 40}" y2="{base}" stroke="{color}" stroke-width="2.5"/>')
        out.append(text(x(v), top + 32, f"{label}: {v:.1f}", 13, INK, "middle" if x(v) > LEFT + 80 else "start", 600))
    return out


def main() -> None:
    body = [
        text(LEFT, 34, "Green wave against 40 random signal offset plans", 19, weight=700),
        text(LEFT, 56, "Each gray dot is one random plan, averaged over 5 traffic seeds and grouped with its nearest neighbors. Lower is better.", 12, MUTED),
    ]
    for i, spec in enumerate(PANELS):
        body += panel(100 + i * 225, *spec)
    body.append(text(LEFT, HEIGHT - 18, "Uncalibrated simulation of Avenida Pereira Barreto, seeds 42 to 46. Random offsets are not the city's real offsets.", 12, MUTED))
    OUT.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" '
        'font-family="system-ui, -apple-system, Segoe UI, Helvetica, Arial, sans-serif" role="img" '
        'aria-label="Dot plots comparing the green wave with 40 random signal offset plans">\n'
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="#ffffff"/>\n' + "\n".join(body) + "\n</svg>\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
