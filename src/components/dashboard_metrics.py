import streamlit as st


def render_dashboard_metrics(summary: dict) -> None:
    currency = summary["currency"]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Income",
        f"{currency} {summary['income']:,.2f}",
    )

    col2.metric(
        "Total Expenses",
        f"{currency} {summary['expenses']:,.2f}",
    )

    col3.metric(
        "Balance",
        f"{currency} {summary['balance']:,.2f}",
        delta=f"{summary['balance']:+,.2f}",
    )
