"""Zippto Night Owl dashboard:  py -m streamlit run app.py"""
from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")

@st.cache_resource
def load():
    return pd.read_parquet(Path(__file__).parent / "dashboard_data" / "orders.parquet")

df = load()
st.title("Zippto Night Owl: do late-night orders make money?")

f = st.sidebar
cities = f.multiselect("City", sorted(df.city.unique()), placeholder="All cities")
bands = f.multiselect("Hour band", list(df.band.cat.categories), default=["00-04 Night"], placeholder="All hours")
weeks = f.slider("Week (night delivery starts in week 9)", 1, 16, (9, 16))
group = f.radio("Experiment group", ["All", "free_delivery", "control"])
f.caption("Week 1 starts 3 Aug 2026. Groups were assigned at launch (week 9).")

base = df[df.week.between(*weeks)]
if cities:
    base = base[base.city.isin(cities)]
if group != "All":
    base = base[base.group == group]
view = base[base.band.isin(bands)] if bands else base
if view.empty:
    st.warning("No orders match these filters.")
    st.stop()

def metrics(g):
    per_customer = g.customer.value_counts()
    return {"Orders": len(g), "GMV (Rs)": g.gmv.sum(), "Net GMV (Rs)": g.gmv.sum() - g.refund.sum(),
            "AOV (Rs)": g.gmv.mean(), "Margin per order (Rs)": g.margin.mean(),
            "Repeat rate %": 100 * (per_customer >= 2).mean(), "On-time %": 100 * g.on_time.mean()}

m = metrics(view)
for col, (name, value) in zip(st.columns(4) + st.columns(3), m.items()):
    col.metric(name, f"{value:,.2f}" if isinstance(value, float) else f"{value:,}")

st.subheader("Weekly trend")
pick = st.selectbox("Measure", list(m))
st.line_chart(pd.DataFrame({w: metrics(g) for w, g in view.groupby("week")}).T[pick])

st.subheader("Margin per order (Rs) by hour band and city")
st.dataframe(base.pivot_table(index="band", columns="city", values="margin", aggfunc="mean",
                              observed=True, margins=True, margins_name="All").round(2), width="stretch")

st.subheader("Drill down: city, then store, then hour")
city = st.selectbox("Open a city", ["All"] + sorted(view.city.unique()))
level, part = "city", view
if city != "All":
    level, part = "store_id", view[view.city == city]
    store = st.selectbox("Open a store", ["All"] + sorted(part.store_id.unique()))
    if store != "All":
        level, part = "hour", part[part.store_id == store]
table = pd.DataFrame({k: metrics(g) for k, g in part.groupby(level, observed=True)}).T
st.dataframe(table.round(2), width="stretch")

st.caption("Margin = 22% of (GMV - discount) + delivery fee - rider - packaging - night store cost. "
           "Refunds are not deducted from margin. Night store cost includes empty store-nights and is shared "
           "per city-week across night orders.")
