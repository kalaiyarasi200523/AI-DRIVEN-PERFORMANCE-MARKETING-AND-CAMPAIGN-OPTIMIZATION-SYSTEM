"""Ingestion, metrics, segmentation and anomaly detection."""
import numpy as np, pandas as pd

RENAME = {"Day": "date", "date_start": "date", "Campaign": "campaign", "campaign_name": "campaign",
          "Cost": "spend", "Impr.": "impressions", "Clicks": "clicks", "link_clicks": "clicks",
          "Conversions": "conversions", "results": "conversions",
          "Conv. value": "revenue", "purchase_value": "revenue"}
NEEDED = ["date", "campaign", "spend", "impressions", "clicks", "conversions", "revenue"]
SUMS = NEEDED[2:]

def ingest(*sources):
    """Read Google/Meta CSVs (paths or uploads) into one schema."""
    frames = []
    for s in sources:
        df = pd.read_csv(s).rename(columns=RENAME)
        missing = set(NEEDED) - set(df.columns)
        if missing:
            raise ValueError(f"Missing columns: {sorted(missing)}")
        for col, default in (("platform", "unknown"), ("audience", "unknown"),
                             ("creative_id", "unknown"), ("frequency", 1.0)):
            if col not in df:
                df[col] = default
        df["date"] = pd.to_datetime(df["date"])
        if df[NEEDED].isna().any().any() or (df[SUMS] < 0).any().any():
            raise ValueError("Empty or negative values found")
        frames.append(df)
    return pd.concat(frames).sort_values(["campaign", "date"]).reset_index(drop=True)

def add_metrics(df):
    d = df.copy()
    div = lambda a, b: a / b.replace(0, np.nan)
    d["CTR"] = div(d.clicks, d.impressions)
    d["CPC"] = div(d.spend, d.clicks)
    d["CPM"] = div(d.spend, d.impressions) * 1000
    d["CVR"] = div(d.conversions, d.clicks)
    d["CPA"] = div(d.spend, d.conversions)
    d["ROAS"] = div(d.revenue, d.spend)
    return d

def segment(df, by="campaign"):
    g = add_metrics(df.groupby(by, as_index=False)[SUMS].sum())
    overall = g.revenue.sum() / max(g.spend.sum(), 1)
    g["tier"] = np.select([g.ROAS >= overall * 1.1, g.ROAS <= overall * .9], ["High", "Low"], "Average")
    return g

def anomalies(df, window=14, z=2.5, min_clicks=30):
    """Flag days far below the previous `window` days (past data only)."""
    out = []
    for name, g in add_metrics(df).groupby("campaign"):
        for m in ["CTR", "conversions", "ROAS"]:
            past = g[m].shift(1).rolling(window, min_periods=7)
            mean, std = past.mean(), past.std()
            score = (g[m] - mean) / std.replace(0, np.nan)
            hit = (score < -z) & (g[m] < mean * .7) & (g.clicks >= min_clicks)
            out += [dict(date=r.date, campaign=name, metric=m, value=r[m], usual=mean[i])
                    for i, r in g[hit].iterrows()]
    return pd.DataFrame(out, columns=["date", "campaign", "metric", "value", "usual"])
