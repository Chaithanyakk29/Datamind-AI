import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import json
import re
import io
from google import genai
from google.genai import types
import os
from dotenv import load_dotenv
import requests as http

load_dotenv()

API_BASE = os.getenv('DATAMIND_API', 'http://localhost:8000')

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="DataMind AI · BI Dashboards",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS (dark luxury theme) ───────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;500;600;700;800&family=DM+Sans:ital,wght@0,300;0,400;0,500;1,300&display=swap');

/* Root variables */
:root {
  --bg-primary:   #0a0b0f;
  --bg-secondary: #111318;
  --bg-card:      #161920;
  --bg-hover:     #1e222b;
  --accent:       #6c63ff;
  --accent-soft:  #8b85ff;
  --accent-dim:   rgba(108,99,255,0.15);
  --gold:         #f5c842;
  --gold-dim:     rgba(245,200,66,0.12);
  --green:        #2ecc71;
  --red:          #e74c3c;
  --text-primary: #e8eaf0;
  --text-secondary: #8b90a0;
  --text-muted:   #555a6a;
  --border:       rgba(255,255,255,0.06);
  --border-accent: rgba(108,99,255,0.35);
  --radius:       12px;
  --radius-sm:    8px;
}

/* Global reset */
html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
    color: var(--text-primary);
}
.stApp {
    background: var(--bg-primary);
}
.block-container {
    padding: 1.5rem 2rem 3rem;
    max-width: 1600px;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: var(--bg-secondary) !important;
    border-right: 1px solid var(--border);
}
[data-testid="stSidebar"] * {
    color: var(--text-primary) !important;
}

/* Headers */
h1, h2, h3, h4 {
    font-family: 'Syne', sans-serif !important;
    letter-spacing: -0.02em;
}

