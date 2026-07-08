# Quarterfinal prediction results

Run settings: 100,000 simulations, seed `20260708`, data cutoff 8 July 2026.

| Team | Reach semifinal | Reach final | Win title | Market average | Model minus market |
|---|---:|---:|---:|---:|---:|
| Argentina | 81.46% | 56.47% | 31.28% | 18.70% | +12.58 points |
| Spain | 80.31% | 49.19% | 28.98% | 18.60% | +10.38 points |
| France | 79.29% | 40.09% | 21.52% | 33.60% | minus 12.08 points |
| England | 68.45% | 28.74% | 11.73% | 15.85% | minus 4.12 points |
| Norway | 31.55% | 8.70% | 2.17% | 6.15% | minus 3.98 points |
| Belgium | 19.69% | 5.92% | 1.71% | 2.50% | minus 0.79 points |
| Switzerland | 18.54% | 6.09% | 1.35% | 2.20% | minus 0.85 points |
| Morocco | 20.71% | 4.80% | 1.25% | 3.00% | minus 1.75 points |

The model and markets agree on the remaining broad contender group but disagree on its leader. The model favours Argentina and Spain. Both markets strongly favour France.

This gap is a diagnostic question, not a reason to overwrite the forecast. Possible explanations include bracket path treatment, information not represented in the model, different calibration, and market sentiment.

## Ablation readout

Recent form moves every title probability by less than two percentage points. England's confirmed suspension reduces its title probability by about 0.9 points. This is consistent with the design choice to keep overlapping and player level signals bounded.

Machine readable results are in `outputs/`.
