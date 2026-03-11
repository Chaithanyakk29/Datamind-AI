"""
DataMind AI — FastAPI Backend
Handles: LLM queries, data processing, SQLite storage, schema extraction
Frontend (Streamlit app.py) calls this API at http://localhost:8000
"""

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import pandas as pd
import sqlite3
import json
import re
import io
import os
import uuid
from typing import Optional
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="DataMind AI API", version="1.0.0")

# Allow Streamlit frontend to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── In-memory session store (dataset per session) ─────────────────────────────
# Maps session_id -> {"df": DataFrame, "name": str}
DATA_STORE: dict = {}

# ── SQLite for query history ───────────────────────────────────────────────────
DB_PATH = "datamind_history.db"

def init_db():
    con = sqlite3.connect(DB_PATH)
    con.execute("""
        CREATE TABLE IF NOT EXISTS query_history (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            session   TEXT,
            query     TEXT,
            result    TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    con.commit()
    con.close()

init_db()

# ── Pydantic models ────────────────────────────────────────────────────────────
class QueryRequest(BaseModel):
    session_id: str
    query: str
    api_key: str
    history: list = []

class SuggestRequest(BaseModel):
    session_id: str
    api_key: str

class LogRequest(BaseModel):
    session_id: str
    query: str
    result: dict

# ── Helpers ────────────────────────────────────────────────────────────────────
def load_csv_smart(content: bytes) -> pd.DataFrame:
    for enc in ['utf-8', 'latin1', 'cp1252', 'iso-8859-1', 'utf-8-sig']:
        try:
            return pd.read_csv(io.BytesIO(content), encoding=enc)
        except Exception:
            continue
    raise ValueError("Could not decode CSV. Save it as UTF-8.")


def get_schema(df: pd.DataFrame) -> str:
    lines = [f"DataFrame: {len(df)} rows × {len(df.columns)} columns\n\nColumns:"]
    for col in df.columns:
        dtype = str(df[col].dtype)
        if df[col].dtype in ['int64', 'float64']:
            desc = f"numeric | min={df[col].min():.2f} max={df[col].max():.2f} mean={df[col].mean():.2f}"
        else:
            sample = df[col].dropna().unique()[:5].tolist()
            desc = f"categorical | {df[col].nunique()} unique | e.g. {sample}"
        lines.append(f"  • {col} ({dtype}): {desc}")
    lines.append("\nSample rows (first 3):")
    lines.append(df.head(3).to_string(index=False))
    return "\n".join(lines)


SYSTEM_PROMPT = """You are DataMind, an elite business intelligence AI.
Given a DataFrame schema and a user query, respond with ONLY a valid JSON object — no markdown, no extra text.

JSON structure:
{
  "title": "Dashboard title",
  "summary": "1-2 sentence executive summary",
  "charts": [
    {
      "id": "chart_1",
      "type": "bar|line|pie|scatter|area|histogram|box|heatmap|treemap|funnel",
      "title": "Chart title",
      "x_col": "column name or null",
      "y_col": "column name or null",
      "color_col": "column name or null",
      "agg": "sum|mean|count|max|min|none",
      "group_by": ["col1"],
      "sort_by": "value|name|none",
      "sort_asc": false,
      "top_n": null,
      "filter": {},
      "insight": "One key insight"
    }
  ],
  "kpis": [
    {"label": "KPI Name", "column": "col", "agg": "sum|mean|count", "format": "currency|percent|number", "filter": {}}
  ],
  "can_answer": true,
  "error_message": ""
}

CHART TYPE RULES (follow strictly):
- "count of X", "how many X", "proportion", "alive/not alive", "yes/no split" → pie (≤8 cats) or bar (>8)
- "trend", "over time", "by month/year", "stock", "sales growth" → line or area
- "compare", "top N", "ranking", "by region/category" → bar
- "distribution", "spread" → histogram or box
- "correlation", "relationship between" → scatter
- For COUNT: set agg="count", group_by=[x_col], y_col=x_col

Be precise. Never hallucinate column names."""


def call_gemini_api(api_key: str, prompt: str, history: list) -> dict:
    client = genai.Client(api_key=api_key)
    messages = []
    for h in history[-6:]:
        messages.append(types.Content(role=h["role"], parts=[types.Part(text=h["content"])]))
    messages.append(types.Content(role="user", parts=[types.Part(text=prompt)]))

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


def nan_safe(obj):
    """Recursively replace NaN/Inf with None so JSON serialization never fails."""
    import math
    if isinstance(obj, float):
        return None if (math.isnan(obj) or math.isinf(obj)) else obj
    if isinstance(obj, dict):
        return {k: nan_safe(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [nan_safe(i) for i in obj]
    return obj


# ── Routes ─────────────────────────────────────────────────────────────────────

@app.get("/")
def root():
    return {"status": "DataMind AI API running", "version": "1.0.0"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/upload")
async def upload_csv(file: UploadFile = File(...)):
    """Upload a CSV — stores it in memory and SQLite, returns session_id + schema."""
    content = await file.read()
    try:
        df = load_csv_smart(content)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    session_id = str(uuid.uuid4())
    DATA_STORE[session_id] = {"df": df, "name": file.filename}

    # Also persist to SQLite as a record
    con = sqlite3.connect(DB_PATH)
    con.execute(
        "INSERT INTO query_history (session, query, result) VALUES (?, ?, ?)",
        (session_id, f"[UPLOAD] {file.filename}", json.dumps({"rows": len(df), "cols": list(df.columns)}))
    )
    con.commit()
    con.close()

    # Replace NaN/Inf with None before JSON serialization
    preview = nan_safe(df.head(5).fillna("").to_dict(orient="records"))

    return {
        "session_id": session_id,
        "filename": file.filename,
        "rows": len(df),
        "columns": list(df.columns),
        "dtypes": {c: str(df[c].dtype) for c in df.columns},
        "schema": get_schema(df),
        "preview": preview,
        "null_counts": {c: int(df[c].isna().sum()) for c in df.columns},
    }


@app.post("/query")
async def run_query(req: QueryRequest):
    """Main endpoint: natural language → chart spec JSON."""
    if req.session_id not in DATA_STORE:
        raise HTTPException(status_code=404, detail="Session not found. Upload a CSV first.")

    df = DATA_STORE[req.session_id]["df"]
    schema = get_schema(df)
    prompt = f"DataFrame Schema:\n{schema}\n\nUser Query: {req.query}"

    try:
        result = call_gemini_api(req.api_key, prompt, req.history)
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=422, detail=f"AI response parse error: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    # Save to SQLite history
    con = sqlite3.connect(DB_PATH)
    con.execute(
        "INSERT INTO query_history (session, query, result) VALUES (?, ?, ?)",
        (req.session_id, req.query, json.dumps(result))
    )
    con.commit()
    con.close()

    return result


@app.post("/log")
async def log_query(req: LogRequest):
    """Save a query+result to SQLite history (called even for direct Gemini calls)."""
    con = sqlite3.connect(DB_PATH)
    # Upsert: only insert if this exact query isn't already logged for this session
    existing = con.execute(
        "SELECT id FROM query_history WHERE session=? AND query=? ORDER BY timestamp DESC LIMIT 1",
        (req.session_id, req.query)
    ).fetchone()
    if not existing:
        con.execute(
            "INSERT INTO query_history (session, query, result) VALUES (?, ?, ?)",
            (req.session_id, req.query, json.dumps(req.result))
        )
        con.commit()
    con.close()
    return {"status": "logged"}


@app.post("/suggest")
async def suggest_queries(req: SuggestRequest):
    """Generate dataset-aware suggested queries."""
    if req.session_id not in DATA_STORE:
        raise HTTPException(status_code=404, detail="Session not found.")

    df = DATA_STORE[req.session_id]["df"]
    cols = df.columns.tolist()
    dtypes = {c: str(df[c].dtype) for c in cols}
    sample_vals = {c: [str(v) for v in df[c].dropna().unique()[:4].tolist()] for c in cols}

    prompt = f"""Dataset columns: {cols}
Types: {dtypes}
Sample values: {sample_vals}
Rows: {len(df)}

Generate exactly 8 natural language questions for this dataset.
Rules: mix pie/count, trend (only if date cols exist), comparison, distribution.
Keep each under 10 words.
Return ONLY a JSON array of 8 strings."""

    try:
        client = genai.Client(api_key=req.api_key)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            config=types.GenerateContentConfig(temperature=0.3, max_output_tokens=512),
            contents=[types.Content(role="user", parts=[types.Part(text=prompt)])]
        )
        raw = response.text.strip()
        raw = re.sub(r'^```(?:json)?\s*', '', raw, flags=re.MULTILINE)
        raw = re.sub(r'\s*```$', '', raw, flags=re.MULTILINE)
        queries = json.loads(raw)
        if isinstance(queries, list):
            return {"queries": queries[:8]}
    except Exception:
        pass

    # Rule-based fallback
    num_cols = df.select_dtypes(include="number").columns.tolist()
    cat_cols = df.select_dtypes(exclude="number").columns.tolist()
    date_cols = [c for c in cols if any(k in c.lower() for k in ["date","time","year","month","day"])]
    suggestions = []
    if cat_cols:
        suggestions += [f"Count of each {cat_cols[0]}", f"Proportion of {cat_cols[0]} as pie chart"]
    if len(cat_cols) > 1:
        suggestions.append(f"Compare {cat_cols[0]} by {cat_cols[1]}")
    if num_cols:
        suggestions += [f"Distribution of {num_cols[0]}", f"Average {num_cols[0]} by {cat_cols[0] if cat_cols else 'group'}"]
    if len(num_cols) > 1:
        suggestions += [f"Correlation between {num_cols[0]} and {num_cols[1]}", f"Top 10 by {num_cols[0]}"]
    if date_cols:
        suggestions.append(f"Trend of {num_cols[0] if num_cols else 'count'} over {date_cols[0]}")
    while len(suggestions) < 8:
        suggestions.append(f"Show summary of {cols[len(suggestions) % len(cols)]}")
    return {"queries": suggestions[:8]}


@app.get("/history/{session_id}")
def get_history(session_id: str):
    """Return full query history for a session from SQLite."""
    con = sqlite3.connect(DB_PATH)
    rows = con.execute(
        "SELECT id, query, result, timestamp FROM query_history WHERE session=? ORDER BY timestamp ASC",
        (session_id,)
    ).fetchall()
    con.close()

    history = []
    for r in rows:
        query_text = r[1]
        is_upload = query_text.startswith("[UPLOAD]")
        try:
            result_data = json.loads(r[2]) if r[2] else {}
        except Exception:
            result_data = {}
        history.append({
            "id": r[0],
            "type": "upload" if is_upload else "query",
            "query": query_text,
            "timestamp": r[3],
            "charts_generated": len(result_data.get("charts", [])) if not is_upload else 0,
            "summary": result_data.get("summary", "") if not is_upload else f"File uploaded: {query_text}",
            "can_answer": result_data.get("can_answer", True) if not is_upload else True,
        })
    return {
        "session_id": session_id,
        "total_records": len(history),
        "uploads": sum(1 for h in history if h["type"] == "upload"),
        "queries": sum(1 for h in history if h["type"] == "query"),
        "history": history
    }


@app.get("/history")
def get_all_history():
    """Return all history across all sessions — useful for admin/demo."""
    con = sqlite3.connect(DB_PATH)
    rows = con.execute(
        "SELECT id, session, query, result, timestamp FROM query_history ORDER BY timestamp DESC LIMIT 50"
    ).fetchall()
    con.close()
    history = []
    for r in rows:
        try:
            result_data = json.loads(r[3]) if r[3] else {}
        except Exception:
            result_data = {}
        history.append({
            "id": r[0],
            "session_id": r[1][:8] + "...",
            "type": "upload" if r[2].startswith("[UPLOAD]") else "query",
            "query": r[2],
            "timestamp": r[4],
            "summary": result_data.get("summary", ""),
        })
    return {"total": len(history), "history": history}


@app.get("/sessions")
def list_sessions():
    """List active in-memory sessions with query counts from SQLite."""
    con = sqlite3.connect(DB_PATH)
    result = []
    for k, v in DATA_STORE.items():
        query_count = con.execute(
            "SELECT COUNT(*) FROM query_history WHERE session=? AND query NOT LIKE '[UPLOAD]%'",
            (k,)
        ).fetchone()[0]
        result.append({
            "session_id": k,
            "filename": v["name"],
            "rows": len(v["df"]),
            "queries_run": query_count,
        })
    con.close()
    return {"total_sessions": len(result), "sessions": result}


@app.delete("/sessions/clear")
def clear_old_sessions():
    """Clear all in-memory sessions and duplicate SQLite records. Use to reset state."""
    DATA_STORE.clear()
    con = sqlite3.connect(DB_PATH)
    # Keep only the most recent record per (session, query) pair — remove duplicates
    con.execute("""
        DELETE FROM query_history WHERE id NOT IN (
            SELECT MAX(id) FROM query_history GROUP BY session, query
        )
    """)
    deleted = con.execute("SELECT changes()").fetchone()[0]
    con.commit()
    con.close()
    return {"status": "cleared", "sessions_removed": "all in-memory", "duplicate_records_removed": deleted}