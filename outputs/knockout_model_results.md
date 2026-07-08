# Transparent World Cup knockout model results

Generated at UTC: 2026-07-08T01:47:25+00:00

Simulations: 100,000; random seed: `20260708`.

Bracket input: `/Users/rugan/Documents/New project/Public Profile/World Cup AI Prediction/data/inputs/quarter_final_matchups.csv`. Status: `official_or_user_filled`.

## Model choices

- Baseline strength: dated `team_strength_ratings.csv` rows when present; otherwise a reproducible Elo-style rating derived from the open martj42 international-results CSV.
- Goal-strength layer: each team's historical goals-for/goals-against rates become simple attack and defence multipliers. Match scores are represented with independent Poisson goal distributions.
- Knockout tiebreak: draw probability is assigned by the same Elo-style edge, standing in for extra time / penalties.
- Monte Carlo: each match is sampled from the pairwise win probability; the seed makes reruns reproducible.
- This is not betting advice and does not claim that AI knows the winner. Small differences should be treated as noise.

## Probability table

| Team | Elo | Attack | Defence | Reach QF | Reach SF | Reach final | Win title | Source |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Argentina | 2186.5 | 0.983 | 1.099 | 100.00% | 81.46% | 56.47% | 31.28% | World Football Elo Ratings + recent form |
| Spain | 2200.7 | 1.008 | 0.976 | 100.00% | 80.31% | 49.19% | 28.98% | World Football Elo Ratings + recent form |
| France | 2170.7 | 0.998 | 0.952 | 100.00% | 79.29% | 40.09% | 21.52% | World Football Elo Ratings + recent form |
| England | 2090.6 | 0.983 | 1.113 | 100.00% | 68.45% | 28.74% | 11.73% | World Football Elo Ratings + recent form + confirmed availability |
| Norway | 1987.5 | 1.053 | 0.952 | 100.00% | 31.55% | 8.70% | 2.17% | World Football Elo Ratings + recent form |
| Belgium | 1984.0 | 1.043 | 0.952 | 100.00% | 19.69% | 5.92% | 1.71% | World Football Elo Ratings + recent form |
| Switzerland | 1965.6 | 0.973 | 0.964 | 100.00% | 18.54% | 6.09% | 1.35% | World Football Elo Ratings + recent form |
| Morocco | 1941.2 | 0.958 | 1.113 | 100.00% | 20.71% | 4.80% | 1.25% | World Football Elo Ratings + recent form |

## Round total checks

- reach_qf_pct: 800.0%
- reach_sf_pct: 400.0%
- reach_final_pct: 200.0%
- champion_pct: 99.99%

Expected totals depend on the bracket stage: champion should be ~100%, final ~200%, semi-final ~400% for a quarter-final bracket.

## Limitations

- No proprietary Opta/xG feed is used.
- Historical goal rates are crude team-level signals, not tactical or lineup analysis.
- Injuries, suspensions, fatigue, travel and goalkeeper/player-specific effects are excluded unless explicitly added as sourced inputs.
- If official bracket inputs are empty, the output is only a provisional worked example and should not be published as a current forecast.
