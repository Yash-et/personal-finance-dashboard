import streamlit as st
from src.core.config import APP_ENV, APP_NAME, DEFAULT_CURRENCY

st.set_page_config(
    page_title=APP_NAME,
    page_icon="💰",
    layout="wide",
)

st.title(APP_NAME)

st.write("Manage your income, expenses, budgets, and financial insights.")

st.caption(f"Environment: {APP_ENV} | Reporting currency: {DEFAULT_CURRENCY}")

st.info("Application foundation initialized successfully.")
