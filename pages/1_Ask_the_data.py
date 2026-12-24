"""Ask a question in plain English: the AI writes SQL, DuckDB runs it on our data."""
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st

MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite")
RULES = """Write one DuckDB SELECT query that answers the question. Reply with SQL only.
Table orders (delivered, cleaned orders), one row per order:
customer (id), city (Bengaluru, Mumbai, Gurugram, Hyderabad), store_id, week (1-16; night delivery
launched in week 9, so 'since launch' means week >= 9), hour (0-23 IST; night means hour < 4),
experiment_group ('control' or 'free_delivery'), gmv (Rs), refund (Rs refunded for this order),
margin (Rs per order after rider, packaging and night store cost), on_time (boolean).
Margin means per order: use avg(margin) unless a total is asked. AOV is avg(gmv). Net GMV is sum(gmv - refund). Use since launch unless asked otherwise.
If the table cannot answer the question, reply: SELECT 'This data cannot answer that' AS note"""

@st.cache_resource
def load():
    path = Path(__file__).parents[1] / "dashboard_data" / "orders.parquet"
    return pd.read_parquet(path).rename(columns={"group": "experiment_group"})

def write_sql(question):
    body = {"system_instruction": {"parts": [{"text": RULES}]},
            "contents": [{"parts": [{"text": question}]}],
            "generationConfig": {"temperature": 0}}
    request = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": os.environ["GEMINI_API_KEY"]})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                parts = json.load(response)["candidates"][0]["content"]["parts"]
            break
        except urllib.error.HTTPError as error:
            # Retry only temporary errors (busy server or per-minute limit).
            if error.code not in (429, 500, 503) or attempt == 2:
                raise
            time.sleep(2 * (attempt + 1))
    text = "".join(p.get("text", "") for p in parts)
    return text.replace("```sql", "").replace("```", "").strip()

def run_sql(sql):
    # Safety: one SELECT only, and no access to files or the internet.
    statements = duckdb.extract_statements(sql)
    if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
        raise ValueError("Only a single SELECT query is allowed")
    con = duckdb.connect(config={"enable_external_access": False, "memory_limit": "150MB", "threads": 1})
    con.register("orders", load())
    return con.execute(sql).fetch_df_chunk()

st.title("Ask the data")
st.caption("AI writes the query, so it can be wrong. Check the SQL shown with each answer. "
           "Do not type private information.")

with st.form("ask"):
    question = st.text_input("Question", placeholder="Which city has the lowest night margin?",
                             max_chars=300)
    asked = st.form_submit_button("Ask")

if asked and question:
    if "GEMINI_API_KEY" not in os.environ:
        st.error("The AI key is not set up on the server.")
        st.stop()
    sql = ""
    try:
        sql = write_sql(question)
        st.dataframe(run_sql(sql), hide_index=True)
    except Exception as error:
        st.error(f"Could not answer. Try rephrasing. ({type(error).__name__})")
    if sql:
        st.code(sql, language="sql")
