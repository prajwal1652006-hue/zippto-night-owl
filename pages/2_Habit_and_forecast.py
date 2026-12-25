"""Bonus results, taken from BONUS.md (made by bonus.py)."""
import pandas as pd
import streamlit as st

st.title("Habit and forecast")

st.header("Do night users also order more in the day?")
st.info("No clear difference. Ordering at night did not come with noticeably more day orders.")
st.dataframe(pd.DataFrame({"Group": ["Night users", "Other users"], "Customers": [8968, 33032],
                           "Day orders before launch": [3.454, 3.399],
                           "Day orders after launch": [3.439, 3.437]}), hide_index=True, width="content")
st.caption("Day orders per customer, 8 weeks before and after launch. Difference in change: -0.053 "
           "(95% CI -0.114 to +0.008). This does not prove cause, because users chose to order at night.")

st.header("How many night orders can we expect?")
st.info("About 3,570 night orders a week across the four cities.")
st.bar_chart(pd.DataFrame({"City": ["Bengaluru", "Gurugram", "Hyderabad", "Mumbai"],
                           "Night orders per week": [1211, 642, 613, 1104]}),
             x="City", y="Night orders per week")
st.caption("Forecast for 23 November to 20 December 2026, the four weeks after the data ends. It is the "
           "average of the last 4 weeks, so every week is the same. Past error was about 5.5%. "
           "It ignores holidays and price changes.")
