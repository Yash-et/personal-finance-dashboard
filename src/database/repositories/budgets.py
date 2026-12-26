from calendar import monthrange
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.database.models import Budget, Transaction


class BudgetRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(
        self,
        category_id: int,
        month: date,
        amount: Decimal,
        currency: str,
    ) -> Budget:
        budget = Budget(
            category_id=category_id,
            month=month,
            amount=amount,
            currency=currency,
        )
        self.session.add(budget)
        self.session.flush()
        return budget

    def get_by_id(self, budget_id: int) -> Budget | None:
        return self.session.get(Budget, budget_id)

    def get_by_category_and_month(
        self,
        category_id: int,
        month: date,
    ) -> Budget | None:
        statement = select(Budget).where(
            Budget.category_id == category_id,
            Budget.month == month,
        )
        return self.session.scalar(statement)

    def list_by_month(self, month: date) -> list[Budget]:
        statement = (
            select(Budget).where(Budget.month == month).order_by(Budget.category_id)
        )
        return list(self.session.scalars(statement).all())

    def get_actual_spending(
        self,
        category_id: int,
        month: date,
        reporting_currency: str,
    ) -> Decimal:

        last_day = monthrange(month.year, month.month)[1]

        statement = select(
            Transaction.amount,
            Transaction.exchange_rate,
        ).where(
            Transaction.category_id == category_id,
            Transaction.transaction_type == "expense",
            Transaction.reporting_currency == reporting_currency,
            Transaction.transaction_date >= month,
            Transaction.transaction_date <= month.replace(day=last_day),
        )

        total = Decimal("0")

        for amount, exchange_rate in self.session.execute(statement):
            total += amount * exchange_rate

        return total

    def update(
        self,
        budget_id: int,
        **updates: object,
    ) -> Budget | None:
        budget = self.get_by_id(budget_id)
        if budget is None:
            return None

        allowed_fields = {"category_id", "month", "amount", "currency"}
        invalid_fields = set(updates) - allowed_fields

        if invalid_fields:
            raise ValueError(
                f"Unsupported budget fields: {', '.join(sorted(invalid_fields))}"
            )

        for field, value in updates.items():
            setattr(budget, field, value)

        self.session.flush()
        return budget

    def delete(self, budget_id: int) -> bool:
        budget = self.get_by_id(budget_id)
        if budget is None:
            return False

        self.session.delete(budget)
        self.session.flush()
        return True
