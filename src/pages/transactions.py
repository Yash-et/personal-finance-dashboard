from datetime import date

import pandas as pd
import streamlit as st

from src.core.config import DEFAULT_CURRENCY
from src.core.constants import SUPPORTED_CURRENCIES
from src.database import SessionLocal
from src.services.categories import CategoryService
from src.services.import_export import ImportExportService
from src.services.transactions import TransactionService


def render_transaction_form(
    transaction_service: TransactionService,
    category_service: CategoryService,
) -> None:
    st.subheader("Add Transaction")

    transaction_type = st.selectbox(
        "Transaction Type",
        options=["expense", "income"],
        format_func=str.title,
        key="new_transaction_type",
    )

    categories = category_service.list_categories(transaction_type)
    category_options = {category.name: category.id for category in categories}

    with st.form("add_transaction_form", clear_on_submit=True):
        col1, col2 = st.columns(2)

        with col1:
            amount = st.text_input("Amount", placeholder="e.g. 1500.00")
            currency = st.selectbox(
                "Original Currency",
                options=list(SUPPORTED_CURRENCIES),
                index=list(SUPPORTED_CURRENCIES).index(DEFAULT_CURRENCY),
            )
            reporting_currency = st.selectbox(
                "Reporting Currency",
                options=list(SUPPORTED_CURRENCIES),
                index=list(SUPPORTED_CURRENCIES).index(DEFAULT_CURRENCY),
            )

        with col2:
            exchange_rate = st.text_input(
                "Exchange Rate",
                value="1.00000000",
                help=(
                    "Reporting-currency units per one original-currency unit. "
                    "Use 1 when both currencies are the same."
                ),
            )
            transaction_date = st.date_input(
                "Transaction Date",
                value=date.today(),
            )
            category_name = st.selectbox(
                "Category",
                options=["Uncategorized", *category_options],
            )

        description = st.text_input(
            "Description",
            max_chars=255,
        )

        submitted = st.form_submit_button(
            "Save Transaction",
            width="stretch",
        )

        if submitted:
            category_id = category_options.get(category_name)

            try:
                transaction = transaction_service.create_transaction(
                    transaction_type=transaction_type,
                    amount=amount,
                    currency=currency,
                    reporting_currency=reporting_currency,
                    exchange_rate=exchange_rate,
                    transaction_date=transaction_date,
                    description=description,
                    category_id=category_id,
                )

                st.success(f"Transaction #{transaction.id} saved successfully.")
                st.rerun()

            except ValueError as error:
                st.error(str(error))


def render_transaction_history(
    transaction_service: TransactionService,
) -> None:
    st.subheader("Transaction History")

    col1, col2 = st.columns(2)

    with col1:
        transaction_type = st.selectbox(
            "Filter by Type",
            options=["All", "Income", "Expense"],
        )

    with col2:
        reporting_currency = st.selectbox(
            "Filter by Reporting Currency",
            options=list(SUPPORTED_CURRENCIES),
            index=list(SUPPORTED_CURRENCIES).index(DEFAULT_CURRENCY),
            key="history_reporting_currency",
        )

    transactions = transaction_service.list_transactions(
        transaction_type=(
            None if transaction_type == "All" else transaction_type.lower()
        ),
        reporting_currency=reporting_currency,
    )

    if not transactions:
        st.info("No transactions found for the selected filters.")
        return

    rows = []

    for transaction in transactions:
        converted_amount = transaction.amount * transaction.exchange_rate

        rows.append(
            {
                "ID": transaction.id,
                "Date": transaction.transaction_date,
                "Type": transaction.transaction_type.title(),
                "Description": transaction.description or "-",
                "Category": (
                    transaction.category.name
                    if transaction.category
                    else "Uncategorized"
                ),
                "Original Amount": (
                    f"{transaction.currency} {transaction.amount:,.2f}"
                ),
                "Reporting Amount": (
                    f"{transaction.reporting_currency} {converted_amount:,.2f}"
                ),
                "Exchange Rate": str(transaction.exchange_rate),
            }
        )

    st.dataframe(
        pd.DataFrame(rows),
        width="stretch",
        hide_index=True,
    )


