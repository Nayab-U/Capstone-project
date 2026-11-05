"""Patient Journey Intelligence Platform: clinical evidence dashboard.

Run from the project root:  uv run streamlit run app/streamlit_app.py
"""

import streamlit as st

st.set_page_config(
    page_title="Patient Journey Intelligence · ICU evidence",
    page_icon="🫀",
    layout="wide",
    initial_sidebar_state="collapsed",
)

import dashboard_ui as ui  # noqa: E402  (after set_page_config)

ui.setup_page()

pages = [
    st.Page("views/overview.py", title="Overview", icon=":material/space_dashboard:", default=True),
    st.Page("views/calculator.py", title="Risk calculator", icon=":material/monitor_heart:"),
    st.Page("views/ward.py", title="Ward view", icon=":material/grid_view:"),
    st.Page("views/timeline.py", title="Prediction timeline", icon=":material/schedule:"),
    st.Page("views/drivers.py", title="Key drivers", icon=":material/insights:"),
    st.Page("views/evidence.py", title="Model evidence", icon=":material/fact_check:"),
    st.Page("views/trajectories.py", title="Trajectories", icon=":material/show_chart:"),
    st.Page("views/subgroups.py", title="Subgroups", icon=":material/diversity_3:"),
    st.Page("views/data.py", title="Data & method", icon=":material/database:"),
]
st.navigation(pages, position="top").run()
