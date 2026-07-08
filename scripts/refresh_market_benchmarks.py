#!/usr/bin/env python3
"""Fetch current World Cup title prices from Polymarket and Kalshi.

These prices are stored as external benchmarks. They are never fed back into
the forecast, which keeps market consensus independent from the model.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "inputs" / "prediction_market_snapshot.csv"
POLYMARKET_URL = "https://gamma-api.polymarket.com/events?slug=world-cup-winner"
KALSHI_URL = "https://api.elections.kalshi.com/trade-api/v2/events/KXMENWORLDCUP-26"
TEAMS = {"Spain", "Argentina", "France", "England", "Norway", "Belgium", "Switzerland", "Morocco"}
KALSHI_CODES = {"FR": "France", "ES": "Spain", "GB": "England", "AR": "Argentina", "BE": "Belgium", "MA": "Morocco", "CH": "Switzerland", "NO": "Norway"}


def fetch_json(url: str):
    request = Request(url, headers={"User-Agent": "World Cup transparent model/1.0"})
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def main() -> int:
    accessed = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    rows = []
    event = fetch_json(POLYMARKET_URL)[0]
    for market in event["markets"]:
        team = market.get("groupItemTitle")
        if team in TEAMS:
            probability = 100 * float(json.loads(market["outcomePrices"])[0])
            rows.append({"platform": "Polymarket", "team": team, "probability_pct": f"{probability:.2f}", "price_basis": "last displayed outcome price", "market_updated_at": market["updatedAt"], "accessed_at_utc": accessed, "source_url": "https://polymarket.com/event/world-cup-winner"})

    event = fetch_json(KALSHI_URL)
    for market in event["markets"]:
        code = market["ticker"].rsplit("-", 1)[-1]
        team = KALSHI_CODES.get(code)
        if team in TEAMS:
            bid = float(market["yes_bid_dollars"])
            ask = float(market["yes_ask_dollars"])
            rows.append({"platform": "Kalshi", "team": team, "probability_pct": f"{100 * (bid + ask) / 2:.2f}", "price_basis": "midpoint of best yes bid and ask", "market_updated_at": market["updated_time"], "accessed_at_utc": accessed, "source_url": "https://kalshi.com/markets/kxmenworldcup/mens-world-cup-winner/kxmenworldcup-26"})

    rows.sort(key=lambda row: (row["platform"], -float(row["probability_pct"])))
    with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {OUTPUT} with {len(rows)} benchmark prices")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
