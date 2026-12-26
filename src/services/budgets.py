from datetime import date
from decimal import Decimal, InvalidOperation

from sqlalchemy.orm import Session

from src.core.constants import SUPPORTED_CURRENCIES
from src.database.models import Budget
from src.database.repositories.budgets import BudgetRepository
from src.database.repositories.categories import CategoryRepository
from src.database.repositories.dashboard import DashboardRepository


class BudgetService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.repository = BudgetRepository(session)
        self.category_repository = CategoryRepository(session)
        self.dashboard_repository = DashboardRepository(session)

    @staticmethod
    def _validate_amount(value: Decimal | str | int) -> Decimal:
        try:
            amount = Decimal(str(value))
        except (InvalidOperation, ValueError):
            raise ValueError("Budget amount must be a valid number.") from None

        if not amount.is_finite() or amount <= 0:
            raise ValueError("Budget amount must be greater than zero.")

        if amount.as_tuple().exponent < -2:
            raise ValueError("Budget amount cannot have more than two decimal places.")

        return amount

    @staticmethod
    def _validate_month(value: date) -> date:
        if not isinstance(value, date):
            raise ValueError("Budget month must be a valid date.")

        if value.day != 1:
            raise ValueError("Budget month must be the first day of the month.")

        return value

    @staticmethod
    def _validate_currency(value: str) -> str:
        if not isinstance(value, str):
            raise ValueError("Currency must be text.")

        currency = value.strip().upper()

        if currency not in SUPPORTED_CURRENCIES:
            raise ValueError(f"Unsupported currency: {value}")

        return currency

    def _validate_category(self, category_id: int) -> int:
        if not isinstance(category_id, int) or isinstance(category_id, bool):
            raise ValueError("Category ID must be an integer.")

        category = self.category_repository.get_by_id(category_id)

        if category is None:
            raise ValueError("Category does not exist.")

        if category.category_type != "expense":
            raise ValueError("Budgets can only be assigned to expense categories.")

        return category_id

    def create_budget(
        self,
        category_id: int,
        month: date,
        amount: Decimal | str | int,
        currency: str,
    ) -> Budget:
        try:
            category_id = self._validate_category(category_id)
            month = self._validate_month(month)

            if self.repository.get_by_category_and_month(category_id, month):
                raise ValueError("A budget already exists for this category and month.")

            budget = self.repository.create(
                category_id=category_id,
                month=month,
                amount=self._validate_amount(amount),
                currency=self._validate_currency(currency),
            )

            self.session.commit()
            return budget

        except Exception:
            self.session.rollback()
            raise

    def get_budget(self, budget_id: int) -> Budget | None:
        return self.repository.get_by_id(budget_id)

    def list_budgets(self, month: date) -> list[Budget]:
        return self.repository.list_by_month(self._validate_month(month))

    def update_budget(
        self,
        budget_id: int,
        **updates: object,
    ) -> Budget | None:
        try:
            current = self.repository.get_by_id(budget_id)

            if current is None:
                return None

            validators = {
                "category_id": self._validate_category,
                "month": self._validate_month,
                "amount": self._validate_amount,
                "currency": self._validate_currency,
            }

            invalid_fields = set(updates) - set(validators)

            if invalid_fields:
                raise ValueError(
                    f"Unsupported budget fields: {', '.join(sorted(invalid_fields))}"
                )

            validated = {
                field: validators[field](value) for field, value in updates.items()
            }

            resulting_category = validated.get("category_id", current.category_id)
            resulting_month = validated.get("month", current.month)

            existing = self.repository.get_by_category_and_month(
                resulting_category,
                resulting_month,
            )

            if existing is not None and existing.id != budget_id:
                raise ValueError("A budget already exists for this category and month.")

            budget = self.repository.update(budget_id, **validated)
            self.session.commit()
            return budget

        except Exception:
            self.session.rollback()
            raise

    def delete_budget(self, budget_id: int) -> bool:
        try:
            deleted = self.repository.delete(budget_id)
            self.session.commit()
            return deleted

        except Exception:
            self.session.rollback()
            raise

    def get_budget_progress(self, budget_id: int) -> dict[str, object] | None:
        budget = self.repository.get_by_id(budget_id)

        if budget is None:
            return None

        spent = self.repository.get_actual_spending(
            budget.category_id,
            budget.month,
            budget.currency,
        )

        remaining = budget.amount - spent
        percentage = (spent / budget.amount) * Decimal("100")

        return {
            "budget": budget,
            "spent": spent,
            "remaining": remaining,
            "percentage": percentage,
            "is_exceeded": spent > budget.amount,
        }

    def get_monthly_budget_progress(self, month: date) -> list[dict[str, object]]:
        budgets = self.list_budgets(month)

        return [
            progress
            for budget in budgets
            if (progress := self.get_budget_progress(budget.id)) is not None
        ]
