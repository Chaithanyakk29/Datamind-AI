# ◈ DataMind AI — Conversational BI Dashboard

> Ask questions about your data in plain English. Get instant, interactive dashboards powered by Google Gemini.

---

## 🏗 Architecture

```
User (Plain English Question)
        │
        ▼
Streamlit Frontend (port 8501)
  • Dynamic query suggestions per dataset
  • Demo Mode (3 progressive queries)
  • Vague query guard + helpful hints
  • Collapsible dashboard history
        │  HTTP POST
        ▼
FastAPI Backend (port 8000)
  POST /upload   → Register CSV, extract schema → SQLite
  POST /query    → Schema + History → Gemini → JSON spec
  POST /suggest  → Dataset-aware suggestions
  GET  /history  → Query log from SQLite
        │                    │
        ▼                    ▼
Google Gemini 2.5        SQLite DB
(NL → JSON chart spec)   (query_history table)
        │
        ▼
Chart Engine (app.py)
  apply_chart_ops() → filter+group+agg+sort+topN
  render_chart()    → Plotly interactive figure
  compute_kpi()     → KPI metric cards
        │
        ▼
Plotly Dashboard in Browser
  KPI cards + Bar/Line/Pie/Scatter/Treemap
  Zoom · Pan · Hover tooltips · Download PNG
```

---

## 🚀 Quick Start

### 1. Install
```bash
pip install -r requirements.txt
```

### 2. Configure
```bash
cp .env.example .env
# Add your Gemini API key from https://aistudio.google.com/apikey
```

### 3. Run (two terminals)
```bash
# Terminal 1 — Backend
uvicorn backend:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2 — Frontend
streamlit run app.py
```

Or on Windows: double-click **start.bat**

- App: http://localhost:8501
- API Docs: http://localhost:8000/docs

---

## ✅ Full Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Streamlit |
| Charts | Plotly |
| Backend | FastAPI |
| LLM | Google Gemini 2.5 Flash |
| Storage | CSV + SQLite |

---

## 🎯 Features

- Natural language → interactive dashboard
- Smart chart type selection (pie/bar/line/scatter/histogram/treemap)
- KPI cards auto-generated per query
- Hallucination guard (can_answer: false)
- Vague query detection with helpful nudges
- Dataset-aware AI suggestions (changes per CSV)
- Rolling conversation for follow-up questions
- Any CSV upload with auto encoding detection
- Demo Mode for presentation (3 progressive queries)
- SQLite query history logging
- Download filtered data as CSV

---

## 💬 Demo Queries (Presentation)

**Simple:** `Show total revenue by product category`

**Medium:** `Monthly revenue trend broken down by region`

**Complex:** `Compare revenue vs profit by quarter, show top sales rep and customer segment breakdown`

**Follow-up:** `Now filter this to only show the North region`

> Click **🎬 Demo Mode** in the app to auto-load these queries.

---

## 🏆 Evaluation Coverage

| Criteria | Status |
|---|---|
| Accurate data retrieval | ✅ Schema-aware LLM |
| Correct chart selection | ✅ Intent-matching rules |
| Hallucination handling | ✅ can_answer guard + vague query detection |
| Visual design | ✅ Dark luxury theme |
| Interactivity | ✅ Plotly zoom/hover/download |
| Loading states | ✅ Spinner + progress |
| Architecture pipeline | ✅ Streamlit→FastAPI→Gemini→SQLite |
| Prompt engineering | ✅ Schema injection + structured JSON |
| Error handling | ✅ Encoding, NaN, fallback charts |
| Follow-up questions (+10) | ✅ Rolling 6-message history |
| CSV upload (+20) | ✅ Any CSV, instant analysis |