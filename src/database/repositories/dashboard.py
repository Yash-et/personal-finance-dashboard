from collections import defaultdict
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.database.models import Category, Transaction


class DashboardRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_totals(
        self,
        reporting_currency: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict[str, Decimal]:
        statement = select(
            Transaction.transaction_type,
            Transaction.amount,
            Transaction.exchange_rate,
        ).where(Transaction.reporting_currency == reporting_currency)

        if start_date:
            statement = statement.where(Transaction.transaction_date >= start_date)

        if end_date:
            statement = statement.where(Transaction.transaction_date <= end_date)

        totals = {
            "income": Decimal("0"),
            "expense": Decimal("0"),
        }

        for transaction_type, amount, exchange_rate in self.session.execute(statement):
            totals[transaction_type] += amount * exchange_rate

        return totals

    def get_expenses_by_category(
        self,
        reporting_currency: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[dict[str, object]]:
        statement = (
            select(
                Category.id,
                Category.name,
                Transaction.amount,
                Transaction.exchange_rate,
            )
            .join(Transaction, Transaction.category_id == Category.id)
            .where(
                Transaction.transaction_type == "expense",
                Transaction.reporting_currency == reporting_currency,
            )
        )

        if start_date:
            statement = statement.where(Transaction.transaction_date >= start_date)

        if end_date:
            statement = statement.where(Transaction.transaction_date <= end_date)

        category_totals: dict[int, dict[str, object]] = {}

        for category_id, category_name, amount, exchange_rate in self.session.execute(
            statement
        ):
            if category_id not in category_totals:
                category_totals[category_id] = {
                    "category_id": category_id,
                    "category_name": category_name,
                    "total": Decimal("0"),
                }

            category_totals[category_id]["total"] += amount * exchange_rate

        return sorted(
            category_totals.values(),
            key=lambda item: item["total"],
            reverse=True,
        )

    def get_monthly_trends(
        self,
        reporting_currency: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[dict[str, object]]:
        statement = select(
            Transaction.transaction_date,
            Transaction.transaction_type,
            Transaction.amount,
            Transaction.exchange_rate,
        ).where(Transaction.reporting_currency == reporting_currency)

        if start_date:
            statement = statement.where(Transaction.transaction_date >= start_date)

        if end_date:
            statement = statement.where(Transaction.transaction_date <= end_date)

        monthly_totals: dict[tuple[str, str], Decimal] = defaultdict(
            lambda: Decimal("0")
        )

        for (
            transaction_date,
            transaction_type,
            amount,
            exchange_rate,
        ) in self.session.execute(statement):
            month = transaction_date.strftime("%Y-%m")
            key = (month, transaction_type)
            monthly_totals[key] += amount * exchange_rate

        return [
            {
                "month": month,
                "transaction_type": transaction_type,
                "amount": amount,
            }
            for (month, transaction_type), amount in sorted(monthly_totals.items())
        ]
