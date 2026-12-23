"""M4: free delivery vs control. Run after clean.py:  py experiment.py"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

DATA = Path(__file__).resolve().parent / "data"
LAUNCH = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")
cost = json.loads((DATA / "cost_sheet.json").read_text())
o = pd.read_parquet(DATA / "cleaned_orders.parquet")
exp = pd.read_csv(DATA / "experiment_assignment.csv")
cust = pd.read_csv(DATA / "customers.csv", parse_dates=["signup_date"])
rider = pd.read_csv(DATA / "cost_rider_by_hour.csv").set_index("hour")["rider_cost_per_order"]

# Variable margin only: night store cost is fixed and does not change with the delivery fee.
o["margin"] = (cost["gross_margin_on_goods"] * (o.gmv - o.discount) + o.delivery_fee
               - o.created_at.dt.hour.map(rider) - cost["packaging_cost_per_order"])
o["night"] = o.created_at.dt.hour < 4
post, pre = o[o.created_at >= LAUNCH], o[o.created_at < LAUNCH]
night = post[post.night]

u = exp.merge(cust, on="customer_id", how="left").set_index("customer_id")
def per_user(frame, col=None):
    g = frame.groupby("customer_id")
    s = g.size() if col is None else g[col].sum()
    return s.reindex(u.index, fill_value=0)

u["night_orders"] = per_user(night)
u["converted"] = (u.night_orders > 0).astype(float)
u["day_orders"] = per_user(post[~post.night])
u["all_orders"] = per_user(post)
u["night_gmv"] = per_user(night, "gmv")
u["night_margin"] = per_user(night, "margin")
u["total_margin"] = per_user(post, "margin")
u["pre_orders"] = per_user(pre)
u["pre_gmv"] = per_user(pre, "gmv")
u["tenure_days"] = (LAUNCH.tz_localize(None) - u.signup_date).dt.days
treat = u.experiment_group == "free_delivery"

def row(name, diff, se, control, treatment):
    return {"metric": name, "control": control, "free": treatment, "diff": diff,
            "ci_low": diff - 1.96 * se, "ci_high": diff + 1.96 * se,
            "lift_%": 100 * diff / abs(control), "p_value": 2 * stats.norm.sf(abs(diff / se))}

def compare(col, name):
    c, t = u.loc[~treat, col], u.loc[treat, col]
    se = np.sqrt(c.var() / len(c) + t.var() / len(t))
    return row(name, t.mean() - c.mean(), se, c.mean(), t.mean())

def ratio(num, name):
    """Per-night-order average; delta method because one user has many orders."""
    res = []
    for mask in (~treat, treat):
        y, n = u.loc[mask, num], u.loc[mask, "night_orders"]
        r = y.sum() / n.sum()
        res.append((r, (y - r * n).var() / (len(n) * n.mean() ** 2)))
    (c, vc), (t, vt) = res
    return row(name, t - c, np.sqrt(vc + vt), c, t)

# 1. Randomisation checks
counts = u.experiment_group.value_counts()
srm_p = stats.chisquare(counts.values).pvalue
city_p = stats.chi2_contingency(pd.crosstab(u.city, u.experiment_group)).pvalue
balance = pd.DataFrame([compare(c, c) for c in ["pre_orders", "pre_gmv", "tenure_days"]])

# 2. Effects
effects = pd.DataFrame([
    compare("converted", "conversion: share with a night order"),
    compare("night_orders", "night orders per user"),
    ratio("night_gmv", "night AOV (Rs)"),
    ratio("night_margin", "variable margin per night order (Rs)"),
    compare("night_margin", "night variable margin per user (Rs)"),
    compare("day_orders", "day orders per user"),
    compare("all_orders", "all orders per user"),
    compare("total_margin", "total variable margin per user (Rs)"),
])

# 3. Novelty: night orders per user, week by week
night = night.assign(week=(night.created_at - LAUNCH).dt.days // 7 + 1)
weekly = []
for w, g in night.groupby("week"):
    u["w"] = per_user(g)
    weekly.append({"week": w, **compare("w", "")})
weekly = pd.DataFrame(weekly).drop(columns="metric")
trend = stats.linregress(weekly.week, weekly["lift_%"])

def show(df):
    return "```\n" + df.to_string(index=False, float_format=lambda x: f"{x:.4f}") + "\n```"

text = "\n\n".join([
    "# Experiment readout: free delivery vs control",
    f"## Randomisation\nUsers: {counts.to_dict()}\n\nSample ratio test p = {srm_p:.3f}; "
    f"city mix test p = {city_p:.3f}\n\nBefore launch:", show(balance),
    "## Effects since launch (95% confidence intervals)", show(effects),
    "## Novelty check, week by week", show(weekly),
    f"Change in lift per week: {trend.slope:.2f} points (p = {trend.pvalue:.3f}, only {len(weekly)} points)",
])
print(text)
Path("experiment.md").write_text(text, encoding="utf-8")
