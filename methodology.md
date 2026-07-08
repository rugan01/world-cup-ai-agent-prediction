# Methodology

## Purpose

This is a transparent decision system prototype using the 2026 FIFA World Cup as a test case. It is designed to expose evidence, assumptions and uncertainty. It is not a betting system.

Data cutoff: 8 July 2026, before the quarterfinals.

## Four roles

1. Evidence gatherer
   * Verifies completed matches and the bracket against FIFA.
   * Freezes source URLs, access times and ratings.
2. Quant
   * Converts team strength into match advancement probabilities.
   * Simulates the quarterfinal bracket 100,000 times with a fixed seed.
3. Skeptic
   * Checks stale brackets, future data leakage, double counting and unsupported player claims.
   * Keeps external consensus independent from the forecast.
4. Communicator
   * Explains the result, differences between variants and limitations.

## Verified bracket

* France vs Morocco
* Spain vs Belgium
* Norway vs England
* Argentina vs Switzerland

Only these eight teams enter the simulation. Eliminated teams cannot receive a nonzero probability.

## Model

The dated prior is the World Football Elo snapshot in `data/inputs/team_strength_ratings.csv`.

Open international results provide two bounded additions:

* Recent goal scoring and conceding rates become attack and defence multipliers. Because these overlap with Elo and form, they are shrunk 75% toward neutral.
* The last eight results create a recency weighted form adjustment capped at 35 Elo points.

Pairwise regulation score probabilities use independent Poisson distributions. Draw advancement is assigned with the Elo edge as an approximation for extra time and penalties. The raw advancement probability is shrunk 20% toward 50% because team level inputs omit lineups, tactics and other knockout variance.

The only player availability adjustment is England at minus 8 Elo for Jarell Quansah's confirmed suspension. All player adjustments are capped at 15 Elo points.

Three variants are run with the same seed:

1. Elo and shrunk goal strength baseline
2. Baseline plus recent form
3. Recent form plus confirmed player availability

## Independent benchmarks

Polymarket bid and ask prices were captured after the bracket was complete, converted to midpoints and normalized across the eight remaining teams. They do not enter the model. Kalshi was checked through its official API but excluded because the contracts failed the stated volume and liquidity gate. The external disagreement is reported rather than tuned away.

Social discussion was sampled to surface questions about form, injuries, tactics and confidence. It receives no numerical weight.

## Reproduce

```bash
python3 scripts/refresh_worldcup_sources.py
python3 scripts/refresh_market_benchmarks.py
python3 -m unittest discover -s tests -v
python3 run_prediction.py --simulations 100000 --seed 20260708
python3 scripts/build_market_comparison.py
```

## Limitations

* No proprietary event data, xG feed or confirmed lineup feed is used.
* Goal strength is a simplified team level measure.
* The penalty and extra time model is approximate.
* The form sample is small and partly overlaps with the Elo snapshot.
* Prediction market prices reflect information, positioning and sentiment. They are not ground truth.
* Social samples are selective and may be manipulated.
* One tournament cannot establish predictive accuracy.
