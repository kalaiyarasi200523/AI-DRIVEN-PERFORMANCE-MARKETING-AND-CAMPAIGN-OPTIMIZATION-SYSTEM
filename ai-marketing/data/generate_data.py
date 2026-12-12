"""Synthetic Google + Meta Ads data (120 days, fixed seed) and sample creatives."""
from pathlib import Path
import numpy as np, pandas as pd
from PIL import Image, ImageDraw

OUT = Path(__file__).parent
CAMPAIGNS = [  # name, platform, audience, daily budget, cpm, ctr, cvr, order value
    ("Search_Brand", "google", "Returning buyers", 3000, 180, .035, .050, 900),
    ("Social_Sale", "meta", "Interest 18-30", 5000, 140, .018, .030, 1100),
    ("Social_Lookalike", "meta", "Lookalike 30-45", 4000, 160, .015, .028, 1200),
]
CREATIVES = {  # id: (ad text, colour, ctr multiplier)
    "C1": ("Flat 30% off today only. Shop now", (230, 60, 40), 1.15),
    "C2": ("Discover our new collection", (90, 100, 120), .90),
    "C3": ("Limited offer: buy 1 get 1. Order now", (250, 180, 0), 1.10),
    "C4": ("Quality you can trust", (60, 70, 70), .85),
}

def main(days=120, seed=42):
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2026-08-01", periods=days)
    rows, truth = [], []
    for name, platform, aud, budget, cpm, ctr, cvr, aov in CAMPAIGNS:
        for d, date in enumerate(dates):
            late = max(d - 75, 0) / 45
            week = 1.12 if date.dayofweek >= 5 else 1.0
            spend = budget * rng.uniform(.7, 1.3)
            c_cpm = cpm * rng.normal(1, .05)
            c_ctr = ctr * week * rng.normal(1, .06)
            c_cvr = cvr * rng.normal(1, .08) * (budget / spend) ** .3  # diminishing returns
            if name == "Social_Sale":         # creative fatigue
                c_ctr *= 1 - .45 * late
            if name == "Social_Lookalike":    # saturation
                c_cpm *= 1 + .50 * late
                c_cvr *= 1 - .15 * late
            freq = 1.6 + (2.5 * late if name != "Search_Brand" else 0) + rng.normal(0, .1)
            if d in (45, 95):                 # injected anomalies
                c_ctr *= .5
                c_cvr *= .4
                truth.append((date.date(), name))
            cid = list(CREATIVES)[(d // 10 + len(name)) % 4]
            imp = int(spend / c_cpm * 1000)
            clicks = rng.binomial(imp, min(c_ctr * CREATIVES[cid][2], .5))
            conv = rng.binomial(clicks, min(c_cvr, .5))
            rows.append(dict(date=date.date(), campaign=name, platform=platform, audience=aud,
                             creative_id=cid, frequency=round(freq, 2), spend=round(spend, 2),
                             impressions=imp, clicks=clicks, conversions=conv,
                             revenue=round(conv * aov * rng.normal(1, .07), 2)))
    df = pd.DataFrame(rows)
    df[df.platform == "google"].rename(columns={"date": "Day", "campaign": "Campaign", "spend": "Cost",
        "impressions": "Impr.", "clicks": "Clicks", "conversions": "Conversions",
        "revenue": "Conv. value"}).to_csv(OUT / "google_ads.csv", index=False)
    df[df.platform == "meta"].rename(columns={"date": "date_start", "campaign": "campaign_name",
        "clicks": "link_clicks", "conversions": "results",
        "revenue": "purchase_value"}).to_csv(OUT / "meta_ads.csv", index=False)
    pd.DataFrame(truth, columns=["date", "campaign"]).to_csv(OUT / "anomaly_truth.csv", index=False)
    (OUT / "creatives").mkdir(exist_ok=True)
    for cid, (text, colour, _) in CREATIVES.items():
        img = Image.new("RGB", (600, 600), colour)
        draw = ImageDraw.Draw(img)
        draw.rectangle((60, 400, 540, 500), fill="white")
        draw.text((80, 440), text, fill="black")
        img.save(OUT / "creatives" / f"{cid}.png")
    pd.DataFrame([(c, v[0]) for c, v in CREATIVES.items()],
                 columns=["creative_id", "text"]).to_csv(OUT / "ad_copy.csv", index=False)

if __name__ == "__main__":
    main()
