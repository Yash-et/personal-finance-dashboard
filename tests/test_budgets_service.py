
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from src.database.connection import Base
from src.services.budgets import BudgetService
from src.services.categories import CategoryService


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
        category_service = CategoryService(session)
        category = category_service.create_category("Food", "expense")

        yield BudgetService(session), category
    finally:
        session.close()
        test_engine.dispose()


def test_create_budget(service):
    budget_service, category = service

    budget = budget_service.create_budget(
        category.id,
        date(2026, 12, 1),
        Decimal("5000.00"),
        "INR",
    )

    assert budget.category_id == category.id
    assert budget.month == date(2026, 12, 1)
    assert budget.amount == Decimal("5000.00")
    assert budget.currency == "INR"


def test_get_and_list_budgets(service):
    budget_service, category = service

    created = budget_service.create_budget(
        category.id, date(2026, 12, 1), 5000, "INR"
    )

    assert budget_service.get_budget(created.id).id == created.id
    assert len(budget_service.list_budgets(date(2026, 12, 1))) == 1
    assert budget_service.list_budgets(date(2027, 1, 1)) == []


def test_create_rejects_duplicate_budget(service):
    budget_service, category = service

    budget_service.create_budget(category.id, date(2026, 12, 1), 5000, "INR")

    with pytest.raises(ValueError, match="already exists"):
        budget_service.create_budget(
            category.id, date(2026, 12, 1), 6000, "INR"
        )


@pytest.mark.parametrize("amount", [0, -100, "invalid", "NaN", "Infinity", "10.123"])
def test_create_rejects_invalid_amounts(service, amount):
    budget_service, category = service

    with pytest.raises(ValueError):
        budget_service.create_budget(
            category.id, date(2026, 12, 1), amount, "INR"
        )


def test_create_rejects_invalid_month(service):
    budget_service, category = service

    with pytest.raises(ValueError, match="first day"):
        budget_service.create_budget(
            category.id, date(2026, 12, 15), 5000, "INR"
        )


def test_create_rejects_invalid_currency(service):
    budget_service, category = service

    with pytest.raises(ValueError, match="Unsupported currency"):
        budget_service.create_budget(
            category.id, date(2026, 12, 1), 5000, "XYZ"
        )


def test_create_rejects_missing_category(service):
    budget_service, _ = service

    with pytest.raises(ValueError, match="does not exist"):
        budget_service.create_budget(
            999, date(2026, 12, 1), 5000, "INR"
        )


def test_update_budget(service):
    budget_service, category = service

    budget = budget_service.create_budget(
        category.id, date(2026, 12, 1), 5000, "INR"
    )

    updated = budget_service.update_budget(
        budget.id,
        amount=Decimal("7500.00"),
        currency="USD",
    )

    assert updated is not None
    assert updated.amount == Decimal("7500.00")
    assert updated.currency == "USD"


def test_update_rejects_duplicate_category_month(service):
    budget_service, category = service

    first = budget_service.create_budget(
        category.id, date(2026, 12, 1), 5000, "INR"
    )
    second_category = CategoryService(
        budget_service.session
    ).create_category("Transport", "expense")

    second = budget_service.create_budget(
        second_category.id, date(2026, 12, 1), 3000, "INR"
    )

    with pytest.raises(ValueError, match="already exists"):
        budget_service.update_budget(second.id, category_id=category.id)

    assert budget_service.get_budget(first.id) is not None


def test_update_rejects_unsupported_fields(service):
    budget_service, category = service

    budget = budget_service.create_budget(
        category.id, date(2026, 12, 1), 5000, "INR"
    )

    with pytest.raises(ValueError, match="Unsupported budget fields"):
        budget_service.update_budget(budget.id, description="Invalid")


def test_update_missing_budget(service):
    budget_service, _ = service

    assert budget_service.update_budget(999, amount=5000) is None


def test_delete_budget(service):
    budget_service, category = service

    budget = budget_service.create_budget(
        category.id, date(2026, 12, 1), 5000, "INR"
    )

    assert budget_service.delete_budget(budget.id) is True
    assert budget_service.get_budget(budget.id) is None


def test_delete_missing_budget(service):
    budget_service, _ = service

    assert budget_service.delete_budget(999) is False


def test_get_budget_progress(service):
    budget_service, category = service

    budget = budget_service.create_budget(
        category.id, date(2026, 12, 1), 5000, "INR"
    )

    from src.database.models import Transaction

    budget_service.session.add(
        Transaction(
            transaction_type="expense",
            amount=Decimal("2000"),
            currency="INR",
            reporting_currency="INR",
            exchange_rate=Decimal("1"),
            transaction_date=date(2026, 12, 10),
            category_id=category.id,
        )
    )
    budget_service.session.commit()

    progress = budget_service.get_budget_progress(budget.id)

    assert progress is not None
    assert progress["spent"] == Decimal("2000")
    assert progress["remaining"] == Decimal("3000")
    assert progress["percentage"] == Decimal("40")
    assert progress["is_exceeded"] is False


def test_get_budget_progress_when_exceeded(service):
    budget_service, category = service

    budget = budget_service.create_budget(
        category.id, date(2026, 12, 1), 1000, "INR"
    )

    from src.database.models import Transaction

    budget_service.session.add(
        Transaction(
            transaction_type="expense",
            amount=Decimal("1500"),
            currency="INR",
            reporting_currency="INR",
            exchange_rate=Decimal("1"),
            transaction_date=date(2026, 12, 10),
            category_id=category.id,
        )
    )
    budget_service.session.commit()

    progress = budget_service.get_budget_progress(budget.id)

    assert progress is not None
    assert progress["remaining"] == Decimal("-500")
    assert progress["percentage"] == Decimal("150")
    assert progress["is_exceeded"] is True


def test_get_budget_progress_missing_budget(service):
    budget_service, _ = service

    assert budget_service.get_budget_progress(999) is None


def test_get_monthly_budget_progress(service):
    budget_service, category = service

    budget_service.create_budget(
        category.id, date(2026, 12, 1), 5000, "INR"
    )

    progress = budget_service.get_monthly_budget_progress(date(2026, 12, 1))

    assert len(progress) == 1
    assert progress[0]["spent"] == Decimal("0")
    assert progress[0]["remaining"] == Decimal("5000")