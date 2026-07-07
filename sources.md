# World Cup AI Prediction — source log

Access date for this source framework: 2026-07-06 (Asia/Kolkata).

Important publication gate: final publication cannot happen until the 2026 World Cup bracket is refreshed after the Round of 16 is complete. The knockout inputs in `data/inputs/round_of_16_results.csv` and `data/inputs/quarter_final_matchups.csv` are placeholders/schema until official results are available and rechecked.

## Source policy

- Use FIFA official pages as the source of truth for 2026 fixtures, match statuses, final scores, and the completed Round-of-16 / quarter-final bracket.
- Use open or clearly citable datasets only for historical priors and reproducible modelling inputs.
- Do not scrape, copy, or reproduce proprietary Opta data. If Opta is mentioned in the article, cite it only as an external benchmark or contextual reference, not as a data source for the model.
- Preserve downloaded raw files under `data/raw/` and derived/model-ready inputs under `data/inputs/`.

## Registered sources

| ID | Purpose | Source / URL | Access date | License / usage note | Refresh rule |
|---|---|---|---|---|---|
| fifa-2026-tournament | Official tournament landing page and navigation to fixture/match centre pages | https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026 | 2026-07-06 | FIFA website; use for verification/citation. Do not bulk reproduce site content. | Recheck whenever preparing final copy. |
| fifa-2026-matches | Official fixture / match centre page for 2026 match statuses and scores | https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026/matches | 2026-07-06 | FIFA website; source-of-truth for 2026 final scores and bracket. | Must refresh after the final Round-of-16 match and again before publication. |
| fifa-2026-scores-fixtures | Alternate FIFA scores/fixtures route observed live | https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026/scores-fixtures | 2026-07-06 | FIFA website; verification/citation route. | Use as fallback if match-centre URL changes. |
| international-results | Open international match results dataset by martj42 | https://github.com/martj42/international_results and raw CSV https://raw.githubusercontent.com/martj42/international_results/master/results.csv | 2026-07-06 | GitHub API reported repository license as CC0 1.0 Universal. Good for historical match outcomes and model backtesting. | Run `python3 scripts/refresh_worldcup_sources.py` to redownload latest raw CSV. |
| world-football-elo | World Football Elo Ratings | https://www.eloratings.net/ | 2026-07-06 | Public rating site. Use as reputable Elo reference/citation and/or manually snapshotted ratings with date. Confirm reuse terms before reproducing large tables. | Capture a dated snapshot before model rerun; record `rating_date` in `team_strength_ratings.csv`. |
| openfootball-worldcup | OpenFootball World Cup datasets | https://github.com/openfootball/worldcup | 2026-07-06 | GitHub API reported repository license as CC0 1.0 Universal. Useful fallback/cross-check for historical World Cup data. | Optional cross-check; not the source of truth for 2026 live scores. |

## Input files in this framework

- `data/raw/international_results.csv` — raw historical match results downloaded from martj42/international_results.
- `data/raw/source_status.json` — latest HTTP/status metadata captured by refresh script.
- `data/inputs/match_results_schema.json` — documented schema for official 2026 match-result ingestion.
- `data/inputs/round_of_16_results.csv` — placeholder/table to fill after all Round-of-16 matches are final.
- `data/inputs/quarter_final_matchups.csv` — placeholder/table for derived quarter-final matchups.
- `data/inputs/team_strength_ratings.csv` — machine-readable rating snapshot schema for Elo/open rating inputs.

## Refresh checklist

1. Run `python3 scripts/refresh_worldcup_sources.py` from this folder.
2. Open FIFA match centre and confirm every Round-of-16 fixture has status `final` before using the bracket.
3. Update `data/inputs/round_of_16_results.csv` with official FIFA match IDs/URLs, teams, scores, extra-time/penalty notes, and winner.
4. Derive `data/inputs/quarter_final_matchups.csv` only from the official winners, not from predicted winners.
5. Refresh `data/inputs/team_strength_ratings.csv` from the chosen rating source and record `rating_source`, `rating_date`, `source_url`, and any manual notes.
6. Rerun the prediction notebook/script only after the above inputs are updated.
7. Before 2026-07-09, perform a final source-log review: URLs still load, source dates are current, bracket rows match FIFA, and article draft states the model is not using proprietary Opta data.
8. Do not publish until this checklist is complete after the Round of 16 is complete.
