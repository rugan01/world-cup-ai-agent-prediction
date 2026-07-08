# Quarterfinal prediction results

Run settings: 100,000 simulations, seed `20260708`, data cutoff 8 July 2026.

| Team | Reach semifinal | Reach final | Win title | Polymarket | Model minus market |
|---|---:|---:|---:|---:|---:|
| Argentina | 81.46% | 56.47% | 31.28% | 18.94% | +12.34 points |
| Spain | 80.31% | 49.19% | 28.98% | 18.74% | +10.24 points |
| France | 79.29% | 40.09% | 21.52% | 32.98% | minus 11.46 points |
| England | 68.45% | 28.74% | 11.73% | 15.81% | minus 4.08 points |
| Norway | 31.55% | 8.70% | 2.17% | 5.91% | minus 3.74 points |
| Belgium | 19.69% | 5.92% | 1.71% | 2.47% | minus 0.76 points |
| Switzerland | 18.54% | 6.09% | 1.35% | 2.17% | minus 0.82 points |
| Morocco | 20.71% | 4.80% | 1.25% | 2.98% | minus 1.73 points |

The model and the liquid Polymarket benchmark disagree on the leader. The model favours Argentina and Spain. Polymarket favours France.

The Polymarket quotes were captured at 12:01 UTC on 8 July 2026. Raw bid-ask midpoints summed to 99.00%, then were normalized to 100%. Kalshi was excluded because its official API reported no usable volume and zero liquidity for the quarterfinalist contracts.

This gap is a diagnostic question, not a reason to overwrite the forecast. Possible explanations include bracket path treatment, information not represented in the model, different calibration, and market sentiment.

## Ablation readout

Recent form moves every title probability by less than two percentage points. England's confirmed suspension reduces its title probability by about 0.9 points. This is consistent with the design choice to keep overlapping and player level signals bounded.

Machine readable results are in `outputs/`.
