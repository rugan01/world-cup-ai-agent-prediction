# World Cup AI Agent Prediction Prototype

A transparent prototype for exploring how specialised AI agents can assemble,
challenge, and communicate a probabilistic decision.

The 2026 FIFA World Cup is the test case. The broader subject is decision-system
design: source quality, model assumptions, uncertainty, review gates, and the
evidence required to change a forecast.

This is not a betting system and does not claim that AI can know the winner.
It is an educational working model intended to make its assumptions inspectable.

## What the prototype separates

- **Data Scout:** freezes match results, bracket state, ratings, and source dates.
- **Quant:** converts team strength into match probabilities and simulates paths.
- **Skeptic:** checks stale inputs, double-counting, fragile assumptions, and gaps.
- **Storyteller:** communicates probabilities with limitations attached.

## Model

The reproducible engine lives in `scripts/knockout_model.py`.
`run_prediction.py` is its command-line entry point.

The model combines:

- a dated World Football Elo prior;
- shrunk attack and defence multipliers derived from open historical results;
- a capped recent form adjustment;
- a bounded confirmed player availability layer;
- Poisson goal distributions for match-level probabilities;
- seeded Monte Carlo simulation of the knockout bracket.

The repository uses Python's standard library only.

## Run locally

```bash
python3 scripts/refresh_worldcup_sources.py
python3 scripts/refresh_market_benchmarks.py
python3 -m unittest discover -s tests -v
python3 run_prediction.py --simulations 100000 --seed 20260708
python3 scripts/build_market_comparison.py
```

Generated files are written under `outputs/`.

## Inputs and publication gate

The publishable input is `data/inputs/quarter_final_matchups.csv`, populated only
from verified completed matches.

`data/inputs/provisional_knockout_bracket.csv` exists solely to exercise the
pipeline before the official bracket is complete. Any output produced from this
fallback is labelled `provisional_worked_example_not_for_publication`.

Before publishing a forecast:

1. Verify every completed match against an official FIFA record.
2. Build the bracket only from verified winners.
3. Confirm eliminated teams are absent and therefore have 0% probability.
4. Capture dated team-strength inputs.
5. Rerun the tests and simulation.
6. Record the exact cutoff time, seed, simulation count, and limitations.

## Data sources

- [FIFA World Cup 2026 scores and fixtures](https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026/scores-fixtures)
- [World Football Elo Ratings](https://www.eloratings.net/)
- [martj42 international football results](https://github.com/martj42/international_results), distributed under CC0 1.0
- [OpenFootball World Cup datasets](https://github.com/openfootball/worldcup), used as an optional historical cross-check

See `sources.md` for the dated source policy and refresh checklist.

## External benchmarks

Prediction markets and public discussion are intentionally kept outside the core
forecast. Market prices can provide a dated external benchmark. Social discussion
can surface hypotheses, injuries, or tactical concerns. Neither becomes a model
coefficient without evidence that it adds reliable, sufficiently independent
information.

## Limitations

- No proprietary Opta or event-level feed is used.
- The baseline does not automatically ingest confirmed lineups, injuries,
  suspensions, tactical matchups, travel, or goalkeeper-specific data.
- Historical goal rates are simplified team-level signals.
- Small probability differences should be treated as noise.
- One tournament cannot establish predictive accuracy.

## Current result

The Round of 16 bracket was verified on 8 July 2026. The 100,000 run gives
Argentina 31.28%, Spain 28.98%, France 21.52% and England 11.73% to win the title.
The normalized Polymarket snapshot instead places France at 32.98%. Kalshi was
excluded because its official API reported no usable volume and zero liquidity.
The disagreement is retained as an independent diagnostic rather than used to
tune the model.

See `prediction-results.md`, `outputs/market_comparison.csv` and the carousel for
the complete dated readout.

- [Final LinkedIn carousel PDF](carousel/FIFA-World-Cup-AI-Agent-Model-Quarterfinals.pdf)
- [Full model probabilities](outputs/knockout_probabilities.csv)
- [Model versus market comparison](outputs/market_comparison.csv)

## Disclaimer

This project is independent and is not affiliated with or endorsed by FIFA,
Polymarket, Kalshi, or any national football association. It is for educational
and research purposes only and is not betting or financial advice.

## License

Project code and original documentation are released under the MIT License.
Third-party datasets remain subject to their respective licenses and terms.
