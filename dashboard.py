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
# Users assigned to each experiment group, by home city (experiment_assignment.csv + customers.csv).
ASSIGNED = {'Bengaluru': {'control': 7119, 'free_delivery': 7255}, 'Gurugram': {'control': 3798, 'free_delivery': 3729}, 'Hyderabad': {'control': 3731, 'free_delivery': 3727}, 'Mumbai': {'control': 6254, 'free_delivery': 6387}}
st.markdown("""<div style="background:linear-gradient(120deg,#0F172A,#312E81);padding:1.6rem 1.8rem;
border-radius:14px;margin-bottom:1rem"><div style="color:#FBBF24;font-weight:600">🌙 Zippto Night Owl</div>
<div style="color:#FFFFFF;font-size:2rem;font-weight:700;line-height:1.25">Do late-night orders make money?</div>
<div style="color:#C7D2FE">Delivered orders from 4 cities. Night means 12 AM to 4 AM.</div></div>""",
            unsafe_allow_html=True)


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
# Key findings follow the city, week and group filters (the hour band applies further down).
since = base[base.week >= 9]
night, day = since[since.hour < 4], since[since.hour >= 4]
if night.empty:
    st.info("Night delivery started in week 9. Include week 9 or later to see night results.")
else:
    m, d = night.margin.mean(), day.margin.mean()
    st.info(f"For your selection, a night order {'loses' if m < 0 else 'earns'} Rs {abs(m):,.2f} "
            f"on average, while a day order earns Rs {d:,.2f}.")
    left, right = st.columns(2)
    with left:
        st.subheader("Do night orders make money?")
        by_city = night.groupby("city", observed=True).margin.mean().round(2).rename("margin").reset_index()
        by_city["city"] = by_city.city.astype(str)
        st.altair_chart(alt.Chart(by_city).mark_bar().encode(
            x=alt.X("city:N", title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("margin:Q", title="Rs per night order"),
            color=alt.condition(alt.datum.margin < 0, alt.value("#DC2626"), alt.value("#16A34A")),
            tooltip=["city", "margin"]), width="stretch")
        st.caption("How to read: each bar is one city. Red, below zero, means money is lost "
                   "on each night order. A longer bar means a bigger loss.")
    with right:
        st.subheader("Did free delivery bring more night orders?")
        weekly = base[(base.week >= 9) & (base.hour < 4)] if group == "All" else df[
            (df.hour < 4) & df.week.between(max(weeks[0], 9), weeks[1])
            & df.city.isin(cities or list(ASSIGNED))]
        weekly = weekly.groupby(["week", "group"], observed=True).size().rename("orders").reset_index()
        users = [sum(ASSIGNED[c][g] for c in (cities or ASSIGNED)) for g in weekly.group.astype(str)]
        weekly["per_user"] = weekly.orders / users
        weekly["week"] = weekly.week - 8
        weekly["Group"] = weekly.group.astype(str).map(
            {"control": "Normal fee", "free_delivery": "Free delivery"})
        st.altair_chart(alt.Chart(weekly).mark_line(point=True).encode(
            x=alt.X("week:O", title="Week since launch", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("per_user:Q", title="Night orders per user"),
            color=alt.Color("Group:N", legend=alt.Legend(orient="bottom"), scale=alt.Scale(
                domain=["Normal fee", "Free delivery"], range=["#64748B", "#EA580C"])),
            tooltip=["week", "Group", alt.Tooltip("per_user:Q", format=".4f")]), width="stretch")
        st.caption("How to read: a gap between the lines is the extra ordering from free delivery. "
                   "When the lines meet, free delivery no longer makes a difference. "
                   "This chart always compares both groups.")

st.header("Explore with filters")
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
    col.metric(name, f"{value:,.2f}" if isinstance(value, float) else f"{value:,}", border=True)

st.subheader("Weekly trend")
pick = st.selectbox("Measure", list(m))
trend = pd.DataFrame([{"week": w, "value": metrics(g)[pick]} for w, g in view.groupby("week")])
st.altair_chart(alt.Chart(trend).mark_line(point=True).encode(
    x=alt.X("week:O", title="Week", axis=alt.Axis(labelAngle=0)),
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
