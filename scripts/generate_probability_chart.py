#!/usr/bin/env python3
"""Generate the dated title probability chart used by the carousel."""
import csv
from pathlib import Path

import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
with (ROOT / "outputs" / "knockout_probabilities.csv").open() as handle:
    rows = list(csv.DictReader(handle))

teams = [row["team"] for row in reversed(rows)]
values = [float(row["champion_pct"]) for row in reversed(rows)]

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12})
fig, ax = plt.subplots(figsize=(9, 6.5), facecolor="#FAF8F3")
ax.set_facecolor("#FAF8F3")
colors = ["#F05A28" if team in {"Argentina", "Spain", "France", "England"} else "#5B5A55" for team in teams]
bars = ax.barh(teams, values, color=colors, height=0.66)
ax.set_xlim(0, 35)
ax.set_xlabel("Title probability")
ax.spines[["top", "right", "left"]].set_visible(False)
ax.grid(axis="x", alpha=0.18)
ax.set_axisbelow(True)
for bar, value in zip(bars, values):
    ax.text(value + 0.5, bar.get_y() + bar.get_height() / 2, f"{value:.1f}%", va="center", fontweight="bold")
fig.tight_layout()
fig.savefig(ROOT / "world-cup-title-probabilities.png", dpi=180, bbox_inches="tight", facecolor=fig.get_facecolor())
