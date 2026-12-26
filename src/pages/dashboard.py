from datetime import date, timedelta

import pandas as pd
import streamlit as st

from src.components.charts import (
    render_expense_category_chart,
    render_monthly_trend_chart,
)
from src.components.dashboard_metrics import render_dashboard_metrics
from src.core.config import DEFAULT_CURRENCY
from src.core.constants import SUPPORTED_CURRENCIES
from src.database import SessionLocal
from src.services.categories import CategoryService
from src.services.dashboard import DashboardService
from src.services.transactions import TransactionService


def get_date_range(
    period: str,
    custom_start: date | None = None,
    custom_end: date | None = None,
) -> tuple[date | None, date | None]:
    today = date.today()

    if period == "This month":
        return today.replace(day=1), today

    if period == "Last month":
        last_day = today.replace(day=1) - timedelta(days=1)
        return last_day.replace(day=1), last_day

    if period == "This year":
        return today.replace(month=1, day=1), today

    if period == "Custom range":
        return custom_start, custom_end

    return None, None


def render_recent_transactions(
    transactions: list,
) -> None:
    st.subheader("Recent Transactions")

    if not transactions:
        st.info("No transactions found for the selected filters.")
        return

    rows = []

    for transaction in transactions[:10]:
        rows.append(
            {
                "Date": transaction.transaction_date,
                "Type": transaction.transaction_type.title(),
                "Description": transaction.description or "-",
                "Category": (
                    transaction.category.name
                    if transaction.category
                    else "Uncategorized"
                ),
                "Amount": f"{transaction.currency} {transaction.amount:,.2f}",
                "Reporting Currency": transaction.reporting_currency,
            }
        )

    st.dataframe(
        pd.DataFrame(rows),
        width="stretch",
        hide_index=True,
    )


def render_dashboard() -> None:
    st.title("Financial Dashboard")
    st.caption("Your financial overview at a glance.")

    currency_options = list(SUPPORTED_CURRENCIES)

    default_index = (
        currency_options.index(DEFAULT_CURRENCY)
        if DEFAULT_CURRENCY in currency_options
        else 0
    )

    reporting_currency = st.selectbox(
        "Reporting Currency",
        options=currency_options,
        index=default_index,
    )

    period = st.selectbox(
        "Date Range",
        options=[
            "All time",
            "This month",
            "Last month",
            "This year",
            "Custom range",
        ],
        index=1,
    )

    custom_start = None
    custom_end = None

    if period == "Custom range":
        col1, col2 = st.columns(2)

        custom_start = col1.date_input(
            "Start Date",
            value=date.today().replace(day=1),
        )
        custom_end = col2.date_input(
            "End Date",
            value=date.today(),
        )

        if custom_start > custom_end:
            st.error("Start date cannot be after end date.")
            return

    start_date, end_date = get_date_range(
        period,
        custom_start,
        custom_end,
    )

    with SessionLocal() as session:
        CategoryService(session).seed_default_categories()

        dashboard_service = DashboardService(session)
        transaction_service = TransactionService(session)

        summary = dashboard_service.get_summary(
            start_date=start_date,
            end_date=end_date,
            reporting_currency=reporting_currency,
        )

        category_expenses = dashboard_service.get_expenses_by_category(
            start_date=start_date,
            end_date=end_date,
            reporting_currency=reporting_currency,
        )

        monthly_trends = dashboard_service.get_monthly_trends(
            start_date=start_date,
            end_date=end_date,
            reporting_currency=reporting_currency,
        )

        transactions = transaction_service.list_transactions(
            start_date=start_date,
            end_date=end_date,
            reporting_currency=reporting_currency,
        )

        render_dashboard_metrics(summary)

        st.divider()

        chart_col1, chart_col2 = st.columns(2)

        with chart_col1:
            render_monthly_trend_chart(
                monthly_trends,
                reporting_currency,
            )

        with chart_col2:
            render_expense_category_chart(
                category_expenses,
                reporting_currency,
            )

        st.divider()

        render_recent_transactions(transactions)


if __name__ == "__main__":
    render_dashboard()
