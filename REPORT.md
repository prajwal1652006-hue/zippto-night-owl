# Zippto Night Owl: report

Live dashboard: https://zippto-night-owl-yp8xwyswbmatzphfxnmhwu.streamlit.app/
Code: [clean.py](clean.py), [analyze.py](analyze.py), [experiment.py](experiment.py). Answers with SQL: [answers.md](answers.md)

## CFO memo

**Decision:** End free night delivery now. Keep night delivery with the ₹25 fee in Bengaluru and Mumbai. In Gurugram and Hyderabad, run a 4-week trial with fewer night stores and pause night delivery there if margin stays negative.

**Evidence** (8 weeks from 28 September)
1. Night orders lost ₹21.52 each (about ₹6.3 lakh in total). Day orders made ₹97.17 each.
2. Free delivery raised night orders per user by 14.9%, but the lift fell from 37% in week 1 to 0% in week 8. It cut night margin per user before store cost by 31%.
3. With the fee, night margin per order is positive in Bengaluru (₹10.6) and Mumbai (₹4.4), but negative in Gurugram (−₹37.3) and Hyderabad (−₹38.7).

**Expected effect:** ending free delivery should reduce the 8-week night loss from ₹6.3 lakh to roughly ₹2.5–3.7 lakh, assuming similar demand, costs and store count. It does not make nights profitable overall.

**Risks**
- Night customers repeat often (85.7% ordered twice or more). Cutting night service could affect loyalty, which this data cannot measure.
- Eight weeks is too short to judge long-term habits.
- The experiment tested the delivery fee, not the effect of closing night delivery.
- With fewer stores, delivery times and rider costs could rise.

## Data quality

| Issue | Rows affected | Fix |
|---|---|---|
| UTC timestamps mixed with IST | 102,224 raw | Added 5:30 to timestamps ending in Z |
| City spelling variants | 102,359 raw | Mapped to 4 city names |
| Duplicate order IDs | 3,702 (1,133 identical in raw file; the rest differ only in format) | Kept one row per order ID |
| Test orders | 900 after deduplication (917 raw rows) | Removed |
| Refunds as negative rows | 10,128 raw, 10,005 after cleaning | Stored separately, linked to the parent order |
| Cancelled orders | 8,793 raw, 8,661 after cleaning | Excluded |

After cleaning, no UTC stamps or city variants remain. No unknown customer, store or rider IDs were found in delivered orders.

| Step | Rows left |
|---|---|
| Raw | 340,249 |
| Duplicates removed | 336,547 |
| Test orders removed | 335,647 |
| Delivered orders (refunds and cancellations set aside) | 316,981 |

## Unit economics

Margin = 22% × (GMV − discount) + delivery fee − rider cost by hour − ₹7 packaging − night store cost (₹2,300 per store-night, including empty nights).

Margin per order (₹) since launch, by hour band and city:

| Hour band | Bengaluru | Gurugram | Hyderabad | Mumbai | All |
|---|---|---|---|---|---|
| 00–04 (night) | −1.8 | −50.7 | −52.1 | −9.4 | −21.5 |
| 06–12 | 97.7 | 98.1 | 96.9 | 97.6 | 97.6 |
| 12–17 | 99.5 | 99.3 | 98.1 | 98.4 | 98.9 |
| 17–22 | 97.0 | 98.0 | 98.0 | 97.7 | 97.6 |
| 22–24 | 88.9 | 90.3 | 91.4 | 90.4 | 90.0 |

**Night orders are not margin-positive.** Refunds are not deducted, as the cost sheet's revenue formula leaves them out. Deducting the lost 22% share would make the night figure about −₹24.4.

## 12 questions

