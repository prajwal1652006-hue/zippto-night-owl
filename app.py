"""Zippto Night Owl dashboard:  py -m streamlit run app.py"""
from pathlib import Path
import altair as alt
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")

@st.cache_resource
def load():
    return pd.read_parquet(Path(__file__).parent / "dashboard_data" / "orders.parquet")

df = load()
st.title("Zippto Night Owl: do late-night orders make money?")

# Key findings: all cities, since launch (week 9). The sidebar filters do not change this section.
ASSIGNED = {"control": 20902, "free_delivery": 21098}  # users per group, experiment_assignment.csv
since = df[df.week >= 9]
night = since[since.hour < 4]
st.info(f"Since launch, a night order loses Rs {-night.margin.mean():,.2f} on average, "
        f"while a day order earns Rs {since[since.hour >= 4].margin.mean():,.2f}.")

left, right = st.columns(2)
with left:
    st.subheader("Night margin per order by city (Rs)")
    st.bar_chart(night.groupby("city", observed=True).margin.mean().round(2), y_label="Rs per order")
with right:
    st.subheader("Night orders per user, by week")
    weekly = night.groupby(["week", "group"], observed=True).size().rename("orders").reset_index()
    weekly["per_user"] = weekly.orders / weekly.group.astype(str).map(ASSIGNED)
    weekly["week"] = weekly.week - 8
    # Altair charts do not zoom when the page is scrolled.
    st.altair_chart(alt.Chart(weekly).mark_line(point=True).encode(
        x=alt.X("week:O", title="Week since launch"),
        y=alt.Y("per_user:Q", title="Orders per user"),
        color=alt.Color("group:N", title="Group", legend=alt.Legend(orient="bottom")),
        tooltip=["week", "group", alt.Tooltip("per_user:Q", format=".4f")]), width="stretch")
    st.caption("The free-delivery lead shrinks and is gone by week 8.")

st.header("Explore with filters")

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
trend = pd.DataFrame([{"week": w, "value": metrics(g)[pick]} for w, g in view.groupby("week")])
st.altair_chart(alt.Chart(trend).mark_line(point=True).encode(
    x=alt.X("week:O", title="Week"),
    y=alt.Y("value:Q", title=pick, scale=alt.Scale(zero=False)),
    tooltip=["week", alt.Tooltip("value:Q", format=",.2f")]), width="stretch")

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
