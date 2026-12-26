from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from src.database.connection import Base
from src.database.models import Transaction
from src.services.categories import CategoryService
from src.services.transactions import TransactionService


@pytest.fixture
def service():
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
        yield TransactionService(session)
    finally:
        session.close()
        test_engine.dispose()


def test_create_transaction_with_normalized_values(service):
    transaction = service.create_transaction(
        transaction_type=" EXPENSE ",
        amount="1250.50",
        currency="inr",
        reporting_currency="inr",
        description="  Groceries  ",
    )

    assert transaction.transaction_type == "expense"
    assert transaction.amount == Decimal("1250.50")
    assert transaction.currency == "INR"
    assert transaction.reporting_currency == "INR"
    assert transaction.description == "Groceries"


@pytest.mark.parametrize(
    "amount",
    ["0", "-100", "invalid", "NaN", "Infinity", "12.345"],
)
def test_create_rejects_invalid_amounts(service, amount):
    with pytest.raises(ValueError):
        service.create_transaction(
            transaction_type="expense",
            amount=amount,
            currency="INR",
            reporting_currency="INR",
        )

    assert service.list_transactions() == []


def test_create_rejects_invalid_currency(service):
    with pytest.raises(ValueError, match="Unsupported currency"):
        service.create_transaction(
            transaction_type="expense",
            amount="100",
            currency="XYZ",
            reporting_currency="INR",
        )


def test_create_rejects_invalid_exchange_rate(service):
    with pytest.raises(ValueError, match="Exchange rate"):
        service.create_transaction(
            transaction_type="expense",
            amount="100",
            currency="USD",
            reporting_currency="INR",
            exchange_rate="0",
        )


def test_update_transaction(service):
    transaction = service.create_transaction(
        transaction_type="income",
        amount="50000",
        currency="INR",
        reporting_currency="INR",
    )

    updated = service.update_transaction(
        transaction.id,
        amount="55000",
        description="Monthly salary",
    )

    assert updated is not None
    assert updated.amount == Decimal("55000")
    assert updated.description == "Monthly salary"


def test_update_rejects_invalid_values_without_partial_changes(service):
    transaction = service.create_transaction(
        transaction_type="expense",
        amount="500",
        currency="INR",
        reporting_currency="INR",
    )

    with pytest.raises(ValueError):
        service.update_transaction(
            transaction.id,
            amount="1000",
            currency="XYZ",
        )

    refreshed = service.get_transaction(transaction.id)

    assert refreshed is not None
    assert refreshed.amount == Decimal("500.00")
    assert refreshed.currency == "INR"


def test_list_transactions_rejects_invalid_date_range(service):
    with pytest.raises(ValueError, match="Start date cannot be after end date"):
        service.list_transactions(
            start_date=date(2026, 12, 20),
            end_date=date(2026, 12, 1),
        )


def test_delete_transaction(service):
    transaction = service.create_transaction(
        transaction_type="expense",
        amount="250",
        currency="INR",
        reporting_currency="INR",
    )

    assert service.delete_transaction(transaction.id) is True
    assert service.get_transaction(transaction.id) is None
    assert service.delete_transaction(transaction.id) is False


def test_failed_operation_rolls_back_session(service):
    with pytest.raises(ValueError):
        service.create_transaction(
            transaction_type="expense",
            amount="-100",
            currency="INR",
            reporting_currency="INR",
        )

    remaining = service.session.scalars(select(Transaction)).all()

    assert remaining == []


def test_create_transaction_with_category(service):
    category_service = CategoryService(service.session)
    category = category_service.create_category("Food", "expense")

    transaction = service.create_transaction(
        transaction_type="expense",
        amount="500",
        currency="INR",
        reporting_currency="INR",
        category_id=category.id,
    )

    assert transaction.category_id == category.id
    assert transaction.category.name == "Food"


def test_transaction_rejects_mismatched_category(service):
    category_service = CategoryService(service.session)
    category = category_service.create_category("Salary", "income")

    with pytest.raises(ValueError, match="must match"):
        service.create_transaction(
            transaction_type="expense",
            amount="500",
            currency="INR",
            reporting_currency="INR",
            category_id=category.id,
        )


def test_transaction_rejects_missing_category(service):
    with pytest.raises(ValueError, match="does not exist"):
        service.create_transaction(
            transaction_type="expense",
            amount="500",
            currency="INR",
            reporting_currency="INR",
            category_id=999,
        )


def test_update_transaction_category(service):
    category_service = CategoryService(service.session)
    category = category_service.create_category("Transport", "expense")

    transaction = service.create_transaction(
        transaction_type="expense",
        amount="300",
        currency="INR",
        reporting_currency="INR",
    )

    updated = service.update_transaction(
        transaction.id,
        category_id=category.id,
    )

    assert updated is not None
    assert updated.category_id == category.id


def test_update_rejects_mismatched_category(service):
    category_service = CategoryService(service.session)
    category = category_service.create_category("Salary", "income")

    transaction = service.create_transaction(
        transaction_type="expense",
        amount="300",
        currency="INR",
        reporting_currency="INR",
    )

    with pytest.raises(ValueError, match="must match"):
        service.update_transaction(
            transaction.id,
            category_id=category.id,
        )

    refreshed = service.get_transaction(transaction.id)

    assert refreshed is not None
    assert refreshed.category_id is None
