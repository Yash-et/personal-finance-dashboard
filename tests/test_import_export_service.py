
import csv
import io
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from src.database.connection import Base
from src.database.models import Transaction
from src.services.categories import CategoryService
from src.services.import_export import ImportExportService


@pytest.fixture
def service():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)

    TestSession = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )
    session = TestSession()

    CategoryService(session).seed_default_categories()

    try:
        yield ImportExportService(session)
    finally:
        session.close()
        engine.dispose()


def make_csv(rows):
    output = io.StringIO()
    writer = csv.DictWriter(
        output,
        fieldnames=ImportExportService.CSV_COLUMNS,
    )
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


def valid_row(**overrides):
    row = {
        "transaction_type": "expense",
        "amount": "1500.00",
        "currency": "INR",
        "reporting_currency": "INR",
        "exchange_rate": "1.00000000",
        "transaction_date": "2026-12-01",
        "description": "Groceries",
        "category": "Food",
    }
    row.update(overrides)
    return row


def test_import_valid_transaction(service):
    imported = service.import_transactions(make_csv([valid_row()]))

    assert imported == 1

    transactions = service.transaction_service.list_transactions()
    assert len(transactions) == 1
    assert transactions[0].amount == Decimal("1500.00")
    assert transactions[0].category.name == "Food"


def test_import_multiple_transactions(service):
    rows = [
        valid_row(),
        valid_row(amount="2000.00", description="Shopping"),
    ]

    assert service.import_transactions(make_csv(rows)) == 2
    assert len(service.transaction_service.list_transactions()) == 2


def test_import_rejects_invalid_amount(service):
    with pytest.raises(ValueError, match="row 2"):
        service.import_transactions(make_csv([valid_row(amount="-100")]))

    assert service.transaction_service.list_transactions() == []


def test_import_rejects_invalid_currency(service):
    with pytest.raises(ValueError, match="row 2"):
        service.import_transactions(make_csv([valid_row(currency="XYZ")]))

    assert service.transaction_service.list_transactions() == []


def test_import_rejects_unknown_category(service):
    with pytest.raises(ValueError, match="does not exist"):
        service.import_transactions(
            make_csv([valid_row(category="Unknown")])
        )

    assert service.transaction_service.list_transactions() == []


def test_import_rejects_missing_columns(service):
    with pytest.raises(ValueError, match="exactly these columns"):
        service.import_transactions("amount,currency\n100,INR\n")


def test_import_rejects_empty_csv(service):
    with pytest.raises(ValueError, match="empty or missing headers"):
        service.import_transactions("")


def test_import_is_atomic(service):
    rows = [
        valid_row(),
        valid_row(amount="invalid"),
    ]

    with pytest.raises(ValueError, match="row 3"):
        service.import_transactions(make_csv(rows))

    assert service.transaction_service.list_transactions() == []


def test_export_transactions(service):
    service.transaction_service.create_transaction(
        transaction_type="expense",
        amount="1500.00",
        currency="INR",
        reporting_currency="INR",
        transaction_date=date(2026, 12, 1),
        description="Groceries",
    )

    content = service.export_transactions()
    rows = list(csv.DictReader(io.StringIO(content)))

    assert len(rows) == 1
    assert rows[0]["amount"] == "1500.00"
    assert rows[0]["currency"] == "INR"
    assert rows[0]["description"] == "Groceries"


def test_export_import_round_trip(service):
    service.transaction_service.create_transaction(
        transaction_type="expense",
        amount="100.00",
        currency="USD",
        reporting_currency="INR",
        exchange_rate="92.86000000",
        transaction_date=date(2026, 12, 1),
        description="Imported expense",
    )

    content = service.export_transactions()

    # Use a separate in-memory database session for the import.
    engine = service.session.get_bind()
    TestSession = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )

    session = TestSession()
    try:
        importer = ImportExportService(session)
        assert importer.import_transactions(content) == 1

        transactions = session.scalars(select(Transaction)).all()
        assert len(transactions) == 2
        assert transactions[1].amount == Decimal("100.00")
        assert transactions[1].exchange_rate == Decimal("92.86000000")
    finally:
        session.close()
