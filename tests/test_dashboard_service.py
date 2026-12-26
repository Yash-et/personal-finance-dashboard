from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from src.database.connection import Base
from src.database.models import Category, Transaction
from src.services.dashboard import DashboardService


@pytest.fixture
def dashboard():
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

    try:
        yield DashboardService(session), session
    finally:
        session.close()
        test_engine.dispose()


def add_category(session, name="Food", category_type="expense"):
    category = Category(
        name=name,
        category_type=category_type,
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
    currency="INR",
    reporting_currency="INR",
    exchange_rate="1.0",
    transaction_date=date(2026, 12, 15),
):
    transaction = Transaction(
        transaction_type=transaction_type,
        amount=Decimal(amount),
        currency=currency,
        reporting_currency=reporting_currency,
        exchange_rate=Decimal(exchange_rate),
        transaction_date=transaction_date,
        category_id=category_id,
    )
    session.add(transaction)
    session.flush()
    return transaction


def test_empty_dashboard_summary(dashboard):
    service, _ = dashboard

    summary = service.get_summary(reporting_currency="INR")

    assert summary == {
        "income": Decimal("0"),
        "expenses": Decimal("0"),
        "balance": Decimal("0"),
        "currency": "INR",
    }


def test_dashboard_summary_calculates_balance(dashboard):
    service, session = dashboard

    add_transaction(session, "income", "50000")
    add_transaction(session, "expense", "15000")

    summary = service.get_summary(reporting_currency="INR")

    assert summary["income"] == Decimal("50000")
    assert summary["expenses"] == Decimal("15000")
    assert summary["balance"] == Decimal("35000")


def test_dashboard_summary_applies_exchange_rates(dashboard):
    service, session = dashboard

    add_transaction(
        session,
        "income",
        "100",
        currency="USD",
        reporting_currency="INR",
        exchange_rate="85.50",
    )

    summary = service.get_summary(reporting_currency="INR")

    assert summary["income"] == Decimal("8550.00")


def test_dashboard_summary_filters_reporting_currency(dashboard):
    service, session = dashboard

    add_transaction(session, "income", "10000", reporting_currency="INR")
    add_transaction(session, "income", "500", reporting_currency="USD")

    summary = service.get_summary(reporting_currency="INR")

    assert summary["income"] == Decimal("10000")
    assert summary["currency"] == "INR"


def test_dashboard_summary_applies_date_range(dashboard):
    service, session = dashboard

    add_transaction(
        session,
        "income",
        "10000",
        transaction_date=date(2026, 12, 5),
    )
    add_transaction(
        session,
        "income",
        "20000",
        transaction_date=date(2026, 12, 15),
    )
    add_transaction(
        session,
        "income",
        "30000",
        transaction_date=date(2026, 12, 25),
    )

    summary = service.get_summary(
        start_date=date(2026, 12, 10),
        end_date=date(2026, 12, 20),
        reporting_currency="INR",
    )

    assert summary["income"] == Decimal("20000")


def test_dashboard_rejects_invalid_date_range(dashboard):
    service, _ = dashboard

    with pytest.raises(
        ValueError,
        match="Start date cannot be after end date",
    ):
        service.get_summary(
            start_date=date(2026, 12, 20),
            end_date=date(2026, 12, 10),
        )


def test_expenses_by_category(dashboard):
    service, session = dashboard

    food = add_category(session, "Food")
    transport = add_category(session, "Transport")

    add_transaction(
        session,
        "expense",
        "3000",
        category_id=food.id,
    )
    add_transaction(
        session,
        "expense",
        "1500",
        category_id=food.id,
    )
    add_transaction(
        session,
        "expense",
        "2000",
        category_id=transport.id,
    )

    results = service.get_expenses_by_category(
        reporting_currency="INR",
    )

    assert len(results) == 2
    assert results[0]["category_name"] == "Food"
    assert results[0]["total"] == Decimal("4500")
    assert results[1]["category_name"] == "Transport"
    assert results[1]["total"] == Decimal("2000")


def test_expenses_by_category_excludes_income(dashboard):
    service, session = dashboard

    food = add_category(session, "Food")

    add_transaction(
        session,
        "income",
        "10000",
        category_id=food.id,
    )
    add_transaction(
        session,
        "expense",
        "2500",
        category_id=food.id,
    )

    results = service.get_expenses_by_category(
        reporting_currency="INR",
    )

    assert len(results) == 1
    assert results[0]["total"] == Decimal("2500")


def test_expenses_by_category_rejects_invalid_date_range(dashboard):
    service, _ = dashboard

    with pytest.raises(
        ValueError,
        match="Start date cannot be after end date",
    ):
        service.get_expenses_by_category(
            start_date=date(2026, 12, 20),
            end_date=date(2026, 12, 10),
        )


def test_monthly_trends_returns_grouped_data(dashboard):
    service, session = dashboard

    add_transaction(
        session,
        "income",
        "50000",
        transaction_date=date(2026, 11, 5),
    )
    add_transaction(
        session,
        "expense",
        "12000",
        transaction_date=date(2026, 11, 15),
    )
    add_transaction(
        session,
        "income",
        "60000",
        transaction_date=date(2026, 12, 5),
    )

    results = service.get_monthly_trends(reporting_currency="INR")

    assert results == [
        {
            "month": "2026-11",
            "transaction_type": "expense",
            "amount": Decimal("12000"),
        },
        {
            "month": "2026-11",
            "transaction_type": "income",
            "amount": Decimal("50000"),
        },
        {
            "month": "2026-12",
            "transaction_type": "income",
            "amount": Decimal("60000"),
        },
    ]


def test_monthly_trends_returns_empty_list(dashboard):
    service, _ = dashboard

    assert service.get_monthly_trends(reporting_currency="INR") == []


def test_monthly_trends_rejects_invalid_date_range(dashboard):
    service, _ = dashboard

    with pytest.raises(
        ValueError,
        match="Start date cannot be after end date",
    ):
        service.get_monthly_trends(
            start_date=date(2026, 12, 20),
            end_date=date(2026, 12, 10),
        )


def test_monthly_trends_filters_reporting_currency(dashboard):
    service, session = dashboard

    add_transaction(
        session,
        "income",
        "10000",
        reporting_currency="INR",
    )
    add_transaction(
        session,
        "income",
        "500",
        reporting_currency="USD",
    )

    results = service.get_monthly_trends(reporting_currency="INR")

    assert len(results) == 1
    assert results[0]["amount"] == Decimal("10000")
