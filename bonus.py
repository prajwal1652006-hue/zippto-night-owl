"""Bonus: day ordering by night users, and a 4-week night demand forecast.  py bonus.py"""
from pathlib import Path
import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parent / "data"
L = pd.Timestamp("2026-09-28")
o = pd.read_parquet(DATA / "cleaned_orders.parquet")
o["t"] = o.created_at.dt.tz_localize(None)
night, day = o[(o.t >= L) & (o.t.dt.hour < 4)], o[o.t.dt.hour >= 4]

# 1. Day orders per customer, 8 weeks before vs 8 weeks after launch
ids = pd.read_csv(DATA / "customers.csv").customer_id
u = pd.DataFrame(index=ids)
u["before"] = day[day.t < L].groupby("customer_id").size().reindex(ids, fill_value=0)
u["after"] = day[day.t >= L].groupby("customer_id").size().reindex(ids, fill_value=0)
u["change"] = u.after - u.before
u["group"] = np.where(u.index.isin(night.customer_id), "night users", "others")
g = u.groupby("group")
table = g[["before", "after", "change"]].mean()
table["customers"] = g.size()
did = table.change["night users"] - table.change["others"]
se = np.sqrt((g.change.var() / g.size()).sum())

# 2. Forecast: average of the last 4 weeks for each city and weekday
daily = (night.groupby([night.t.dt.normalize().rename("date"), "city"]).size()
         .unstack(fill_value=0).asfreq("D", fill_value=0))

def forecast(history, dates):
    recent = history.iloc[-28:]
    means = recent.groupby(recent.index.dayofweek).mean()
    return pd.DataFrame(means.loc[dates.dayofweek].values, index=dates, columns=history.columns)

# Backtest: predict weeks 5-8 using weeks 1-4 only
actual = daily.iloc[28:]
pred = forecast(daily.iloc[:28], actual.index)
weekly = lambda d: d.groupby(np.arange(len(d)) // 7).sum()
error = (weekly(pred) - weekly(actual)).abs() / weekly(actual)
total_error = ((weekly(pred).sum(axis=1) - weekly(actual).sum(axis=1)).abs() / weekly(actual).sum(axis=1)).mean()

future = pd.date_range(daily.index[-1] + pd.Timedelta(days=1), periods=28)
fc = weekly(forecast(daily, future))
fc.index = [f"week of {d:%d %b}" for d in future[::7]]
city_error = error.mean()
rows = ["| Week | " + " | ".join(f"{c}" for c in fc.columns) + " | Total |",
        "|---" * (len(fc.columns) + 2) + "|"]
for week, r in fc.iterrows():
    rows.append(f"| {week} | " + " | ".join(f"{r[c]:.0f} (±{100*city_error[c]:.0f}%)" for c in fc.columns)
                + f" | {r.sum():.0f} |")

text = f"""# Bonus analysis

## Do night users order more during the day?

Day orders per customer, 8 weeks before and after launch:

```
{table.round(3).to_string()}
```

Difference in change (night users minus others): {did:+.3f} orders (95% CI {did-1.96*se:+.3f} to {did+1.96*se:+.3f}).

This is not proof of cause. Night users chose to order at night, and they are picked using their behaviour after launch.

## 4-week night demand forecast (delivered orders)

Method: average of the last 4 weeks for each city and weekday.

{chr(10).join(rows)}

Backtest (weeks 1-4 predicting weeks 5-8): average weekly error {100*total_error:.1f}% for the total.
The ± figures are the average backtest error by city, not a confidence interval.
The forecast assumes no change in price or service and ignores holidays.
"""
print(text)
Path("BONUS.md").write_text(text, encoding="utf-8")
