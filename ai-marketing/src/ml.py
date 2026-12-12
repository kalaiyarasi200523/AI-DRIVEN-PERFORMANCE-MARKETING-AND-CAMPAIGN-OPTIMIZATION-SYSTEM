"""Next-day conversion prediction. Features use only past days."""
import numpy as np, pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

def features(df):
    d = df.sort_values(["campaign", "date"]).copy()
    g = d.groupby("campaign")
    cols = ["spend", "weekday"]      # spend is the planned budget, known in advance
    for c in ["conversions", "clicks", "impressions", "frequency"]:
        d[c + "_lag1"] = g[c].shift(1)
        d[c + "_avg7"] = g[c].transform(lambda s: s.shift(1).rolling(7).mean())
        cols += [c + "_lag1", c + "_avg7"]
    d["weekday"] = d.date.dt.dayofweek
    for name in sorted(d.campaign.unique()):   # stands in for audience and platform
        d["is_" + name] = (d.campaign == name).astype(int)
        cols.append("is_" + name)
    return d.dropna(subset=cols), cols

def evaluate(df, test_days=21):
    d, cols = features(df)
    cut = d.date.max() - pd.Timedelta(days=test_days)
    tr, te = d[d.date <= cut], d[d.date > cut]
    preds = {"Naive (7-day average)": te.conversions_avg7}
    for name, model in [("Linear regression", LinearRegression()),
                        ("Gradient boosting", GradientBoostingRegressor(
                            n_estimators=150, max_depth=2, learning_rate=.05, random_state=42))]:
        preds[name] = model.fit(tr[cols], tr.conversions).predict(te[cols])
    scores = pd.DataFrame([dict(model=n, MAE=mean_absolute_error(te.conversions, p),
                                RMSE=np.sqrt(mean_squared_error(te.conversions, p)),
                                R2=r2_score(te.conversions, p)) for n, p in preds.items()])
    best = scores.sort_values("MAE").model.iloc[0]
    out = te[["date", "campaign", "conversions"]].assign(predicted=np.asarray(preds[best]))
    return scores, out, best
