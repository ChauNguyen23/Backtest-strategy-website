import streamlit as st

# Load all the pages on the website
page = st.navigation(
    [
        st.Page("app_pages/introduction.py", title = "Introduction", icon = "👋"),
        st.Page("app_pages/strat_display.py",title = "Backtest", icon = "📈"),
        st.Page("app_pages/compare.py", title="Compare Strategies", icon="⚖️"),
        st.Page("app_pages/live_sim.py", title="Live Simulator", icon="⚡")
    ]
)

page.run()