def render_edit_transaction(
    transaction_service: TransactionService,
    category_service: CategoryService,
) -> None:
    st.subheader("Edit Transaction")

    transactions = transaction_service.list_transactions()

    if not transactions:
        st.info("No transactions available to edit.")
        return

    transaction_options = {
        (
            f"#{item.id} · {item.transaction_date} · "
            f"{item.transaction_type.title()} · "
            f"{item.description or 'No description'}"
        ): item.id
        for item in transactions
    }

    selected_label = st.selectbox(
        "Select Transaction",
        options=list(transaction_options),
        key="edit_transaction_selection",
    )

    transaction = transaction_service.get_transaction(
        transaction_options[selected_label]
    )

    if transaction is None:
        st.warning("Transaction no longer exists.")
        return

    categories = category_service.list_categories(transaction.transaction_type)

    category_options = {
        "Uncategorized": None,
        **{item.name: item.id for item in categories},
    }

    current_category = next(
        (
            name
            for name, category_id in category_options.items()
            if category_id == transaction.category_id
        ),
        "Uncategorized",
    )

    with st.form(f"edit_transaction_form_{transaction.id}"):
        transaction_type = st.selectbox(
            "Transaction Type",
            options=["expense", "income"],
            index=["expense", "income"].index(transaction.transaction_type),
        )

        # Categories must match the selected transaction type.
        selected_categories = category_service.list_categories(transaction_type)
        selected_category_options = {
            "Uncategorized": None,
            **{item.name: item.id for item in selected_categories},
        }

        default_category = (
            current_category
            if current_category in selected_category_options
            else "Uncategorized"
        )

        category_name = st.selectbox(
            "Category",
            options=list(selected_category_options),
            index=list(selected_category_options).index(default_category),
        )

        col1, col2 = st.columns(2)

        with col1:
            amount = st.text_input(
                "Amount",
                value=str(transaction.amount),
            )
            currency = st.selectbox(
                "Original Currency",
                options=list(SUPPORTED_CURRENCIES),
                index=list(SUPPORTED_CURRENCIES).index(transaction.currency),
            )
            reporting_currency = st.selectbox(
                "Reporting Currency",
                options=list(SUPPORTED_CURRENCIES),
                index=list(SUPPORTED_CURRENCIES).index(transaction.reporting_currency),
            )

        with col2:
            exchange_rate = st.text_input(
                "Exchange Rate",
                value=str(transaction.exchange_rate),
            )
            transaction_date = st.date_input(
                "Transaction Date",
                value=transaction.transaction_date,
            )
            description = st.text_input(
                "Description",
                value=transaction.description or "",
                max_chars=255,
            )

        submitted = st.form_submit_button(
            "Save Changes",
            width="stretch",
        )

        if submitted:
            try:
                transaction_service.update_transaction(
                    transaction.id,
                    transaction_type=transaction_type,
                    amount=amount,
                    currency=currency,
                    reporting_currency=reporting_currency,
                    exchange_rate=exchange_rate,
                    transaction_date=transaction_date,
                    description=description,
                    category_id=selected_category_options[category_name],
                )
                st.success("Transaction updated successfully.")
                st.rerun()

            except ValueError as error:
                st.error(str(error))


def render_delete_transaction(
    transaction_service: TransactionService,
) -> None:
    st.subheader("Delete Transaction")

    transactions = transaction_service.list_transactions()

    if not transactions:
        st.info("No transactions available to delete.")
        return

    transaction_options = {
        (
            f"#{item.id} · {item.transaction_date} · "
            f"{item.transaction_type.title()} · "
            f"{item.description or 'No description'}"
        ): item.id
        for item in transactions
    }

    selected_label = st.selectbox(
        "Select Transaction to Delete",
        options=list(transaction_options),
        key="delete_transaction_selection",
    )

    transaction_id = transaction_options[selected_label]

    confirmed = st.checkbox(
        "I understand this action cannot be undone.",
        key=f"confirm_delete_{transaction_id}",
    )

    if st.button(
        "Delete Transaction",
        disabled=not confirmed,
        type="secondary",
    ):
        deleted = transaction_service.delete_transaction(transaction_id)

        if deleted:
            st.success("Transaction deleted successfully.")
            st.rerun()
        else:
            st.warning("Transaction was not found.")

def render_import_export(
    import_export_service: ImportExportService,
) -> None:
    st.subheader("Import / Export Transactions")

    csv_content = import_export_service.export_transactions()

    st.download_button(
        "Export Transactions (CSV)",
        data=csv_content,
        file_name="transactions.csv",
        mime="text/csv",
        width="stretch",
    )

    uploaded_file = st.file_uploader(
        "Import Transactions from CSV",
        type=["csv"],
    )

    if uploaded_file is not None and st.button(
        "Import Transactions",
        width="stretch",
    ):
        try:
            content = uploaded_file.getvalue().decode("utf-8-sig")
            imported_count = import_export_service.import_transactions(content)
            st.success(f"Successfully imported {imported_count} transactions.")
            st.rerun()
        except (ValueError, UnicodeDecodeError) as error:
            st.error(str(error))
            
def render_transactions() -> None:
    st.title("Transaction Management")
    st.caption("Record and manage your income and expenses.")

    with SessionLocal() as session:
        category_service = CategoryService(session)
        transaction_service = TransactionService(session)

        category_service.seed_default_categories()

        render_transaction_form(
            transaction_service,
            category_service,
        )

        st.divider()

        render_transaction_history(transaction_service)
        st.divider()
        render_edit_transaction(
            transaction_service,
            category_service,
        )
        st.divider()
        render_delete_transaction(transaction_service)

        st.divider()
        render_import_export(ImportExportService(session))

if __name__ == "__main__":
    render_transactions()
