"""Answer the 12 business questions. Run after clean.py:  py analyze.py"""
import json
from pathlib import Path
import duckdb
import pandas as pd

DATA = Path(__file__).resolve().parent / "data"
cost = json.loads((DATA / "cost_sheet.json").read_text())
con = duckdb.connect()

# Keep IST wall-clock time and drop the time zone label, so SQL cannot shift it.
for name, file in [("orders", "cleaned_orders.parquet"), ("refunds", "refunds.parquet")]:
    df = pd.read_parquet(DATA / file)
    df["created_at"] = df["created_at"].dt.tz_localize(None)
    con.register(name, df)
for name, file in [("stores", "stores.csv"), ("rider", "cost_rider_by_hour.csv"),
                   ("exp", "experiment_assignment.csv"), ("raw", "orders.csv")]:
    con.register(name, pd.read_csv(DATA / file))

# Orders since launch. A refund counts against its parent order (order_id without -R).
con.execute(f"""
CREATE VIEW s AS
SELECT o.*, CASE WHEN hour(o.created_at) < 4 THEN 'night' ELSE 'day' END AS period,
       COALESCE(r.refund, 0) AS refund,
       {cost['gross_margin_on_goods']} * (o.gmv - o.discount) + o.delivery_fee AS revenue,
       c.rider_cost_per_order AS rider_cost
FROM orders o
JOIN rider c ON c.hour = hour(o.created_at)
LEFT JOIN (SELECT replace(order_id, '-R', '') AS order_id, -sum(gmv) AS refund
           FROM refunds GROUP BY 1) r USING (order_id)
WHERE o.created_at >= TIMESTAMP '2026-09-28'
""")

# Night store cost: every night-enabled store, every night since launch, even with no orders.
con.execute(f"""
CREATE VIEW store_cost AS
SELECT city, count(*) * {cost['night_store_cost_per_store_per_night_inr']}
       * (SELECT date_diff('day', DATE '2026-09-28', max(created_at)::DATE) + 1 FROM s) AS night_cost
FROM stores WHERE night_enabled GROUP BY city
""")

margin = f"""
SELECT period,
  round((sum(revenue - rider_cost - {cost['packaging_cost_per_order']})
         - CASE WHEN period = 'night' THEN (SELECT sum(night_cost) FROM store_cost) ELSE 0 END)
        / count(*), 2) AS margin_per_order
FROM s GROUP BY period ORDER BY period"""

Q = {
 "1. Delivered orders (16 weeks)": "SELECT count(*) AS orders FROM orders",
 "2. Net GMV by city": "SELECT city, round(sum(gmv - refund), 2) AS net_gmv FROM s GROUP BY city ORDER BY net_gmv DESC",
 "3. Night order share %": "SELECT round(100 * avg((period = 'night')::INT), 2) AS pct FROM s",
 "4. AOV": "SELECT period, round(avg(gmv), 2) AS aov FROM s GROUP BY period ORDER BY period",
 "5. On-time %": "SELECT period, round(100 * avg((delivered_minutes <= promised_minutes)::INT), 2) AS pct FROM s GROUP BY period ORDER BY period",
 "6. Contribution margin per order": margin,
 "7. Night margin per order by city": f"""
   SELECT city, round((sum(revenue - rider_cost - {cost['packaging_cost_per_order']}) - any_value(night_cost))
          / count(*), 2) AS margin_per_order
   FROM s JOIN store_cost USING (city) WHERE period = 'night' GROUP BY city ORDER BY margin_per_order""",
 "8. Night repeat rate %": """
   SELECT round(100 * avg((n >= 2)::INT), 2) AS pct FROM
   (SELECT customer_id, count(*) AS n FROM s WHERE period = 'night' GROUP BY customer_id)""",
 "9. Refund rate %": "SELECT period, round(100 * sum(refund) / sum(gmv), 2) AS pct FROM s GROUP BY period ORDER BY period",
 "10. Duplicate rows removed": "SELECT count(*) - count(DISTINCT order_id) AS duplicates FROM raw",
 "11. Raw UTC rows": "SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z'",
 "12. Night orders per assigned user": """
   WITH g AS (
     SELECT e.experiment_group, count(s.order_id) * 1.0 / count(DISTINCT e.customer_id) AS per_user
     FROM exp e LEFT JOIN s ON s.customer_id = e.customer_id AND s.period = 'night'
     GROUP BY 1)
   SELECT experiment_group, round(per_user, 4) AS per_user,
          round(100 * (per_user / (SELECT per_user FROM g WHERE experiment_group = 'control') - 1), 2) AS lift_pct
   FROM g ORDER BY 1""",
}

out = ["# Answers to the 12 questions"]
for title, sql in Q.items():
    result = con.execute(sql).df().to_string(index=False)
    print(f"\n{title}\n{result}")
    out.append(f"\n## {title}\n\n```\n{result}\n```\n\n```sql\n{sql.strip()}\n```")
views = con.execute("SELECT sql FROM duckdb_views() WHERE view_name IN ('s','store_cost')").df()["sql"]
out.append("\n## Shared views used above\n\n```sql\n" + "\n".join(views) + "\n```")
Path("answers.md").write_text("\n".join(out), encoding="utf-8")
print("\nSaved answers.md")
