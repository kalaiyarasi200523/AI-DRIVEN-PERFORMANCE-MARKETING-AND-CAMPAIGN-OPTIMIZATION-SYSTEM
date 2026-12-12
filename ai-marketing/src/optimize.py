"""Budget optimiser, root-cause checks, strategy and creative analysis."""
from pathlib import Path
import numpy as np, pandas as pd
from PIL import Image, ImageStat
from .core import add_metrics, segment

def _predict(spend, value, new_spend):
    """Fit value = a * spend^b (diminishing returns, 0.3 <= b <= 0.95)."""
    x, y = np.log(spend), np.log(value + 1)
    b = np.cov(x, y)[0, 1] / np.var(x, ddof=1) if np.var(x) > 0 else .7
    b = float(np.clip(b, .3, .95))
    a = np.exp(np.mean(y - b * x))
    return a * new_spend ** b

def budget_plan(df, recent=30, limit=.30, runs=300, seed=1):
    d = df[df.date > df.date.max() - pd.Timedelta(days=recent)]
    groups = dict(tuple(d.groupby("campaign")))
    names = list(groups)
    now = np.array([groups[n].spend.mean() for n in names])
    value = lambda i, s, col, g: _predict(g.spend.values, g[col].values, s)
    new, step = now.copy(), now.sum() * .01
    for _ in range(100):   # move 1% from the weakest marginal return to the strongest
        marg = np.array([value(i, new[i] * 1.01, "revenue", groups[n]) -
                         value(i, new[i], "revenue", groups[n]) for i, n in enumerate(names)])
        marg = marg / (new * .01)
        up = [i for i in range(len(names)) if new[i] + step <= now[i] * (1 + limit)]
        down = [i for i in range(len(names)) if new[i] - step >= now[i] * (1 - limit)]
        if not up or not down:
            break
        i, j = max(up, key=lambda k: marg[k]), min(down, key=lambda k: marg[k])
        if marg[i] <= marg[j] * 1.05:
            break
        new[i] += step
        new[j] -= step
    rng, rows = np.random.default_rng(seed), []
    for i, n in enumerate(names):
        g = groups[n]
        row = dict(campaign=n, current=round(now[i]), proposed=round(new[i]),
                   change_pct=round((new[i] / now[i] - 1) * 100, 1))
        samples = [g.iloc[rng.integers(0, len(g), len(g))] for _ in range(runs)]
        for col in ["conversions", "revenue"]:
            sims = [value(i, new[i], col, s) for s in samples]
            row[col + "_low"], row[col + "_high"] = np.percentile(sims, [10, 90]).round(1)
        width = (row["revenue_high"] - row["revenue_low"]) / max(row["revenue_high"], 1)
        row["confidence"] = "Low" if width > .2 or len(g) < 21 else "Medium"
        rows.append(row)
    return pd.DataFrame(rows)

def diagnose(df, days=14):
    """Compare the last `days` with the first 60 days for each campaign."""
    out = []
    for name, g in df.groupby("campaign"):
        g = g.sort_values("date")
        old, new = g.head(60), g.tail(days)
        a, b = (add_metrics(x[["spend", "impressions", "clicks", "conversions", "revenue"]]
                            .sum().to_frame().T).iloc[0] for x in (old, new))
        ch = {m: b[m] / a[m] - 1 for m in ["CTR", "CPM", "CVR", "ROAS"]}
        freq = new.frequency.mean() / old.frequency.mean() - 1
        causes, actions = [], []
        if ch["CTR"] < -.15 and freq > .2:
            causes.append(f"Possible creative fatigue: CTR {ch['CTR']:+.0%}, frequency {freq:+.0%}")
            actions.append("Test 3 new creatives and cap frequency")
        if ch["CPM"] > .15:
            causes.append(f"Possible audience saturation or costlier auctions: CPM {ch['CPM']:+.0%}")
            actions.append("Widen or refresh the audience; exclude recent buyers")
        if ch["CVR"] < -.15:
            causes.append(f"Weaker conversion rate: CVR {ch['CVR']:+.0%}")
            actions.append("Check landing page, offer and tracking")
        out.append(dict(campaign=name, ROAS_change=f"{ch['ROAS']:+.0%}",
                        status="Underperforming" if ch["ROAS"] < -.15 else "Stable",
                        causes="; ".join(causes) or "No clear decline",
                        actions="; ".join(actions) or "Keep running; test small budget increases"))
    return pd.DataFrame(out)

def strategy(df):
    plan = budget_plan(df).set_index("campaign")
    lines = []
    for r in diagnose(df).itertuples():
        p = plan.loc[r.campaign]
        lines.append(f"**{r.campaign}** ({r.status}): {r.causes}. Days 1-3: {r.actions}. "
                     f"Days 4-10: move daily budget from {p.current:,} towards {p.proposed:,} in steps. "
                     f"Days 11-14: keep the change only if CPA and ROAS hold. Confidence: {p.confidence}.")
    return lines

def creative_analysis(df, folder):
    folder = Path(folder)
    text = pd.read_csv(folder / "ad_copy.csv")
    rows = []
    for r in text.itertuples():
        img = Image.open(folder / "creatives" / f"{r.creative_id}.png").convert("RGB")
        stat, low = ImageStat.Stat(img.convert("L")), r.text.lower()
        rows.append(dict(creative_id=r.creative_id, text=r.text, length=len(r.text),
                         has_cta=any(w in low for w in ["shop", "order", "buy"]),
                         urgency=any(w in low for w in ["today", "limited", "now"]),
                         offer=any(w in low for w in ["%", "offer", "off", "get 1"]),
                         brightness=round(stat.mean[0]), contrast=round(stat.stddev[0]),
                         saturation=round(ImageStat.Stat(img.convert("HSV")).mean[1]),
                         aspect=round(img.width / img.height, 2)))
    perf = segment(df, "creative_id")[["creative_id", "CTR", "CVR", "ROAS"]]
    return pd.DataFrame(rows).merge(perf, on="creative_id")
