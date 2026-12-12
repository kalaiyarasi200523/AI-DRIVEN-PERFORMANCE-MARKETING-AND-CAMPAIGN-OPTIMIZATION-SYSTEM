"""One command: generate data, evaluate, open the dashboard."""
import subprocess, sys
from pathlib import Path
import pandas as pd
from data.generate_data import main as generate
from src import core, ml

ROOT = Path(__file__).parent

def write_evaluation(df):
    scores, _, best = ml.evaluate(df)
    truth = pd.read_csv(ROOT / "data/anomaly_truth.csv", parse_dates=["date"])
    found = set(map(tuple, core.anomalies(df)[["date", "campaign"]].values))
    real = set(map(tuple, truth[["date", "campaign"]].values))
    hit = len(found & real)
    table = "\n".join(f"| {r.model} | {r.MAE:.2f} | {r.RMSE:.2f} | {r.R2:.2f} |" for r in scores.itertuples())
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs/model_evaluation.md").write_text(f"""# Model evaluation

Target: daily conversions. Time-based split, last 21 days for testing.

| Model | MAE | RMSE | R2 |
|---|---|---|---|
{table}

Lowest MAE: {best}.

## Anomaly detection
Precision {hit / max(len(found), 1):.2f}, recall {hit / max(len(real), 1):.2f} on {len(real)} injected campaign-days.

## Limitations
- Synthetic data, so real accuracy will differ.
- The model assumes next-day spend is known.
- Model is chosen on the same test window, so its score is slightly optimistic.
- Slow declines (fatigue) are caught by diagnosis, not the daily anomaly detector.
""")
    print(scores.to_string(index=False))

if __name__ == "__main__":
    generate()
    write_evaluation(core.ingest(ROOT / "data/google_ads.csv", ROOT / "data/meta_ads.csv"))
    if "--no-ui" not in sys.argv:
        subprocess.run([sys.executable, "-m", "streamlit", "run", str(ROOT / "app/dashboard.py")])
