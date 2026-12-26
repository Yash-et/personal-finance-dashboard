from decimal import Decimal

from src.core.config import DEFAULT_CURRENCY
from src.services.dashboard import DashboardService


class AnalyticsService:
    def __init__(self, dashboard_service: DashboardService) -> None:
        self.dashboard_service = dashboard_service

    def get_monthly_cash_flow(
        self,
        start_date=None,
        end_date=None,
        reporting_currency: str = DEFAULT_CURRENCY,
    ) -> list[dict[str, object]]:
        trends = self.dashboard_service.get_monthly_trends(
            start_date=start_date,
            end_date=end_date,
            reporting_currency=reporting_currency,
        )

        monthly: dict[str, dict[str, Decimal]] = {}

        for item in trends:
            month = item["month"]
            transaction_type = item["transaction_type"]

            if month not in monthly:
                monthly[month] = {
                    "income": Decimal("0"),
                    "expenses": Decimal("0"),
                }

            key = "income" if transaction_type == "income" else "expenses"
            monthly[month][key] += item["amount"]

        return [
            {
                "month": month,
                "income": values["income"],
                "expenses": values["expenses"],
                "net_cash_flow": values["income"] - values["expenses"],
            }
            for month, values in sorted(monthly.items())
        ]

    def get_average_monthly_totals(
        self,
        start_date=None,
        end_date=None,
        reporting_currency: str = DEFAULT_CURRENCY,
    ) -> dict[str, Decimal]:
        cash_flow = self.get_monthly_cash_flow(
            start_date=start_date,
            end_date=end_date,
            reporting_currency=reporting_currency,
        )

        if not cash_flow:
            return {
                "income": Decimal("0"),
                "expenses": Decimal("0"),
            }

        month_count = Decimal(len(cash_flow))

        return {
            "income": sum(
                (item["income"] for item in cash_flow),
                Decimal("0"),
            )
            / month_count,
            "expenses": sum(
                (item["expenses"] for item in cash_flow),
                Decimal("0"),
            )
            / month_count,
        }

    def get_top_spending_category(
        self,
        start_date=None,
        end_date=None,
        reporting_currency: str = DEFAULT_CURRENCY,
    ) -> dict[str, object] | None:
        categories = self.dashboard_service.get_expenses_by_category(
            start_date=start_date,
            end_date=end_date,
            reporting_currency=reporting_currency,
        )

        return categories[0] if categories else None

    def get_expense_to_income_ratio(
        self,
        start_date=None,
        end_date=None,
        reporting_currency: str = DEFAULT_CURRENCY,
    ) -> Decimal | None:
        summary = self.dashboard_service.get_summary(
            start_date=start_date,
            end_date=end_date,
            reporting_currency=reporting_currency,
        )

        if summary["income"] == 0:
            return None

        return summary["expenses"] / summary["income"] * Decimal("100")
