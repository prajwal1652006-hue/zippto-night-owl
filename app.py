"""Entry point: names the pages in the sidebar and runs the selected one."""
import streamlit as st

st.navigation([
    st.Page("dashboard.py", title="Dashboard", icon="📊", default=True),
    st.Page("pages/1_Ask_the_data.py", title="Ask the data", icon="💬"),
    st.Page("pages/2_Habit_and_forecast.py", title="Habit and forecast", icon="📈"),
]).run()
