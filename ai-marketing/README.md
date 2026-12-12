# AI-driven performance marketing system

## Run (Python 3.10+)
    python -m venv .venv
    .venv\Scripts\activate        # Mac/Linux: source .venv/bin/activate
    pip install -r requirements.txt
    python run.py                 # data, evaluation, dashboard
    pytest                        # tests

## Requirement map
| Requirement | File |
|---|---|
| Ingestion, metrics, segmentation, anomalies | src/core.py |
| ML prediction | src/ml.py |
| Recommendations, budget, creatives, strategy | src/optimize.py |
| Report | src/report.py |
| Dashboard | app/dashboard.py |
| 120 days synthetic data | data/generate_data.py |
| Model evaluation | docs/model_evaluation.md (written by run.py) |

Recommendations are rule-based. Ad platform APIs are not connected; use CSV files.
Nothing here guarantees conversions or revenue.
