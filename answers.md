# Answers to the 12 questions

## 1. Delivered orders (16 weeks)

```
 orders
 316981
```

```sql
SELECT count(*) AS orders FROM orders
```

## 2. Net GMV by city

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

## 3. Night order share %

```
  pct
16.89
```

```sql
SELECT round(100 * avg((period = 'night')::INT), 2) AS pct FROM s
```

## 4. AOV

```
period    aov
   day 575.30
 night 475.08
```

```sql
SELECT period, round(avg(gmv), 2) AS aov FROM s GROUP BY period ORDER BY period
```

## 5. On-time %

```
period   pct
   day 66.58
 night 80.31
```

```sql
SELECT period, round(100 * avg((delivered_minutes <= promised_minutes)::INT), 2) AS pct FROM s GROUP BY period ORDER BY period
```

## 6. Contribution margin per order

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

## 7. Night margin per order by city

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

## 8. Night repeat rate %

```
  pct
85.72
```

```sql
SELECT round(100 * avg((n >= 2)::INT), 2) AS pct FROM
   (SELECT customer_id, count(*) AS n FROM s WHERE period = 'night' GROUP BY customer_id)
```

## 9. Refund rate %

```
period  pct
   day 1.81
 night 2.72
```

```sql
SELECT period, round(100 * sum(refund) / sum(gmv), 2) AS pct FROM s GROUP BY period ORDER BY period
```

## 10. Duplicate rows removed

```
 duplicates
       3702
```

```sql
SELECT count(*) - count(DISTINCT order_id) AS duplicates FROM raw
```

## 11. Raw UTC rows

```
 utc_rows
   102224
```

```sql
SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z'
```

## 12. Night orders per assigned user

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

## Shared views used above

```sql
CREATE VIEW s AS SELECT o.*, CASE  WHEN (("hour"(o.created_at) < 4)) THEN ('night') ELSE 'day' END AS period, COALESCE(r.refund, 0) AS refund, ((0.22 * (o.gmv - o.discount)) + o.delivery_fee) AS revenue, c.rider_cost_per_order AS rider_cost FROM orders AS o INNER JOIN rider AS c ON ((c."hour" = "hour"(o.created_at))) LEFT JOIN (SELECT "replace"(order_id, '-R', '') AS order_id, -(sum(gmv)) AS refund FROM refunds GROUP BY 1) AS r USING (order_id) WHERE (o.created_at >= CAST('2026-09-28' AS TIMESTAMP));
CREATE VIEW store_cost AS SELECT city, ((count_star() * 2300.0) * (SELECT (date_diff('day', CAST('2026-09-28' AS "DATE"), CAST(max(created_at) AS "DATE")) + 1) FROM s)) AS night_cost FROM stores WHERE night_enabled GROUP BY city;
```