| # | Question | Answer |
|---|---|---|
| 1 | Delivered orders | 316,981 |
| 2 | Net GMV since launch | Bengaluru ₹32,123,772; Mumbai ₹29,164,027; Gurugram ₹17,017,373; Hyderabad ₹16,815,853 |
| 3 | Night share | 16.89% |
| 4 | AOV night / day | ₹475.08 / ₹575.30 |
| 5 | On-time night / day | 80.31% / 66.58% |
| 6 | Margin per order night / day | −₹21.52 / ₹97.17 |
| 7 | Worst night city | Hyderabad (−₹52.14) |
| 8 | Night repeat rate | 85.72% |
| 9 | Refund rate night / day | 2.72% / 1.81% |
| 10 | Duplicates removed | 3,702 |
| 11 | Raw UTC rows | 102,224 |
| 12 | Night orders per user, free / control | 0.7467 / 0.6501 (+14.85%) |

The query for each answer is in the appendix at the end of this report.

## Experiment

21,098 users had free delivery and 20,902 were controls. Sample ratio (p = 0.34), city mix (p = 0.49) and pre-launch orders and GMV were balanced. Account age differed by about 3 days (p = 0.009).

| Measure | Difference (95% CI) | p-value |
|---|---|---|
| Conversion to night ordering | +0.35 points (−0.43 to 1.14) | 0.38 |
| Night orders per user | +0.097 (0.067 to 0.126) | < 0.001 |
| Night AOV | +₹0.99 (−4.21 to 6.19) | 0.71 |
| Night margin per order, before store cost | −₹24.73 (−25.87 to −23.59) | < 0.001 |
| Night margin per user, before store cost | −₹12.48 (−14.16 to −10.80) | < 0.001 |

The weekly lift faded from 37% to 0%, a clear novelty effect. Full tables: [experiment.md](experiment.md).

## AI judgment

**Where AI helped:** Codex wrote the first cleaning script. Claude helped plan the method and wrote the analysis, experiment and dashboard code and the draft of this report. VS Code Copilot applied one fix to the cleaning script.

**How it was checked:** the cleaning script stops on unknown cities or statuses; row counts add up at each step; the dashboard data step checks that store cost totals correctly; results on my laptop matched Claude's test run.

A second script using only Python's standard library, also written by Claude, recomputed questions 1–6 and 8–12 from the raw CSV, and the results matched.

**Where AI was wrong**
- Codex's script was not run when written. It missed five city spellings and the cancelled status, and its checks stopped both.
- Claude pinned pyarrow 27.0.0, which conflicts with Streamlit 1.69.0. The Render build failed until it was changed to 26.0.1.

**My role:** I ran each step of the pipeline, deployed the dashboard, tested the chat with known answers, reran the analysis from a fresh clone, and collected friends' feedback that led to design changes.

## Later additions

**Dashboard:** a headline result, a chart of night margin by city, and a weekly chart comparing free delivery with control.

**Ask the data:** Gemini turns a question into SQL and DuckDB runs it on the cleaned data. Only a single SELECT is allowed, with no file or internet access. Claude wrote the code.

**What went wrong and was fixed**
- The chat first ranked cities by total margin instead of margin per order, and named Gurugram instead of Hyderabad. I added a rule to its instructions.
- Gemini sometimes returned 503 (busy), so an automatic retry was added.
- Render showed 502 errors (cause not confirmed), so the dashboard moved to Streamlit Community Cloud.

## Appendix: answer queries

### 1. Delivered orders (16 weeks)

```
 orders
 316981
```

```sql
SELECT count(*) AS orders FROM orders
```

### 2. Net GMV by city

```
     city     net_gmv
Bengaluru 32123771.74
   Mumbai 29164027.49
 Gurugram 17017372.66
Hyderabad 16815852.52
```

```sql
SELECT city, round(sum(gmv - refund), 2) AS net_gmv FROM s GROUP BY city ORDER BY net_gmv DESC
```

### 3. Night order share %

```
  pct
16.89
```

```sql
SELECT round(100 * avg((period = 'night')::INT), 2) AS pct FROM s
```

### 4. AOV

