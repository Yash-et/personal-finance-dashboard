from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from src.database.connection import Base
from src.database.repositories.transactions import TransactionRepository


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
        yield TransactionRepository(session)
    finally:
        session.close()
        test_engine.dispose()


def test_create_and_get_transaction(repository):
    transaction = repository.create(
        transaction_type="expense",
        amount=Decimal("1250.50"),
        currency="INR",
        reporting_currency="INR",
        description="Groceries",
    )

    retrieved = repository.get_by_id(transaction.id)

    assert retrieved is not None
    assert retrieved.amount == Decimal("1250.50")
    assert retrieved.transaction_type == "expense"
    assert retrieved.description == "Groceries"


def test_list_transactions_with_filters(repository):
    repository.create(
        transaction_type="income",
        amount=Decimal("50000"),
        currency="INR",
        reporting_currency="INR",
        transaction_date=date(2026, 12, 1),
    )

    repository.create(
        transaction_type="expense",
        amount=Decimal("2000"),
        currency="INR",
        reporting_currency="INR",
        transaction_date=date(2026, 12, 10),
    )

    repository.create(
        transaction_type="expense",
        amount=Decimal("3000"),
        currency="INR",
        reporting_currency="INR",
        transaction_date=date(2026, 12, 20),
    )

    expenses = repository.list_all(transaction_type="expense")

    assert len(expenses) == 2
    assert all(item.transaction_type == "expense" for item in expenses)

    filtered = repository.list_all(
        start_date=date(2026, 12, 5),
        end_date=date(2026, 12, 15),
    )

    assert len(filtered) == 1
    assert filtered[0].amount == Decimal("2000.00")


def test_update_transaction(repository):
    transaction = repository.create(
        transaction_type="expense",
        amount=Decimal("500"),
        currency="INR",
        reporting_currency="INR",
    )

    updated = repository.update(
        transaction.id,
        amount=Decimal("750"),
        description="Updated expense",
    )

    assert updated is not None
    assert updated.amount == Decimal("750")
    assert updated.description == "Updated expense"


def test_update_rejects_unsupported_fields(repository):
    transaction = repository.create(
        transaction_type="income",
        amount=Decimal("1000"),
        currency="INR",
        reporting_currency="INR",
    )

    with pytest.raises(ValueError, match="Unsupported transaction fields"):
        repository.update(transaction.id, id=999)


def test_delete_transaction(repository):
    transaction = repository.create(
        transaction_type="expense",
        amount=Decimal("250"),
        currency="INR",
        reporting_currency="INR",
    )

    assert repository.delete(transaction.id) is True
    assert repository.get_by_id(transaction.id) is None
    assert repository.delete(transaction.id) is False
