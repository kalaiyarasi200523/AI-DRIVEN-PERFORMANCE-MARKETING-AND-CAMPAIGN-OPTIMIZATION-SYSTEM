import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd, plotly.express as px, streamlit as st
from src import core, ml, optimize
from src.report import build_report

st.set_page_config(page_title="Ad campaign advisor", layout="wide")
DATA = Path(__file__).resolve().parents[1] / "data"
files = st.sidebar.file_uploader("Upload Google/Meta CSVs (optional)", type="csv", accept_multiple_files=True)
try:
    df = core.ingest(*(files or [DATA / "google_ads.csv", DATA / "meta_ads.csv"]))
except ValueError as e:
    st.error(f"Could not load the files. {e}")
    st.stop()
page = st.sidebar.radio("Page", ["Overview", "Trends", "Anomalies", "Predictions", "Budget", "Creatives", "Strategy", "Report"])
st.title(page)
st.caption("Estimates from past data. No recommendation guarantees conversions or revenue.")

if page == "Overview":
    t = df[core.SUMS].sum()
    for col, (label, v) in zip(st.columns(4), [("Spend", t.spend), ("Revenue", t.revenue),
                               ("Conversions", t.conversions), ("ROAS", t.revenue / max(t.spend, 1))]):
        col.metric(label, f"{v:,.2f}" if label == "ROAS" else f"{v:,.0f}")
    by = st.selectbox("Compare by", ["campaign", "platform", "audience"])
    seg = core.segment(df, by)
    st.dataframe(seg, hide_index=True)
    st.plotly_chart(px.bar(seg, x=by, y="ROAS", color="tier"))
elif page == "Trends":
    m = st.selectbox("Metric", ["ROAS", "CTR", "CPA", "CPC", "CPM", "CVR", "conversions", "spend"])
    st.plotly_chart(px.line(core.add_metrics(df), x="date", y=m, color="campaign"))
elif page == "Anomalies":
    st.dataframe(core.anomalies(df), hide_index=True)
elif page in ("Predictions", "Budget", "Strategy", "Report") and df.groupby("campaign").size().min() < 60:
    st.warning("This page needs at least 60 days of data for every campaign.")
elif page == "Predictions":
    scores, out, best = ml.evaluate(df)
    st.dataframe(scores, hide_index=True)
    st.write(f"Lowest test error: {best}")
    st.plotly_chart(px.line(out, x="date", y=["conversions", "predicted"], facet_row="campaign", height=650))
elif page == "Budget":
    plan = optimize.budget_plan(df)
    st.dataframe(plan, hide_index=True)
    st.plotly_chart(px.bar(plan, x="campaign", y=["current", "proposed"], barmode="group"))
    st.info("Ranges are 80% bootstrap intervals per day. They assume past spend-response holds, "
            "and do not cover new competitors, seasonality shifts or tracking changes. Test changes gradually.")
elif page == "Creatives":
    if files:
        st.warning("Creative analysis uses the sample creatives only.")
    else:
        st.dataframe(optimize.creative_analysis(df, DATA), hide_index=True)
        st.write("These are correlations across only four creatives, not proof of cause.")
        for col, p in zip(st.columns(4), sorted((DATA / "creatives").glob("*.png"))):
            col.image(str(p), caption=p.stem)
elif page == "Strategy":
    st.dataframe(optimize.diagnose(df), hide_index=True)
    for line in optimize.strategy(df):
        st.markdown(line)
elif page == "Report":
    st.download_button("Download report", build_report(df), "campaign_report.html", "text/html")