/* Logo / brand */
.brand-header {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 0.5rem 0 2rem;
    border-bottom: 1px solid var(--border);
    margin-bottom: 1.5rem;
}
.brand-icon {
    width: 42px; height: 42px;
    background: linear-gradient(135deg, var(--accent) 0%, #a855f7 100%);
    border-radius: 10px;
    display: flex; align-items: center; justify-content: center;
    font-size: 20px;
    box-shadow: 0 0 24px rgba(108,99,255,0.4);
}
.brand-name {
    font-family: 'Syne', sans-serif;
    font-size: 1.3rem;
    font-weight: 800;
    background: linear-gradient(135deg, #fff 30%, var(--accent-soft));
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    line-height: 1.1;
}
.brand-sub {
    font-size: 0.7rem;
    color: var(--text-muted);
    font-family: 'DM Sans', sans-serif;
    letter-spacing: 0.08em;
    text-transform: uppercase;
}

/* Metric cards */
.metric-row {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 14px;
    margin-bottom: 1.5rem;
}
.metric-card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 18px 20px;
    transition: border-color 0.2s, transform 0.2s;
}
.metric-card:hover {
    border-color: var(--border-accent);
    transform: translateY(-2px);
}
.metric-label {
    font-size: 0.72rem;
    color: var(--text-muted);
    text-transform: uppercase;
    letter-spacing: 0.1em;
    margin-bottom: 6px;
}
.metric-value {
    font-family: 'Syne', sans-serif;
    font-size: 1.6rem;
    font-weight: 700;
    color: var(--text-primary);
    line-height: 1.1;
}
.metric-delta {
    font-size: 0.75rem;
    margin-top: 4px;
}
.metric-delta.up   { color: var(--green); }
.metric-delta.down { color: var(--red); }

/* Chat messages */
.chat-user {
    background: var(--accent-dim);
    border: 1px solid var(--border-accent);
    border-radius: var(--radius) var(--radius) var(--radius) 4px;
    padding: 12px 16px;
    margin: 8px 0;
    color: var(--text-primary);
    font-size: 0.92rem;
    max-width: 85%;
    margin-left: auto;
}
.chat-ai {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: var(--radius) var(--radius) 4px var(--radius);
    padding: 12px 16px;
    margin: 8px 0;
    color: var(--text-secondary);
    font-size: 0.88rem;
    max-width: 85%;
}
.chat-label {
    font-size: 0.68rem;
    font-weight: 600;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    margin-bottom: 4px;
}
.chat-label.user { color: var(--accent-soft); }
.chat-label.ai   { color: var(--text-muted); }

/* Query pills */
.pill-row {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin: 0.75rem 0;
}
.pill {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 999px;
    padding: 5px 14px;
    font-size: 0.78rem;
    color: var(--text-secondary);
    cursor: pointer;
    transition: all 0.15s;
    display: inline-block;
}
.pill:hover {
    border-color: var(--accent);
    color: var(--accent-soft);
    background: var(--accent-dim);
}

/* Chart container */
.chart-container {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 4px;
    margin: 10px 0;
}

/* Section title */
.section-title {
    font-family: 'Syne', sans-serif;
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.15em;
    text-transform: uppercase;
    color: var(--text-muted);
    margin: 1.5rem 0 0.75rem;
    display: flex;
    align-items: center;
    gap: 8px;
}
.section-title::after {
    content: '';
    flex: 1;
    height: 1px;
    background: var(--border);
}

/* Status badge */
.status-badge {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 4px 10px;
    border-radius: 999px;
    font-size: 0.72rem;
    font-weight: 500;
}
.status-badge.success {
    background: rgba(46,204,113,0.12);
    color: var(--green);
    border: 1px solid rgba(46,204,113,0.3);
}
.status-badge.error {
    background: rgba(231,76,60,0.12);
    color: var(--red);
    border: 1px solid rgba(231,76,60,0.3);
}
.status-badge.info {
    background: var(--accent-dim);
    color: var(--accent-soft);
    border: 1px solid var(--border-accent);
}

/* Streamlit widget overrides */
.stTextInput > div > div > input,
.stTextArea > div > div > textarea {
    background: var(--bg-card) !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--radius-sm) !important;
    color: var(--text-primary) !important;
    font-family: 'DM Sans', sans-serif !important;
    font-size: 0.9rem !important;
}
.stTextInput > div > div > input:focus,
.stTextArea > div > div > textarea:focus {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 2px var(--accent-dim) !important;
}
.stButton > button {
    background: linear-gradient(135deg, var(--accent), #a855f7) !important;
    border: none !important;
    border-radius: var(--radius-sm) !important;
    color: white !important;
    font-family: 'Syne', sans-serif !important;
    font-weight: 600 !important;
    font-size: 0.85rem !important;
    padding: 0.5rem 1.4rem !important;
    letter-spacing: 0.03em !important;
    transition: opacity 0.2s, transform 0.15s !important;
}
.stButton > button:hover {
    opacity: 0.88 !important;
    transform: translateY(-1px) !important;
}
.stSelectbox > div > div,
.stMultiSelect > div > div {
    background: var(--bg-card) !important;
    border-color: var(--border) !important;
    color: var(--text-primary) !important;
}
[data-testid="stFileUploader"] {
    background: var(--bg-card) !important;
    border: 1.5px dashed var(--border) !important;
    border-radius: var(--radius) !important;
}
[data-testid="stFileUploader"]:hover {
    border-color: var(--accent) !important;
}
.stDataFrame {
    background: var(--bg-card) !important;
    border-radius: var(--radius) !important;
}
.stAlert {
    border-radius: var(--radius-sm) !important;
    background: var(--bg-card) !important;
}
div[data-testid="stSpinner"] > div {
    border-top-color: var(--accent) !important;
}

/* Scrollbar */
::-webkit-scrollbar { width: 5px; height: 5px; }
::-webkit-scrollbar-track { background: var(--bg-primary); }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 99px; }
::-webkit-scrollbar-thumb:hover { background: var(--accent); }
</style>
""", unsafe_allow_html=True)


# ── Helpers ───────────────────────────────────────────────────────────────────
def load_csv(file_or_path):
    """Load a CSV with smart encoding detection."""
    encodings = ['utf-8', 'latin1', 'cp1252', 'iso-8859-1', 'utf-8-sig']
    for enc in encodings:
        try:
            if hasattr(file_or_path, 'read'):
                file_or_path.seek(0)
                df = pd.read_csv(file_or_path, encoding=enc)
            else:
                df = pd.read_csv(file_or_path, encoding=enc)
            return df
        except (UnicodeDecodeError, Exception):
            continue
    raise ValueError("Could not decode the CSV file. Try saving it as UTF-8.")


def get_df_schema(df: pd.DataFrame) -> str:
    """Return a compact schema description for the LLM."""
    lines = [f"DataFrame with {len(df)} rows and {len(df.columns)} columns.\n\nColumns:"]
    for col in df.columns:
        dtype = str(df[col].dtype)
        n_unique = df[col].nunique()
        if df[col].dtype in ['int64', 'float64']:
            desc = f"  numeric | min={df[col].min():.2f}, max={df[col].max():.2f}, mean={df[col].mean():.2f}"
        else:
            sample = df[col].dropna().unique()[:6].tolist()
            desc = f"  categorical | {n_unique} unique values, e.g. {sample}"
        lines.append(f"  • {col} ({dtype}): {desc}")

    # Sample rows
    lines.append("\nSample rows (first 4):")
    lines.append(df.head(4).to_string(index=False))
    return "\n".join(lines)


def generate_suggested_queries(df: pd.DataFrame, client) -> list:
    """Use Gemini to generate 8 dataset-specific suggested queries."""
    cols = df.columns.tolist()
    dtypes = {c: str(df[c].dtype) for c in cols}
    sample_vals = {}
    for c in cols:
        vals = df[c].dropna().unique()[:4].tolist()
        sample_vals[c] = [str(v) for v in vals]

    prompt = f"""You are given a dataset with these columns: {cols}
Column types: {dtypes}
Sample values per column: {sample_vals}
Total rows: {len(df)}

