"""Build the small file the dashboard reads. Run after clean.py:  py prepare_dashboard.py"""
import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
cost = json.loads((DATA / "cost_sheet.json").read_text())
LAUNCH = pd.Timestamp("2026-09-28")

o = pd.read_parquet(DATA / "cleaned_orders.parquet")
r = pd.read_parquet(DATA / "refunds.parquet")
o["created_at"] = o.created_at.dt.tz_localize(None)
o["refund"] = o.order_id.map(-r.set_index(r.order_id.str.replace("-R", "")).gmv).fillna(0)
o["hour"] = o.created_at.dt.hour
o["week"] = (o.created_at.dt.normalize() - pd.Timestamp("2026-08-03")).dt.days // 7 + 1
exp = pd.read_csv(DATA / "experiment_assignment.csv")
o["group"] = o.customer_id.map(exp.set_index("customer_id").experiment_group)
o["customer"] = pd.factorize(o.customer_id)[0]
o["on_time"] = o.delivered_minutes <= o.promised_minutes
rider = pd.read_csv(DATA / "cost_rider_by_hour.csv").set_index("hour").rider_cost_per_order
o["margin_before_store"] = (cost["gross_margin_on_goods"] * (o.gmv - o.discount) + o.delivery_fee
                            - o.hour.map(rider) - cost["packaging_cost_per_order"])

# Night store cost per city and week (empty store-nights included), shared by that city-week's night orders.
stores = pd.read_csv(DATA / "stores.csv")
per_night = stores[stores.night_enabled].groupby("city").size() * cost["night_store_cost_per_store_per_night_inr"]
night = (o.hour < 4) & (o.created_at >= LAUNCH)
nights = pd.date_range(LAUNCH, o.created_at.max().normalize()).to_series()
nights_per_week = nights.groupby((nights - pd.Timestamp("2026-08-03")).dt.days // 7 + 1).size()
orders_cw = o[night].groupby(["city", "week"]).size()
share = pd.Series({(c, w): per_night[c] * nights_per_week[w] / n for (c, w), n in orders_cw.items()})
o["store_cost"] = 0.0
o.loc[night, "store_cost"] = share.reindex(pd.MultiIndex.from_frame(o.loc[night, ["city", "week"]])).values
o["margin"] = o.margin_before_store - o.store_cost

total = sum(per_night[c] for c in per_night.index) * len(nights)
assert abs(o.store_cost.sum() - total) < 1, "Night store cost does not add up"

o["band"] = pd.cut(o.hour, [-1, 3, 5, 11, 16, 21, 23], labels=[
    "00-04 Night", "04-06 Early", "06-12 Morning", "12-17 Afternoon", "17-22 Evening", "22-24 Late"])
cols = ["customer", "city", "store_id", "week", "hour", "band", "group", "gmv", "refund", "margin", "on_time"]
out = o[cols].astype({"city": "category", "store_id": "category", "group": "category",
                      "week": "int8", "hour": "int8", "customer": "int32"})
(ROOT / "dashboard_data").mkdir(exist_ok=True)
out.to_parquet(ROOT / "dashboard_data" / "orders.parquet", index=False)
print(f"Saved {len(out):,} rows; night margin per order since launch: {o.loc[night, 'margin'].mean():.2f}")
