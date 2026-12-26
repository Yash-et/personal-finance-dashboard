from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from src.database.connection import Base
from src.database.models import Category, Transaction
from src.database.repositories.dashboard import DashboardRepository


@pytest.fixture
def repository():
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
        yield DashboardRepository(session), session
    finally:
        session.close()
        test_engine.dispose()


def create_transaction(
    session,
    transaction_type,
    amount,
    category_id=None,
    reporting_currency="INR",
    currency="INR",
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


def test_get_totals_returns_zero_for_empty_database(repository):
    dashboard_repository, session = repository

    result = dashboard_repository.get_totals("INR")

    assert result == {"income": 0, "expense": 0}


def test_get_totals_aggregates_income_and_expenses(repository):
    dashboard_repository, session = repository

    create_transaction(session, "income", "50000.00")
    create_transaction(session, "income", "10000.00")
    create_transaction(session, "expense", "5000.00")

    result = dashboard_repository.get_totals("INR")

    assert Decimal(str(result["income"])) == Decimal("60000.00")
    assert Decimal(str(result["expense"])) == Decimal("5000.00")


def test_get_totals_uses_exchange_rate(repository):
    dashboard_repository, session = repository

    create_transaction(
        session,
        "income",
        "100.00",
        currency="USD",
        exchange_rate="83.50000000",
    )

    result = dashboard_repository.get_totals("INR")

    assert Decimal(str(result["income"])) == Decimal("8350.00")


def test_get_totals_filters_reporting_currency(repository):
    dashboard_repository, session = repository

    create_transaction(session, "income", "1000.00", reporting_currency="INR")
    create_transaction(session, "income", "2000.00", reporting_currency="USD")

    result = dashboard_repository.get_totals("INR")

    assert Decimal(str(result["income"])) == Decimal("1000.00")


def test_get_totals_filters_date_range(repository):
    dashboard_repository, session = repository

    create_transaction(
        session,
        "income",
        "1000.00",
        transaction_date=date(2026, 12, 5),
    )
    create_transaction(
        session,
        "income",
        "2000.00",
        transaction_date=date(2026, 12, 15),
    )
    create_transaction(
        session,
        "income",
        "3000.00",
        transaction_date=date(2026, 12, 25),
    )

    result = dashboard_repository.get_totals(
        "INR",
        start_date=date(2026, 12, 10),
        end_date=date(2026, 12, 20),
    )

    assert Decimal(str(result["income"])) == Decimal("2000.00")


def test_get_expenses_by_category(repository):
    dashboard_repository, session = repository

    category = Category(
        name="Food",
        category_type="expense",
        is_default=True,
    )
    session.add(category)
    session.flush()

    create_transaction(
        session,
        "expense",
        "500.00",
        category_id=category.id,
    )
    create_transaction(
        session,
        "expense",
        "300.00",
        category_id=category.id,
    )

    result = dashboard_repository.get_expenses_by_category("INR")

    assert len(result) == 1
    assert result[0]["category_name"] == "Food"
    assert Decimal(str(result[0]["total"])) == Decimal("800.00")


def test_get_expenses_by_category_excludes_uncategorized(repository):
    dashboard_repository, session = repository

    create_transaction(session, "expense", "500.00")

    result = dashboard_repository.get_expenses_by_category("INR")

    assert result == []


def test_get_expenses_by_category_excludes_income(repository):
    dashboard_repository, session = repository

    category = Category(
        name="Salary",
        category_type="income",
        is_default=True,
    )
    session.add(category)
    session.flush()

    create_transaction(
        session,
        "income",
        "50000.00",
        category_id=category.id,
    )

    result = dashboard_repository.get_expenses_by_category("INR")

    assert result == []


def test_totals_preserve_decimal_precision(repository):
    dashboard_repository, session = repository

    create_transaction(
        session,
        "income",
        "123.45",
        exchange_rate="1.12345678",
    )
    create_transaction(
        session,
        "income",
        "0.10",
        exchange_rate="1.00000000",
    )

    totals = dashboard_repository.get_totals("INR")

    expected = Decimal("123.45") * Decimal("1.12345678") + Decimal("0.10") * Decimal(
        "1.00000000"
    )

    assert totals["income"] == expected


def test_get_monthly_trends_groups_income_and_expenses_by_month(repository):
    dashboard_repository, session = repository

    create_transaction(
        session,
        "income",
        "50000.00",
        transaction_date=date(2026, 11, 5),
    )
    create_transaction(
        session,
        "expense",
        "10000.00",
        transaction_date=date(2026, 11, 15),
    )
    create_transaction(
        session,
        "income",
        "60000.00",
        transaction_date=date(2026, 12, 5),
    )
    create_transaction(
        session,
        "expense",
        "15000.00",
        transaction_date=date(2026, 12, 15),
    )

    result = dashboard_repository.get_monthly_trends("INR")

    assert result == [
        {
            "month": "2026-11",
            "transaction_type": "expense",
            "amount": Decimal("10000.00"),
        },
        {
            "month": "2026-11",
            "transaction_type": "income",
            "amount": Decimal("50000.00"),
        },
        {
            "month": "2026-12",
            "transaction_type": "expense",
            "amount": Decimal("15000.00"),
        },
        {
            "month": "2026-12",
            "transaction_type": "income",
            "amount": Decimal("60000.00"),
        },
    ]


def test_get_monthly_trends_applies_exchange_rates(repository):
    dashboard_repository, session = repository

    create_transaction(
        session,
        "income",
        "100.00",
        currency="USD",
        exchange_rate="85.50000000",
    )
    create_transaction(
        session,
        "expense",
        "20.00",
        currency="USD",
        exchange_rate="85.50000000",
    )

    result = dashboard_repository.get_monthly_trends("INR")

    assert result[0]["amount"] == Decimal("1710.0000000000")
    assert result[1]["amount"] == Decimal("8550.0000000000")


def test_get_monthly_trends_filters_reporting_currency(repository):
    dashboard_repository, session = repository

    create_transaction(session, "income", "1000.00", reporting_currency="INR")
    create_transaction(session, "income", "2000.00", reporting_currency="USD")

    result = dashboard_repository.get_monthly_trends("INR")

    assert len(result) == 1
    assert result[0]["amount"] == Decimal("1000.000000000")


def test_get_monthly_trends_filters_date_range(repository):
    dashboard_repository, session = repository

    create_transaction(
        session,
        "income",
        "1000.00",
        transaction_date=date(2026, 11, 5),
    )
    create_transaction(
        session,
        "income",
        "2000.00",
        transaction_date=date(2026, 12, 15),
    )
    create_transaction(
        session,
        "income",
        "3000.00",
        transaction_date=date(2027, 1, 5),
    )

    result = dashboard_repository.get_monthly_trends(
        "INR",
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 31),
    )

    assert result == [
        {
            "month": "2026-12",
            "transaction_type": "income",
            "amount": Decimal("2000.000000000"),
        }
    ]


def test_get_monthly_trends_returns_empty_list_for_empty_database(repository):
    dashboard_repository, _ = repository

    result = dashboard_repository.get_monthly_trends("INR")

    assert result == []
