# MarketMind AI — AI-Driven Performance Marketing & Campaign Optimization System

MarketMind AI is a full-stack performance marketing intelligence platform built with **React + Vite + Tailwind CSS + Recharts** on the frontend and **Python + FastAPI + SQLite + Scikit-learn + ReportLab** on the backend.

It analyzes Google Ads and Meta Ads campaigns, segments performance, detects KPI anomalies via Isolation Forest, predicts conversion likelihood with a leakage-safe Random Forest Classifier, recommends budget reallocations under uncertainty constraints, evaluates creative text and images, and generates multi-section PDF reports.

---

## Project Structure

```text
sparkdig/
├── frontend/                 # React + Vite + Tailwind + Recharts dashboard
│   ├── public/
│   ├── src/
│   │   ├── assets/
│   │   ├── charts/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── layouts/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── utils/
│   │   ├── App.jsx
│   │   ├── index.css
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
├── backend/                  # FastAPI + SQLite + ML + Analytics + ReportLab
│   ├── app/
│   │   ├── ml/               # Random Forest predictor & Isolation Forest detector
│   │   ├── models/           # Pydantic schemas
│   │   ├── routes/           # REST API routers
│   │   ├── services/         # Ingestion, analytics, segmentation, budget, creative, PDF
│   │   ├── utils/            # Safe math & metric utilities
│   │   ├── config.py
│   │   ├── database.py
│   │   └── main.py
│   └── requirements.txt
├── data/                     # SQLite DB, synthetic_campaign_data.csv, raw & processed CSVs
├── models/                   # Saved joblib models & evaluation JSON reports
├── reports/                  # Generated ReportLab PDF reports & templates
├── uploads/                  # Uploaded CSVs & creative images
├── tests/                    # Automated pytest suite
├── .env.example
├── .gitignore
├── README.md
└── run.py                    # Root VS Code launcher
```

---

## Setup & Installation (Relative to `sparkdig/`)

### 1. Install Python Dependencies
```bash
python -m pip install -r backend/requirements.txt
```

### 2. Install Frontend Dependencies
Requires Node.js (LTS 18+ or 20+):
```bash
cd frontend
npm install
cd ..
```

### 3. Initialize Database & Generate 90-Day Synthetic Dataset
*(Also runs automatically when starting the backend or `run.py`)*:
```bash
python -c "import sys; sys.path.insert(0, 'backend'); from app.services.ingestion import generate_synthetic_dataset; from app.ml.conversion_predictor import train_conversion_model; print(generate_synthetic_dataset(days=90)); print(train_conversion_model()['metrics'])"
```

### 4. Start the Complete Application from VS Code
Open the `sparkdig` folder in Visual Studio Code and run:
```bash
python run.py
```
- **Frontend UI:** `http://127.0.0.1:5173`
- **Backend API & Swagger Docs:** `http://127.0.0.1:8000/docs`

### 5. Run Automated Tests
```bash
python -m pytest tests/ -v
```

---

## Mandatory Demonstration Scenarios Included

1. **Brand Awareness Campaign (`CMP-101`)** — Google Ads · Budget `₹50,000` · Young Adults · **Moderate Performing**
2. **Lead Generation Campaign (`CMP-102`)** — Meta Ads · Budget `₹80,000` · Working Professionals · **High Performing**
3. **Product Sales Campaign (`CMP-103`)** — Google Ads · Budget `₹30,000` · Online Shoppers · **Underperforming / Declining**

---

## Transparency & Limitations

- All ML evaluation metrics are computed on a chronological train/test split of historical/synthetic data with lagged features to prevent target leakage. Synthetic metrics do **not** represent proven real-world ad network accuracy.
- Recommendations, conversion probabilities, and budget optimizations carry explicit uncertainty ranges and **never guarantee conversions or revenue**.
