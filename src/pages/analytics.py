from datetime import date, timedelta
from decimal import Decimal

import pandas as pd
import plotly.express as px
import streamlit as st

from src.analytics import AnalyticsService
from src.core.config import DEFAULT_CURRENCY
from src.core.constants import SUPPORTED_CURRENCIES
from src.database import SessionLocal
from src.services.dashboard import DashboardService


def get_analytics_date_range(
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


def render_monthly_cash_flow_chart(data: list[dict]) -> None:
    st.subheader("Monthly Cash Flow")

    if not data:
        st.info("No transaction history available for this period.")
        return

    chart_data = []

    for item in data:
        chart_data.append(
            {
                "month": item["month"],
                "transaction_type": "Income",
                "amount": float(item["income"]),
            }
        )
        chart_data.append(
            {
                "month": item["month"],
                "transaction_type": "Expenses",
                "amount": float(item["expenses"]),
            }
        )

    dataframe = pd.DataFrame(chart_data)

    figure = px.bar(
        dataframe,
        x="month",
        y="amount",
        color="transaction_type",
        barmode="group",
        labels={
            "month": "Month",
            "amount": "Amount",
            "transaction_type": "Transaction Type",
        },
        title="Monthly Income vs Expenses",
    )

    figure.update_layout(
        xaxis_title="Month",
        yaxis_title="Amount",
        legend_title="Transaction Type",
    )

    st.plotly_chart(figure, width="stretch")


def render_cash_flow_table(data: list[dict], currency: str) -> None:
    st.subheader("Monthly Breakdown")

    if not data:
        st.info("No monthly data to display.")
        return

    rows = [
        {
            "Month": item["month"],
            "Income": f"{currency} {item['income']:,.2f}",
            "Expenses": f"{currency} {item['expenses']:,.2f}",
            "Net Cash Flow": f"{currency} {item['net_cash_flow']:,.2f}",
        }
        for item in data
    ]

    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)


def render_insights(
    cash_flow: list[dict],
    top_category: dict | None,
    expense_ratio: Decimal | None,
    currency: str,
) -> None:
    st.subheader("Insights")

    if not cash_flow:
        st.info("Add transactions to generate financial insights.")
        return

    latest = cash_flow[-1]

    if latest["net_cash_flow"] > 0:
        st.success(
            f"Your latest month's net cash flow is positive: "
            f"{currency} {latest['net_cash_flow']:,.2f}."
        )
    elif latest["net_cash_flow"] < 0:
        st.warning(
            f"Your latest month's expenses exceeded income by "
            f"{currency} {abs(latest['net_cash_flow']):,.2f}."
        )
    else:
        st.info("Your latest month's income and expenses are balanced.")

    if top_category:
        st.write(
            f"Your highest spending category is "
            f"**{top_category['category_name']}** "
            f"({currency} {top_category['total']:,.2f})."
        )

    if expense_ratio is not None:
        st.write(f"Expenses account for {expense_ratio:.1f}% of income.")
    else:
        st.write("Expense-to-income ratio is unavailable because income is zero.")


def render_analytics() -> None:
    st.title("Financial Analytics")
    st.caption("Explore your cash flow and spending patterns.")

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
        key="analytics_reporting_currency",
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
        key="analytics_date_range",
    )

    custom_start = None
    custom_end = None

    if period == "Custom range":
        col1, col2 = st.columns(2)
        custom_start = col1.date_input(
            "Start Date",
            value=date.today().replace(day=1),
            key="analytics_start_date",
        )
        custom_end = col2.date_input(
            "End Date",
            value=date.today(),
            key="analytics_end_date",
        )

        if custom_start > custom_end:
            st.error("Start date cannot be after end date.")
            return

    start_date, end_date = get_analytics_date_range(
        period,
        custom_start,
        custom_end,
    )

    with SessionLocal() as session:
        dashboard_service = DashboardService(session)
        analytics_service = AnalyticsService(dashboard_service)

        cash_flow = analytics_service.get_monthly_cash_flow(
            start_date=start_date,
            end_date=end_date,
            reporting_currency=reporting_currency,
        )

        averages = analytics_service.get_average_monthly_totals(
            start_date=start_date,
            end_date=end_date,
            reporting_currency=reporting_currency,
        )

        top_category = analytics_service.get_top_spending_category(
            start_date=start_date,
            end_date=end_date,
            reporting_currency=reporting_currency,
        )

        expense_ratio = analytics_service.get_expense_to_income_ratio(
            start_date=start_date,
            end_date=end_date,
            reporting_currency=reporting_currency,
        )

        st.subheader("Average Monthly Performance")

        metric1, metric2, metric3 = st.columns(3)
        metric1.metric(
            "Average Monthly Income",
            f"{reporting_currency} {averages['income']:,.2f}",
        )
        metric2.metric(
            "Average Monthly Expenses",
            f"{reporting_currency} {averages['expenses']:,.2f}",
        )
        metric3.metric(
            "Expense-to-Income Ratio",
            f"{expense_ratio:.1f}%" if expense_ratio is not None else "N/A",
        )

        st.divider()

        render_monthly_cash_flow_chart(cash_flow)
        render_cash_flow_table(cash_flow, reporting_currency)

        st.divider()

        render_insights(
            cash_flow,
            top_category,
            expense_ratio,
            reporting_currency,
        )


if __name__ == "__main__":
    render_analytics()
