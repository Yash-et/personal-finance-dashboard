import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from src.database.connection import Base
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
        yield CategoryService(session)
    finally:
        session.close()
        test_engine.dispose()


def test_seed_default_categories(service):
    created = service.seed_default_categories()

    assert created == 15
    assert len(service.list_categories("income")) == 5
    assert len(service.list_categories("expense")) == 10
    assert all(category.is_default for category in service.list_categories())


def test_seed_defaults_without_duplicates(service):
    first_count = service.seed_default_categories()
    second_count = service.seed_default_categories()

    assert first_count == 15
    assert second_count == 0
    assert len(service.list_categories()) == 15


def test_create_custom_category(service):
    category = service.create_category("Subscriptions", "expense")

    assert category.name == "Subscriptions"
    assert category.category_type == "expense"
    assert category.is_default is False


def test_create_rejects_duplicate_names(service):
    service.create_category("Subscriptions", "expense")

    with pytest.raises(ValueError, match="already exists"):
        service.create_category("subscriptions", "expense")


def test_create_rejects_invalid_category(service):
    with pytest.raises(ValueError, match="must be income or expense"):
        service.create_category("Invalid", "transfer")


@pytest.mark.parametrize("name", ["", "   ", "x" * 51])
def test_create_rejects_invalid_names(service, name):
    with pytest.raises(ValueError):
        service.create_category(name, "expense")


def test_update_custom_category(service):
    category = service.create_category("Old Name", "expense")

    updated = service.update_category(category.id, "New Name")

    assert updated is not None
    assert updated.name == "New Name"


def test_default_category_cannot_be_updated(service):
    service.seed_default_categories()

    category = next(
        item for item in service.list_categories("expense") if item.name == "Food"
    )

    with pytest.raises(ValueError, match="cannot be edited"):
        service.update_category(category.id, "Dining")


def test_delete_custom_category(service):
    category = service.create_category("Temporary", "expense")

    assert service.delete_category(category.id) is True
    assert service.get_category(category.id) is None


def test_default_category_cannot_be_deleted(service):
    service.seed_default_categories()

    category = next(
        item for item in service.list_categories("income") if item.name == "Salary"
    )

    with pytest.raises(ValueError, match="cannot be deleted"):
        service.delete_category(category.id)


def test_assigned_category_cannot_be_deleted(service):
    category = service.create_category("Groceries", "expense")

    from src.database.models import Transaction

    transaction = Transaction(
        transaction_type="expense",
        amount=100,
        currency="INR",
        reporting_currency="INR",
        exchange_rate=1,
        category_id=category.id,
    )

    service.session.add(transaction)
    service.session.commit()

    with pytest.raises(ValueError, match="assigned to transactions"):
        service.delete_category(category.id)


def test_categories_can_be_filtered_by_type(service):
    service.seed_default_categories()

    income = service.list_categories("income")
    expenses = service.list_categories("expense")

    assert all(item.category_type == "income" for item in income)
    assert all(item.category_type == "expense" for item in expenses)


def test_missing_category_operations(service):
    assert service.get_category(999) is None
    assert service.update_category(999, "Missing") is None
    assert service.delete_category(999) is False
