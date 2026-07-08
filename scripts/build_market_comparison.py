#!/usr/bin/env python3
"""Join independent prediction-market benchmarks to model probabilities."""
from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def rows(path: Path):
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def main() -> int:
    model = {row["team"]: float(row["champion_pct"]) for row in rows(ROOT / "outputs" / "knockout_probabilities.csv")}
    markets = defaultdict(dict)
    for row in rows(ROOT / "data" / "inputs" / "prediction_market_snapshot.csv"):
        markets[row["team"]][row["platform"]] = float(row["probability_pct"])
    output = []
    for team, model_probability in sorted(model.items(), key=lambda item: item[1], reverse=True):
        poly = markets[team].get("Polymarket")
        kalshi = markets[team].get("Kalshi")
        consensus = sum(v for v in (poly, kalshi) if v is not None) / len([v for v in (poly, kalshi) if v is not None])
        output.append({
            "team": team,
            "model_pct": f"{model_probability:.2f}",
            "polymarket_pct": f"{poly:.2f}" if poly is not None else "",
            "kalshi_pct": f"{kalshi:.2f}" if kalshi is not None else "",
            "market_average_pct": f"{consensus:.2f}",
            "model_minus_market_pp": f"{model_probability - consensus:.2f}",
        })
    path = ROOT / "outputs" / "market_comparison.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=output[0].keys())
        writer.writeheader()
        writer.writerows(output)
    print(f"Wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
