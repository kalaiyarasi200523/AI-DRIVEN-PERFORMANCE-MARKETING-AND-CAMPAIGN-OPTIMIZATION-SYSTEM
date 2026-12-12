# Model evaluation

Target: daily conversions. Time-based split, last 21 days for testing.

| Model | MAE | RMSE | R2 |
|---|---|---|---|
| Naive (7-day average) | 4.66 | 6.25 | 0.67 |
| Linear regression | 4.55 | 6.15 | 0.68 |
| Gradient boosting | 7.13 | 9.20 | 0.27 |

Lowest MAE: Linear regression.

## Anomaly detection
Precision 0.40, recall 0.67 on 6 injected campaign-days.

## Limitations
- Synthetic data, so real accuracy will differ.
- The model assumes next-day spend is known.
- Model is chosen on the same test window, so its score is slightly optimistic.
- Slow declines (fatigue) are caught by diagnosis, not the daily anomaly detector.