Generate exactly 8 natural language questions a business analyst would ask about this dataset.
Rules:
- Each question should be answerable using the available columns
- Mix different chart types: include at least 1 pie/count question, 1 trend/time question if date columns exist, 1 comparison, 1 distribution
- If no date column exists, skip time-series questions
- Keep each question under 10 words
- Return ONLY a JSON array of 8 strings, no extra text, no markdown fences
Example format: ["Question 1", "Question 2", ...]"""

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            config=types.GenerateContentConfig(temperature=0.3, max_output_tokens=512),
            contents=[types.Content(role="user", parts=[types.Part(text=prompt)])]
        )
        raw = response.text.strip()
        raw = re.sub(r'^```(?:json)?\s*', '', raw, flags=re.MULTILINE)
        raw = re.sub(r'\s*```$', '', raw, flags=re.MULTILINE)
        queries = json.loads(raw)
        if isinstance(queries, list) and len(queries) >= 4:
            return queries[:8]
    except Exception:
        pass

    # Fallback: generate rule-based suggestions from column names
    suggestions = []
    num_cols = df.select_dtypes(include="number").columns.tolist()
    cat_cols = df.select_dtypes(exclude="number").columns.tolist()
    date_cols = [c for c in cols if any(k in c.lower() for k in ["date","time","year","month","day"])]

    if cat_cols:
        suggestions.append(f"Count of each {cat_cols[0]}")
        suggestions.append(f"Proportion of {cat_cols[0]} as pie chart")
    if len(cat_cols) > 1:
        suggestions.append(f"Compare {cat_cols[0]} by {cat_cols[1]}")
    if num_cols:
        suggestions.append(f"Distribution of {num_cols[0]}")
        suggestions.append(f"Average {num_cols[0]} by {cat_cols[0] if cat_cols else 'category'}")
    if len(num_cols) > 1:
        suggestions.append(f"Correlation between {num_cols[0]} and {num_cols[1]}")
        suggestions.append(f"Top 10 by {num_cols[0]}")
    if date_cols:
        suggestions.append(f"{num_cols[0] if num_cols else 'count'} trend over {date_cols[0]}")
    else:
        suggestions.append(f"Show summary statistics")

    # Pad to 8 if needed
    while len(suggestions) < 8:
        suggestions.append(f"Show {num_cols[0] if num_cols else cols[0]} breakdown")
    return suggestions[:8]


SYSTEM_PROMPT = """You are DataMind, an elite business intelligence AI. Your job is to translate natural language questions into beautiful, insightful data analysis and visualizations.

Given a DataFrame schema and a user query, you must respond with ONLY a valid JSON object — no extra text, no markdown fences.

The JSON must follow this exact structure:
{
  "title": "Short descriptive dashboard title",
  "summary": "1-2 sentence executive summary of the insight",
  "charts": [
    {
      "id": "chart_1",
      "type": "bar|line|pie|scatter|area|histogram|box|heatmap|treemap|funnel",
      "title": "Chart title",
      "x_col": "column name or null",
      "y_col": "column name or null",
      "color_col": "column name or null",
      "agg": "sum|mean|count|max|min|none",
      "group_by": ["col1", "col2"] or [],
      "sort_by": "value|name|none",
      "sort_asc": true|false,
      "top_n": null or integer (e.g. 10 for top 10),
      "filter": {"column": "value"} or {},
      "insight": "One key insight from this chart"
    }
  ],
  "kpis": [
    {"label": "KPI Name", "column": "column_name", "agg": "sum|mean|count|max|min", "format": "currency|percent|number", "filter": {}}
  ],
  "can_answer": true,
  "error_message": "" 
}

Rules:
- can_answer must be false if the query cannot be answered with the available columns. In that case, set error_message.
- Generate 1–4 charts. Choose chart type based on the question intent:

  CHART TYPE SELECTION RULES (follow strictly):
  • "count of X", "how many X", "number of X", "alive or not", "yes/no split", "proportion/percentage of categories" → pie (if ≤8 categories) or bar (if >8 categories)
  • "trend", "over time", "by month/year/week/day", "stock price", "sales over time", "growth" → line or area
  • "compare", "top N", "ranking", "highest/lowest", "by region/category/segment" → bar
  • "distribution", "spread", "range of values" → histogram or box
  • "relationship", "correlation between X and Y" → scatter
  • "breakdown", "composition", "share of" → treemap or pie
  • "funnel", "stages", "conversion" → funnel

  KEY INTENT EXAMPLES:
  - "pie chart of species" → type: "pie", x_col: species column, agg: "count"
  - "count of survived vs not survived" → type: "pie", x_col: survived column, agg: "count"
  - "how many people in each class" → type: "bar", x_col: class column, agg: "count"
  - "stock price over time" → type: "line", x_col: date column, y_col: price column
  - "monthly sales trend" → type: "line", x_col: month column, y_col: sales column
  - "revenue by region" → type: "bar", x_col: region, y_col: revenue, agg: "sum"
  - "sepal length distribution" → type: "histogram", x_col: sepal_length

- For COUNT-based charts (agg: "count"):
  • y_col should be the same as x_col (the column being counted), NOT null
  • group_by should contain the x_col column
  • The engine will auto-create a count column

