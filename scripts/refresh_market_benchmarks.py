#!/usr/bin/env python3
"""Fetch and normalize current World Cup title prices.

These prices are stored as external benchmarks. They are never fed back into
the forecast, which keeps market consensus independent from the model. Kalshi
is included only when its public API reports non-zero liquidity and usable
volume for every remaining team.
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
MIN_KALSHI_LIQUIDITY_USD = 10_000.0
MIN_KALSHI_VOLUME_USD = 10_000.0


def fetch_json(url: str):
    request = Request(url, headers={"User-Agent": "World Cup transparent model/1.0"})
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def dollars(value) -> float:
    try:
        return float(value or 0.0)
    except (TypeError, ValueError):
        return 0.0


def normalize(rows):
    denominator = sum(row["raw_midpoint_probability_pct"] for row in rows)
    if denominator <= 0:
        raise ValueError("Cannot normalize an empty or zero-valued market snapshot")
    for row in rows:
        row["probability_pct"] = 100.0 * row["raw_midpoint_probability_pct"] / denominator
        row["normalization_denominator_pct"] = denominator
    return rows


def main() -> int:
    accessed = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    rows = []
    event = fetch_json(POLYMARKET_URL)[0]
    for market in event["markets"]:
        team = market.get("groupItemTitle")
        if team in TEAMS:
            bid = dollars(market.get("bestBid"))
            ask = dollars(market.get("bestAsk"))
            if not (0 < bid <= ask < 1):
                raise ValueError(f"Invalid Polymarket quote for {team}: bid={bid}, ask={ask}")
            rows.append({
                "platform": "Polymarket",
                "team": team,
                "bid": 100 * bid,
                "ask": 100 * ask,
                "spread": 100 * (ask - bid),
                "raw_midpoint_probability_pct": 50 * (bid + ask),
                "volume_usd": dollars(market.get("volume")),
                "liquidity_usd": dollars(market.get("liquidity")),
                "market_updated_at": market["updatedAt"],
                "accessed_at_utc": accessed,
                "source_url": "https://polymarket.com/event/world-cup-winner",
                "verification_notes": "Official public event API; active two-sided market",
            })
    if {row["team"] for row in rows} != TEAMS:
        raise ValueError("Polymarket snapshot does not contain all eight quarterfinalists")
    rows = normalize(rows)

    kalshi_event = fetch_json(KALSHI_URL)
    kalshi_rows = []
    for market in kalshi_event["markets"]:
        code = market["ticker"].rsplit("-", 1)[-1]
        team = KALSHI_CODES.get(code)
        if team in TEAMS:
            bid = dollars(market.get("yes_bid_dollars"))
            ask = dollars(market.get("yes_ask_dollars"))
            volume = dollars(market.get("volume"))
            liquidity = dollars(market.get("liquidity_dollars"))
            kalshi_rows.append({
                "platform": "Kalshi",
                "team": team,
                "bid": 100 * bid,
                "ask": 100 * ask,
                "spread": 100 * (ask - bid),
                "raw_midpoint_probability_pct": 50 * (bid + ask),
                "volume_usd": volume,
                "liquidity_usd": liquidity,
                "market_updated_at": market["updated_time"],
                "accessed_at_utc": accessed,
                "source_url": "https://kalshi.com/markets/kxmenworldcup/mens-world-cup-winner/kxmenworldcup-26",
                "verification_notes": "Official public event API; included only after liquidity gate",
            })

    kalshi_eligible = (
        {row["team"] for row in kalshi_rows} == TEAMS
        and all(row["bid"] > 0 and row["ask"] >= row["bid"] for row in kalshi_rows)
        and all(row["volume_usd"] >= MIN_KALSHI_VOLUME_USD for row in kalshi_rows)
        and all(row["liquidity_usd"] >= MIN_KALSHI_LIQUIDITY_USD for row in kalshi_rows)
    )
    if kalshi_eligible:
        rows.extend(normalize(kalshi_rows))
    else:
        print("Kalshi excluded: official API did not report sufficient volume and liquidity for every quarterfinalist")

    rows.sort(key=lambda row: (row["platform"], -float(row["probability_pct"])))
    for row in rows:
        for field in ("bid", "ask", "spread", "raw_midpoint_probability_pct", "probability_pct", "normalization_denominator_pct"):
            row[field] = f"{row[field]:.2f}"
        for field in ("volume_usd", "liquidity_usd"):
            row[field] = f"{row[field]:.2f}"
    with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {OUTPUT} with {len(rows)} benchmark prices")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
