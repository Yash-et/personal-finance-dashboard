from datetime import date
from decimal import Decimal

import streamlit as st

from src.core.constants import SUPPORTED_CURRENCIES
from src.database import SessionLocal
from src.services.budgets import BudgetService
from src.services.categories import CategoryService


def render_budget_form(
    service: BudgetService,
    categories: list,
    month: date,
) -> None:
    st.subheader("Add Monthly Budget")

    if not categories:
        st.info("Create an expense category before adding a budget.")
        return

    with st.form("add_budget_form", clear_on_submit=True):
        category_options = {category.name: category.id for category in categories}

        category_name = st.selectbox(
            "Expense Category",
            options=list(category_options),
        )

        amount = st.number_input(
            "Budget Amount",
            min_value=0.01,
            step=100.0,
        )

        currency = st.selectbox(
            "Reporting Currency",
            options=sorted(SUPPORTED_CURRENCIES),
            index=sorted(SUPPORTED_CURRENCIES).index("INR"),
        )

        submitted = st.form_submit_button("Create Budget")

        if submitted:
            try:
                service.create_budget(
                    category_options[category_name],
                    month,
                    Decimal(str(amount)),
                    currency,
                )
                st.success("Budget created.")
                st.rerun()
            except ValueError as error:
                st.error(str(error))


def render_budget_progress(service: BudgetService, month: date) -> None:
    st.subheader("Monthly Budget Overview")

    progress_items = service.get_monthly_budget_progress(month)

    if not progress_items:
        st.info("No budgets created for this month.")
        return

    for item in progress_items:
        budget = item["budget"]
        category = budget.category
        spent = item["spent"]
        remaining = item["remaining"]
        percentage = item["percentage"]
        exceeded = item["is_exceeded"]

        with st.container(border=True):
            st.write(f"**{category.name}**")
            st.caption(f"Budget: {budget.currency} {budget.amount:,.2f}")

            st.write(f"Spent: {budget.currency} {spent:,.2f}")

            st.progress(min(float(percentage) / 100, 1.0))

            col1, col2 = st.columns(2)

            with col1:
                st.metric(
                    "Remaining",
                    f"{budget.currency} {remaining:,.2f}",
                )

            with col2:
                st.metric(
                    "Used",
                    f"{percentage:.1f}%",
                )

            if exceeded:
                st.warning("Budget exceeded.")
            elif percentage >= 80:
                st.warning("You are approaching your budget limit.")

            col1, col2 = st.columns(2)

            with col1:
                if st.button("Edit", key=f"edit_budget_{budget.id}"):
                    st.session_state["editing_budget_id"] = budget.id
                    st.rerun()

            with col2:
                if st.button("Delete", key=f"delete_budget_{budget.id}"):
                    service.delete_budget(budget.id)
                    st.success("Budget deleted.")
                    st.rerun()


def render_edit_budget_form(
    service: BudgetService,
    categories: list,
) -> None:
    budget_id = st.session_state.get("editing_budget_id")

    if budget_id is None:
        return

    budget = service.get_budget(budget_id)

    if budget is None:
        st.session_state.pop("editing_budget_id", None)
        return

    st.subheader(f"Edit Budget: {budget.category.name}")

    category_options = {category.name: category.id for category in categories}
    category_names = list(category_options)

    with st.form("edit_budget_form"):
        selected_category = st.selectbox(
            "Expense Category",
            options=category_names,
            index=next(
                (
                    index
                    for index, category_id in enumerate(category_options.values())
                    if category_id == budget.category_id
                ),
                0,
            ),
        )

        month = st.date_input(
            "Budget Month",
            value=budget.month,
        )

        amount = st.number_input(
            "Budget Amount",
            min_value=0.01,
            value=float(budget.amount),
            step=100.0,
        )

        currencies = sorted(SUPPORTED_CURRENCIES)

        currency = st.selectbox(
            "Reporting Currency",
            options=currencies,
            index=currencies.index(budget.currency),
        )

        col1, col2 = st.columns(2)

        with col1:
            submitted = st.form_submit_button("Save Changes")

        with col2:
            cancelled = st.form_submit_button("Cancel")

        if submitted:
            try:
                service.update_budget(
                    budget.id,
                    category_id=category_options[selected_category],
                    month=month.replace(day=1),
                    amount=Decimal(str(amount)),
                    currency=currency,
                )
                st.session_state.pop("editing_budget_id", None)
                st.success("Budget updated.")
                st.rerun()
            except ValueError as error:
                st.error(str(error))

        if cancelled:
            st.session_state.pop("editing_budget_id", None)
            st.rerun()


def render_budgets() -> None:
    st.title("Monthly Budgets")
    st.caption("Set spending limits and track your monthly expenses.")

    selected_month = st.date_input(
        "Select Month",
        value=date.today().replace(day=1),
    ).replace(day=1)

    with SessionLocal() as session:
        service = BudgetService(session)
        category_service = CategoryService(session)

        categories = category_service.list_categories("expense")

        render_budget_form(service, categories, selected_month)
        st.divider()
        render_edit_budget_form(service, categories)
        st.divider()
        render_budget_progress(service, selected_month)


if __name__ == "__main__":
    render_budgets()
