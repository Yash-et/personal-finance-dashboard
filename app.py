import streamlit as st
from src.core.config import APP_ENV, APP_NAME, DEFAULT_CURRENCY
from src.database import initialize_database
from src.pages.analytics import render_analytics
from src.pages.budgets import render_budgets
from src.pages.categories import render_categories
from src.pages.dashboard import render_dashboard
from src.pages.transactions import render_transactions

st.set_page_config(
    page_title=APP_NAME,
    page_icon="💰",
    layout="wide",
)

initialize_database()

st.sidebar.title("Navigation")

page = st.sidebar.radio(
    "Go to",
    ["Dashboard", "Analytics", "Categories", "Transactions", "Budgets"],
)

if page == "Dashboard":
    render_dashboard()
elif page == "Analytics":
    render_analytics()
elif page == "Categories":
    render_categories()
elif page == "Transactions":
    render_transactions()
elif page == "Budgets":
    render_budgets()

st.sidebar.divider()

st.sidebar.caption(f"Environment: {APP_ENV} | Default currency: {DEFAULT_CURRENCY}")