- Generate 2–4 KPIs (key numbers shown at the top).
- For group_by: list columns to group before aggregating.
- The x_col/y_col must be actual column names from the schema.
- Be precise. Never hallucinate column names.
"""


def call_gemini(client, user_query: str, schema: str, history: list) -> dict:
    """Call Gemini API using google-genai SDK with gemini-2.0-flash-lite."""
    messages = []
    for h in history[-6:]:
        messages.append(
            types.Content(role=h["role"], parts=[types.Part(text=h["content"])])
        )

    user_content = f"DataFrame Schema:\n{schema}\n\nUser Query: {user_query}"
    messages.append(
        types.Content(role="user", parts=[types.Part(text=user_content)])
    )

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0.1,
            max_output_tokens=4096,
        ),
        contents=messages,
    )

    raw = response.text.strip()
    raw = re.sub(r'^```(?:json)?\s*', '', raw, flags=re.MULTILINE)
    raw = re.sub(r'\s*```$', '', raw, flags=re.MULTILINE)
    return json.loads(raw)

def apply_chart_ops(df: pd.DataFrame, chart: dict) -> pd.DataFrame:
    """Filter, group, aggregate, sort, and limit a dataframe per chart spec."""
    dfc = df.copy()

    # Apply filters
    for col, val in (chart.get("filter") or {}).items():
        if col in dfc.columns:
            dfc = dfc[dfc[col].astype(str).str.lower() == str(val).lower()]

    if dfc.empty:
        return dfc

    x_col     = chart.get("x_col")
    color_col = chart.get("color_col")
    y_col     = chart.get("y_col")
    agg       = chart.get("agg", "sum") or "sum"
    group_cols = chart.get("group_by") or []

    # Build group-by list: prefer explicit group_by, fall back to x+color
    grp = [c for c in group_cols if c and c in dfc.columns]
    if not grp:
        grp = [c for c in [x_col, color_col] if c and c in dfc.columns]

    if grp:
        if agg == "count":
            # Use a guaranteed-safe name that never collides with groupby cols
            count_col = "__count__"
            dfc = dfc.groupby(grp).size().reset_index(name=count_col)
            chart["y_col"] = count_col
            if not chart.get("x_col") and grp:
                chart["x_col"] = grp[0]
        elif y_col and y_col in dfc.columns:
            agg_map = {"sum": "sum", "mean": "mean", "max": "max", "min": "min"}
            func = agg_map.get(agg, "sum")
            dfc = dfc.groupby(grp)[y_col].agg(func).reset_index()
        else:
            # y_col missing or not in df — do a count as fallback
            count_col = "__count__"
            dfc = dfc.groupby(grp).size().reset_index(name=count_col)
            chart["y_col"] = count_col

    # Sort
    y_col_now = chart.get("y_col")
    x_col_now = chart.get("x_col")
    sort_by   = chart.get("sort_by", "none")
    sort_asc  = chart.get("sort_asc", False)
    if sort_by == "value" and y_col_now and y_col_now in dfc.columns:
        dfc = dfc.sort_values(y_col_now, ascending=sort_asc)
    elif sort_by == "name" and x_col_now and x_col_now in dfc.columns:
        dfc = dfc.sort_values(x_col_now, ascending=sort_asc)

    # Top N
    top_n = chart.get("top_n")
    if top_n and isinstance(top_n, int) and top_n > 0:
        dfc = dfc.head(top_n)

    return dfc


PLOTLY_THEME = dict(
    template="plotly_dark",
    paper_bgcolor="rgba(22,25,32,1)",
    plot_bgcolor="rgba(22,25,32,1)",
    font=dict(family="DM Sans, sans-serif", color="#8b90a0", size=12),
    title_font=dict(family="Syne, sans-serif", size=15, color="#e8eaf0"),
    margin=dict(l=40, r=20, t=50, b=40),
    legend=dict(
        bgcolor="rgba(22,25,32,0.8)",
        bordercolor="rgba(255,255,255,0.06)",
        borderwidth=1,
    ),
    colorway=["#6c63ff","#f5c842","#2ecc71","#e74c3c","#3498db","#e67e22","#9b59b6","#1abc9c","#e91e63","#ff9800"],
)

def render_chart(df: pd.DataFrame, chart: dict) -> go.Figure | None:
    """Render a Plotly figure based on chart spec."""
    # apply_chart_ops may mutate chart["x_col"] / chart["y_col"] for count aggs
    chart = dict(chart)  # shallow copy so we don't mutate session state
    dfc = apply_chart_ops(df, chart)
    if dfc.empty:
        return None

    ctype = chart.get("type", "bar")
    title = chart.get("title", "")

    # Re-read cols AFTER apply_chart_ops (it may have patched them)
    x_col = chart.get("x_col")
    y_col = chart.get("y_col")
    color = chart.get("color_col")

    # Safety: set to None if column doesn't exist in result df
    x_col = x_col if x_col and x_col in dfc.columns else None
    y_col = y_col if y_col and y_col in dfc.columns else None
    color = color if color and color in dfc.columns else None

    # Smart fallback column detection
    num_cols = dfc.select_dtypes(include="number").columns.tolist()
    cat_cols = dfc.select_dtypes(exclude="number").columns.tolist()
    if x_col is None and cat_cols:
        x_col = cat_cols[0]
    if y_col is None and num_cols:
        y_col = num_cols[0]

    fig = None
    try:
        if ctype == "pie":
            # Pie needs names (categorical) + values (numeric)
            names_col  = x_col or (cat_cols[0] if cat_cols else None)
            values_col = y_col or (num_cols[0] if num_cols else None)
            if names_col and values_col and names_col in dfc.columns and values_col in dfc.columns:
                fig = px.pie(dfc, names=names_col, values=values_col, title=title, hole=0.45)
                fig.update_traces(
                    textposition='inside',
                    textinfo='percent+label',
                    insidetextorientation='radial'
                )
            else:
                # Last resort: just count rows per category
                if names_col and names_col in dfc.columns:
                    tmp = dfc[names_col].value_counts().reset_index()
                    tmp.columns = [names_col, "count"]
                    fig = px.pie(tmp, names=names_col, values="count", title=title, hole=0.45)
                    fig.update_traces(textposition='inside', textinfo='percent+label')

        elif ctype == "bar":
            fig = px.bar(dfc, x=x_col, y=y_col, color=color, title=title,
                         barmode="group", text_auto='.2s')
            fig.update_traces(marker_line_width=0, textposition="outside")

        elif ctype == "line":
            fig = px.line(dfc, x=x_col, y=y_col, color=color, title=title, markers=True)
            fig.update_traces(line_width=2.5)

        elif ctype == "area":
            fig = px.area(dfc, x=x_col, y=y_col, color=color, title=title)

        elif ctype == "scatter":
            fig = px.scatter(dfc, x=x_col, y=y_col, color=color, title=title, size_max=18)

        elif ctype == "histogram":
            fig = px.histogram(dfc, x=x_col or y_col, color=color, title=title, nbins=30)

        elif ctype == "box":
            fig = px.box(dfc, x=x_col, y=y_col, color=color, title=title)

        elif ctype == "heatmap":
            pivot_x = x_col or (cat_cols[0] if len(cat_cols) > 0 else None)
            pivot_y = color or (cat_cols[1] if len(cat_cols) > 1 else None)
            if pivot_x and pivot_y:
                pivot = dfc.pivot_table(index=pivot_y, columns=pivot_x,
                                        aggfunc='size', fill_value=0)
                fig = px.imshow(pivot, title=title,
                                color_continuous_scale="Viridis", aspect="auto")

        elif ctype == "treemap":
            path_cols = [c for c in [color, x_col] if c and c in dfc.columns]
            if path_cols and y_col:
                fig = px.treemap(dfc, path=path_cols, values=y_col, title=title,
                                 color=y_col, color_continuous_scale="RdYlGn")

        elif ctype == "funnel":
            fig = px.funnel(dfc, x=y_col, y=x_col, title=title)

        # Fallback: always produce something
        if fig is None:
            if y_col:
                fig = px.bar(dfc, x=x_col, y=y_col, color=color, title=title)
            elif x_col:
                tmp = dfc[x_col].value_counts().reset_index()
                tmp.columns = [x_col, "count"]
                fig = px.bar(tmp, x=x_col, y="count", title=title)
            else:
                return None

        fig.update_layout(**PLOTLY_THEME)
        fig.update_layout(height=380)
        return fig

    except Exception as e:
        # Try absolute last resort
        try:
            if cat_cols:
                tmp = dfc[cat_cols[0]].value_counts().reset_index()
                tmp.columns = [cat_cols[0], "count"]
                fig = px.bar(tmp, x=cat_cols[0], y="count", title=title)
                fig.update_layout(**PLOTLY_THEME)
                fig.update_layout(height=380)
                return fig
        except Exception:
            pass
        return None


def compute_kpi(df: pd.DataFrame, kpi: dict) -> str:
    """Compute a KPI value."""
    col  = kpi.get("column")
    agg  = kpi.get("agg", "sum")
    fmt  = kpi.get("format", "number")
    flt  = kpi.get("filter", {})

    dfc = df.copy()
    for fc, fv in flt.items():
        if fc in dfc.columns:
            dfc = dfc[dfc[fc].astype(str).str.lower() == str(fv).lower()]

    if col not in dfc.columns:
        return "N/A"

    try:
        if agg == "sum":     val = dfc[col].sum()
        elif agg == "mean":  val = dfc[col].mean()
        elif agg == "count": val = dfc[col].count()
        elif agg == "max":   val = dfc[col].max()
        elif agg == "min":   val = dfc[col].min()
        else:                val = dfc[col].sum()

        if fmt == "currency": return f"${val:,.0f}"
        if fmt == "percent":  return f"{val:.1f}%"
        if isinstance(val, float): return f"{val:,.2f}"
        return f"{val:,.0f}"
    except Exception:
        return "N/A"


# ── Session state ──────────────────────────────────────────────────────────────
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []   # [{role, content}]
if "render_history" not in st.session_state:
    st.session_state.render_history = []  # [{query, result}]
if "df" not in st.session_state:
    st.session_state.df = None
if "df_name" not in st.session_state:
    st.session_state.df_name = None
if "query_input" not in st.session_state:
    st.session_state.query_input = ""
if "suggested_queries" not in st.session_state:
    st.session_state.suggested_queries = []
if "suggestions_for_df" not in st.session_state:
    st.session_state.suggestions_for_df = None
if "api_session_id" not in st.session_state:
    st.session_state.api_session_id = None
if "last_uploaded_filename" not in st.session_state:
    st.session_state.last_uploaded_filename = None
if "demo_mode" not in st.session_state:
    st.session_state.demo_mode = False
if "demo_step" not in st.session_state:
    st.session_state.demo_step = 0


# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div class="brand-header">
      <div class="brand-icon">◈</div>
      <div>
        <div class="brand-name">DataMind AI</div>
        <div class="brand-sub">Business Intelligence</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # Backend status
    st.markdown('<div class="section-title">⚙ Configuration</div>', unsafe_allow_html=True)
    try:
        r = http.get(f"{API_BASE}/health", timeout=2)
        if r.status_code == 200:
            st.markdown('<span class="status-badge success">● Backend API running</span>', unsafe_allow_html=True)
        else:
            st.markdown('<span class="status-badge error">● Backend API error</span>', unsafe_allow_html=True)
    except Exception:
        st.markdown('<span class="status-badge error">● Backend offline — run backend.py</span>', unsafe_allow_html=True)

    # API key loaded silently from .env — never shown in UI
    api_key = os.getenv("GEMINI_API_KEY", "")
    if api_key:
        st.markdown('<span class="status-badge success">● Gemini API key loaded</span>', unsafe_allow_html=True)
    else:
        st.error("⚠ GEMINI_API_KEY missing in .env file")

    st.markdown('<div class="section-title">📂 Data Source</div>', unsafe_allow_html=True)

    data_mode = st.radio("Data Source", ["Use Sample Dataset", "Upload your CSV"], label_visibility="collapsed")

    if data_mode == "Upload your CSV":
        uploaded = st.file_uploader("Drop CSV here", type=["csv"],
                                     accept_multiple_files=False,
                                     label_visibility="collapsed")
        if uploaded:
            # Only process if this is a NEW file (not a Streamlit rerun of the same file)
            is_new_file = st.session_state.last_uploaded_filename != uploaded.name
            try:
                if is_new_file:
                    # Load locally for chart rendering
                    df_loaded = load_csv(uploaded)
                    st.session_state.df = df_loaded
                    st.session_state.df_name = uploaded.name
                    st.session_state.last_uploaded_filename = uploaded.name
                    st.session_state.chat_history = []
                    st.session_state.render_history = []
                    st.session_state.suggested_queries = []
                    st.session_state.suggestions_for_df = None
                    # Register with FastAPI backend ONCE per new file
                    try:
                        resp = http.post(
                            f"{API_BASE}/upload",
                            files={"file": (uploaded.name, uploaded.getvalue(), "text/csv")},
                            timeout=10
                        )
                        if resp.status_code == 200:
                            st.session_state.api_session_id = resp.json().get("session_id")
                            st.success(f"✓ Loaded {len(df_loaded):,} rows · Session created: {st.session_state.api_session_id[:8]}...")
                        else:
                            st.session_state.api_session_id = None
                            st.success(f"✓ Loaded {len(df_loaded):,} rows (local mode)")
                    except Exception:
                        st.session_state.api_session_id = None
                        st.success(f"✓ Loaded {len(df_loaded):,} rows (local mode)")
                # If same file rerun — silently reuse existing session, no new upload
            except Exception as e:
                st.error(f"Error: {e}")
    else:
        try:
            df_loaded = load_csv("sample_data.csv")
            if st.session_state.df_name != "sample_data.csv":
                st.session_state.df = df_loaded
                st.session_state.df_name = "sample_data.csv"
                st.session_state.last_uploaded_filename = None  # reset so next upload works
                st.session_state.chat_history = []
                st.session_state.render_history = []
        except Exception as e:
            st.error(f"Could not load sample data: {e}")

    # Dataset info
    if st.session_state.df is not None:
        df = st.session_state.df
        st.markdown('<div class="section-title">📊 Dataset Info</div>', unsafe_allow_html=True)
        col1, col2 = st.columns(2)
        col1.metric("Rows", f"{len(df):,}")
        col2.metric("Columns", len(df.columns))
        with st.expander("View columns"):
            for c in df.columns:
                dtype = str(df[c].dtype)
                icon = "🔢" if dtype in ['int64','float64'] else "🔤"
                st.markdown(f"{icon} `{c}`")

    # Session ID — permanently visible
    st.markdown('<div class="section-title">💬 Session</div>', unsafe_allow_html=True)

    sid = st.session_state.get("api_session_id")
    if sid:
        st.markdown(f"""
        <div style="background:rgba(108,99,255,0.1);border:1px solid rgba(108,99,255,0.3);
                    border-radius:8px;padding:10px 12px;margin-bottom:8px;">
          <div style="color:#8b85ff;font-size:0.68rem;font-weight:700;
                      letter-spacing:0.1em;text-transform:uppercase;margin-bottom:4px;">
            ◈ Active Session ID
          </div>
          <div style="color:#e8eaf0;font-size:0.72rem;font-family:monospace;
                      word-break:break-all;line-height:1.5;">
            {sid}
          </div>
          <div style="color:#8b90a0;font-size:0.68rem;margin-top:6px;">
            Use this in API Docs → <code style="color:#8b85ff;">GET /history/{{session_id}}</code>
          </div>
        </div>
        """, unsafe_allow_html=True)
        # Copy-friendly text box
        st.text_input("Copy Session ID", value=sid, key="session_id_display",
                      label_visibility="collapsed", help="Copy and paste this into API Docs /history endpoint")
    else:
        st.markdown('<span style="color:#8b90a0;font-size:0.8rem;">No active session yet — upload a CSV to begin</span>', unsafe_allow_html=True)

    if st.button("🗑 Clear conversation"):
        st.session_state.chat_history = []
        st.session_state.render_history = []
        st.rerun()


# ── Main area ──────────────────────────────────────────────────────────────────
df = st.session_state.df

# Hero header
col_title, col_demo = st.columns([4, 1])
with col_title:
    st.markdown("""
