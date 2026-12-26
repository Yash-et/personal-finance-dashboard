from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from src.database.connection import Base
from src.database.models import Transaction
from src.database.repositories.budgets import BudgetRepository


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
        yield BudgetRepository(session)
    finally:
        session.close()
        test_engine.dispose()


@pytest.fixture
def expense_category(repository):
    from src.database.repositories.categories import CategoryRepository

    return CategoryRepository(repository.session).create(
        name="Groceries",
        category_type="expense",
    )


def test_create_and_get_budget(repository, expense_category):
    budget = repository.create(
        category_id=expense_category.id,
        month=date(2026, 12, 1),
        amount=Decimal("10000"),
        currency="INR",
    )

    retrieved = repository.get_by_id(budget.id)

    assert retrieved is not None
    assert retrieved.amount == Decimal("10000.00")
    assert retrieved.currency == "INR"
    assert retrieved.month == date(2026, 12, 1)


def test_get_by_category_and_month(repository, expense_category):
    repository.create(
        category_id=expense_category.id,
        month=date(2026, 12, 1),
        amount=Decimal("5000"),
        currency="INR",
    )

    budget = repository.get_by_category_and_month(
        expense_category.id,
        date(2026, 12, 1),
    )

    assert budget is not None
    assert budget.amount == Decimal("5000.00")


def test_list_budgets_by_month(repository, expense_category):
    repository.create(
        category_id=expense_category.id,
        month=date(2026, 12, 1),
        amount=Decimal("5000"),
        currency="INR",
    )

    budgets = repository.list_by_month(date(2026, 12, 1))

    assert len(budgets) == 1
    assert budgets[0].category_id == expense_category.id


def test_update_budget(repository, expense_category):
    budget = repository.create(
        category_id=expense_category.id,
        month=date(2026, 12, 1),
        amount=Decimal("5000"),
        currency="INR",
    )

    updated = repository.update(
        budget.id,
        amount=Decimal("7500"),
    )

    assert updated is not None
    assert updated.amount == Decimal("7500")


def test_update_rejects_unsupported_fields(repository, expense_category):
    budget = repository.create(
        category_id=expense_category.id,
        month=date(2026, 12, 1),
        amount=Decimal("5000"),
        currency="INR",
    )

    with pytest.raises(ValueError, match="Unsupported budget fields"):
        repository.update(budget.id, id=999)


def test_delete_budget(repository, expense_category):
    budget = repository.create(
        category_id=expense_category.id,
        month=date(2026, 12, 1),
        amount=Decimal("5000"),
        currency="INR",
    )

    assert repository.delete(budget.id) is True
    assert repository.get_by_id(budget.id) is None
    assert repository.delete(budget.id) is False

def test_get_actual_spending(repository, expense_category):
    repository.create(
        expense_category.id,
        date(2026, 12, 1),
        Decimal("5000"),
        "INR",
    )

    transactions = [
        Transaction(
            transaction_type="expense",
            amount=Decimal("1000"),
            currency="USD",
            reporting_currency="INR",
            exchange_rate=Decimal("83"),
            transaction_date=date(2026, 12, 5),
            category_id=expense_category.id,
        ),
        Transaction(
            transaction_type="expense",
            amount=Decimal("500"),
            currency="INR",
            reporting_currency="INR",
            exchange_rate=Decimal("1"),
            transaction_date=date(2026, 12, 10),
            category_id=expense_category.id,
        ),
    ]

    repository.session.add_all(transactions)
    repository.session.commit()

    actual = repository.get_actual_spending(
        expense_category.id,
        date(2026, 12, 1),
        "INR",
    )

    assert actual == Decimal("83500")

def test_get_actual_spending_excludes_other_month_and_currency(
    repository, expense_category
):
    repository.session.add_all(
        [
            Transaction(
                transaction_type="expense",
                amount=1000,
                currency="INR",
                reporting_currency="INR",
                exchange_rate=1,
                transaction_date=date(2027, 1, 5),
                category_id=expense_category.id,
            ),
            Transaction(
                transaction_type="expense",
                amount=1000,
                currency="USD",
                reporting_currency="USD",
                exchange_rate=1,
                transaction_date=date(2026, 12, 5),
                category_id=expense_category.id,
            ),
        ]
    )
    repository.session.commit()

    actual = repository.get_actual_spending(
        expense_category.id,
        date(2026, 12, 1),
        "INR",
    )

    assert actual == Decimal("0")