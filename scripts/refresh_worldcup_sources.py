#!/usr/bin/env python3
"""Refresh reproducible World Cup prediction source inputs.

This script intentionally avoids proprietary Opta data. It downloads the open
martj42 international results CSV and records reachability metadata for FIFA,
Elo, and optional open-data sources. Official 2026 knockout results still require
human verification against FIFA match pages before publication.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE = Path(__file__).resolve().parents[1]
RAW = BASE / "data" / "raw"
INPUTS = BASE / "data" / "inputs"
RAW.mkdir(parents=True, exist_ok=True)
INPUTS.mkdir(parents=True, exist_ok=True)

USER_AGENT = "Hermes World Cup source refresh/1.0"
SOURCES = {
    "fifa_2026_tournament": "https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026",
    "fifa_2026_matches": "https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026/matches",
    "fifa_2026_scores_fixtures": "https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026/scores-fixtures",
    "international_results_csv": "https://raw.githubusercontent.com/martj42/international_results/master/results.csv",
    "world_football_elo": "https://www.eloratings.net/",
    "openfootball_worldcup": "https://github.com/openfootball/worldcup",
}


def fetch(url: str, *, save_to: Path | None = None, max_preview_bytes: int = 200) -> dict:
    checked_at = dt.datetime.now(dt.timezone.utc).isoformat()
    req = Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urlopen(req, timeout=30) as response:
            body = response.read()
            if save_to:
                save_to.write_bytes(body)
            return {
                "url": url,
                "checked_at": checked_at,
                "status": response.status,
                "final_url": response.geturl(),
                "content_type": response.headers.get("content-type"),
                "bytes": len(body),
                "saved_to": str(save_to.relative_to(BASE)) if save_to else None,
                "preview": body[:max_preview_bytes].decode("utf-8", "replace"),
            }
    except HTTPError as exc:
        return {"url": url, "checked_at": checked_at, "status": exc.code, "error": str(exc)}
    except URLError as exc:
        return {"url": url, "checked_at": checked_at, "status": None, "error": str(exc)}


def summarize_international_results(csv_path: Path) -> dict:
    if not csv_path.exists():
        return {"available": False}
    total = 0
    world_cup_rows = 0
    latest_date = None
    with csv_path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        fields = reader.fieldnames or []
        for row in reader:
            total += 1
            if row.get("tournament") == "FIFA World Cup":
                world_cup_rows += 1
            latest_date = row.get("date") or latest_date
    return {
        "available": True,
        "rows": total,
        "fifa_world_cup_rows": world_cup_rows,
        "latest_date_seen": latest_date,
        "columns": fields,
    }


def main() -> int:
    status = {}
    for key, url in SOURCES.items():
        save_to = RAW / "international_results.csv" if key == "international_results_csv" else None
        status[key] = fetch(url, save_to=save_to)

    status["international_results_summary"] = summarize_international_results(RAW / "international_results.csv")
    status["publication_gate"] = (
        "Do not publish final prediction until FIFA official Round-of-16 results are final "
        "and data/inputs/round_of_16_results.csv plus quarter_final_matchups.csv are refreshed."
    )
    status_path = RAW / "source_status.json"
    status_path.write_text(json.dumps(status, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps({
        "wrote": str(status_path),
        "downloaded": str(RAW / "international_results.csv"),
        "international_results_summary": status["international_results_summary"],
        "publication_gate": status["publication_gate"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
