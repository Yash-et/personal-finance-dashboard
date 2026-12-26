from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from src.core.config import DEFAULT_CURRENCY
from src.database.repositories.dashboard import DashboardRepository


class DashboardService:
    def __init__(self, session: Session) -> None:
        self.repository = DashboardRepository(session)

    def get_summary(
        self,
        start_date: date | None = None,
        end_date: date | None = None,
        reporting_currency: str = DEFAULT_CURRENCY,
    ) -> dict[str, Decimal | str]:
        if start_date and end_date and start_date > end_date:
            raise ValueError("Start date cannot be after end date.")

        totals = self.repository.get_totals(
            reporting_currency=reporting_currency,
            start_date=start_date,
            end_date=end_date,
        )

        income = Decimal(str(totals["income"]))
        expenses = Decimal(str(totals["expense"]))

        return {
            "income": income,
            "expenses": expenses,
            "balance": income - expenses,
            "currency": reporting_currency,
        }

    def get_expenses_by_category(
        self,
        start_date: date | None = None,
        end_date: date | None = None,
        reporting_currency: str = DEFAULT_CURRENCY,
    ) -> list[dict[str, object]]:
        if start_date and end_date and start_date > end_date:
            raise ValueError("Start date cannot be after end date.")

        return self.repository.get_expenses_by_category(
            reporting_currency=reporting_currency,
            start_date=start_date,
            end_date=end_date,
        )

    def get_monthly_trends(
        self,
        start_date: date | None = None,
        end_date: date | None = None,
        reporting_currency: str = DEFAULT_CURRENCY,
    ) -> list[dict[str, object]]:
        if start_date and end_date and start_date > end_date:
            raise ValueError("Start date cannot be after end date.")

        return self.repository.get_monthly_trends(
            reporting_currency=reporting_currency,
            start_date=start_date,
            end_date=end_date,
        )
