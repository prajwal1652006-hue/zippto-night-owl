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
Table data_quality(step, row_count) records the cleaning: use it for questions about cleaning,
duplicates, test orders, time zones, city names or rows removed.
Users may misspell or use old city names: Bangalore, banglore or blr mean Bengaluru; Bombay means
Mumbai; Gurgaon means Gurugram; hyd means Hyderabad.
For a broad question (such as 'tell me about' a city), return a summary like this, changing the city:
SELECT city, CASE WHEN hour < 4 THEN 'night' ELSE 'day' END AS period, count(*) AS orders,
round(avg(gmv),2) AS aov, round(avg(margin),2) AS margin_per_order, round(100*avg(on_time::INT),2) AS on_time_pct
FROM orders WHERE week >= 9 AND city = 'Bengaluru' GROUP BY city, period ORDER BY period
For a broad question about the whole business, use the same query without the city filter and column.
Only if the question is unrelated to this data, reply: SELECT 'This data cannot answer that' AS note"""

@st.cache_resource
def load():
    path = Path(__file__).parents[1] / "dashboard_data" / "orders.parquet"
    return pd.read_parquet(path).rename(columns={"group": "experiment_group"})

CLEANING = pd.DataFrame([
    ("raw rows", 340249), ("UTC rows converted to IST", 102224), ("city spelling variants fixed", 102359),
    ("duplicate rows removed", 3702), ("test rows removed", 900),
    ("total rows removed (duplicates and test)", 4602), ("refund rows kept separately", 10005),
    ("cancelled rows excluded", 8661), ("delivered orders after cleaning", 316981)],
    columns=["step", "row_count"])

def ask_ai(rules, question):
    body = {"system_instruction": {"parts": [{"text": rules}]},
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

def write_sql(question):
    return ask_ai(RULES, question)

def explain(question, result):
    rules = ("Answer the question in one or two simple sentences for a non-technical reader, "
             "using only the result given. Money is in rupees. A negative margin is a loss. "
             "If the result does not answer it, say so.")
    return ask_ai(rules, f"Question: {question}\nResult:\n{result.head(20).to_csv(index=False)}")

def run_sql(sql):
    # Safety: one SELECT only, and no access to files or the internet.
    statements = duckdb.extract_statements(sql)
    if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
        raise ValueError("Only a single SELECT query is allowed")
    con = duckdb.connect(config={"enable_external_access": False, "memory_limit": "150MB", "threads": 1})
    con.register("orders", load())
    con.register("data_quality", CLEANING)
    return con.execute(sql).fetch_df_chunk()

st.title("Ask the data")
st.write("Try: *Tell me about Bangalore* · *Which city loses the most per night order?* · "
         "*How many duplicate rows were removed?*")
st.caption("AI writes the query, so it can be wrong. Check the table and SQL with each answer. "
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
        result = run_sql(sql)
        if list(result.columns) == ["note"]:
            st.warning("I can only answer questions about Zippto's orders and data cleaning. "
                       "Try one of the examples above.")
            st.stop()
        try:
            st.success(explain(question, result))
            st.caption("This sentence is written by AI. The table below is the actual result.")
        except Exception:
            st.caption("A summary is not available right now. Here is the result.")
        st.dataframe(result, hide_index=True)
    except Exception as error:
        st.error(f"Could not answer. Try rephrasing. ({type(error).__name__})")
    if sql:
        with st.expander("See the SQL query"):
            st.code(sql, language="sql")
