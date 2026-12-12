from .core import segment, anomalies
from .optimize import diagnose, budget_plan, strategy

def build_report(df):
    html = lambda t: t.to_html(index=False, float_format="%.3f")
    parts = ["<meta charset='utf-8'><style>body{font-family:sans-serif;margin:2em}"
             "td,th{padding:4px 8px}</style><h1>Campaign report</h1>",
             f"<p>{df.date.min().date()} to {df.date.max().date()}</p>",
             "<h2>Performance</h2>", html(segment(df)), "<h2>Diagnosis</h2>", html(diagnose(df)),
             "<h2>Budget (daily)</h2>", html(budget_plan(df)), "<h2>Anomalies</h2>", html(anomalies(df)),
             "<h2>14-day strategy</h2>"]
    parts += [f"<p>{s.replace('**', '')}</p>" for s in strategy(df)]
    parts.append("<p>Estimates only. No result is guaranteed.</p>")
    return "".join(parts)
