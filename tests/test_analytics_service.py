from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from src.analytics import AnalyticsService
from src.database.connection import Base
from src.database.models import Category, Transaction
from src.services.dashboard import DashboardService


@pytest.fixture
def analytics():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=test_engine)

    TestSession = sessionmaker(
        bind=test_engine,
        autoflush=False,
        expire_on_commit=False,
    )
    session = TestSession()

    dashboard_service = DashboardService(session)

    try:
        yield AnalyticsService(dashboard_service), session
    finally:
        session.close()
        test_engine.dispose()


def add_category(session, name="Food"):
    category = Category(
        name=name,
        category_type="expense",
        is_default=False,
    )
    session.add(category)
    session.flush()
    return category


def add_transaction(
    session,
    transaction_type,
    amount,
    *,
    category_id=None,
    transaction_date=date(2026, 12, 15),
    reporting_currency="INR",
):
    transaction = Transaction(
        transaction_type=transaction_type,
        amount=Decimal(amount),
        currency="INR",
        reporting_currency=reporting_currency,
        exchange_rate=Decimal("1"),
        transaction_date=transaction_date,
        category_id=category_id,
    )
    session.add(transaction)
    session.flush()
    return transaction


def test_monthly_cash_flow(analytics):
    service, session = analytics

    add_transaction(session, "income", "50000", transaction_date=date(2026, 11, 5))
    add_transaction(session, "expense", "12000", transaction_date=date(2026, 11, 15))
    add_transaction(session, "income", "60000", transaction_date=date(2026, 12, 5))

    results = service.get_monthly_cash_flow()

    assert results == [
        {
            "month": "2026-11",
            "income": Decimal("50000"),
            "expenses": Decimal("12000"),
            "net_cash_flow": Decimal("38000"),
        },
        {
            "month": "2026-12",
            "income": Decimal("60000"),
            "expenses": Decimal("0"),
            "net_cash_flow": Decimal("60000"),
        },
    ]


def test_monthly_cash_flow_returns_empty_list(analytics):
    service, _ = analytics

    assert service.get_monthly_cash_flow() == []


def test_average_monthly_totals(analytics):
    service, session = analytics

    add_transaction(session, "income", "50000", transaction_date=date(2026, 11, 5))
    add_transaction(session, "expense", "10000", transaction_date=date(2026, 11, 15))
    add_transaction(session, "income", "70000", transaction_date=date(2026, 12, 5))
    add_transaction(session, "expense", "30000", transaction_date=date(2026, 12, 15))

    results = service.get_average_monthly_totals()

    assert results["income"] == Decimal("60000")
    assert results["expenses"] == Decimal("20000")


def test_average_monthly_totals_returns_zero_for_empty_data(analytics):
    service, _ = analytics

    assert service.get_average_monthly_totals() == {
        "income": Decimal("0"),
        "expenses": Decimal("0"),
    }


def test_top_spending_category(analytics):
    service, session = analytics

    food = add_category(session, "Food")
    transport = add_category(session, "Transport")

    add_transaction(session, "expense", "3000", category_id=food.id)
    add_transaction(session, "expense", "5000", category_id=transport.id)

    result = service.get_top_spending_category()

    assert result["category_name"] == "Transport"
    assert result["total"] == Decimal("5000")


def test_top_spending_category_returns_none_when_empty(analytics):
    service, _ = analytics

    assert service.get_top_spending_category() is None


def test_expense_to_income_ratio(analytics):
    service, session = analytics

    add_transaction(session, "income", "50000")
    add_transaction(session, "expense", "15000")

    result = service.get_expense_to_income_ratio()

    assert result == Decimal("30.000")


def test_expense_to_income_ratio_returns_none_when_income_is_zero(analytics):
    service, session = analytics

    add_transaction(session, "expense", "15000")

    assert service.get_expense_to_income_ratio() is None


def test_analytics_respects_reporting_currency(analytics):
    service, session = analytics

    add_transaction(session, "income", "50000", reporting_currency="INR")
    add_transaction(session, "income", "1000", reporting_currency="USD")

    results = service.get_monthly_cash_flow(reporting_currency="INR")

    assert len(results) == 1
    assert results[0]["income"] == Decimal("50000")


def test_analytics_rejects_invalid_date_range(analytics):
    service, _ = analytics

    with pytest.raises(ValueError, match="Start date cannot be after end date"):
        service.get_monthly_cash_flow(
            start_date=date(2026, 12, 20),
            end_date=date(2026, 12, 10),
        )
