import pandas as pd
import plotly.express as px
import streamlit as st


def render_expense_category_chart(
    category_expenses: list[dict],
    currency: str,
) -> None:
    st.subheader("Expenses by Category")

    if not category_expenses:
        st.info("No categorized expenses found for this period.")
        return

    dataframe = pd.DataFrame(category_expenses)

    figure = px.pie(
        dataframe,
        names="category_name",
        values="total",
        hole=0.45,
        title=f"Expense Distribution ({currency})",
    )

    st.plotly_chart(figure, width="stretch")


def render_monthly_trend_chart(
    monthly_data: list[dict],
    currency: str,
) -> None:
    st.subheader("Monthly Income vs Expenses")

    if not monthly_data:
        st.info("No transaction history available for this period.")
        return

    dataframe = pd.DataFrame(monthly_data)

    figure = px.bar(
        dataframe,
        x="month",
        y="amount",
        color="transaction_type",
        barmode="group",
        labels={
            "month": "Month",
            "amount": f"Amount ({currency})",
            "transaction_type": "Transaction Type",
        },
    )

    st.plotly_chart(figure, width="stretch")
