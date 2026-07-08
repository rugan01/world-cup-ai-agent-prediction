#!/usr/bin/env python3
"""Transparent Elo + goal-strength knockout Monte Carlo model.

The module is deliberately small and auditable. It uses only local CSV inputs from
this project folder: official/provisional bracket inputs, optional team rating
snapshots, and the open historical international-results CSV downloaded by the
source refresh script.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

ROUND_OUTPUTS = {
    "round_of_16": "reach_qf_pct",
    "quarter_final": "reach_sf_pct",
    "semi_final": "reach_final_pct",
    "final": "champion_pct",
}
DEFAULT_SEED = 20260706
DEFAULT_SIMS = 50000
BASE_GOALS_PER_TEAM = 1.25


@dataclass(frozen=True)
class TeamStrength:
    team: str
    elo: float
    attack: float
    defence: float
    rating_source: str = "derived"


@dataclass(frozen=True)
class MatchSpec:
    match_id: str
    stage: str
    team_a: str
    team_b: str


def read_csv_rows(path: Path) -> List[dict]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return [dict(r) for r in csv.DictReader(f)]


def clean(value: object) -> str:
    return str(value or "").strip()


def safe_float(value: object, default: float = 0.0) -> float:
    try:
        text = clean(value)
        return float(text) if text else default
    except (TypeError, ValueError):
        return default


def load_team_strengths(path: Path) -> Dict[str, TeamStrength]:
    """Load a dated team-strength snapshot if the source framework has one."""
    teams: Dict[str, TeamStrength] = {}
    for row in read_csv_rows(path):
        team = clean(row.get("team"))
        rating = safe_float(row.get("rating"), 0.0)
        if not team or rating <= 0:
            continue
        teams[team] = TeamStrength(
            team=team,
            elo=rating,
            attack=max(0.45, safe_float(row.get("attack_strength"), 1.0) or 1.0),
            defence=max(0.45, safe_float(row.get("defence_strength"), 1.0) or 1.0),
            rating_source=clean(row.get("rating_source")) or clean(row.get("rating_system")) or "team_strength_ratings.csv",
        )
    return teams


def _completed_winners(round_of_16_results: Path) -> Dict[str, str]:
    winners: Dict[str, str] = {}
    for row in read_csv_rows(round_of_16_results):
        match_id = clean(row.get("match_id"))
        status = clean(row.get("status")).lower()
        winner = clean(row.get("winner"))
        if match_id and status == "final" and winner:
            winners[match_id] = winner
    return winners


def validate_publication_inputs(project_root: Path) -> List[str]:
    """Validate the completed Round of 16 and winner-derived QF bracket."""
    result_rows = read_csv_rows(project_root / "data" / "inputs" / "round_of_16_results.csv")
    if len(result_rows) != 8:
        raise ValueError(f"Publication gate requires 8 Round-of-16 rows, found {len(result_rows)}")
    winners = []
    eliminated = []
    match_ids = set()
    for row in result_rows:
        match_id = clean(row.get("match_id"))
        home = clean(row.get("home_team"))
        away = clean(row.get("away_team"))
        winner = clean(row.get("winner"))
        status = clean(row.get("status")).lower()
        if not match_id or match_id in match_ids:
            raise ValueError(f"Invalid or duplicate Round-of-16 match id: {match_id!r}")
        if status != "final":
            raise ValueError(f"Round-of-16 match {match_id} is not final")
        if winner not in {home, away}:
            raise ValueError(f"Round-of-16 match {match_id} has invalid winner {winner!r}")
        match_ids.add(match_id)
        winners.append(winner)
        eliminated.append(away if winner == home else home)
    if len(set(winners)) != 8:
        raise ValueError("Round-of-16 winners must be eight unique teams")

    qf_rows = read_csv_rows(project_root / "data" / "inputs" / "quarter_final_matchups.csv")
    if len(qf_rows) != 4:
        raise ValueError(f"Publication gate requires 4 quarter-finals, found {len(qf_rows)}")
    qf_teams = [clean(row.get(side)) for row in qf_rows for side in ("team_1", "team_2")]
    if len(set(qf_teams)) != 8 or set(qf_teams) != set(winners):
        raise ValueError("Quarter-final teams must exactly equal the eight verified Round-of-16 winners")
    stale = set(qf_teams) & set(eliminated)
    if stale:
        raise ValueError(f"Eliminated teams present in quarter-final bracket: {sorted(stale)}")
    return sorted(eliminated)


def load_knockout_bracket(path: Path, extra_matches: Optional[Sequence[MatchSpec]] = None) -> List[MatchSpec]:
    """Load quarter-final or generic knockout matchups.

    The source framework currently has quarter_final_matchups.csv. If that file
    contains four QFs, this function adds the standard semi-final/final references:
    W_QF1 v W_QF2, W_QF3 v W_QF4, and W_SF1 v W_SF2.
    """
    matches: List[MatchSpec] = []
    rows = read_csv_rows(path)
    for idx, row in enumerate(rows, start=1):
        status = clean(row.get("status")).lower()
        if status in {"cancelled", "postponed"}:
            continue
        match_id = clean(row.get("match_id")) or clean(row.get("quarter_final_id")) or clean(row.get("id")) or f"QF{idx}"
        stage = clean(row.get("stage")) or ("quarter_final" if "quarter_final_id" in row else "")
        team_a = clean(row.get("team_a")) or clean(row.get("team_1")) or clean(row.get("home_team"))
        team_b = clean(row.get("team_b")) or clean(row.get("team_2")) or clean(row.get("away_team"))
        if not (match_id and stage and team_a and team_b):
            continue
        matches.append(MatchSpec(match_id=match_id, stage=stage, team_a=team_a, team_b=team_b))
    if extra_matches:
        matches.extend(extra_matches)
    stages = [m.stage for m in matches]
    if stages and set(stages) == {"quarter_final"} and len(matches) == 4:
        qf_ids = [m.match_id for m in matches]
        matches.extend(
            [
                MatchSpec("SF1", "semi_final", f"W_{qf_ids[0]}", f"W_{qf_ids[1]}"),
                MatchSpec("SF2", "semi_final", f"W_{qf_ids[2]}", f"W_{qf_ids[3]}"),
                MatchSpec("F1", "final", "W_SF1", "W_SF2"),
            ]
        )
    return matches


def load_bracket_from_framework(project_root: Path) -> Tuple[List[MatchSpec], Path, str]:
    """Prefer official quarter-final inputs; fall back to an explicit provisional example."""
    qf_path = project_root / "data" / "inputs" / "quarter_final_matchups.csv"
    bracket = load_knockout_bracket(qf_path)
    if bracket:
        return bracket, qf_path, "official_or_user_filled"

    provisional = project_root / "data" / "inputs" / "provisional_knockout_bracket.csv"
    bracket = load_knockout_bracket(provisional)
    if bracket:
        return bracket, provisional, "provisional_worked_example_not_for_publication"

    raise ValueError(
        "No knockout bracket rows found. Fill data/inputs/quarter_final_matchups.csv "
        "after official Round-of-16 completion, or provide a clearly marked provisional bracket."
    )


def teams_in_bracket(bracket: Sequence[MatchSpec]) -> List[str]:
    teams = []
    seen = set()
    for match in bracket:
        for side in (match.team_a, match.team_b):
            if not side.startswith("W_") and side not in seen:
                teams.append(side)
                seen.add(side)
    return teams


def validate_bracket(bracket: Sequence[MatchSpec], strengths: Mapping[str, TeamStrength]) -> None:
    if not bracket:
        raise ValueError("Bracket is empty")
    match_ids = set()
    resolved = set(strengths)
    for match in bracket:
        if match.match_id in match_ids:
            raise ValueError(f"Duplicate match_id: {match.match_id}")
        if match.team_a == match.team_b:
            raise ValueError(f"Match {match.match_id} has the same side twice: {match.team_a}")
        for side in (match.team_a, match.team_b):
            if side.startswith("W_"):
                ref = side[2:]
                if ref not in match_ids:
                    raise ValueError(f"Match {match.match_id} references unknown or later match winner {side}")
            elif side not in strengths:
                raise ValueError(f"Missing team strength for {side}")
        match_ids.add(match.match_id)
        resolved.add(f"W_{match.match_id}")
    if not any(m.stage == "final" for m in bracket):
        raise ValueError("Bracket has no final")


def derive_strengths_from_history(
    results_csv: Path,
    selected_teams: Iterable[str],
    cutoff_date: str = "2026-07-07",
) -> Dict[str, TeamStrength]:
    """Derive an Elo-ish baseline and simple goal strengths from open match results.

    This is a fallback when a dated World Football Elo snapshot has not yet been
    entered in team_strength_ratings.csv. It is reproducible, but should be
    described as a derived baseline rather than an official Elo table.
    """
    wanted = set(selected_teams)
    ratings = defaultdict(lambda: 1500.0)
    recent_goals: Dict[str, List[Tuple[str, float, float]]] = defaultdict(list)
    rows = read_csv_rows(results_csv)
    rows.sort(key=lambda r: clean(r.get("date")))
    for row in rows:
        match_date = clean(row.get("date"))
        if not match_date or match_date > cutoff_date:
            continue
        home = clean(row.get("home_team"))
        away = clean(row.get("away_team"))
        if not home or not away:
            continue
        hs = safe_float(row.get("home_score"), None)  # type: ignore[arg-type]
        a_s = safe_float(row.get("away_score"), None)  # type: ignore[arg-type]
        if hs is None or a_s is None:
            continue
        tournament = clean(row.get("tournament"))
        k = 14.0 if tournament == "Friendly" else 24.0
        margin = min(3.0, abs(hs - a_s))
        margin_mult = 1.0 + 0.18 * margin
        expected_home = 1.0 / (1.0 + 10 ** ((ratings[away] - ratings[home]) / 400.0))
        actual_home = 1.0 if hs > a_s else 0.5 if hs == a_s else 0.0
        delta = k * margin_mult * (actual_home - expected_home)
        ratings[home] += delta
        ratings[away] -= delta
        if home in wanted:
            recent_goals[home].append((match_date, hs, a_s))
        if away in wanted:
            recent_goals[away].append((match_date, a_s, hs))
    rates: Dict[str, Tuple[float, float]] = {}
    for team in wanted:
        sample = sorted(recent_goals.get(team, []), key=lambda x: x[0], reverse=True)[:20]
        if sample:
            rates[team] = (
                sum(gf_value for _, gf_value, _ in sample) / len(sample),
                sum(ga_value for _, _, ga_value in sample) / len(sample),
            )
    avg_scored = sum(v[0] for v in rates.values()) / len(rates) if rates else BASE_GOALS_PER_TEAM
    avg_conceded = sum(v[1] for v in rates.values()) / len(rates) if rates else BASE_GOALS_PER_TEAM
    strengths: Dict[str, TeamStrength] = {}
    for team in wanted:
        if team in rates:
            scored_rate, conceded_rate = rates[team]
            attack = max(0.65, min(1.45, scored_rate / max(0.2, avg_scored)))
            # Higher defence is better: teams conceding below the average receive
            # a multiplier above 1.0, and leaky defences fall below 1.0.
            defence = max(0.65, min(1.45, avg_conceded / max(0.2, conceded_rate)))
        else:
            attack, defence = 1.0, 1.0
        strengths[team] = TeamStrength(team=team, elo=round(ratings[team], 1), attack=attack, defence=defence, rating_source="derived_from_international_results")
    return strengths


def complete_strengths(project_root: Path, bracket: Sequence[MatchSpec]) -> Dict[str, TeamStrength]:
    selected = teams_in_bracket(bracket)
    loaded = load_team_strengths(project_root / "data" / "inputs" / "team_strength_ratings.csv")
    derived = derive_strengths_from_history(
        project_root / "data" / "raw" / "international_results.csv",
        selected,
        cutoff_date="2026-07-07",
    )
    missing = [t for t in selected if t not in loaded]
    if missing:
        for team in missing:
            loaded[team] = derived[team]
    # Add reproducible goal-strength estimates to dated Elo rows that do not
    # explicitly provide attack and defence fields.
    for team in selected:
        if team in loaded and loaded[team].attack == 1.0 and loaded[team].defence == 1.0:
            # Goal rates overlap with Elo and recent form, so shrink them 75%
            # toward neutral instead of treating them as fully independent proof.
            shrunk_attack = 1.0 + 0.25 * (derived[team].attack - 1.0)
            shrunk_defence = 1.0 + 0.25 * (derived[team].defence - 1.0)
            loaded[team] = TeamStrength(
                team,
                loaded[team].elo,
                shrunk_attack,
                shrunk_defence,
                loaded[team].rating_source,
            )
    return {team: loaded[team] for team in selected}


def recent_form_adjustments(
    results_csv: Path,
    selected_teams: Iterable[str],
    cutoff_date: str = "2026-07-07",
    matches_per_team: int = 8,
) -> Dict[str, float]:
    """Return conservative Elo-point adjustments from recent results.

    The latest match has the highest weight. Goal difference is clipped so one
    large win cannot dominate. The final adjustment is capped at 35 Elo points.
    """
    wanted = set(selected_teams)
    history: Dict[str, List[Tuple[str, float]]] = defaultdict(list)
    for row in read_csv_rows(results_csv):
        date = clean(row.get("date"))
        if not date or date > cutoff_date:
            continue
        home, away = clean(row.get("home_team")), clean(row.get("away_team"))
        if home not in wanted and away not in wanted:
            continue
        hs = safe_float(row.get("home_score"), None)  # type: ignore[arg-type]
        aws = safe_float(row.get("away_score"), None)  # type: ignore[arg-type]
        if hs is None or aws is None:
            continue
        gd = max(-3.0, min(3.0, hs - aws))
        home_result = 1.0 if gd > 0 else 0.5 if gd == 0 else 0.0
        away_result = 1.0 - home_result
        history[home].append((date, home_result + 0.06 * gd))
        history[away].append((date, away_result - 0.06 * gd))
    adjustments: Dict[str, float] = {}
    for team in wanted:
        recent = sorted(history.get(team, []), key=lambda x: x[0], reverse=True)[:matches_per_team]
        if not recent:
            adjustments[team] = 0.0
            continue
        weights = [0.82 ** i for i in range(len(recent))]
        score = sum(value * weight for (_, value), weight in zip(recent, weights)) / sum(weights)
        adjustments[team] = round(max(-35.0, min(35.0, 50.0 * (score - 0.5))), 1)
    return adjustments


def load_player_adjustments(path: Path) -> Dict[str, float]:
    adjustments: Dict[str, float] = {}
    for row in read_csv_rows(path):
        team = clean(row.get("team"))
        value = safe_float(row.get("elo_adjustment"), 0.0)
        if team:
            adjustments[team] = max(-15.0, min(15.0, value))
    return adjustments


def adjust_strengths(
    strengths: Mapping[str, TeamStrength],
    adjustments: Mapping[str, float],
    label: str,
) -> Dict[str, TeamStrength]:
    return {
        team: TeamStrength(
            team=s.team,
            elo=s.elo + adjustments.get(team, 0.0),
            attack=s.attack,
            defence=s.defence,
            rating_source=f"{s.rating_source} + {label}" if adjustments.get(team, 0.0) else s.rating_source,
        )
        for team, s in strengths.items()
    }


def expected_goals(team_a: str, team_b: str, strengths: Mapping[str, TeamStrength]) -> Tuple[float, float]:
    a = strengths[team_a]
    b = strengths[team_b]
    elo_factor = 10 ** ((a.elo - b.elo) / 800.0)
    raw_a = BASE_GOALS_PER_TEAM * elo_factor * a.attack / max(0.45, b.defence)
    raw_b = BASE_GOALS_PER_TEAM / elo_factor * b.attack / max(0.45, a.defence)
    total = raw_a + raw_b
    if total > 3.4:
        scale = 3.4 / total
        raw_a *= scale
        raw_b *= scale
    elif total < 1.4:
        scale = 1.4 / total
        raw_a *= scale
        raw_b *= scale
    return max(0.15, raw_a), max(0.15, raw_b)


def poisson_pmf(lam: float, max_goals: int = 10) -> List[float]:
    probs = [math.exp(-lam)]
    for k in range(1, max_goals + 1):
        probs.append(probs[-1] * lam / k)
    probs[-1] += max(0.0, 1.0 - sum(probs))
    return probs


def match_win_probability(team_a: str, team_b: str, strengths: Mapping[str, TeamStrength]) -> float:
    lam_a, lam_b = expected_goals(team_a, team_b, strengths)
    pa = poisson_pmf(lam_a)
    pb = poisson_pmf(lam_b)
    win_a = 0.0
    draw = 0.0
    for ga, pga in enumerate(pa):
        for gb, pgb in enumerate(pb):
            joint = pga * pgb
            if ga > gb:
                win_a += joint
            elif ga == gb:
                draw += joint
    elo_edge = 1.0 / (1.0 + 10 ** ((strengths[team_b].elo - strengths[team_a].elo) / 400.0))
    raw_probability = win_a + draw * elo_edge
    # Team-level data misses lineups, tactical matchups and knockout variance.
    # Shrink the raw estimate toward 50% to avoid false precision.
    calibrated_probability = 0.5 + 0.80 * (raw_probability - 0.5)
    return min(0.95, max(0.05, calibrated_probability))


def _resolve(side: str, winners: Mapping[str, str]) -> str:
    return winners[side[2:]] if side.startswith("W_") else side


def run_simulation(
    bracket: Sequence[MatchSpec],
    strengths: Mapping[str, TeamStrength],
    simulations: int = DEFAULT_SIMS,
    seed: int = DEFAULT_SEED,
) -> Tuple[List[dict], dict]:
    validate_bracket(bracket, strengths)
    rng = random.Random(seed)
    teams = sorted(teams_in_bracket(bracket))
    counts = {team: {col: 0 for col in ROUND_OUTPUTS.values()} for team in teams}
    # If the supplied bracket starts at the quarter-finals, listed teams have
    # already reached the QF. If it starts at the Round of 16, winners earn QF
    # counts when the R16 matches are simulated below.
    if not any(m.stage == "round_of_16" for m in bracket):
        for team in teams:
            counts[team]["reach_qf_pct"] = simulations
    match_probs: Dict[Tuple[str, str], float] = {}
    for i, a in enumerate(teams):
        for b in teams[i + 1 :]:
            match_probs[(a, b)] = match_win_probability(a, b, strengths)
    for _ in range(simulations):
        winners: Dict[str, str] = {}
        for match in bracket:
            a = _resolve(match.team_a, winners)
            b = _resolve(match.team_b, winners)
            key = (a, b) if a < b else (b, a)
            p_key_first = match_probs[key]
            p_a = p_key_first if key[0] == a else 1.0 - p_key_first
            winner = a if rng.random() < p_a else b
            winners[match.match_id] = winner
            out_col = ROUND_OUTPUTS.get(match.stage)
            if out_col:
                counts[winner][out_col] += 1
    rows: List[dict] = []
    for team in teams:
        s = strengths[team]
        rows.append(
            {
                "team": team,
                "elo": f"{s.elo:.1f}",
                "attack_strength": f"{s.attack:.3f}",
                "defence_strength": f"{s.defence:.3f}",
                "rating_source": s.rating_source,
                "reach_qf_pct": f"{100 * counts[team]['reach_qf_pct'] / simulations:.2f}",
                "reach_sf_pct": f"{100 * counts[team]['reach_sf_pct'] / simulations:.2f}",
                "reach_final_pct": f"{100 * counts[team]['reach_final_pct'] / simulations:.2f}",
                "champion_pct": f"{100 * counts[team]['champion_pct'] / simulations:.2f}",
            }
        )
    rows.sort(key=lambda r: float(r["champion_pct"]), reverse=True)
    metadata = {
        "simulations": simulations,
        "seed": seed,
        "teams": len(teams),
        "matches": len(bracket),
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    return rows, metadata


def write_csv(path: Path, rows: Sequence[Mapping[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def round_sums(rows: Sequence[Mapping[str, str]]) -> Dict[str, float]:
    return {
        col: round(sum(float(r[col]) for r in rows), 2)
        for col in ["reach_qf_pct", "reach_sf_pct", "reach_final_pct", "champion_pct"]
        if col in rows[0]
    }


def validate_output_probabilities(rows: Sequence[Mapping[str, str]], eliminated_teams: Iterable[str]) -> None:
    if len(rows) != 8:
        raise ValueError(f"Quarter-final output must contain 8 teams, found {len(rows)}")
    output_teams = {clean(row.get("team")) for row in rows}
    stale = output_teams & set(eliminated_teams)
    if stale:
        raise ValueError(f"Eliminated teams received model output: {sorted(stale)}")
    for row in rows:
        for column in ("reach_qf_pct", "reach_sf_pct", "reach_final_pct", "champion_pct"):
            value = float(row[column])
            if not 0.0 <= value <= 100.0:
                raise ValueError(f"Invalid {column} for {row['team']}: {value}")
    expected = {"reach_qf_pct": 800.0, "reach_sf_pct": 400.0, "reach_final_pct": 200.0, "champion_pct": 100.0}
    sums = round_sums(rows)
    for column, target in expected.items():
        if abs(sums[column] - target) > 0.1:
            raise ValueError(f"Probability mass check failed for {column}: {sums[column]} vs {target}")


def write_markdown(path: Path, rows: Sequence[Mapping[str, str]], metadata: Mapping[str, object], bracket_source: Path, bracket_status: str) -> None:
    sums = round_sums(rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        f.write("# Transparent World Cup knockout model results\n\n")
        f.write(f"Generated at UTC: {metadata['generated_at_utc']}\n\n")
        f.write(f"Simulations: {metadata['simulations']:,}; random seed: `{metadata['seed']}`.\n\n")
        f.write(f"Bracket input: `{bracket_source}`. Status: `{bracket_status}`.\n\n")
        if "provisional" in bracket_status:
            f.write("Important: this is a worked example, not a publishable forecast. Replace it with official FIFA-filled bracket rows after the Round of 16 is complete.\n\n")
        f.write("## Model choices\n\n")
        f.write("- Baseline strength: dated `team_strength_ratings.csv` rows when present; otherwise a reproducible Elo-style rating derived from the open martj42 international-results CSV.\n")
        f.write("- Goal-strength layer: each team's historical goals-for/goals-against rates become simple attack and defence multipliers. Match scores are represented with independent Poisson goal distributions.\n")
        f.write("- Knockout tiebreak: draw probability is assigned by the same Elo-style edge, standing in for extra time / penalties.\n")
        f.write("- Monte Carlo: each match is sampled from the pairwise win probability; the seed makes reruns reproducible.\n")
        f.write("- This is not betting advice and does not claim that AI knows the winner. Small differences should be treated as noise.\n\n")
        f.write("## Probability table\n\n")
        f.write("| Team | Elo | Attack | Defence | Reach QF | Reach SF | Reach final | Win title | Source |\n")
        f.write("|---|---:|---:|---:|---:|---:|---:|---:|---|\n")
        for r in rows:
            f.write(
                f"| {r['team']} | {r['elo']} | {r['attack_strength']} | {r['defence_strength']} | "
                f"{r['reach_qf_pct']}% | {r['reach_sf_pct']}% | {r['reach_final_pct']}% | {r['champion_pct']}% | {r['rating_source']} |\n"
            )
        f.write("\n## Round total checks\n\n")
        for col, total in sums.items():
            f.write(f"- {col}: {total}%\n")
        f.write("\nExpected totals depend on the bracket stage: champion should be ~100%, final ~200%, semi-final ~400% for a quarter-final bracket.\n\n")
        f.write("## Limitations\n\n")
        f.write("- No proprietary Opta/xG feed is used.\n")
        f.write("- Historical goal rates are crude team-level signals, not tactical or lineup analysis.\n")
        f.write("- Injuries, suspensions, fatigue, travel and goalkeeper/player-specific effects are excluded unless explicitly added as sourced inputs.\n")
        f.write("- If official bracket inputs are empty, the output is only a provisional worked example and should not be published as a current forecast.\n")


def write_run_metadata(path: Path, metadata: Mapping[str, object], bracket: Sequence[MatchSpec], bracket_source: Path, bracket_status: str) -> None:
    payload = dict(metadata)
    payload.update(
        {
            "bracket_source": str(bracket_source),
            "bracket_status": bracket_status,
            "bracket": [m.__dict__ for m in bracket],
            "assumptions": [
                "Pairwise match probabilities combine Elo-style team strength with Poisson goal-strength estimates.",
                "Extra-time/penalty outcomes are approximated by Elo edge when regulation score model is tied.",
                "Outputs are uncertainty estimates, not predictions with certainty or betting recommendations.",
            ],
        }
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Run transparent World Cup knockout Monte Carlo model")
    parser.add_argument("--project-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--simulations", type=int, default=DEFAULT_SIMS)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args(argv)

    project_root = args.project_root.resolve()
    bracket, bracket_source, bracket_status = load_bracket_from_framework(project_root)
    eliminated_teams = validate_publication_inputs(project_root) if "provisional" not in bracket_status else []
    baseline_strengths = complete_strengths(project_root, bracket)
    form_adjustment = recent_form_adjustments(
        project_root / "data" / "raw" / "international_results.csv",
        baseline_strengths,
    )
    form_strengths = adjust_strengths(baseline_strengths, form_adjustment, "recent form")
    player_adjustment = load_player_adjustments(project_root / "data" / "inputs" / "player_adjustments.csv")
    full_strengths = adjust_strengths(form_strengths, player_adjustment, "confirmed availability")

    baseline_rows, baseline_meta = run_simulation(
        bracket, baseline_strengths, simulations=args.simulations, seed=args.seed
    )
    form_rows, form_meta = run_simulation(
        bracket, form_strengths, simulations=args.simulations, seed=args.seed
    )
    rows, metadata = run_simulation(
        bracket, full_strengths, simulations=args.simulations, seed=args.seed
    )
    for variant_rows in (baseline_rows, form_rows, rows):
        validate_output_probabilities(variant_rows, eliminated_teams)
    out_dir = project_root / "outputs"
    write_csv(out_dir / "knockout_probabilities.csv", rows)
    write_csv(out_dir / "baseline_probabilities.csv", baseline_rows)
    write_csv(out_dir / "recent_form_probabilities.csv", form_rows)
    ablation_rows = []
    baseline_by_team = {row["team"]: row for row in baseline_rows}
    form_by_team = {row["team"]: row for row in form_rows}
    full_by_team = {row["team"]: row for row in rows}
    for team in sorted(full_by_team, key=lambda t: float(full_by_team[t]["champion_pct"]), reverse=True):
        ablation_rows.append({
            "team": team,
            "baseline_title_pct": baseline_by_team[team]["champion_pct"],
            "with_recent_form_pct": form_by_team[team]["champion_pct"],
            "with_player_availability_pct": full_by_team[team]["champion_pct"],
            "recent_form_elo_adjustment": f"{form_adjustment.get(team, 0.0):.1f}",
            "player_elo_adjustment": f"{player_adjustment.get(team, 0.0):.1f}",
        })
    write_csv(out_dir / "ablation_results.csv", ablation_rows)
    write_markdown(out_dir / "knockout_model_results.md", rows, metadata, bracket_source, bracket_status)
    metadata = dict(metadata)
    metadata["variants"] = {
        "baseline": baseline_meta,
        "recent_form": form_meta,
        "recent_form_plus_player_availability": metadata.copy(),
    }
    metadata["recent_form_elo_adjustments"] = form_adjustment
    metadata["player_elo_adjustments"] = player_adjustment
    metadata["eliminated_team_probabilities_pct"] = {team: 0.0 for team in eliminated_teams}
    write_run_metadata(out_dir / "knockout_model_run.json", metadata, bracket, bracket_source, bracket_status)
    print(f"Wrote {out_dir / 'knockout_probabilities.csv'}")
    print(f"Wrote {out_dir / 'knockout_model_results.md'}")
    print(f"Wrote {out_dir / 'knockout_model_run.json'}")
    for col, total in round_sums(rows).items():
        print(f"{col} total: {total}%")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
