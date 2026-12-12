import io, pandas as pd, pytest
from data.generate_data import main
from src import core, optimize

@pytest.fixture(scope="module")
def df():
    main()
    return core.ingest("data/google_ads.csv", "data/meta_ads.csv")

def test_zero_division():
    row = pd.DataFrame([dict(spend=10, impressions=0, clicks=0, conversions=0, revenue=0)])
    assert core.add_metrics(row).CTR.isna().all()

def test_bad_file():
    with pytest.raises(ValueError):
        core.ingest(io.StringIO("a,b\n1,2"))

def test_anomaly_found(df):
    assert len(core.anomalies(df)) > 0

def test_budget_limits(df):
    p = optimize.budget_plan(df)
    assert p.change_pct.abs().max() <= 30.1
    assert abs(p.current.sum() - p.proposed.sum()) <= 3