<div style="padding: 1.5rem 0 1rem;">
  <h1 style="font-family:Syne,sans-serif;font-size:2.2rem;font-weight:800;
              background:linear-gradient(135deg,#fff 30%,#8b85ff);
              -webkit-background-clip:text;-webkit-text-fill-color:transparent;
              margin:0 0 0.3rem;letter-spacing:-0.03em;">
    Conversational BI Dashboard
  </h1>
  <p style="color:#8b90a0;font-size:0.9rem;margin:0;">
    Ask anything about your data in plain English — get instant, interactive dashboards.
  </p>
</div>
""", unsafe_allow_html=True)
with col_demo:
    st.markdown("<div style='padding-top:1.8rem'></div>", unsafe_allow_html=True)
    if st.button("🎬 Demo Mode", help="Load 3 progressive demo queries for presentation", use_container_width=True):
        st.session_state.demo_mode = True
        st.session_state.demo_step = 0

if df is None:
    st.info("👈 Configure your API key and select a data source in the sidebar to get started.")
    st.stop()

if not api_key:
    st.warning("⚠️ Please enter your Gemini API key in the sidebar. Get one free at [aistudio.google.com](https://aistudio.google.com).")
    st.stop()

# Initialize Gemini client
try:
    client = genai.Client(api_key=api_key)
except Exception as e:
    st.error(f"Failed to initialize Gemini client: {e}")
    st.stop()

schema = get_df_schema(df)

# Model: gemini-2.0-flash-lite (free tier)

# ── Dynamic suggested queries (dataset-aware) ─────────────────────────────────
st.markdown('<div class="section-title">💡 Suggested queries for this dataset</div>', unsafe_allow_html=True)

# Regenerate suggestions when dataset changes
current_df_sig = f"{st.session_state.df_name}_{len(df)}_{list(df.columns)}"
if st.session_state.suggestions_for_df != current_df_sig:
    with st.spinner("◈ Generating smart suggestions for your dataset…"):
        st.session_state.suggested_queries = generate_suggested_queries(df, client)
        st.session_state.suggestions_for_df = current_df_sig

example_queries = st.session_state.suggested_queries or [
    "Show data distribution", "Count by category",
    "Compare numeric columns", "Show top 10 rows",
    "Distribution of values", "Correlation analysis",
    "Summary statistics", "Show breakdown by group",
]

# Render pill buttons
pill_cols = st.columns(4)
for i, q in enumerate(example_queries):
    if pill_cols[i % 4].button(q, key=f"pill_{i}", use_container_width=True):
        st.session_state.query_input = q

# ── Demo Mode banner ─────────────────────────────────────────────────────────
DEMO_QUERIES = [
    "Show total revenue by product category as a bar chart",
    "Monthly revenue trend broken down by region for all quarters",
    "Compare revenue vs profit by quarter, show top sales rep and customer segment breakdown",
]

if st.session_state.get("demo_mode"):
    step = st.session_state.demo_step
    if step < len(DEMO_QUERIES):
        st.markdown(f"""
        <div style="background:rgba(108,99,255,0.1);border:1px solid rgba(108,99,255,0.35);
                    border-radius:10px;padding:12px 16px;margin-bottom:1rem;">
          <span style="color:#8b85ff;font-size:0.72rem;font-weight:700;letter-spacing:0.1em;
                       text-transform:uppercase;">🎬 Demo Mode — Query {step+1} of {len(DEMO_QUERIES)}</span>
          <p style="color:#e8eaf0;margin:4px 0 0;font-size:0.9rem;">{DEMO_QUERIES[step]}</p>
        </div>
        """, unsafe_allow_html=True)
        st.session_state.query_input = DEMO_QUERIES[step]
        st.session_state.demo_step += 1
        if st.session_state.demo_step >= len(DEMO_QUERIES):
            st.session_state.demo_mode = False
    else:
        st.session_state.demo_mode = False

# ── Query input ────────────────────────────────────────────────────────────────
st.markdown('<div class="section-title">🔍 Ask Your Data</div>', unsafe_allow_html=True)

with st.form("query_form", clear_on_submit=True):
    inp_col, btn_col = st.columns([5, 1])
    with inp_col:
        user_query = st.text_input(
            "Query",
            value=st.session_state.query_input,
            placeholder="e.g. Show me monthly sales revenue for Q3 broken down by region…",
            label_visibility="collapsed",
        )
    with btn_col:
        submitted = st.form_submit_button("Generate ↗", use_container_width=True)

st.session_state.query_input = ""

# ── Process query ──────────────────────────────────────────────────────────────
VAGUE_PATTERNS = [
    "show me something", "anything interesting", "what can you do",
    "hello", "hi ", "test", "help me", "show everything",
    "make a chart", "give me a graph", "show me a chart",
]

if submitted and user_query.strip():
    # Vague query guard — give helpful nudge instead of failing
    query_lower = user_query.lower().strip()
    is_vague = len(query_lower) < 8 or any(p in query_lower for p in VAGUE_PATTERNS)
    if is_vague:
        st.warning(f"""⚠️ Your query seems too vague. Try being more specific, for example:
- *"Show count of each category as a pie chart"*
- *"Compare revenue by region as a bar chart"*
- *"Show trend of sales over time"*""")
    else:
        st.session_state.chat_history.append({"role": "user", "content": user_query})

    if not is_vague:
     with st.spinner("◈ DataMind is thinking…"):
        try:
            # Try FastAPI backend first; fall back to direct Gemini call
            result = None
            if st.session_state.get("api_session_id"):
                try:
                    resp = http.post(f"{API_BASE}/query", json={
                        "session_id": st.session_state.api_session_id,
                        "query": user_query,
                        "api_key": api_key,
                        "history": st.session_state.chat_history[:-1],
                    }, timeout=30)
                    if resp.status_code == 200:
                        result = resp.json()
                except Exception:
                    pass  # fall through to direct call

            if result is None:
                result = call_gemini(client, user_query, schema, st.session_state.chat_history[:-1])

            assistant_summary = result.get("summary", "Dashboard generated.")
            st.session_state.chat_history.append({"role": "model", "content": assistant_summary})
            st.session_state.render_history.append({"query": user_query, "result": result})

            # Always log query to backend SQLite (even for direct Gemini calls)
            sid = st.session_state.get("api_session_id") or st.session_state.get("sample_session_id")
            if sid:
                try:
                    http.post(f"{API_BASE}/log", json={
                        "session_id": sid,
                        "query": user_query,
                        "result": result,
                    }, timeout=5)
                except Exception:
                    pass
        except json.JSONDecodeError as e:
            st.error(f"⚠ Could not parse AI response. Please try rephrasing your query. ({e})")
        except Exception as e:
                st.error(f"⚠ Error: {e}")

# ── Render dashboards ──────────────────────────────────────────────────────────
if st.session_state.render_history:
    # Show latest dashboard prominently; older ones collapsed
    for idx, entry in enumerate(reversed(st.session_state.render_history)):
        is_latest = idx == 0
        query  = entry["query"]
        result = entry["result"]

        label = f"{'◈ ' if is_latest else ''}  {query}"
        with st.expander(label, expanded=is_latest):

            if not result.get("can_answer", True):
                st.markdown(f"""
                <div class="status-badge error">⚠ Cannot Answer</div>
                <p style="color:#8b90a0;margin-top:8px;">{result.get('error_message','This query cannot be answered with the available data.')}</p>
                """, unsafe_allow_html=True)
                continue

            # Dashboard title + summary
            st.markdown(f"""
            <div style="margin-bottom:1rem;">
              <h2 style="font-family:Syne,sans-serif;font-size:1.25rem;font-weight:700;
                         color:#e8eaf0;margin:0 0 6px;">{result.get('title','Dashboard')}</h2>
              <p style="color:#8b90a0;font-size:0.875rem;margin:0;">{result.get('summary','')}</p>
            </div>
            """, unsafe_allow_html=True)

            # KPI row
            kpis = result.get("kpis", [])
            if kpis:
                kpi_cols = st.columns(min(len(kpis), 4))
                for ki, kpi in enumerate(kpis[:4]):
                    val = compute_kpi(df, kpi)
                    with kpi_cols[ki]:
                        st.markdown(f"""
                        <div class="metric-card">
                          <div class="metric-label">{kpi.get('label','KPI')}</div>
                          <div class="metric-value">{val}</div>
                        </div>
                        """, unsafe_allow_html=True)

            st.markdown("")  # spacer

            # Charts
            charts = result.get("charts", [])
            if not charts:
                st.info("No charts were generated for this query.")
                continue

            # Layout: 1 chart = full width, 2+ = 2-col grid
            n = len(charts)
            if n == 1:
                fig = render_chart(df, charts[0])
                if fig:
                    st.markdown('<div class="chart-container">', unsafe_allow_html=True)
                    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": True, "scrollZoom": True})
                    st.markdown('</div>', unsafe_allow_html=True)
                    insight = charts[0].get("insight", "")
                    if insight:
                        st.markdown(f'<p style="color:#8b90a0;font-size:0.8rem;margin-top:4px;">💡 {insight}</p>',
                                    unsafe_allow_html=True)
                else:
                    st.warning("Could not render chart — please rephrase.")
            else:
                # 2-column grid
                left_col, right_col = st.columns(2)
                for ci, chart in enumerate(charts):
                    container = left_col if ci % 2 == 0 else right_col
                    with container:
                        fig = render_chart(df, chart)
                        if fig:
                            st.markdown('<div class="chart-container">', unsafe_allow_html=True)
                            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": True})
                            st.markdown('</div>', unsafe_allow_html=True)
                            insight = chart.get("insight", "")
                            if insight:
                                st.markdown(f'<p style="color:#8b90a0;font-size:0.8rem;margin-top:2px;">💡 {insight}</p>',
                                            unsafe_allow_html=True)
                        else:
                            st.warning(f"Could not render: {chart.get('title','Chart')}")

            # Download option
            st.markdown("")
            dl_buf = io.BytesIO()
            df.to_csv(dl_buf, index=False)
            st.download_button(
                "⬇ Download filtered data as CSV",
                dl_buf.getvalue(),
                file_name="datamind_export.csv",
                mime="text/csv",
                key=f"dl_{idx}",
            )

# ── Chat history ───────────────────────────────────────────────────────────────
if st.session_state.chat_history:
    st.markdown('<div class="section-title">💬 Conversation History</div>', unsafe_allow_html=True)
    with st.expander("View conversation", expanded=False):
        for msg in st.session_state.chat_history:
            if msg["role"] == "user":
                st.markdown(f"""
                <div class="chat-label user">You</div>
                <div class="chat-user">{msg['content']}</div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class="chat-label ai">DataMind AI</div>
                <div class="chat-ai">{msg['content']}</div>
                """, unsafe_allow_html=True)

# ── Raw data preview ───────────────────────────────────────────────────────────
with st.expander("🗂 Raw data preview", expanded=False):
    st.markdown(f'<p style="color:#555a6a;font-size:0.8rem;">Showing first 100 rows of <strong>{st.session_state.df_name}</strong></p>', unsafe_allow_html=True)
    st.dataframe(df.head(100), use_container_width=True, height=280)