```
period    aov
   day 575.30
 night 475.08
```

```sql
SELECT period, round(avg(gmv), 2) AS aov FROM s GROUP BY period ORDER BY period
```

### 5. On-time %

```
period   pct
   day 66.58
 night 80.31
```

```sql
SELECT period, round(100 * avg((delivered_minutes <= promised_minutes)::INT), 2) AS pct FROM s GROUP BY period ORDER BY period
```

### 6. Contribution margin per order

```
period  margin_per_order
   day             97.17
 night            -21.52
```

```sql
SELECT period,
  round((sum(revenue - rider_cost - 7.0)
         - CASE WHEN period = 'night' THEN (SELECT sum(night_cost) FROM store_cost) ELSE 0 END)
        / count(*), 2) AS margin_per_order
FROM s GROUP BY period ORDER BY period
```

### 7. Night margin per order by city

```
     city  margin_per_order
Hyderabad            -52.14
 Gurugram            -50.65
   Mumbai             -9.41
Bengaluru             -1.77
```

```sql
SELECT city, round((sum(revenue - rider_cost - 7.0) - any_value(night_cost))
          / count(*), 2) AS margin_per_order
   FROM s JOIN store_cost USING (city) WHERE period = 'night' GROUP BY city ORDER BY margin_per_order
```

### 8. Night repeat rate %

```
  pct
85.72
```

```sql
SELECT round(100 * avg((n >= 2)::INT), 2) AS pct FROM
   (SELECT customer_id, count(*) AS n FROM s WHERE period = 'night' GROUP BY customer_id)
```

### 9. Refund rate %

```
period  pct
   day 1.81
 night 2.72
```

```sql
SELECT period, round(100 * sum(refund) / sum(gmv), 2) AS pct FROM s GROUP BY period ORDER BY period
```

### 10. Duplicate rows removed

```
 duplicates
       3702
```

```sql
SELECT count(*) - count(DISTINCT order_id) AS duplicates FROM raw
```

### 11. Raw UTC rows

```
 utc_rows
   102224
```

```sql
SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z'
```

### 12. Night orders per assigned user

```
experiment_group  per_user  lift_pct
         control    0.6501      0.00
   free_delivery    0.7467     14.85
```

```sql
WITH g AS (
     SELECT e.experiment_group, count(s.order_id) * 1.0 / count(DISTINCT e.customer_id) AS per_user
     FROM exp e LEFT JOIN s ON s.customer_id = e.customer_id AND s.period = 'night'
     GROUP BY 1)
   SELECT experiment_group, round(per_user, 4) AS per_user,
          round(100 * (per_user / (SELECT per_user FROM g WHERE experiment_group = 'control') - 1), 2) AS lift_pct
   FROM g ORDER BY 1
```

### Shared views used above

```sql
CREATE VIEW s AS SELECT o.*, CASE  WHEN (("hour"(o.created_at) < 4)) THEN ('night') ELSE 'day' END AS period, COALESCE(r.refund, 0) AS refund, ((0.22 * (o.gmv - o.discount)) + o.delivery_fee) AS revenue, c.rider_cost_per_order AS rider_cost FROM ((orders AS o INNER JOIN rider AS c ON ((c."hour" = "hour"(o.created_at)))) LEFT JOIN (SELECT "replace"(order_id, '-R', '') AS order_id, (-(sum(gmv))) AS refund FROM refunds GROUP BY 1) AS r USING (order_id)) WHERE (o.created_at >= CAST('2026-09-28' AS TIMESTAMP));
CREATE VIEW store_cost AS SELECT city, ((count_star() * 2300.0) * (SELECT (date_diff('day', CAST('2026-09-28' AS DATE), CAST(max(created_at) AS DATE)) + 1) FROM s)) AS night_cost FROM stores WHERE night_enabled GROUP BY city;
```

## Bonus
Day ordering and the 4-week forecast: [BONUS.md](BONUS.md)


